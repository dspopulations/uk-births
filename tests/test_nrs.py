# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Check Scottish age detail, registration totals and cell references."""

import hashlib

import pandas as pd
import pytest

from dspopulations_uk_births.paths import DATA_DIR
from dspopulations_uk_births.schema import BIRTHS_FILE, read_table
from dspopulations_uk_births.sources.nrs import RELEASES, births_by_mother_age


@pytest.fixture(scope="module")
def counts():
    return births_by_mother_age(DATA_DIR)


def test_workbooks_reproduce_scottish_rows(counts):
    source_record = (DATA_DIR / "sources" / "nrs.md").read_text().splitlines()
    for edition, *_ in RELEASES:
        release = f"nrs-births-{edition}"
        path = DATA_DIR / "raw" / "nrs" / f"{release}.xlsx"
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        assert any(path.name in line and digest in line for line in source_record)
        assert set(counts[counts.release == release].year) == set(
            map(str, range(1989, edition + 1))
        )
    table = read_table(DATA_DIR / BIRTHS_FILE)
    scotland = table[table.nation == "Scotland"].reset_index(drop=True)
    pd.testing.assert_frame_equal(counts.replace("", pd.NA), scotland)


def test_known_ages_and_latest_cells(counts):
    latest = counts[counts.release == "nrs-births-2025"]
    for year, total, unstated in (("1989", 63480, 101), ("2025", 45067, 3)):
        rows = latest[latest.year == year]
        assert rows.births.astype(int).sum() == total - unstated
        assert (
            rows.mother_age_low.tolist()
            == rows.mother_age_high.tolist()
            == list(map(str, range(12, 59)))
        )
    age_58 = latest[(latest.year == "2025") & (latest.mother_age_low == "58")].iloc[0]
    assert (age_58.births, age_58.location) == ("1", "Table_BT.02!CD60")
    age_30 = counts[(counts.year == "1989") & (counts.mother_age_low == "30")]
    assert age_30.births.tolist() == ["3718"] * 3


def test_incomplete_single_ages_keep_only_the_unresolved_birth_in_each_band(counts):
    groups = counts[counts.mother_age_low != counts.mother_age_high]
    assert len(groups) == 6
    assert set(
        zip(
            groups.year,
            groups.mother_age_low,
            groups.mother_age_high,
            groups.births,
            strict=True,
        )
    ) == {("2019", "", "15", "1"), ("2021", "50", "", "1")}
    assert groups.age_component.eq("band_remainder").all()
    for edition, *_ in RELEASES:
        rows = counts[counts.release == f"nrs-births-{edition}"]
        younger = rows[rows.year == "2019"]
        older = rows[rows.year == "2021"]
        assert younger.births.astype(int).sum() == 49863 - 6
        assert older.births.astype(int).sum() == 47786 - 4
        singles = younger[younger.mother_age_low.eq(younger.mother_age_high)].set_index(
            "mother_age_low"
        )
        assert singles.loc[["13", "14", "15"], "births"].tolist() == ["2", "5", "22"]
        singles = older[older.mother_age_low.eq(older.mother_age_high)].set_index(
            "mother_age_low"
        )
        assert singles.loc[["53", "54", "56"], "births"].tolist() == ["1", "2", "1"]
