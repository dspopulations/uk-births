# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

import json

import pytest

from dspopulations_uk_births.paths import DATA_DIR, RAW_DIR
from dspopulations_uk_births.schema import REGISTER_FILE, read_table
from dspopulations_uk_births.sources.ndscr_2013 import (
    extract_figures,
    register_observations,
)


def _extract():
    return json.loads(
        (DATA_DIR / "extracted" / "ndscr-2013.json").read_text(encoding="utf-8")
    )


def test_2013_extract_matches_pdf_when_available():
    path = RAW_DIR / "ndscr" / "annrep2013_FINAL.pdf"
    if not path.exists():
        pytest.skip("See docs/data-preparation.md for the separately held 2013 report.")
    assert extract_figures(path) == _extract()


def test_2013_calendar_years_and_published_totals():
    frame = register_observations(_extract())
    annual = frame[frame["location"].str.startswith("p. 18, table 13")]
    counts = annual.pivot(
        index=["period_start", "period_end"],
        columns=["outcome", "figure_type"],
        values="count",
    )
    assert counts.index.tolist() == [
        (f"{year}-01-01", f"{year}-12-31") for year in range(1989, 2014)
    ]
    assert set(annual["dated_by"]) == {"diagnosis"}
    assert set(annual["published"]) == {"2014-12"}
    assert counts["total", "reported"].sum() == 37379
    assert counts["live_birth", "reported"].sum() == 16980
    assert counts["live_birth", "estimated"].sum() == 17068
    assert counts["unknown", "reported"].sum() == 1435
    assert counts["live_birth", "reported"].iloc[0] == 750
    assert counts["live_birth", "reported"].iloc[-1] == 716
    assert counts["live_birth", "estimated"].iloc[-1] == 728
    assert counts["unknown", "reported"].iloc[-1] == 205


def test_2013_breakdowns_and_rates():
    frame = register_observations(_extract())
    latest = frame[frame.period_start == "2013-01-01"]
    assert set(latest.vintage) == {"first_published"}
    assert latest.note.str.contains("Provisional").all()
    assert set(frame.loc[frame.period_start < "2013-01-01", "vintage"]) == {"restated"}
    ages = latest[latest.mother_age_low.notna() | latest.mother_age_high.notna()]
    assert ages["count"].sum() + 180 == 1886
    assert list(ages.loc[ages.mother_age_low.isna(), "mother_age_high"]) == [19]
    assert list(ages.loc[ages.mother_age_high.isna(), "mother_age_low"]) == [45]
    all_ages = latest[latest.mother_age_low.isna() & latest.mother_age_high.isna()]
    national = all_ages.loc[all_ages.nation == "England and Wales"].set_index(
        ["outcome", "figure_type"]
    )
    reported = national.xs("reported", level="figure_type")
    assert reported.loc["termination", "count"] == 925
    assert reported.loc["fetal_death", "count"] == 40
    assert (
        reported.drop(index="total")["count"].sum()
        == reported.loc["total", "count"]
        == 1886
    )
    rate_cols = ["denominator_type", "rate_per_10000", "ci_low", "ci_high"]
    assert national.loc[("total", "reported"), rate_cols].tolist() == [
        "total_births",
        27,
        26,
        28,
    ]
    assert national.loc[("live_birth", "estimated"), rate_cols].tolist() == [
        "live_births",
        10,
        10,
        11,
    ]
    regions = all_ages[all_ages.nation != "England and Wales"]
    assert regions.loc[regions.outcome == "termination", "count"].sum() == 924
    wales = regions[regions.nation == "Wales"].set_index("outcome")
    assert wales.loc["total", "rate_per_10000"] == 19
    assert wales.loc["termination", "count"] == 33
    assert regions.ci_low.isna().all()


def test_tracked_2013_rows_match_extract():
    frame = read_table(DATA_DIR / REGISTER_FILE)
    stored = frame.loc[frame.release == "ndscr-2013"].reset_index(drop=True)
    assert stored.equals(register_observations(_extract()).astype("string"))
