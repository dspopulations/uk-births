# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Check the different case populations used in Figure 3."""

import pandas as pd
import pytest

from dspopulations_uk_births.paths import DATA_DIR, RAW_DIR, REPO_ROOT
from dspopulations_uk_births.sources.ncardrs import FILES

# The 2018 layout: an overall total, then timing groups with outcome rows.
TABLE_2018: list[list[str | float]] = [
    ["Timing of diagnosis", "Outcome", "Number"],
    ["Total2", "", 20.0],
    ["Antenatal", "Total", 10.0],
    ["", "TOPFA1", 7.0],
    ["", "Miscarriage (20-23 weeks)", 1.0],
    ["", "Stillbirth (24+ weeks)", 0.0],
    ["", "Live birth", 2.0],
    ["Postnatal", "Total", 8.0],
    ["", "TOPFA1", 1.0],
    ["", "Miscarriage (20-23 weeks)", 0.0],
    ["", "Stillbirth (24+ weeks)", 1.0],
    ["", "Live birth", 6.0],
    ["Unknown", "Total", 2.0],
    ["1 = Termination of pregnancy with fetal anomaly", "", ""],
]


@pytest.fixture
def extraction(monkeypatch):
    monkeypatch.syspath_prepend(str(REPO_ROOT / "scripts"))
    import extract_prenatal_outcomes

    return extract_prenatal_outcomes


def test_figure_3_keeps_each_case_population(monkeypatch):
    monkeypatch.syspath_prepend(str(REPO_ROOT / "scripts"))
    from build_paper_figure_3 import OUTCOMES, figure_data

    early, england, england_all, scotland = figure_data()
    assert early.year.tolist() == list(range(1989, 2014))
    assert tuple(early[["prenatal", "total"]].sum()) == (21134, 37379)
    assert early.iloc[-1].termination_pct == 90
    assert england.year.tolist() == list(range(2014, 2023))
    assert england.definition.tolist() == [
        "ncardrs-cytogenetic-diagnosis",
        *(["ncardrs-full-2015-17"] * 3),
        *(["ncardrs-full"] * 2),
        *(["ncardrs-including-partial"] * 3),
    ]
    assert england.dated_by.tolist() == ["diagnosis", *(["pregnancy_end"] * 8)]
    assert england.loc[
        england.year.between(2015, 2017), ["total", "unknown"]
    ].sum().tolist() == [3420, 785]
    assert england.iloc[-1][OUTCOMES].tolist() == [114, 901, 9, 0]
    assert scotland.total.tolist() == [141, 68, 77, 150, 118]
    assert scotland.iloc[-1][OUTCOMES].tolist() == [33, 72, 13, 0]
    # All timings: national live birth counts as published, and prenatal cases included.
    assert england_all.year.tolist() == england.year.tolist()
    assert england_all.total.gt(england.total).all()
    assert england_all.live_birth.tolist() == [
        671,
        720,
        741,
        704,
        722,
        685,
        673,
        700,
        693,
    ]
    assert england_all.loc[england_all.year.eq(2018), OUTCOMES].values.tolist() == [
        [722, 799, 41, 8]
    ]
    assert england_all.iloc[-1][["total", *OUTCOMES]].tolist() == [
        1751,
        693,
        1014,
        44,
        0,
    ]


def test_timing_groups_read_each_group_and_check_totals(extraction):
    groups = extraction.timing_groups(TABLE_2018, 2)
    assert groups == {
        "Antenatal": dict(total=10, live_birth=2, termination=7, loss=1, unknown=0),
        "Postnatal": dict(total=8, live_birth=6, termination=1, loss=1, unknown=0),
        "Unknown": dict(total=2, live_birth=0, termination=0, loss=0, unknown=2),
    }
    assert extraction.combined(groups) == dict(
        total=20, live_birth=8, termination=8, loss=2, unknown=2
    )


def test_timing_groups_reject_inconsistent_tables(extraction):
    wrong_total = [row.copy() for row in TABLE_2018]
    wrong_total[1][2] = 21.0
    with pytest.raises(ValueError, match="published total"):
        extraction.timing_groups(wrong_total, 2)
    # Only the unknown-timing group may consist of a total alone.
    no_outcomes = TABLE_2018[:3] + TABLE_2018[7:]
    with pytest.raises(ValueError, match="Antenatal outcomes"):
        extraction.timing_groups(no_outcomes, 2)
    repeated = TABLE_2018[:-1] + TABLE_2018[2:7]
    with pytest.raises(ValueError, match="two places"):
        extraction.timing_groups(repeated, 2)


def test_outcome_extracts_match_the_publications(extraction):
    folder = RAW_DIR / "ncardrs"
    # The 2015 report and 2021 workbook are held locally; the other files are tracked.
    if not all((folder / FILES[year][0]).exists() for year in (2015, 2021)):
        pytest.skip("See the NCARDRS source record for the locally held originals")
    prenatal, all_timings = extraction.extract(folder)
    for name, frame in [
        ("ncardrs-prenatal-outcomes.csv", prenatal),
        ("ncardrs-all-timing-outcomes.csv", all_timings),
    ]:
        pd.testing.assert_frame_equal(
            frame, pd.read_csv(DATA_DIR / "extracted" / name), check_dtype=False
        )
