# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Checks on expected births from births by mother's age."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from dspopulations_uk_births.expected import band_chance, expected_births


def _linear_risk(ages: np.ndarray) -> np.ndarray:
    """A toy risk curve: 1 in 10,000 per year of age."""
    return ages / 10_000


def _steep_risk(ages: np.ndarray) -> np.ndarray:
    """A toy risk curve that, like the Morris curve, rises faster with age."""
    return 0.001 * 1.3 ** (ages - 30)


def _births(**columns: list[object]) -> pd.DataFrame:
    rows = len(columns["births"])
    base: dict[str, list[object]] = {
        "source": ["ons"] * rows,
        "release": ["ons-2024"] * rows,
        "nation": ["England"] * rows,
        "year": [2024] * rows,
    }
    return pd.DataFrame(base | columns)


def test_band_chance_reads_single_years():
    chance = band_chance(pd.Series([30, 40]), pd.Series([30, 40]), _linear_risk)
    assert chance.tolist() == pytest.approx([0.003, 0.004])


@pytest.mark.parametrize(("low", "high"), [(35, 39), (None, 19), (45, None)])
def test_band_chance_rejects_wider_bands_without_weights(low: object, high: object):
    with pytest.raises(ValueError, match="single years of age"):
        band_chance(pd.Series([low]), pd.Series([high]), _linear_risk)


def test_band_chance_weights_ages_within_a_band():
    # More births at 35 than at 39, as in recent years.
    weights = pd.Series([4.0, 3.0, 2.0, 1.0, 0.0], index=range(35, 40))
    chance = band_chance(
        pd.Series([35]), pd.Series([39]), _steep_risk, age_weights=weights
    )
    ages = np.arange(35, 40.0)
    expected = np.average(_steep_risk(ages), weights=weights.to_numpy())
    assert chance.tolist() == pytest.approx([expected])
    assert chance[0] < np.mean(_steep_risk(ages))


def test_band_chance_closes_open_bands_at_the_weights():
    weights = pd.Series(1.0, index=range(15, 50))
    chance = band_chance(
        pd.Series([None, 30, 45]),
        pd.Series([19, 30, None]),
        _steep_risk,
        age_weights=weights,
    )
    expected = [
        np.mean(_steep_risk(np.arange(15, 20.0))),
        _steep_risk(np.array(30.0)),
        np.mean(_steep_risk(np.arange(45, 50.0))),
    ]
    assert chance.tolist() == pytest.approx(expected)


@pytest.mark.parametrize(
    ("weights", "message"),
    [
        (pd.Series([1.0, -1.0], index=[30, 31]), "non-negative"),
        (pd.Series([1.0, None], index=[30, 31]), "non-negative"),
        (pd.Series([1.0, 1.0], index=[30.5, 31]), "whole ages"),
        (pd.Series([0.0, 0.0], index=[30, 31]), "no births in the bands"),
        (pd.Series([1.0], index=[40]), "no births in the bands"),
    ],
)
def test_band_chance_checks_the_weights(weights: pd.Series, message: str):
    with pytest.raises(ValueError, match=message):
        band_chance(pd.Series([30]), pd.Series([31]), _linear_risk, age_weights=weights)


def test_band_chance_needs_a_bound():
    with pytest.raises(ValueError, match="at least one bound"):
        band_chance(pd.Series([None]), pd.Series([None]), _linear_risk)


def test_grouped_bands_depend_on_the_spread_within_them():
    # 900 births at 35 and 100 at 39 give fewer expected births than the
    # same 1,000 births spread evenly from 35 to 39, because the chance rises
    # with age. A band of 35 to 39 gives the right answer only with weights
    # that match the spread.
    skewed = _births(
        mother_age_low=[35, 39], mother_age_high=[35, 39], births=[900, 100]
    )
    even = _births(
        mother_age_low=list(range(35, 40)),
        mother_age_high=list(range(35, 40)),
        births=[200] * 5,
    )
    banded = _births(mother_age_low=[35], mother_age_high=[39], births=[1_000])
    skewed_weights = pd.Series([900.0, 0, 0, 0, 100], index=range(35, 40))
    even_weights = pd.Series(1.0, index=range(35, 40))

    by_year = expected_births(skewed, _steep_risk)["expected"].iloc[0]
    by_even_year = expected_births(even, _steep_risk)["expected"].iloc[0]
    assert by_year < by_even_year

    def by_band(weights: pd.Series) -> float:
        result = expected_births(banded, _steep_risk, age_weights=weights)
        return result["expected"].iloc[0]

    assert by_band(skewed_weights) == pytest.approx(by_year)
    assert by_band(even_weights) == pytest.approx(by_even_year)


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


@pytest.mark.parametrize(
    "counts", [[None, None], [100, None]], ids=["all missing", "one missing"]
)
def test_expected_births_rejects_missing_counts(counts: list[object]):
    births = _births(mother_age_low=[30, 31], mother_age_high=[30, 31], births=counts)
    with pytest.raises(ValueError, match="Births are missing"):
        expected_births(births, _linear_risk)


def test_expected_births_rejects_negative_counts():
    births = _births(mother_age_low=[30], mother_age_high=[30], births=[-1])
    with pytest.raises(ValueError, match="Births are negative"):
        expected_births(births, _linear_risk)
