# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Check the US side of the comparison with UK period changes."""

import numpy as np
import pandas as pd
import pytest

from dspopulations_uk_births.paths import REPO_ROOT


@pytest.fixture(scope="module")
def comparison():
    with pytest.MonkeyPatch.context() as patch:
        patch.syspath_prepend(str(REPO_ROOT / "scripts"))
        import compare_us_period_change

        yield compare_us_period_change


def test_us_counts_match_the_uk_morris_curve(comparison):
    counts = comparison.us_counts()
    totals = counts.groupby("year")[["births", "known", "recorded"]].sum()
    assert totals.loc[2015].tolist() == [3988733, 3982744, 2060]
    assert totals.loc[2025].tolist() == [3619990, 3608227, 1797]


def test_us_split_matches_the_uk_method(comparison):
    split = comparison.us_split(comparison.us_counts())
    matched = split.loc[
        split.population.eq("one population") & split.comparison.eq("matched")
    ].pivot(index="unit", columns="measure", values="value")
    np.testing.assert_allclose(
        matched[["total births", "maternal age", "remaining ratio"]].sum(axis=1),
        matched.change,
    )
    births = matched.loc["births per year"]
    assert births[["earlier", "later"]].round(1).tolist() == [2063.8, 1877.0]
    # A single population's birth total cancels from its prevalence.
    assert matched.loc["per 10000 live births", "total births"] == pytest.approx(0)
    shares = split.loc[split.measure.eq("remaining ratio"), "percent_of_earlier"]
    assert shares.between(-16, -13).all()


def test_us_groups_must_cover_every_year(comparison):
    counts = comparison.us_counts()
    # Mothers of more than one race form their own group only from 2014.
    with pytest.raises(ValueError, match="lacks a population"):
        comparison.us_factors(counts, (2010, 2015), by_group=True)
    comparison.us_factors(counts, (2010, 2015), by_group=False)


def synthetic_years(country, years, rate, ratio):
    steps = np.arange(len(years))
    births = 1e5 * rate**steps
    expected = 20 * rate**steps
    return pd.DataFrame(
        {
            "country": country,
            "year": years,
            "live_births": births,
            "count": ratio * expected,
            "expected": expected,
            "prevalence_per_10000": 1e4 * ratio * expected / births,
            "expected_per_10000": 1e4 * expected / births,
            "ratio_to_expected": ratio,
        }
    )


def test_trends_recover_a_constant_rate(comparison):
    table = synthetic_years("UK", range(2015, 2024), 1.03, 0.5)
    result = comparison.trends(table)
    # The UK has no years after 2023, so the span to 2025 is left out.
    assert set(zip(result.start, result.end, strict=True)) == {
        (2015, 2023),
        (2016, 2023),
    }
    rates = result.set_index("measure").percent_per_year
    np.testing.assert_allclose(rates[["live_births", "count"]], 3.0)
    np.testing.assert_allclose(
        rates[["prevalence_per_10000", "ratio_to_expected"]], 0, atol=1e-9
    )


def test_levels_give_the_us_share_matching_the_uk_ratio(comparison):
    table = pd.concat(
        [
            synthetic_years("UK", range(2015, 2024), 1.0, 0.5),
            synthetic_years("US", range(2015, 2024), 1.0, 0.2),
        ]
    )
    result = comparison.levels(table)
    np.testing.assert_allclose(result.us_share_matching_uk_ratio, 0.4)
    uk = result.loc[result.country.eq("UK")]
    np.testing.assert_allclose(uk.count_per_year, 10.0)
    np.testing.assert_allclose(uk.prevalence_per_10000, 1.0)
