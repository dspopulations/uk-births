# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Regression checks for maternal-age projection inputs and missing-nation transfer."""

import numpy as np
import pandas as pd
import pytest
import xarray as xr

from dspopulations_uk_births.models.modern import NATIONS
from dspopulations_uk_births.paths import DATA_DIR, REPO_ROOT


def test_age_grid_and_matched_uk_birth_total(monkeypatch):
    monkeypatch.syspath_prepend(str(REPO_ROOT / "scripts"))
    from project_live_births import demographics

    table = pd.read_csv(DATA_DIR / "extracted/ons-projected-births.csv")
    weights = pd.Series([1, 1, 1, 1], index=[14, 15, 46, 48])
    result = demographics(table, weights)
    assert result.loc[("principal", 2036), "births"].sum() == 629068
    assert result.loc[("principal", 2036), "expected"].sum() == pytest.approx(
        1994.9, abs=0.1
    )
    with pytest.raises(ValueError, match="Incomplete"):
        demographics(table.iloc[1:], weights)


def test_transfer_weights_joint_draws_and_different_last_years(monkeypatch):
    monkeypatch.syspath_prepend(str(REPO_ROOT / "scripts"))
    from project_live_births import project

    names = [*NATIONS, "Northern Ireland"]
    index = pd.MultiIndex.from_tuples(
        [("principal", 2027, n) for n in names], names=["variant", "year", "nation"]
    )
    demo = pd.DataFrame(
        {
            "births": [100, 100, 100, 100],
            "expected": [10, 20, 30, 40],
            "expected_tail": [10, 20, 30, 40],
        },
        index=index,
    )
    years = [2023, 2020, 2023]
    obs = pd.DataFrame({"nation": NATIONS, "year": years})
    dims = ("chain", "draw", "nation")
    p = xr.Dataset(
        {
            "ratio": (("chain", "draw", "observation"), np.array([[[0.5, 0.6, 0.7]]])),
            "slope": (dims, np.zeros((1, 1, 3))),
            "bend": (dims, np.zeros((1, 1, 3))),
        },
        coords={
            "nation": NATIONS,
            "observation": [f"{n}-{y}" for n, y in zip(NATIONS, years, strict=True)],
        },
    )
    # The third draw has more births. The posterior median stays at the first
    # draw while the arithmetic mean increases.
    p = xr.concat([p, p, p.assign(ratio=p.ratio * 1.4)], dim="draw")
    result = project(demo, p, obs).set_index("nation")
    assert result.loc["Northern Ireland", "mean_median"] == pytest.approx(40 * 38 / 60)
    assert result.loc["United Kingdom", "mean_median"] == pytest.approx(
        result.loc[names, "mean_median"].sum()
    )
    assert result.loc["United Kingdom", "prevalence_median"] == pytest.approx(
        (38 + 40 * 38 / 60) / 400 * 10000
    )
    p["slope"] = (dims, np.full((1, 3, 3), np.log(1.01)))
    prolonged = project(demo, p, obs, trend_years=3).set_index("nation")
    assert prolonged.loc["United Kingdom", "mean_median"] == pytest.approx(
        result.loc["United Kingdom", "mean_median"] * 1.01**3
    )
