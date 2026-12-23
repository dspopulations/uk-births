# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Refit the joint scenarios giving the greatest shared rise and Welsh relative decline."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr
from check_joint_register_age import expected_array
from check_register_completeness import adjusted_changes
from dse_research_utils.environment.setup import init_script
from fit_ratio_trends import summaries
from fit_shared_ratio_trend import resume_fit

from dspopulations_uk_births.comparison import rescale_register_totals
from dspopulations_uk_births.file_io import save_json, save_table
from dspopulations_uk_births.joint_register_age import Scenario
from dspopulations_uk_births.models.ukb05 import NATIONS, annual_counts
from dspopulations_uk_births.paths import DATA_DIR
from dspopulations_uk_births.revisions import original_counts
from dspopulations_uk_births.runs import (
    file_hashes,
    project_code,
    read_json,
    verify_hashes,
)


def main():
    init_script()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    run = parser.parse_args().run
    verify_hashes(read_json(run / "manifest.json")["inputs_sha256"])
    table = pd.read_csv(run / "annual-expectations.csv")
    grid = pd.read_csv(run / "stable/results.csv")
    latest = annual_counts(pd.read_csv(DATA_DIR / "recorded-to-expected.csv"))
    original, _ = original_counts(
        latest, pd.read_csv(DATA_DIR / "register-observations.csv")
    )
    periods = pd.read_csv(run / "register-periods.csv")
    lookup = {
        key: g.set_index("year")
        .loc[
            latest.loc[latest.nation.eq(g.nation.iat[0]), "year"],
            "expected_live_births",
        ]
        .to_numpy()
        for key, g in table.groupby(
            ["nation", "shape", "start", "end", "allocation", "curve"]
        )
    }
    checks = []
    for name, quantity, policy in [
        ("shared-rise", "Shared", "one-percent-maximum"),
        ("welsh-decline", "Wales minus Scotland", "one-percent-minimum"),
    ]:
        candidates = grid[(grid.quantity == quantity) & (grid.policy == policy)]
        index = (
            candidates["median"].idxmax()
            if name == "shared-rise"
            else candidates["median"].idxmin()
        )
        chosen = grid.loc[index]
        scenario = Scenario(**chosen[list(Scenario._fields)].to_dict())
        expected = expected_array(latest, lookup, scenario)
        source = original if scenario.vintage == "original-where-matched" else latest
        rows = source.assign(
            expectation_register_total=rescale_register_totals(
                latest
            ).register_all_live_births,
            expected_live_births=expected,
            recorded_to_expected=source.recorded_live_births / expected,
        )
        folder = run / f"check-{name}"
        resume_fit(rows, folder, target=0.995)
        rates = (
            np.full(len(periods), -1)
            if name == "shared-rise"
            else np.select(
                [periods.nation.eq("Wales"), periods.nation.eq("Scotland")],
                [1, -1],
                default=0,
            )
        )
        with xr.open_dataset(
            folder / "fit.nc", engine="h5netcdf", group="posterior"
        ) as p:
            slopes = (
                p.slope.sel(nation=list(NATIONS))
                .transpose("chain", "draw", "nation")
                .values
            )
            values = adjusted_changes(slopes, periods, rates)[quantity]
            checks.append(
                {
                    **chosen.to_dict(),
                    **{f"direct_{k}": v for k, v in summaries(values).items()},
                }
            )
    save_table(pd.DataFrame(checks), run / "extreme-checks.csv")
    inputs = [
        *project_code(),
        DATA_DIR / "recorded-to-expected.csv",
        DATA_DIR / "register-observations.csv",
        run / "manifest.json",
        run / "annual-expectations.csv",
        run / "register-periods.csv",
        run / "stable/results.csv",
        *sorted(run.glob("check-*/manifest.json")),
    ]
    save_json(file_hashes(inputs), run / "extreme-check-inputs.json")


if __name__ == "__main__":
    main()
