# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Compare annual trends using national and register totals at the same maternal ages."""

import numpy as np
import pandas as pd
from dse_research_utils.environment.setup import init_script
from fit_ratio_trends import fit as fit_national
from fit_shared_ratio_trend import fit as fit_shared

from dspopulations_uk_births.comparison import annual_counts, rescale_register_totals
from dspopulations_uk_births.file_io import save_json, save_table
from dspopulations_uk_births.paths import DATA_DIR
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


def main() -> None:
    init_script()
    run = create_run("register-birth-totals")
    rows = annual_counts(pd.read_csv(DATA_DIR / "recorded-to-expected.csv"))
    scaled = rescale_register_totals(rows)
    save_table(scaled, run / "annual-rescaling.csv")
    for name, observations in [("baseline", rows), ("rescaled", scaled)]:
        fit_shared(observations, run / f"shared-{name}")
        fit_national(
            observations, run / f"national-{name}", separate_slopes=False, slope_sd=0.10
        )

    # Reuse the same draws to resolve shifts smaller than the error of two independent fits.
    estimates = []
    checks = []
    for model in ("shared", "national"):
        with open_posterior(run / f"{model}-baseline") as p:
            if model == "shared":
                draws = annual_changes(p)
            else:
                draws = {
                    name: 100 * np.expm1(p.log_trend.sel(trend_group=name).values)
                    for name in p.trend_group.values
                }
            for scenario, nations in [
                ("Wales", ["Wales"]),
                ("Scotland", ["Scotland"]),
                ("Both", ["Wales", "Scotland"]),
            ]:
                if model == "national" and scenario == "Both":
                    # These slopes are independent, so each needs only its own weights.
                    continue
                expected = np.where(
                    rows.nation.isin(nations),
                    scaled.expected_live_births,
                    rows.expected_live_births,
                )
                # Both models give each register level the same normal prior.
                weights, ess = normalised_weights(
                    exposure_log_weights(p, rows, expected)
                )
                require_support(ess, weights.size, f"{model}, {scenario}")
                checks.append(
                    {
                        "model": model,
                        "scenario": scenario,
                        "draws": weights.size,
                        "weight_ess": ess,
                    }
                )
                for quantity, values in draws.items():
                    if model == "national" and quantity != scenario:
                        continue
                    mean, shift, se = paired_mean(values, weights)
                    low, median, high = SortedDraws(values).quantiles(weights)
                    estimates.append(
                        {
                            "model": model,
                            "rescaled_nations": scenario,
                            "quantity": quantity,
                            "baseline_mean": float(values.mean()),
                            "rescaled_mean": mean,
                            "shift_pp_per_year": shift,
                            "simulation_se_shift": se,
                            "median": median,
                            "lower_95": low,
                            "upper_95": high,
                        }
                    )
    save_table(pd.DataFrame(estimates), run / "trend-comparisons.csv")
    save_table(pd.DataFrame(checks), run / "weight-checks.csv")
    inputs = [*project_code(), DATA_DIR / "recorded-to-expected.csv"]
    save_json(
        {
            "sha256": file_hashes(inputs),
            "fit_manifests_sha256": file_hashes(
                sorted(run.glob("*/manifest.json")), base=run
            ),
        },
        run / "manifest.json",
    )


if __name__ == "__main__":
    main()
