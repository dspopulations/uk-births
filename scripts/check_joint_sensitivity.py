# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Cross UKB02 recording scenarios with the Morris, allocation and revision choices."""

import argparse
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr
from check_maternal_age_sensitivity import exposures
from check_register_completeness import adjusted_changes, register_periods
from dse_research_utils.environment.setup import init_script
from fit_ratio_trends import summaries
from fit_shared_ratio_trend import checked_observations, fit
from scipy.special import logsumexp
from summarise_ratio_revisions import changes, log_count_weights

from dspopulations_uk_births import (
    annual_expected,
    expected,
    maternal_age_sensitivity,
    revisions,
)
from dspopulations_uk_births.file_io import save_json, save_table
from dspopulations_uk_births.models.ukb05 import NATIONS, annual_counts
from dspopulations_uk_births.paths import DATA_DIR, RAW_DIR, REPO_ROOT
from dspopulations_uk_births.runs import (
    create_run,
    file_hashes,
    read_json,
    verify_hashes,
)

CHECKS = (
    "stable",
    "england-up-scotland-down",
    "scottish-linked-records-down",
    "recent-cohort-shortfall",
    "scottish-recording-85-to-75",
    "scottish-recording-95-to-75",
)
# This check varies all four inputs and fits the adjusted trends directly.
DIRECT = (
    "england-up-scotland-down",
    "original-where-matched",
    "flatter",
    "scotland-pooled",
)


def joint_weights(
    p: xr.Dataset,
    rows: pd.DataFrame,
    versions: dict[str, pd.DataFrame],
    expectations: dict[tuple[str, str], np.ndarray],
    recording: str,
) -> tuple[dict, list[dict]]:
    weights = {}
    diagnostics = []
    for vintage, target in versions.items():
        # First replace the counts at the reference expectation. Then replace the
        # expectation using those SAME target counts in the likelihood ratio.
        log_counts = log_count_weights(p, rows, target).sum(axis=-1)
        count_weights = np.exp(log_counts - logsumexp(log_counts))
        for (curve, allocation), exposure in expectations.items():
            w = count_weights * maternal_age_sensitivity.exposure_weights(
                p, target, exposure
            )
            w = w.ravel() / w.sum()
            ess = float(1 / (w @ w))
            if not np.isfinite(ess) or ess < 0.1 * w.size:
                raise ValueError(
                    f"Insufficient weight overlap: {recording}, {vintage}, {curve}, {allocation}"
                )
            weights[vintage, curve, allocation] = w
            diagnostics.append(
                dict(
                    recording=recording,
                    vintage=vintage,
                    curve=curve,
                    allocation=allocation,
                    weight_ess=ess,
                    draws=w.size,
                    max_weight_share=w.max(),
                )
            )
    return weights, diagnostics


def conditional_results(
    draws: dict[str, np.ndarray], weights: dict, assumptions: dict
) -> list[dict]:
    records = []
    for quantity, sample in draws.items():
        values = sample.ravel()
        order = np.argsort(values)
        ordered = values[order]
        n_negative = np.searchsorted(ordered, 0.0)
        for (vintage, curve, allocation), w in weights.items():
            cumulative = np.cumsum(w[order])
            low, median, high = ordered[
                np.searchsorted(
                    cumulative, cumulative[-1] * np.array([0.025, 0.5, 0.975])
                )
            ]
            records.append(
                {
                    **assumptions,
                    "vintage": vintage,
                    "curve": curve,
                    "allocation": allocation,
                    "quantity": quantity,
                    "mean": float(w @ values),
                    "median": median,
                    "lower_95": low,
                    "upper_95": high,
                    "probability_negative": cumulative[n_negative - 1] / cumulative[-1]
                    if n_negative
                    else 0.0,
                }
            )
    return records


def factor_effects(grid: pd.DataFrame, periods: pd.DataFrame) -> pd.DataFrame:
    """Within the main grid, change just one factor and check additivity of means."""
    definitions = periods.definition.tolist()
    main = grid.loc[grid[definitions].abs().max(axis=1).le(1)].copy()
    baseline = dict.fromkeys(definitions, 0) | {
        "vintage": "latest",
        "curve": "central",
        "allocation": "standard",
    }
    factors = {
        "recording": definitions,
        **{k: [k] for k in ("vintage", "curve", "allocation")},
    }
    reference = main.loc[main[list(baseline)].eq(baseline).all(axis=1)].set_index(
        "quantity"
    )["mean"]
    main["additive_mean"] = main.quantity.map(reference)
    rows = {}
    for factor, varied in factors.items():
        fixed = [k for k in baseline if k not in varied]
        grouped = main.groupby(["quantity", *fixed])["mean"]
        span = grouped.max() - grouped.min()
        rows[factor] = span.groupby("quantity").max()
        at_reference = main[fixed].eq({k: baseline[k] for k in fixed}).all(axis=1)
        keys = ["quantity", *varied]
        single = main.loc[at_reference, keys + ["mean"]]
        matched = main[keys].merge(single, on=keys, validate="many_to_one", how="left")
        main["additive_mean"] += matched["mean"].to_numpy() - main.quantity.map(
            reference
        )
    residual = (main["mean"] - main["additive_mean"]).abs()
    rows["max_absolute_departure_from_additivity"] = residual.groupby(
        main.quantity
    ).max()
    return pd.DataFrame(rows).reset_index()


def direct_check(
    run: Path,
    original: pd.DataFrame,
    recording: pd.Series,
    exposure: np.ndarray,
    results: pd.DataFrame,
) -> None:
    rows = original.assign(
        expected_live_births=exposure,
        recorded_to_expected=original.recorded_live_births / exposure,
        relative_recording=recording,
    )
    fit(rows, run / "combined-direct-fit", target=0.995)
    keys = ["recording", "vintage", "curve", "allocation"]
    weighted = results.set_index(keys).loc[[DIRECT]].reset_index()
    with xr.open_dataset(
        run / "combined-direct-fit/fit.nc", group="posterior", engine="h5netcdf"
    ) as p:
        check = pd.DataFrame(
            [
                {
                    "quantity": name,
                    "direct_mean": values.mean(),
                    **{f"direct_{k}": v for k, v in summaries(values).items()},
                }
                for name, values in changes(p).items()
            ]
        )
    save_table(
        weighted.merge(check, on="quantity", validate="one_to_one"),
        run / "direct-check.csv",
    )


def main() -> None:
    init_script()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "completeness_run",
        type=Path,
        help="Completed output of check_register_completeness.py",
    )
    source = parser.parse_args().completeness_run.resolve()
    run = create_run("UKB02-joint")
    source_hashes = read_json(source / "analysis-inputs.json")
    verify_hashes(source_hashes)
    latest = annual_counts(pd.read_csv(DATA_DIR / "recorded-to-expected.csv"))
    original, audit = revisions.original_counts(
        latest, pd.read_csv(DATA_DIR / "register-observations.csv")
    )
    save_table(audit, run / "count-audit.csv")
    versions = {"latest": latest, "original-where-matched": original}
    table = exposures(latest, run)
    index = pd.MultiIndex.from_frame(latest[["nation", "year"]])
    expectations = {
        (str(g.curve.iat[0]), str(g.allocation.iat[0])): g.set_index(["nation", "year"])
        .loc[index, "expected_live_births"]
        .to_numpy()
        for _, g in table.groupby(["curve", "allocation"])
    }
    np.testing.assert_allclose(
        expectations["central", "standard"],
        latest.expected_live_births,
        atol=1e-8,
        rtol=0,
    )
    periods = register_periods(latest, source / "stable")
    save_table(periods, run / "register-periods.csv")
    grid = []
    extra = []
    diagnostics = []
    fit_files = []
    for name in CHECKS:
        folder = source / name
        rows = checked_observations(folder, latest)
        fit_files.extend(
            [folder / f for f in ["fit.nc", "manifest.json", "observations.csv"]]
        )
        with xr.open_dataset(
            folder / "fit.nc", group="posterior", engine="h5netcdf"
        ) as p:
            weights, checks = joint_weights(p, rows, versions, expectations, name)
            diagnostics.extend(checks)
            if name == "stable":
                slopes = (
                    p.slope.sel(nation=list(NATIONS))
                    .transpose("chain", "draw", "nation")
                    .values
                )
                rate_grid = [
                    *product((-1, 0, 1), repeat=len(periods)),
                    *[(v,) * len(periods) for v in (-2, 2)],
                ]
                for rates in rate_grid:
                    assumptions = dict(zip(periods.definition, rates, strict=True))
                    grid.extend(
                        conditional_results(
                            adjusted_changes(slopes, periods, np.array(rates)),
                            weights,
                            assumptions,
                        )
                    )
            else:
                extra.extend(
                    conditional_results(changes(p), weights, {"recording": name})
                )
        print(f"Completed {name}", flush=True)
    grid_table = pd.DataFrame(grid)
    checks_table = pd.DataFrame(extra)
    save_table(grid_table, run / "joint-sensitivity.csv")
    save_table(factor_effects(grid_table, periods), run / "factor-effects.csv")
    save_table(checks_table, run / "adjusted-trend-checks.csv")
    save_table(pd.DataFrame(diagnostics), run / "weight-checks.csv")
    direct_rows = pd.read_csv(source / DIRECT[0] / "observations.csv")
    direct_check(
        run,
        original,
        direct_rows.relative_recording,
        expectations[DIRECT[2:]],
        checks_table,
    )
    inputs = [
        Path(__file__),
        Path(maternal_age_sensitivity.__file__),
        Path(annual_expected.__file__),
        Path(expected.__file__),
        Path(revisions.__file__),
        DATA_DIR / "extracted/morris-2005.csv",
        DATA_DIR / "births-by-mother-age.csv",
        DATA_DIR / "register-observations.csv",
        *annual_expected.workbooks(RAW_DIR),
        REPO_ROOT / "scripts/check_maternal_age_sensitivity.py",
        REPO_ROOT / "scripts/summarise_ratio_revisions.py",
    ]
    manifest = {
        "sha256": source_hashes | file_hashes(inputs),
        "completeness_run": str(source),
        "fit_inputs_sha256": file_hashes(fit_files, base=source),
        "direct_check": list(DIRECT),
    }
    save_json(manifest, run / "manifest.json")


if __name__ == "__main__":
    main()
