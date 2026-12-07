# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Check the risk equation, grouped ages and the annual series."""

import numpy as np
import pandas as pd
import pytest

from dspopulations_uk_births.annual_expected import _distribute, annual_estimates
from dspopulations_uk_births.expected import morris_probability
from dspopulations_uk_births.paths import DATA_DIR, RAW_DIR
from dspopulations_uk_births.schema import BIRTHS_FILE, read_table


def test_corrected_morris_table_two():
    # The paper reports odds of one affected birth to N unaffected births.
    p = morris_probability(np.array([20, 30, 35, 40, 45, 50]))
    assert np.rint((1 - p) / p).tolist() == [1476, 938, 352, 85, 35, 25]


def test_band_allocation_preserves_single_ages_and_uses_fallback_only_if_needed():
    rows = pd.DataFrame(
        {
            "mother_age_low": [None, 39, 40],
            "mother_age_high": [18, 39, None],
            "births": [10, 4, 30],
        }
    )
    nearby = pd.Series([0, 0, 0, 2, 1], index=[17, 18, 39, 40, 41])
    fallback = pd.Series([1, 3, 2, 1, 2], index=nearby.index)
    got = _distribute(rows, nearby, fallback)
    assert got.to_dict() == {17: 2.5, 18: 7.5, 39: 4, 40: 20, 41: 10}


def test_remainder_allocation_adds_only_the_unresolved_birth_to_exact_counts():
    rows = pd.DataFrame(
        {
            "mother_age_low": [14, 15, None],
            "mother_age_high": [14, 15, 15],
            "births": [5, 22, 1],
            "age_component": ["", "", "band_remainder"],
        }
    )
    weights = pd.Series([3, 1], index=[14, 15])
    assert _distribute(rows, weights, weights).to_dict() == {14: 5.75, 15: 22.25}


def test_annual_file_matches_inputs_and_has_one_total_per_geography_year():
    births = read_table(DATA_DIR / BIRTHS_FILE)
    estimates = annual_estimates(births, RAW_DIR)
    saved = pd.read_csv(DATA_DIR / "expected-live-births.csv")
    pd.testing.assert_frame_equal(
        estimates, saved, check_dtype=False, rtol=0, atol=0.00000001
    )
    assert not saved.duplicated(["nation", "year"]).any()
    expected_geographies = {
        "England",
        "Wales",
        "England and Wales",
        "Scotland",
        "Northern Ireland",
    }
    assert set(saved.nation) == expected_geographies
    for nation, group in saved.groupby("nation"):
        start = 1993 if nation in {"England", "Wales"} else 1989
        assert group.year.tolist() == list(range(start, 2026))
    indexed = saved.set_index(["nation", "year"])
    # Every birth has a published single age in this NI release. Calculate directly
    # from the input rows, independently of the annual selection and weighting.
    ni = births[(births.release == "nisra-vs1048") & (births.year == "2022")]
    direct = np.dot(
        ni.births.astype(int),
        morris_probability(ni.mother_age_low.astype(int).to_numpy()),
    )
    assert indexed.at[
        ("Northern Ireland", 2022), "expected_live_births"
    ] == pytest.approx(direct, abs=1e-8)
    scotland = indexed.loc[("Scotland", 1989)]
    assert (scotland.live_births, scotland.births_age_unstated) == (63480, 101)
    assert scotland.expected_live_births == pytest.approx(
        scotland.expected_known_age * 63480 / 63379, abs=1e-8
    )
    england = indexed.loc[("England", 2022)]
    assert (england.live_births, england.births_age_unstated) == (577046, 13)
    assert england.release == "ons-districts-2022-2023 + ons-registrations-2025-v2"
    assert indexed.at[("England", 2013), "release"] == "ons-districts-1993-2021-revised"
