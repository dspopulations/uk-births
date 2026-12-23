# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Check UKB02 under alternative Morris curves and empirical age-band allocations."""

from pathlib import Path

import numpy as np
import pandas as pd
from dse_research_utils.environment.setup import init_script
from fit_shared_ratio_trend import fit

from dspopulations_uk_births import (
    annual_expected,
    maternal_age_sensitivity,
)
from dspopulations_uk_births.annual_expected import ALLOCATIONS, annual_age_profiles
from dspopulations_uk_births.comparison import annual_counts
from dspopulations_uk_births.file_io import save_json, save_table
from dspopulations_uk_births.paths import DATA_DIR, RAW_DIR
from dspopulations_uk_births.posterior import (
    SortedDraws,
    annual_changes,
    normalised_weights,
    open_posterior,
    paired_mean,
    require_support,
)
from dspopulations_uk_births.reweighting import exposure_log_weights
from dspopulations_uk_births.runs import create_run, file_hashes, project_code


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
    for allocation in ALLOCATIONS:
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
    run = create_run("UKB02-maternal-age")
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
    fit(rows, run / "baseline")
    results = []
    checks = []
    with open_posterior(run / "baseline") as p:
        draws = {
            name: SortedDraws(values) for name, values in annual_changes(p).items()
        }
        for (allocation, curve), expected in scenarios.items():
            weights, ess = normalised_weights(exposure_log_weights(p, rows, expected))
            checks.append(
                {
                    "allocation": allocation,
                    "curve": curve,
                    "weight_ess": ess,
                    "draws": weights.size,
                    "max_weight_share": weights.max(),
                }
            )
            require_support(ess, weights.size, f"{allocation}, {curve}")
            for name, values in draws.items():
                mean, shift, se = paired_mean(
                    values.values.reshape(weights.shape), weights
                )
                low, median, high = values.quantiles(weights)
                results.append(
                    {
                        "allocation": allocation,
                        "curve": curve,
                        "quantity": name,
                        "mean": mean,
                        "mean_shift_from_baseline": shift,
                        "simulation_se_shift": se,
                        "median": median,
                        "lower_95": low,
                        "upper_95": high,
                        "probability_negative": values.probability_negative(weights),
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
    fit(other, run / "direct-check")
    with open_posterior(run / "direct-check") as p:
        means = {
            name: float(values.mean()) for name, values in annual_changes(p).items()
        }
    checked = result.loc[
        result.allocation.eq(extreme.allocation) & result.curve.eq(extreme.curve)
    ].copy()
    checked["direct_fit_mean"] = checked.quantity.map(means)
    save_table(checked, run / "direct-check.csv")
    paths = [
        *project_code(),
        DATA_DIR / "births-by-mother-age.csv",
        DATA_DIR / "extracted/morris-2005.csv",
        *annual_expected.workbooks(RAW_DIR),
    ]
    save_json(file_hashes(paths), run / "sensitivity-inputs.json")


if __name__ == "__main__":
    main()
