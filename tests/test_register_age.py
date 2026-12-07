# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""The register age sensitivity must attain the specified mean without inventing ages."""

import numpy as np
import pandas as pd
import pytest

from dspopulations_uk_births import register_age
from dspopulations_uk_births.expected import morris_probability
from dspopulations_uk_births.register_age import SHAPES, age_shares


@pytest.mark.parametrize("shape", SHAPES)
def test_redistribution_preserves_total_and_achieves_mean_age_gap(shape):
    ages = np.array([22, 25, 32, 35, 37, 40])
    births = np.array([0, 20, 40, 21, 12, 7])
    base = births / births.sum()
    risk = morris_probability(ages)
    np.testing.assert_array_equal(age_shares(ages, births, 0, shape), base)
    for gap in [-0.5, 0.5]:
        shifted = age_shares(ages, births, gap, shape)
        assert shifted.sum() == pytest.approx(1)
        assert shifted @ ages == pytest.approx(base @ ages + gap)
        assert ((shifted == 0) == (base == 0)).all()
        assert (shifted @ risk - base @ risk) * gap > 0
        relative = shifted[1:] / base[1:]
        if shape == "share-35-plus":
            np.testing.assert_allclose(relative[:2], relative[0])
            np.testing.assert_allclose(relative[2:], relative[-1])
        else:
            slope = np.diff(np.log(relative)) / np.diff(ages[1:])
            np.testing.assert_allclose(slope, slope[0])


def test_gap_progresses_across_the_scottish_register_change(monkeypatch, tmp_path):
    profile = pd.Series([500, 400, 100], index=[25, 32, 39])
    years = [2000, 2020, 2021, 2024]
    info = [{"nation": "Scotland", "year": year, "live_births": 1000} for year in years]
    register_total = 980
    expected = register_total * np.average(
        morris_probability(profile.index.to_numpy()), weights=profile
    )
    rows = pd.DataFrame(info).assign(
        population_live_births=1000,
        register_all_live_births=register_total,
        expected_live_births=expected,
        recorded_live_births=4,
        definition=["sliccd"] * 2 + ["cardriss"] * 2,
        release="test",
    )
    monkeypatch.setattr(
        register_age, "annual_age_profiles", lambda *_: ((i, profile) for i in info)
    )
    result = register_age.annual_scenarios(rows, pd.DataFrame(), tmp_path)
    for _, group in result.groupby("shape"):
        path = group[group.start_gap.eq(-0.5) & group.end_gap.eq(0.5)]
        np.testing.assert_allclose(
            path.age_gap_years, [-0.5, 20 / 24 - 0.5, 21 / 24 - 0.5, 0.5]
        )
        np.testing.assert_allclose(
            path.register_mean_age - path.national_mean_age, path.age_gap_years
        )
        np.testing.assert_array_equal(
            path.register_all_live_births, [register_total] * 4
        )
        zero = group[group.start_gap.eq(0) & group.end_gap.eq(0)]
        np.testing.assert_allclose(zero.expected_live_births, expected)
