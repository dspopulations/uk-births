# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Check how each register period contributes to the recording adjustment."""

import numpy as np
import pandas as pd
import pytest
import xarray as xr

from dspopulations_uk_births.paths import REPO_ROOT


def test_period_information_removes_each_intercept_and_allows_for_dispersion(
    tmp_path, monkeypatch
):
    monkeypatch.syspath_prepend(str(REPO_ROOT / "scripts"))
    from check_register_completeness import register_periods

    years = np.array([2000, 2001, 2004, 2020, 2021])
    mu = np.array([2.0, 1.0, 4.0, 1.0, 1.0])
    rows = pd.DataFrame(
        {
            "nation": "Scotland",
            "source": ["old"] * 3 + ["new"] * 2,
            "definition": ["a"] * 3 + ["b"] * 2,
            "year": years,
            "expected_live_births": mu,
        }
    )
    dataset = xr.Dataset(
        {
            "ratio": (("chain", "draw", "observation"), np.ones((1, 1, len(rows)))),
            "log_extra_cv": (("chain", "draw", "nation"), np.zeros((1, 1, 1))),
        },
        coords={
            "nation": ["Scotland"],
            "observation": (rows.nation + " " + rows.year.astype(str)).tolist(),
        },
    )
    dataset.to_netcdf(tmp_path / "fit.nc", group="posterior", engine="h5netcdf")
    periods = register_periods(rows, tmp_path).set_index("source")
    # With alpha = 1, the annual weights are mu/(1+mu). Take the slope
    # information after removing the intercept from the two-column design.
    w = np.diag(mu[:3] / (1 + mu[:3]))
    design = np.column_stack([np.ones(3), years[:3] - 2000])
    fisher = design.T @ w @ design
    old = fisher[1, 1] - fisher[0, 1] ** 2 / fisher[0, 0]
    assert periods.at["old", "slope_information"] == pytest.approx(old)
    assert periods.at["new", "slope_information"] == pytest.approx(0.25)
    assert periods.at["new", "national_information_share"] == pytest.approx(
        0.25 / (0.25 + old)
    )
