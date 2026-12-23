# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Fit the shared trend and estimate all national rate differences from joint draws."""

from itertools import combinations
from pathlib import Path
from tempfile import TemporaryDirectory, mkdtemp

import numpy as np
import pandas as pd
import xarray as xr
from dse_research_utils.environment.setup import init_script
from dse_research_utils.metadata.provenance import sha256_file

from dspopulations_uk_births import comparison
from dspopulations_uk_births.file_io import save_json, save_table, write_atomically
from dspopulations_uk_births.models import fitting, ukb02, ukb05
from dspopulations_uk_births.paths import DATA_DIR, REPO_ROOT
from dspopulations_uk_births.posterior import interval_summary
from dspopulations_uk_births.runs import (
    create_run,
    diagnostics_pass,
    environment_record,
    file_hashes,
    read_json,
    verify_hashes,
)

TARGET_ACCEPT = 0.985


def trend_tables(draws: xr.Dataset) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    changes = 100 * np.expm1(draws.slope)
    shared = 100 * np.expm1(draws.shared.values)
    nations = draws.nation.values.tolist()
    rates = [
        {
            "series": "Shared"
            if len(nations) == 3
            else "Shared (" + " and ".join(nations) + ")",
            **interval_summary(shared),
            "probability_decline": float((shared < 0).mean()),
        }
    ]
    for nation in nations:
        values = changes.sel(nation=nation).values
        rates.append(
            {
                "series": nation,
                **interval_summary(values),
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
                **interval_summary(difference),
                "probability_first_lower": float((difference < 0).mean()),
            }
        )
    gap = (changes.max("nation") - changes.min("nation")).values
    return (
        pd.DataFrame(rates),
        pd.DataFrame(pairs),
        {
            **interval_summary(gap),
            "probability_range_over_2pp": float((gap > 2).mean()),
        },
    )


def fit(
    rows: pd.DataFrame,
    directory: Path,
    *,
    spread_scale: float = ukb02.SPREAD_SCALE,
    target: float = TARGET_ACCEPT,
    nations: tuple[str, ...] = comparison.NATIONS,
) -> None:
    directory.mkdir()
    save_table(rows, directory / "observations.csv")
    settings = fitting.SamplerSettings(
        prior_draws=3000, tune=1800, draws=2500, target_accept=target, seed=451026
    )
    model = ukb02.build_model(rows, spread_scale, nations=nations)
    drawn = fitting.sample(model, settings, ukb02.PARAMETERS)
    print(directory.name, drawn.quality.summary_line(), flush=True)
    manifest = {
        "model": "UKB02",
        "nations": list(nations),
        "scenario": directory.name,
        "spread_prior_scale": spread_scale,
        "prior_draws": settings.prior_draws,
        "posterior_draws_per_chain": settings.draws,
        "tune": settings.tune,
        "chains": settings.chains,
        "target_accept": settings.target_accept,
        "sampler": fitting.SAMPLER,
        "seeds_prior_fit_predictive": settings.seeds,
        "diagnostics": fitting.diagnostics_record(drawn.quality),
        **environment_record(),
        # Later scripts reuse a fit only while each of these files is unchanged.
        "sha256": file_hashes(
            [
                Path(__file__),
                Path(ukb02.__file__),
                Path(ukb05.__file__),
                Path(comparison.__file__),
                Path(fitting.__file__),
                DATA_DIR / "recorded-to-expected.csv",
                REPO_ROOT / "uv.lock",
            ]
        ),
        "input_observations_sha256": sha256_file(directory / "observations.csv"),
    }
    save_json(manifest, directory / "manifest.json")
    if not diagnostics_pass(manifest["diagnostics"]):
        raise RuntimeError(f"Sampler checks failed in {directory}")
    write_atomically(
        directory / "fit.nc",
        lambda temporary: drawn.trace.to_netcdf(temporary, engine="h5netcdf"),
    )
    posterior = drawn.posterior
    rates, pairs, gap = trend_tables(posterior)
    _, _, prior_gap = trend_tables(drawn.prior)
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
    ].reset_index(drop=True)
    save_table(
        annual.join(
            fitting.annual_quantiles(
                {
                    "ratio": posterior.ratio,
                    "prior_count": drawn.prior_count,
                    "predictive_count": drawn.predictive_count,
                },
                ("lower_95", "median", "upper_95"),
            )
        ),
        directory / "annual-fit.csv",
    )


def checked_observations(
    folder: Path, expected: pd.DataFrame | None = None
) -> pd.DataFrame:
    """Return a saved fit's observations if later analysis may reuse the fit.

    Check its model, sampler diagnostics, code and data. Then check that its
    observations match ``expected``, if given.
    """
    manifest = read_json(folder / "manifest.json")
    if (
        manifest["model"] != "UKB02"
        or manifest["scenario"] != folder.name
        or manifest["spread_prior_scale"] != ukb02.SPREAD_SCALE
    ):
        raise ValueError(f"Unexpected baseline model in {folder}")
    if not diagnostics_pass(manifest["diagnostics"]):
        raise ValueError(f"Failed sampler checks in {folder}")
    verify_hashes(manifest["sha256"])
    path = folder / "observations.csv"
    verify_hashes({path.name: manifest["input_observations_sha256"]}, base=folder)
    rows = pd.read_csv(path)
    if expected is not None:
        pd.testing.assert_frame_equal(
            rows[expected.columns], expected, check_dtype=False, rtol=1e-12, atol=1e-12
        )
    return rows


def resume_fit(rows: pd.DataFrame, folder: Path, *, target: float) -> None:
    """Reuse a checked fit, or publish a fresh one after all summaries are written."""
    if (folder / "fit.nc").is_file() and (folder / "annual-fit.csv").is_file():
        checked_observations(folder, rows)
        return
    if folder.exists():
        # Keep a partial fit outside the one-level search for completed fits.
        backup = Path(mkdtemp(prefix=".incomplete-", dir=folder.parent))
        folder.rename(backup / folder.name)
    print("Fitting", folder, flush=True)
    with TemporaryDirectory(prefix=".sampling-", dir=folder.parent) as work:
        staged = Path(work) / folder.name
        fit(rows, staged, target=target)
        staged.rename(folder)


def main() -> None:
    init_script()
    rows = comparison.annual_counts(pd.read_csv(DATA_DIR / "recorded-to-expected.csv"))
    run = create_run("UKB02")
    fit(rows, run / "main")
    fit(rows, run / "narrower-spread", spread_scale=0.01)
    fit(rows, run / "wider-spread", spread_scale=0.08, target=0.998)
    shared_years = rows.groupby("year").nation.nunique()
    fit(
        rows.loc[
            rows.year.isin(shared_years.index[shared_years.eq(len(comparison.NATIONS))])
        ],
        run / "common-years",
    )
    selections = comparison.denominator_selections(rows)
    save_table(selections, run / "denominator-selections.csv")
    availability = []
    for name in ("no_known_mismatch", "confirmed_match", "retain_registration_proxy"):
        selected = rows.loc[selections[name]]
        nations = tuple(n for n in comparison.NATIONS if n in set(selected.nation))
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
            fit(selected, run / name, nations=nations, target=0.995)
    save_table(pd.DataFrame(availability), run / "comparison-availability.csv")


if __name__ == "__main__":
    main()
