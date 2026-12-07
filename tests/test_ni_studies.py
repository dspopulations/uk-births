# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Check the Northern Ireland studies against the printed counts and the build."""

import json

import pandas as pd
import pytest

from dspopulations_uk_births.paths import DATA_DIR
from dspopulations_uk_births.sources import ni_studies


def test_national_counts_keep_their_coverage_and_dates():
    rows = ni_studies.register_observations(DATA_DIR)
    assert set(rows.nation) == {"Northern Ireland"}
    assert set(rows.outcome) == {"live_birth"}
    assert set(rows.figure_type) == {"reported"}
    national = rows.loc[rows.area.isna()].set_index("definition")
    assert national["count"].to_dict() == {
        "little-singleton": "259",
        "little-twin": "3",
        "tubman-newborn": "81",
        "dean-ni": "956",
        "devlin-neonatal": "192",
    }
    newborn = national.loc["tubman-newborn"]
    assert (newborn.period_start, newborn.period_end, newborn.denominator) == (
        "1987-11",
        "1989-11",
        "53847",
    )
    assert national.loc["devlin-neonatal", "dated_by"] == "diagnosis"
    assert national.loc["dean-ni", "vintage"] == "unconfirmed"
    assert "devlin-2004-12" not in set(rows.release)


def test_published_district_totals_agree_with_age_breakdowns():
    rows = ni_studies.register_observations(DATA_DIR)
    district = rows.loc[rows.area == "Newry and Mourne District"]
    totals = district.mother_age_low.isna() & district.mother_age_high.isna()
    assert list(district.loc[totals, "count"]) == ["37", "33"]
    ages = district.loc[~totals].copy()
    ages["count"] = ages["count"].astype(int)
    assert ages.groupby(["period_start", "period_end"])["count"].sum().to_dict() == {
        ("1961-01-01", "1970-12-31"): 37,
        ("1971-01-01", "1980-12-31"): 33,
        ("1961-01-01", "1980-12-31"): 70,
    }
    assert list(ages.loc[ages.mother_age_low == "45", "count"]) == [4, 1, 5]


def test_offline_build_matches_register():
    table = pd.read_csv(
        DATA_DIR / "register-observations.csv", dtype="string", keep_default_na=False
    )
    expected = table.loc[table.source == "ni-studies"].reset_index(drop=True)
    pd.testing.assert_frame_equal(
        ni_studies.register_observations(DATA_DIR).fillna(""), expected
    )


def test_locally_held_papers_reproduce_extract():
    raw = DATA_DIR / "raw" / "ni-studies"
    if not all((raw / f"{release}.pdf").exists() for release in ni_studies.SHA256):
        pytest.skip("Local copies of the four journal articles are required")
    expected = json.loads(
        (DATA_DIR / "extracted" / "ni-studies.json").read_text(encoding="utf-8")
    )
    assert ni_studies.extract_local_files(raw) == expected
