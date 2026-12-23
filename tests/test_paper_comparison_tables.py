# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Check the tables that explain the gap from earlier UK estimates for 2011 to 2015."""

import shutil

import build_paper_results as paper
import numpy as np
import pandas as pd
import pytest
from build_paper_figure_3 import SCOTTISH_ROWS, scottish_outcomes

from dspopulations_uk_births.paths import RAW_DIR

YEARS = range(2011, 2016)
UK_BIRTHS = 1000.0
DENOMINATOR = 1_000_000


def cells(table: str) -> list[list[str]]:
    return [
        [cell.strip() for cell in line.strip("|").split("|")]
        for line in table.splitlines()[2:]
    ]


def committed(name: str) -> list[list[str]]:
    return cells((paper.PAPER / name).read_text(encoding="utf-8"))


@pytest.fixture
def england() -> pd.DataFrame:
    """Recorded counts of 90 against estimates of 100. Each birth counts 1.5 times in the UK."""
    return pd.DataFrame(
        {
            "covered_actual": 100.0,
            "recorded_live_births": 90,
            "uk_weight": 1.5,
        },
        index=pd.Index(YEARS, name="year"),
    )


def test_recorded_counts_replace_each_period_in_turn(england):
    rows = cells(paper.english_recording_table(england, UK_BIRTHS, DENOMINATOR))
    # Each year removes 10 English births, or 15 for the UK.
    assert [row[3] for row in rows] == ["1,000.0", "955.0", "940.0", "925.0"]
    assert [row[0] for row in rows[1:]] == ["2011–2013", "2014", "2015"]
    assert [row[4] for row in rows] == ["10.00", "9.55", "9.40", "9.25"]


def test_capture_shares_keep_the_reference_at_ninety_percent(england):
    england_2015 = england.loc[2015].copy()
    outcomes = pd.DataFrame(
        {
            "year": [2015, 2015],
            "stage": ["antenatal", "postnatal"],
            "imputed_live": [1.0, 2.0],
        }
    )
    england_2015["covered_actual"] = 93 / 0.9
    estimates = paper.english_capture_estimates(england_2015, UK_BIRTHS, outcomes)
    by_share = estimates.set_index("percent")
    assert by_share.at[100, "english_births"] == pytest.approx(93)
    assert by_share.at[90, "uk_births"] == pytest.approx(UK_BIRTHS)
    assert by_share.at[100, "uk_births"] == pytest.approx(
        UK_BIRTHS + 1.5 * (93 - 93 / 0.9)
    )
    rows = cells(paper.english_capture_table(estimates, UK_BIRTHS, DENOMINATOR))
    assert rows[2] == ["90% (reference)", "103", "1,000", "10.00", "0.00"]

    totals = paper.english_combined_totals(england.loc[2014], estimates)
    np.testing.assert_allclose(totals.recorded - totals.adjusted, -15)


def test_linkage_series_start_from_the_final_estimate(england):
    linkage = pd.DataFrame(
        {
            "year": [2011, 2012, 2013],
            "estimated_total": 100,
            "linked_before_undetected": 96,
            "ndscr_recorded": 90,
        }
    )
    rows = cells(
        paper.english_linkage_table(england, linkage, 1100.0, DENOMINATOR).replace(
            ",", ""
        )
    )
    assert [row[1] for row in rows] == ["300", "288", "270"]
    # Three years lose 4 and then 10 births each, at 1.5 for the UK.
    assert [row[2] for row in rows] == ["11.00", "10.82", "10.55"]
    assert rows[0][4] == "100%"


def test_remaining_gap_applies_capture_to_the_scottish_and_welsh_counts(england):
    recorded = pd.DataFrame(
        {"England": 90.0, "Scotland": 9.0, "Wales": 18.0, "Northern Ireland": np.nan},
        index=england.index,
    )
    rows = cells(paper.remaining_gap_table(recorded, england, 96.0, DENOMINATOR))
    # Five years at a UK weight of 1.5: England 675, Scotland 67.5, Wales 135.
    totals = [float(row[3]) for row in rows]
    expected = [
        675 + 1.5 * 6 + 75 + 150,
        675 + 75 + 150,
        675 + 67.5 + 150,
        675 + 75 + 135,
        675 + 67.5 + 135,
    ]
    np.testing.assert_allclose(totals, expected, atol=0.05)


def test_running_averages_pool_counts_before_taking_a_rate():
    counts = pd.DataFrame(
        {"Population": 100_000, "LB N": range(100, 110)}, index=range(2008, 2018)
    )
    gb = pd.Series({2014: 700_000, 2015: 700_000})
    ni = pd.Series({2014: 24_000, 2015: 24_000})
    affected = pd.Series({2014: 30.0, 2015: 30.0})
    table, inputs = paper.eurocat_running_averages(
        counts, counts.loc[:2012], gb, ni, affected
    )
    row = inputs.loc[
        inputs.scenario.eq("Five years ending in target year")
        & inputs.target_year.eq(2014)
    ].squeeze()
    assert row.regional_affected == 102 + 103 + 104 + 105 + 106
    assert row.regional_per_10000 == pytest.approx(10.4)
    assert row.uk_per_10000 == pytest.approx(10_000 * (728 + 30) / 724_000)
    assert cells(table)[1][:4] == [row.scenario, "2010–14", "10.40", "10.47"]


def test_regional_rates_pool_both_years():
    counts = pd.DataFrame(
        {"Population": [1000, 3000], "LB N": [1, 6]}, index=[2014, 2015]
    )
    estimates = pd.DataFrame(
        {"England": 8.0, "Scotland": 1.0, "Wales": 1.0}, index=[2014, 2015]
    )
    births = pd.Series({2014: 10_000, 2015: 10_000})
    rows = cells(paper.regional_eurocat_table(counts, estimates, births))
    assert rows[-1] == ["Both years", "7", "4,000", "17.50", "10.00"]


def test_committed_comparison_tables_agree_with_each_other():
    recording = committed("_table-english-recording.qmd")
    capture = {row[0]: row for row in committed("_table-english-capture.qmd")}
    combined = committed("_table-english-combined.qmd")
    linkage = committed("_table-english-linkage.qmd")
    gap = committed("_table-remaining-gap.qmd")
    # The unchanged reference: 4,789.5 births, or 12.12 per 10,000.
    assert recording[0][-1] == capture["90% (reference)"][3] == combined[0][2]
    assert combined[2][2] == capture["100%"][3]
    # Each table starts where the one before it ends.
    assert linkage[0][2:4] == combined[-1][2:4]
    assert gap[0][4] == linkage[-1][2]
    # Two routes to recorded English counts in all five years.
    assert recording[-1][3:] == gap[1][3:5]
    assert [recording[0][-1], combined[-1][2], linkage[-1][2], gap[-1][4]] == [
        "12.12",
        "11.60",
        "10.55",
        "10.39",
    ]


def scottish_sheet() -> list[list]:
    sheet: list[list] = [["", *[""] * 5] for _ in range(14)]
    sheet[5][1:] = ["2019/20", "2020/21a[1]", "2020/21b[1]", "2021/22", "2022/23"]
    for row, (label, values) in enumerate(
        zip(SCOTTISH_ROWS, ([10] * 5, [4] * 5, [1] * 5, [5] * 5), strict=True), start=10
    ):
        sheet[row] = [f"   {label}", *values]
    return sheet


def test_scottish_outcomes_are_read_by_label():
    frame = scottish_outcomes(scottish_sheet())
    assert frame.termination.tolist() == [5] * 5
    assert frame.loss.tolist() == [1] * 5
    # Losses and terminations in the other order still add up to the total.
    swapped = scottish_sheet()
    swapped[12], swapped[13] = swapped[13], swapped[12]
    with pytest.raises(ValueError, match="outcome rows"):
        scottish_outcomes(swapped)
    wrong = scottish_sheet()
    wrong[11][1] = 5
    with pytest.raises(ValueError, match="do not account for all cases"):
        scottish_outcomes(wrong)


def test_a_eurocat_export_under_another_name_is_refused(tmp_path):
    source = RAW_DIR / "eurocat"
    swapped = tmp_path / "six-registers-2008-2012-2026-08.xlsx"
    shutil.copy(source / "five-registers-2008-2017-2026-08.xlsx", swapped)
    with pytest.raises(ValueError, match="does not match a checksum"):
        paper.eurocat_counts(swapped, range(2008, 2013))
    counts = paper.eurocat_counts(source / swapped.name, range(2008, 2013))
    assert counts["LB N"].tolist() == [286, 293, 259, 266, 233]
