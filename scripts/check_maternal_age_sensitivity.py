# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Check UKB02 under alternative Morris curves and empirical age-band allocations."""

import json
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr
from dse_research_utils.environment.setup import init_script
from dse_research_utils.metadata.provenance import sha256_file
from fit_ratio_trends import save_table
from fit_shared_ratio_trend import fit
from summarise_ratio_revisions import changes, paired_mean

from dspopulations_uk_births import annual_expected, maternal_age_sensitivity
from dspopulations_uk_births.annual_expected import Allocation, annual_age_profiles
from dspopulations_uk_births.file_io import write_text_atomically
from dspopulations_uk_births.models.ukb05 import annual_counts
from dspopulations_uk_births.paths import (
    DATA_DIR,
    RAW_DIR,
    REPO_ROOT,
    resolve_output_root,
)


def exposures(rows: pd.DataFrame, run: Path) -> pd.DataFrame:
    births = pd.read_csv(DATA_DIR / "births-by-mother-age.csv")
    limits = pd.read_csv(DATA_DIR / "extracted/morris-2005.csv")
    wanted = set(zip(rows.nation, rows.year, strict=True))
    ages = np.arange(
        int(births.mother_age_low.min()),
        int(max(births.mother_age_low.max(), births.mother_age_high.max())) + 1,
    )
    curves = maternal_age_sensitivity.risk_profiles(ages, limits)
    save_table(pd.DataFrame({"age": ages, **curves}), run / "risk-profiles.csv")
    records = []
    allocations: tuple[Allocation, ...] = (
        "standard",
        "scotland-nearby",
        "scotland-pooled",
    )
    for allocation in allocations:
        for info, counts in annual_age_profiles(births, RAW_DIR, allocation):
            if (info["nation"], info["year"]) not in wanted:
                continue
            total = info["live_births"]
            profile = (
                counts.reindex(ages, fill_value=0).to_numpy()
                * total
                / (total - info["births_age_unstated"])
            )
            np.testing.assert_allclose(profile.sum(), total, rtol=0, atol=1e-7)
            for name, curve in curves.items():
                records.append(
                    {
                        **info,
                        "allocation": allocation,
                        "curve": name,
                        "expected_live_births": float(profile @ curve),
                    }
                )
    table = pd.DataFrame(records)
    save_table(table, run / "expected-by-scenario.csv")
    return table


def main() -> None:
    init_script()
    run = (
        resolve_output_root()
        / "UKB02-maternal-age"
        / datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    )
    run.mkdir(parents=True)
    print(run, flush=True)
    rows = annual_counts(pd.read_csv(DATA_DIR / "recorded-to-expected.csv"))
    table = exposures(rows, run)
    index = pd.MultiIndex.from_frame(rows[["nation", "year"]])
    scenarios = {
        (str(group.allocation.iat[0]), str(group.curve.iat[0])): group.set_index(
            ["nation", "year"]
        )
        .loc[index, "expected_live_births"]
        .to_numpy()
        for _, group in table.groupby(["allocation", "curve"])
    }
    np.testing.assert_allclose(
        scenarios["standard", "central"], rows.expected_live_births, rtol=0, atol=1e-8
    )
    fit(rows, run / "baseline", 0.03)
    results = []
    checks = []
    with xr.open_dataset(
        run / "baseline/fit.nc", group="posterior", engine="h5netcdf"
    ) as p:
        draws = changes(p)
        for (allocation, curve), expected in scenarios.items():
            weights = maternal_age_sensitivity.exposure_weights(p, rows, expected)
            ess = float(weights.sum() ** 2 / np.square(weights).sum())
            checks.append(
                {
                    "allocation": allocation,
                    "curve": curve,
                    "weight_ess": ess,
                    "draws": weights.size,
                    "max_weight_share": weights.max() / weights.sum(),
                }
            )
            if not np.isfinite(ess) or ess < 0.1 * weights.size:
                raise ValueError(
                    f"Insufficient overlap for {allocation}, {curve}: refit this scenario"
                )
            for name, values in draws.items():
                mean, reverse_shift, se = paired_mean(values, weights)
                low, median, high = np.quantile(
                    values.ravel(),
                    [0.025, 0.5, 0.975],
                    weights=weights.ravel(),
                    method="inverted_cdf",
                )
                results.append(
                    {
                        "allocation": allocation,
                        "curve": curve,
                        "quantity": name,
                        "mean": mean,
                        "mean_shift_from_baseline": -reverse_shift,
                        "simulation_se_shift": se,
                        "median": median,
                        "lower_95": low,
                        "upper_95": high,
                        "probability_negative": np.average(values < 0, weights=weights),
                    }
                )
    result = pd.DataFrame(results)
    save_table(result, run / "sensitivity.csv")
    save_table(pd.DataFrame(checks), run / "weight-checks.csv")
    # Verify the combination that moves any of the three between-nation comparisons furthest.
    pairs = result.loc[result.quantity.str.contains(" minus ")]
    extreme = pairs.loc[pairs.mean_shift_from_baseline.abs().idxmax()]
    expected = scenarios[extreme.allocation, extreme.curve]
    other = rows.assign(
        expected_live_births=expected,
        recorded_to_expected=rows.recorded_live_births / expected,
    )
    fit(other, run / "direct-check", 0.03)
    with xr.open_dataset(
        run / "direct-check/fit.nc", group="posterior", engine="h5netcdf"
    ) as p:
        means = {name: float(values.mean()) for name, values in changes(p).items()}
    checked = result.loc[
        result.allocation.eq(extreme.allocation) & result.curve.eq(extreme.curve)
    ].copy()
    checked["direct_fit_mean"] = checked.quantity.map(means)
    save_table(checked, run / "direct-check.csv")
    paths = [
        Path(__file__),
        Path(annual_expected.__file__),
        Path(maternal_age_sensitivity.__file__),
        REPO_ROOT / "scripts/summarise_ratio_revisions.py",
        REPO_ROOT / "src/dspopulations_uk_births/expected.py",
        DATA_DIR / "births-by-mother-age.csv",
        DATA_DIR / "extracted/morris-2005.csv",
        RAW_DIR / "ons" / f"{annual_expected.ONS}.xlsx",
        RAW_DIR / "nrs" / f"{annual_expected.NRS}.xlsx",
    ]
    write_text_atomically(
        run / "sensitivity-inputs.json",
        json.dumps(
            {str(path.relative_to(REPO_ROOT)): sha256_file(path) for path in paths},
            indent=2,
        )
        + "\n",
    )


if __name__ == "__main__":
    main()
