# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Check ONS maternal ages, release history and national coverage."""

import hashlib

import pandas as pd
import pytest

from dspopulations_uk_births.paths import DATA_DIR, RAW_DIR
from dspopulations_uk_births.schema import BIRTHS_FILE, read_table
from dspopulations_uk_births.sources import ons
from dspopulations_uk_births.sources.ons import (
    COMBINED,
    _check_bands,
    _check_total,
    births_by_mother_age,
)


@pytest.fixture(scope="module")
def counts():
    return births_by_mother_age(DATA_DIR)


def test_workbooks_reproduce_table(counts):
    expected = read_table(DATA_DIR / BIRTHS_FILE)
    pd.testing.assert_frame_equal(
        counts.replace("", pd.NA),
        expected[expected.source == "ons"].reset_index(drop=True),
    )
    by_nation = {nation: set(group.year) for nation, group in counts.groupby("nation")}
    assert by_nation[COMBINED] == set(map(str, range(1989, 2026)))
    assert (
        by_nation["England"] == by_nation["Wales"] == set(map(str, range(1993, 2026)))
    )
    record = (DATA_DIR / "sources" / "ons.md").read_text(encoding="utf-8").splitlines()
    for path in (DATA_DIR / "raw" / "ons").glob("*.xls*"):
        assert path.stem in set(counts.release)
        checksum = hashlib.sha256(path.read_bytes()).hexdigest()
        assert any(path.name in line and checksum in line for line in record)


def test_published_totals_and_age_limits(counts):
    first = counts[counts.year == "1989"].set_index(
        ["mother_age_low", "mother_age_high"]
    )
    assert first.births.astype(int).sum() == 687725
    assert first.loc[("", "14"), "births"] == "208"
    assert first.loc[("15", "15"), "births"] == "1109"
    assert first.loc[("45", ""), "births"] == "491"
    mother = counts[counts.release == "ons-mother-2013"]
    assert mother.births.astype(int).sum() == 698512
    assert mother[mother.mother_age_low == "48"].births.item() == "149"
    versions = counts[(counts.year == "2021") & (counts.nation == COMBINED)]
    assert versions.release.nunique() == 4
    assert (
        versions.groupby(["mother_age_low", "mother_age_high"]).births.nunique() == 1
    ).all()


def test_correction_to_darlington_preserves_both_english_totals(counts):
    older = counts[
        (counts.year == "2013")
        & (counts.nation == "England")
        & (counts.mother_age_low == "40")
        & (counts.mother_age_high == "")
    ].set_index("release")
    assert older.loc["ons-districts-1993-2021", "births"] == "29232"
    assert older.loc["ons-districts-1993-2021-revised", "births"] == "28033"


def test_country_residence_and_missing_ages(counts):
    recent = counts[counts.year == "2023"].copy()
    recent["births"] = recent.births.astype(int)
    totals = recent.groupby(["nation", "release"]).births.sum().to_dict()
    for release in ("ons-districts-2022-2023", "ons-registrations-2023"):
        assert totals["England", release] == 563537
        assert totals["Wales", release] == 27373
    assert totals[COMBINED, "ons-registrations-2023"] == 591072 - 25
    wales = recent[(recent.nation == "Wales") & (recent.mother_age_low == "30")]
    assert dict(zip(wales.mother_age_high, wales.births, strict=True)) == {
        "30": 1859,
        "34": 9153,
    }
    latest = counts[counts.release == "ons-registrations-2025-v2"]
    known = latest[latest.nation == COMBINED]
    assert known.births.astype(int).sum() == 585396 - 73
    assert known[known.mother_age_low == "49"].births.item() == "219"
    assert (
        latest[
            (latest.nation == "Wales") & (latest.mother_age_low == "50")
        ].mother_age_high.item()
        == ""
    )


def test_total_check_allows_unstated_ages_only_from_2018():
    _check_total(100, 100, 2017, "test")
    _check_total(99, 100, 2018, "test")
    with pytest.raises(ValueError, match="published total"):
        _check_total(99, 100, 2017, "test")
    with pytest.raises(ValueError, match="published total"):
        _check_total(101, 100, 2018, "test")


@pytest.mark.parametrize(
    "labels",
    [
        ["Under 20", "20 to 24", "30 to 34", "35 and over"],
        ["Under 20", "20 to 29", "25 to 34", "35 and over"],
        ["20 to 24", "25 and over"],
        ["Under 20", "20 to 24"],
    ],
)
def test_band_check_rejects_gaps_overlaps_and_closed_ends(labels):
    with pytest.raises(ValueError, match="gap or overlap"):
        _check_bands(labels, "test")


def test_band_check_accepts_a_partition_in_any_order():
    _check_bands(["20 to 24", "Under 20", "45 and over", "25 to 44"], "test")


def test_original_district_error_is_the_only_known_exception(monkeypatch):
    path = RAW_DIR / "ons" / "ons-districts-1993-2021.xlsx"
    monkeypatch.setattr(ons, "KNOWN_TOTAL_ERRORS", set())
    with pytest.raises(ValueError, match="663,366"):
        list(ons._districts(path, range(2013, 2014), False))
