# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Fit the shared trend and estimate all national rate differences from joint draws."""

import json
import platform
from dataclasses import asdict
from datetime import UTC, datetime
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd
import pymc as pm
import xarray as xr
from dse_research_utils.environment.setup import init_script
from dse_research_utils.metadata.provenance import (
    git_snapshot,
    package_versions,
    sha256_file,
)
from dse_research_utils.statistics.sampling_quality import sampling_quality
from fit_ratio_trends import save_table, summaries

from dspopulations_uk_births import PACKAGE_LIST
from dspopulations_uk_births.file_io import write_atomically, write_text_atomically
from dspopulations_uk_births.models import ukb02, ukb05
from dspopulations_uk_births.paths import DATA_DIR, REPO_ROOT, resolve_output_root


def trend_tables(draws: xr.Dataset) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    changes = 100 * np.expm1(draws.slope)
    shared = 100 * np.expm1(draws.shared.values)
    nations = draws.nation.values.tolist()
    rates = [
        {
            "series": "Shared"
            if len(nations) == 3
            else "Shared (" + " and ".join(nations) + ")",
            **summaries(shared),
            "probability_decline": float((shared < 0).mean()),
        }
    ]
    for nation in nations:
        values = changes.sel(nation=nation).values
        rates.append(
            {
                "series": nation,
                **summaries(values),
                "probability_decline": float((values < 0).mean()),
            }
        )
    pairs = []
    for first, second in combinations(nations, 2):
        difference = (changes.sel(nation=first) - changes.sel(nation=second)).values
        pairs.append(
            {
                "first": first,
                "second": second,
                **summaries(difference),
                "probability_first_lower": float((difference < 0).mean()),
            }
        )
    gap = (changes.max("nation") - changes.min("nation")).values
    return (
        pd.DataFrame(rates),
        pd.DataFrame(pairs),
        {**summaries(gap), "probability_range_over_2pp": float((gap > 2).mean())},
    )


def fit(
    rows: pd.DataFrame,
    directory: Path,
    spread_scale: float,
    *,
    target: float = 0.985,
    nations: tuple[str, ...] = ukb05.NATIONS,
) -> None:
    directory.mkdir()
    save_table(rows, directory / "observations.csv")
    seed, draws, tune, chains = 451026, 2500, 1800, 4
    with ukb02.build_model(rows, spread_scale, nations=nations):
        prior = pm.sample_prior_predictive(draws=3000, random_seed=seed, backend="c")
        trace = pm.sample(
            draws,
            tune=tune,
            chains=chains,
            cores=1,
            random_seed=seed + 1,
            target_accept=target,
            nuts_sampler="pymc",
            backend="c",
            progressbar=False,
        )
        predictive = pm.sample_posterior_predictive(
            trace, random_seed=seed + 2, backend="c", progressbar=False
        )
    quality = sampling_quality(trace, var_names=ukb02.PARAMETERS)
    print(directory.name, quality.summary_line(), flush=True)
    paths = [
        Path(__file__),
        Path(ukb02.__file__),
        Path(ukb05.__file__),
        REPO_ROOT / "scripts/fit_ratio_trends.py",
        DATA_DIR / "recorded-to-expected.csv",
        REPO_ROOT / "uv.lock",
    ]
    manifest = {
        "model": "UKB02",
        "nations": list(nations),
        "scenario": directory.name,
        "spread_prior_scale": spread_scale,
        "prior_draws": 3000,
        "posterior_draws_per_chain": draws,
        "tune": tune,
        "chains": chains,
        "target_accept": target,
        "sampler": "PyMC NUTS, C backend",
        "seeds_prior_fit_predictive": [seed, seed + 1, seed + 2],
        "diagnostics": asdict(quality),
        "git": asdict(git_snapshot(REPO_ROOT)),
        "python": platform.python_version(),
        "packages": package_versions(
            [*PACKAGE_LIST, "dse-research-utils", "arviz-stats", "xarray"]
        ),
        "sha256": {str(p.relative_to(REPO_ROOT)): sha256_file(p) for p in paths},
        "input_observations_sha256": sha256_file(directory / "observations.csv"),
    }
    write_text_atomically(
        directory / "manifest.json",
        json.dumps(manifest, indent=2, allow_nan=False) + "\n",
    )
    if (
        quality.unassessable
        or quality.max_rhat > 1.01
        or quality.min_ess < 400
        or quality.n_divergences != 0
        or quality.min_bfmi is None
        or quality.min_bfmi < 0.3
    ):
        raise RuntimeError(f"Sampler checks failed in {directory}")
    write_atomically(
        directory / "fit.nc", lambda dest: trace.to_netcdf(dest, engine="h5netcdf")
    )
    posterior = trace.children["posterior"].dataset
    rates, pairs, gap = trend_tables(posterior)
    _, _, prior_gap = trend_tables(prior.children["prior"].dataset)
    save_table(rates, directory / "annual-change-percent.csv")
    save_table(pairs, directory / "rate-differences-pp.csv")
    save_table(
        pd.DataFrame(
            [
                {"distribution": "prior", **prior_gap},
                {"distribution": "posterior", **gap},
            ]
        ),
        directory
        / (
            "three-nation-range-pp.csv"
            if len(nations) == 3
            else "two-nation-range-pp.csv"
        ),
    )
    annual = rows[
        ["nation", "year", "definition", "recorded_live_births", "expected_live_births"]
    ].copy()
    for name, array in [
        ("ratio", posterior.ratio),
        ("prior_count", prior.children["prior_predictive"].dataset["count"]),
        (
            "predictive_count",
            predictive.children["posterior_predictive"].dataset["count"],
        ),
    ]:
        for label, values in zip(
            ("lower_95", "median", "upper_95"),
            array.quantile([0.025, 0.5, 0.975], dim=("chain", "draw")).values,
            strict=True,
        ):
            annual[f"{name}_{label}"] = values
    save_table(annual, directory / "annual-fit.csv")


def main() -> None:
    init_script()
    rows = ukb05.annual_counts(pd.read_csv(DATA_DIR / "recorded-to-expected.csv"))
    run = (
        resolve_output_root() / "UKB02" / datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    )
    run.mkdir(parents=True)
    print(run, flush=True)
    fit(rows, run / "main", 0.03)
    fit(rows, run / "narrower-spread", 0.01)
    fit(rows, run / "wider-spread", 0.08, target=0.998)
    shared_years = rows.groupby("year").nation.nunique()
    fit(
        rows.loc[
            rows.year.isin(shared_years.index[shared_years.eq(len(ukb05.NATIONS))])
        ],
        run / "common-years",
        0.03,
    )
    selections = ukb05.denominator_selections(rows)
    save_table(selections, run / "denominator-selections.csv")
    availability = []
    for name in ("no_known_mismatch", "confirmed_match", "retain_registration_proxy"):
        selected = rows.loc[selections[name]]
        nations = tuple(n for n in ukb05.NATIONS if n in set(selected.nation))
        availability.append(
            {
                "selection": name,
                "nations": ", ".join(nations),
                "observations": len(selected),
                "shared_trend_estimable": len(nations) >= 2,
                "pairwise_comparisons": "; ".join(
                    f"{a} minus {b}" for a, b in combinations(nations, 2)
                ),
            }
        )
        if len(nations) >= 2:
            fit(selected, run / name, 0.03, nations=nations, target=0.995)
    save_table(pd.DataFrame(availability), run / "comparison-availability.csv")


if __name__ == "__main__":
    main()
