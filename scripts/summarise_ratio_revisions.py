# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Estimate small changes between the two UKB02 fits using common posterior draws."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from dse_research_utils.environment.setup import init_script

from dspopulations_uk_births.file_io import save_json, save_table
from dspopulations_uk_births.posterior import (
    annual_changes,
    interval_summary,
    normalised_weights,
    open_posterior,
    paired_mean,
    require_support,
)
from dspopulations_uk_births.reweighting import count_log_weights
from dspopulations_uk_births.runs import file_hashes, project_code


def summarise(run: Path, prefix: str) -> None:
    latest_dir = run / (prefix + "latest")
    original_dir = run / ("restricted-original" if prefix else "original-where-matched")
    latest = pd.read_csv(latest_dir / "observations.csv")
    original = pd.read_csv(original_dir / "observations.csv")
    rows = []
    diagnostics = []
    with open_posterior(latest_dir) as new, open_posterior(original_dir) as old:
        latest_draws = annual_changes(new)
        original_draws = annual_changes(old)
        log_weights = count_log_weights(new, latest, original)
        for source in ("all matched counts", "England only", "Scotland only"):
            mask = (
                np.ones(len(latest), dtype=bool)
                if source == "all matched counts"
                else latest.nation.eq(source.split()[0]).to_numpy()
            )
            lw = log_weights[:, :, mask].sum(axis=2)
            weights, ess = normalised_weights(lw)
            require_support(ess, lw.size, prefix + source)
            diagnostics.append(
                {
                    "comparison": source,
                    "draws": lw.size,
                    "weight_ess": ess,
                    "max_weight_share": float(weights.max()),
                }
            )
            for name, values in latest_draws.items():
                target, shift, se = paired_mean(values, weights)
                record = {
                    "comparison": source,
                    "quantity": name,
                    "original_where_switched_mean": target,
                    "latest_mean": float(values.mean()),
                    "latest_minus_original_mean": -shift,
                    "simulation_se_shift": se,
                }
                if source == "all matched counts":
                    direct = original_draws[name]
                    record["direct_original_mean"] = float(direct.mean())
                    for label, draws in [("original", direct), ("latest", values)]:
                        for statistic, value in interval_summary(draws).items():
                            record[f"{label}_{statistic}"] = value
                rows.append(record)
    save_table(pd.DataFrame(rows), run / (prefix + "revision-shifts.csv"))
    save_table(pd.DataFrame(diagnostics), run / (prefix + "weight-checks.csv"))


def main() -> None:
    init_script()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    run = parser.parse_args().run
    summarise_run(run)


def summarise_run(run: Path) -> None:
    for prefix in ("", "restricted-"):
        summarise(run, prefix)
    save_json(
        {
            "fits_sha256": file_hashes(sorted(run.glob("*/fit.nc")), base=run),
            "sha256": file_hashes(project_code()),
        },
        run / "summary-inputs.json",
    )


if __name__ == "__main__":
    main()
