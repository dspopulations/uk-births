# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Check NISRA release coverage, age limits and agreement across the workbooks."""

import hashlib

import pandas as pd
import pytest

from dspopulations_uk_births.paths import DATA_DIR
from dspopulations_uk_births.schema import BIRTHS_FILE, read_table
from dspopulations_uk_births.sources.nisra import ANNUAL, births_by_mother_age


@pytest.fixture(scope="module")
def counts():
    return births_by_mother_age(DATA_DIR)


def test_workbooks_reproduce_northern_ireland_rows(counts):
    table = read_table(DATA_DIR / BIRTHS_FILE)
    observed = table[table.nation == "Northern Ireland"].reset_index(drop=True)
    pd.testing.assert_frame_equal(counts, observed)
    source = (DATA_DIR / "sources" / "nisra.md").read_text().splitlines()
    for release in counts.release.unique():
        path = DATA_DIR / "raw" / "nisra" / f"{release}.xlsx"
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        assert any(path.name in line and digest in line for line in source)


def test_annual_coverage_single_ages_and_open_band(counts):
    annual = counts[counts.release != "nisra-vs1048"]
    for edition, *_ in ANNUAL:
        rows = annual[annual.release == f"nisra-births-{edition}"]
        sizes = rows.groupby("year").size()
        assert set(sizes.index) == set(map(str, range(1989, edition + 1)))
        assert (sizes == 39).all()
    assert (annual.groupby(["year", "mother_age_low"]).births.nunique() == 1).all()
    latest = annual[annual.release == "nisra-births-2025"]
    for year, total in [("1989", 25831), ("2023", 19962), ("2025", 19062)]:
        assert latest[latest.year == year].births.astype(int).sum() == total
    last = latest[latest.year == "2025"].set_index("mother_age_low")
    assert last.loc["30", "mother_age_high"] == "30"
    assert last.loc["30", "births"] == "1278"
    assert pd.isna(last.loc["50", "mother_age_high"])
    assert (last.loc["50", "births"], last.loc["50", "location"]) == (
        "1",
        "Table 3.3!AO57",
    )


def test_previous_children_table_gives_the_individual_older_ages(counts):
    detail = counts[counts.release == "nisra-vs1048"]
    assert detail.mother_age_low.tolist() == detail.mother_age_high.tolist()
    assert detail.groupby("year").births.agg(lambda x: x.astype(int).sum()).astype(
        int
    ).to_dict() == {"2021": 22071, "2022": 20837}
    tail = detail[detail.mother_age_low.astype(int) >= 50]
    assert list(zip(tail.year, tail.mother_age_low, tail.births, strict=True)) == [
        ("2021", "50", "1"),
        ("2021", "51", "1"),
        ("2022", "50", "1"),
        ("2022", "52", "1"),
    ]
    age_40 = detail[(detail.year == "2022") & (detail.mother_age_low == "40")].iloc[0]
    assert (age_40.births, age_40.location) == ("396", "Table_1.1!D394:D401")


def test_2022_revised_workbook_has_its_own_publication_date():
    rows = pd.read_csv(DATA_DIR / "births-by-mother-age.csv")
    assert set(rows.loc[rows.release.eq("nisra-births-2022"), "published"]) == {
        "2023-11-24"
    }
