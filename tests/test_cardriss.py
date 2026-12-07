# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Check the Scottish national counts across editions and the change of register."""

import hashlib

import pandas as pd
import pytest
from python_calamine import CalamineWorkbook

from dspopulations_uk_births.paths import DATA_DIR
from dspopulations_uk_births.schema import REGISTER_FILE, read_table
from dspopulations_uk_births.sources import cardriss


def test_workbooks_reproduce_all_scottish_rows():
    observed = cardriss.register_observations(DATA_DIR)
    register = read_table(DATA_DIR / REGISTER_FILE)
    scotland = register[register.nation == "Scotland"].reset_index(drop=True)
    pd.testing.assert_frame_equal(observed, scotland)
    assert observed.groupby("source").size().to_dict() == {"cardriss": 9, "sliccd": 131}
    assert set(observed.outcome) == {"live_birth"}
    for key, versions in observed.groupby(["source", "period_start"]):
        assert versions.vintage.tolist() == ["first_published"] + ["restated"] * (
            len(versions) - 1
        ), key


def test_years_republished_and_years_added_later():
    rows = cardriss.register_observations(DATA_DIR)
    linked = rows[rows.source == "sliccd"]
    assert linked[linked.period_start == "2016-01-01"]["count"].tolist() == [
        "68",
        "69",
        "70",
        "71",
        "71",
        "72",
        "72",
    ]
    # The second edition introduced years before 2012 as well as 2018.
    second = linked[linked.published == "2020-10-06"].set_index("period_start")
    assert second.loc["2000-01-01", "vintage"] == "first_published"
    assert second.loc["2012-01-01", "vintage"] == "restated"
    assert second.loc["2018-01-01", "count"] == "48"
    assert second.loc["2018-01-01", "location"] == "2018!B74; 2018!A82"
    assert second.loc["2018-01-01", "denominator"] == "51315"
    early = linked[linked.published.isin(["2019-11-26", "2020-10-06"])]
    assert len(early) == 25
    assert (
        early.denominator.notna().all()
        and early.denominator_type.eq("live_births").all()
    )
    assert early.loc[early.period_start.eq("2017-01-01"), "denominator"].tolist() == [
        "52942",
        "52942",
    ]


def test_overlap_and_latest_register_counts():
    rows = cardriss.register_observations(DATA_DIR)
    overlap = rows[rows.period_start == "2021-01-01"]
    assert overlap.groupby("source")["count"].agg(list).to_dict() == {
        "sliccd": ["45", "45"],
        "cardriss": ["51", "52", "52"],
    }
    latest = rows[rows.published == "2026-10-27"]
    assert latest["count"].tolist() == ["52", "54", "43", "53"]
    assert latest.denominator.tolist() == ["48124", "46603", "45939", "45909"]
    assert (
        latest.iloc[-1].location == "Table 1c Prevalence!E109; Table 1c Prevalence!N109"
    )
    linked = rows.loc[rows.release.eq("sliccd-2025-02-25")].set_index("period_start")
    assert linked.at["2020-01-01", "denominator"] == "47670"


def test_raw_workbooks_match_published_checksums():
    for source, releases in cardriss.RELEASES.items():
        record = (DATA_DIR / "sources" / f"{source}.md").read_text(encoding="utf-8")
        for published, *_ in releases:
            name = f"{published}.xlsx"
            path = DATA_DIR / "raw" / source / name
            checksum = hashlib.sha256(path.read_bytes()).hexdigest()
            assert any(
                name in line and checksum in line for line in record.splitlines()
            )


def test_missing_header_names_the_scottish_workbook_and_sheet():
    path = DATA_DIR / "raw" / "cardriss" / "2026-10-27.xlsx"
    with CalamineWorkbook.from_path(str(path)) as book:
        sheet = book.sheet_names[0]
        with pytest.raises(ValueError, match="missing Year pregnancy ended") as exc:
            list(cardriss._sheet_counts(book, sheet, path))
    assert path.name in str(exc.value) and sheet in str(exc.value)
