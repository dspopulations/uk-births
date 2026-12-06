# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Checks on expected births from births by mother's age."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from dspopulations_uk_births.expected import expected_births, representative_age


def _linear_risk(ages: np.ndarray) -> np.ndarray:
    """A toy risk curve: 1 in 10,000 per year of age."""
    return ages / 10_000


def test_representative_age_handles_open_and_closed_bands():
    low = pd.Series([None, 30, 40, 45])
    high = pd.Series([19, 30, 44, None])
    ages = representative_age(low, high)
    assert ages.tolist() == [19.0, 30.0, 42.0, 45.0]


def test_representative_age_needs_a_bound():
    with pytest.raises(ValueError, match="at least one bound"):
        representative_age(pd.Series([None]), pd.Series([None]))


def test_expected_births_sums_over_age_bands():
    births = pd.DataFrame(
        {
            "source": ["ons"] * 3,
            "release": ["ons-2024"] * 3,
            "nation": ["England", "England", "Wales"],
            "year": [2024, 2024, 2024],
            "mother_age_low": [20, 40, 30],
            "mother_age_high": [20, 40, 30],
            "births": [1_000, 500, 200],
        }
    )
    result = expected_births(births, _linear_risk)

    england = result[result["nation"] == "England"].iloc[0]
    assert england["births"] == 1_500
    assert england["expected"] == pytest.approx(1_000 * 0.002 + 500 * 0.004)

    wales = result[result["nation"] == "Wales"].iloc[0]
    assert wales["expected"] == pytest.approx(200 * 0.003)


def test_expected_births_rejects_a_bad_risk_curve():
    births = pd.DataFrame(
        {
            "source": ["ons"],
            "release": ["ons-2024"],
            "nation": ["England"],
            "year": [2024],
            "mother_age_low": [30],
            "mother_age_high": [30],
            "births": [100],
        }
    )
    with pytest.raises(ValueError, match="from 0 to below 1"):
        expected_births(births, lambda ages: ages)
    with pytest.raises(ValueError, match="one value for each age"):
        expected_births(births, lambda ages: np.array([0.001, 0.002]))


def test_expected_births_rejects_rows_without_a_group():
    births = pd.DataFrame(
        {
            "source": ["ons", "ons"],
            "release": ["ons-2024", None],
            "nation": ["England", "England"],
            "year": [2024, 2024],
            "mother_age_low": [30, 31],
            "mother_age_high": [30, 31],
            "births": [100, 100],
        }
    )
    with pytest.raises(ValueError, match="missing in release"):
        expected_births(births, _linear_risk)
