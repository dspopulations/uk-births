# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Compare annual trends using national and register totals at the same maternal ages."""

import json
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr
from dse_research_utils.environment.setup import init_script
from dse_research_utils.metadata.provenance import sha256_file
from fit_ratio_trends import fit as fit_national
from fit_ratio_trends import save_table
from fit_shared_ratio_trend import fit as fit_shared
from summarise_ratio_revisions import changes, paired_mean

from dspopulations_uk_births.comparison import rescale_register_totals
from dspopulations_uk_births.file_io import write_text_atomically
from dspopulations_uk_births.maternal_age_sensitivity import exposure_weights
from dspopulations_uk_births.models.ukb05 import annual_counts
from dspopulations_uk_births.paths import DATA_DIR, REPO_ROOT, resolve_output_root


def main() -> None:
    init_script()
    run = (
        resolve_output_root()
        / "register-birth-totals"
        / datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    )
    run.mkdir(parents=True)
    print(run, flush=True)
    rows = annual_counts(pd.read_csv(DATA_DIR / "recorded-to-expected.csv"))
    scaled = rescale_register_totals(rows)
    save_table(scaled, run / "annual-rescaling.csv")
    for name, observations in [("baseline", rows), ("rescaled", scaled)]:
        fit_shared(observations, run / f"shared-{name}", 0.03)
        fit_national(
            observations, run / f"national-{name}", separate_slopes=False, slope_sd=0.10
        )

    # Reuse the same draws to resolve shifts smaller than the error of two independent fits.
    estimates = []
    checks = []
    for model in ("shared", "national"):
        with xr.open_dataset(
            run / f"{model}-baseline/fit.nc", group="posterior", engine="h5netcdf"
        ) as p:
            if model == "shared":
                draws = changes(p)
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
                weights = exposure_weights(p, rows, expected)
                ess = float(weights.sum() ** 2 / np.square(weights).sum())
                if not np.isfinite(ess) or ess < 0.1 * weights.size:
                    raise ValueError(
                        f"Too little overlap to weight {model}, {scenario}"
                    )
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
                    mean, reverse_shift, se = paired_mean(values, weights)
                    low, median, high = np.quantile(
                        values.ravel(),
                        [0.025, 0.5, 0.975],
                        weights=weights.ravel(),
                        method="inverted_cdf",
                    )
                    estimates.append(
                        {
                            "model": model,
                            "rescaled_nations": scenario,
                            "quantity": quantity,
                            "baseline_mean": float(values.mean()),
                            "rescaled_mean": mean,
                            "shift_pp_per_year": -reverse_shift,
                            "simulation_se_shift": se,
                            "median": median,
                            "lower_95": low,
                            "upper_95": high,
                        }
                    )
    save_table(pd.DataFrame(estimates), run / "trend-comparisons.csv")
    save_table(pd.DataFrame(checks), run / "weight-checks.csv")
    inputs = [
        Path(__file__),
        REPO_ROOT / "scripts/summarise_ratio_revisions.py",
        REPO_ROOT / "src/dspopulations_uk_births/comparison.py",
        REPO_ROOT / "src/dspopulations_uk_births/maternal_age_sensitivity.py",
        DATA_DIR / "recorded-to-expected.csv",
    ]
    write_text_atomically(
        run / "manifest.json",
        json.dumps(
            {
                "sha256": {
                    str(path.relative_to(REPO_ROOT)): sha256_file(path)
                    for path in inputs
                },
                "fit_manifests_sha256": {
                    str(path.relative_to(run)): sha256_file(path)
                    for path in sorted(run.glob("*/manifest.json"))
                },
            },
            indent=2,
        )
        + "\n",
    )


if __name__ == "__main__":
    main()
