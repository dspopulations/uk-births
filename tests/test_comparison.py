# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Check matching of populations, versions, outcomes and whole periods."""

import pandas as pd
import pytest

from dspopulations_uk_births.comparison import compare_births, rescale_register_totals
from dspopulations_uk_births.models.ukb05 import annual_counts, denominator_selections
from dspopulations_uk_births.paths import DATA_DIR
from dspopulations_uk_births.schema import REGISTER_FILE, read_table


def test_saved_comparisons_match_the_two_input_tables():
    expected = pd.read_csv(DATA_DIR / "expected-live-births.csv")
    saved = pd.read_csv(
        DATA_DIR / "recorded-to-expected.csv",
        dtype={"register_all_live_births": "Int64"},
    )
    built = compare_births(read_table(DATA_DIR / REGISTER_FILE), expected)
    pd.testing.assert_frame_equal(saved, built, check_dtype=False, rtol=0, atol=1e-7)
    assert not saved.duplicated(["nation", "period_start", "period_end"]).any()
    annual = saved.loc[
        saved.period_type.eq("annual") & saved.recorded_to_expected.notna()
    ]
    for nation, start, end in [
        ("England", 2015, 2023),
        ("Wales", 2015, 2020),
        ("Scotland", 2000, 2024),
    ]:
        years = annual.loc[annual.nation.eq(nation), "period_start"].str[:4].astype(int)
        assert years.tolist() == list(range(start, end + 1))
    assert set(annual.nation) == {"England", "Wales", "Scotland"}
    by_year = annual.set_index(["nation", "period_start"])
    assert by_year.at[("England", "2019-01-01"), "recorded_live_births"] == 691
    england = by_year.loc[("England", "2023-01-01")]
    assert england.comparison_basis == "birth_year_totals_differ"
    assert (england.register_all_live_births, england.population_live_births) == (
        563227,
        563561,
    )
    scotland = by_year.loc[("Scotland", "2021-01-01")]
    assert (scotland.source, scotland.recorded_live_births) == ("cardriss", 52)
    assert (
        annual.loc[annual.nation.eq("Scotland"), "comparison_basis"]
        .eq("registration_year_proxy")
        .all()
    )

    wales = saved.query("nation == 'Wales' and period_end == '2024-12-31'").iloc[0]
    total = expected.loc[
        expected.nation.eq("Wales") & expected.year.between(1998, 2024),
        "expected_live_births",
    ].sum()
    assert (wales.period_type, wales.vintage, wales.recorded_live_births) == (
        "pooled",
        "restated",
        945,
    )
    assert wales.recorded_to_expected == pytest.approx(945 / total, rel=0, abs=5e-9)
    diagnosis = saved.loc[saved.comparison_basis.eq("diagnosis_period_only")]
    assert diagnosis.recorded_to_expected.isna().all()
    english = diagnosis.loc[diagnosis.nation.eq("England")]
    assert len(english) == 10
    assert (
        english.loc[
            english.period_start.eq("2014-01-01"), "recorded_live_births"
        ].item()
        == 671
    )
    assert diagnosis.loc[
        diagnosis.nation.eq("Northern Ireland"), "recorded_live_births"
    ].tolist() == [192]
    joint = diagnosis.loc[diagnosis.nation.eq("England and Wales")]
    assert len(joint) == 25
    assert (
        joint.iloc[0].recorded_live_births,
        joint.iloc[-1].recorded_live_births,
    ) == (750, 716)


def test_a_pooled_count_needs_every_expected_year_once():
    register = read_table(DATA_DIR / REGISTER_FILE)
    pooled = register.loc[
        register.release.eq("caris-2025-web-copy") & register.outcome.eq("live_birth")
    ].copy()
    expected = pd.read_csv(DATA_DIR / "expected-live-births.csv").query(
        "nation == 'Wales'"
    )
    with pytest.raises(KeyError):
        compare_births(pooled, expected.loc[expected.year.ne(2000)])
    with pytest.raises(ValueError):
        compare_births(pooled, pd.concat([expected, expected]))
    pooled["count"] = "0"
    assert compare_births(pooled, expected).recorded_to_expected.tolist() == [0.0]


def test_financial_year_only_has_the_normal_empty_comparison_schema():
    register = read_table(DATA_DIR / REGISTER_FILE)
    financial = register[register.release.eq("ndscr-bmj-2009")]
    assert not financial.empty
    result = compare_births(
        financial, pd.read_csv(DATA_DIR / "expected-live-births.csv")
    )
    assert result.empty
    assert list(result) == list(
        pd.read_csv(DATA_DIR / "recorded-to-expected.csv", nrows=0)
    )
    assert str(result.register_all_live_births.dtype) == "Int64"


def test_denominator_checks_keep_only_estimable_comparisons():
    rows = annual_counts(pd.read_csv(DATA_DIR / "recorded-to-expected.csv"))
    checks = denominator_selections(rows)
    assert checks[checks.no_known_mismatch].groupby("nation").size().to_dict() == {
        "England": 8
    }
    assert checks.loc[checks.confirmed_match, "year"].tolist() == list(
        range(2018, 2023)
    )
    assert checks[checks.retain_registration_proxy].groupby(
        "nation"
    ).size().to_dict() == {"England": 8, "Scotland": 24}
    assert (
        checks.loc[checks.nation.eq("Wales"), "denominator_check"].eq("different").all()
    )
    proxy = checks.loc[checks.nation.eq("Scotland")]
    assert (
        proxy.denominator_check.eq("different").all()
        and proxy.comparison_basis.eq("registration_year_proxy").all()
    )


def test_rescaling_uses_the_two_register_totals_and_preserves_risk_per_birth():
    rows = pd.DataFrame(
        {
            "nation": ["Wales", "Scotland", "England"],
            "population_live_births": [1000, 2000, 1000],
            "register_all_live_births": pd.array([900, 2200, None], dtype="Int64"),
            "expected_live_births": [10.0, 40.0, 10.0],
            "recorded_live_births": [5, 8, 4],
            "recorded_to_expected": [0.5, 0.2, 0.4],
        }
    )
    adjusted = rescale_register_totals(rows)
    assert adjusted.expected_live_births.tolist() == pytest.approx([9, 44, 10])
    assert adjusted.recorded_to_expected.tolist() == pytest.approx([5 / 9, 8 / 44, 0.4])
    assert adjusted.recorded_live_births.equals(rows.recorded_live_births)
    for value in (None, 0):
        rows.loc[0, "register_all_live_births"] = value
        with pytest.raises(ValueError, match="both positive birth totals"):
            rescale_register_totals(rows)


def test_latest_count_refuses_overlapping_publication_dates():
    register = read_table(DATA_DIR / REGISTER_FILE)
    pair = (
        register.loc[
            register.source.eq("sliccd") & register.period_start.eq("2018-01-01")
        ]
        .iloc[:2]
        .copy()
    )
    expected = pd.read_csv(DATA_DIR / "expected-live-births.csv")
    pair["published"] = ["2027-02-10", "2027"]
    with pytest.raises(ValueError, match="Ambiguous publication order"):
        compare_births(pair, expected)
    pair["published"] = ["2027-02-10", "2027-03"]
    assert compare_births(pair, expected).release.item() == pair.release.iloc[1]
