# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

import hashlib
import re

import pytest

from dspopulations_uk_births.paths import DATA_DIR, RAW_DIR, SOURCES_DIR
from dspopulations_uk_births.schema import REGISTER_FILE, read_table
from dspopulations_uk_births.sources.ncardrs import (
    FILES,
    LOCAL_ONLY,
    parse_release,
    register_observations,
)


@pytest.fixture(scope="module")
def observations():
    return register_observations(DATA_DIR)


def test_tracked_ncardrs_rows_match_the_sources(observations):
    stored = read_table(DATA_DIR / REGISTER_FILE)
    assert (
        stored.loc[stored.source == "ncardrs"]
        .reset_index(drop=True)
        .equals(observations)
    )
    assert set(observations.release) == {
        f"ncardrs-{year}" for year in range(2015, 2024)
    }
    assert set(observations.dated_by) == {"pregnancy_end", "diagnosis"}
    source = (SOURCES_DIR / "ncardrs.md").read_text(encoding="utf-8")
    for name, digest in re.findall(
        r"\[([\w.-]+)\]\(https?://[^)]+\)[^|]*\|\s*`([\da-f]{64})`", source
    ):
        path = RAW_DIR / "ncardrs" / name
        if path.exists():
            assert hashlib.sha256(path.read_bytes()).hexdigest() == digest, name


@pytest.mark.parametrize("year", LOCAL_ONLY)
def test_local_extract_matches_publication(year):
    if not (RAW_DIR / "ncardrs" / FILES[year][0]).exists():
        pytest.skip("See the NCARDRS source record for the locally held original")
    assert read_table(DATA_DIR / "extracted" / f"ncardrs-{year}.csv").equals(
        parse_release(year, RAW_DIR / "ncardrs")
    )


def test_earliest_national_series_and_regional_coverage(observations):
    live = observations[observations.outcome == "live_birth"]
    early = live[
        live.release.isin(["ncardrs-2015", "ncardrs-2016"])
        & live.dated_by.eq("pregnancy_end")
    ]
    assert early["count"].tolist() == ["138", "394"]
    assert early.area.notna().all()
    national = live[(live.release == "ncardrs-2017") & live.area.isna()]
    assert national[["period_start", "period_end", "count"]].values.tolist() == [
        ["2015-01-01", "2015-12-31", "720"],
        ["2016-01-01", "2016-12-31", "741"],
        ["2017-01-01", "2017-12-31", "704"],
        ["2015-01-01", "2017-12-31", "2165"],
    ]
    assert national.vintage.eq("first_published").all()


def test_national_diagnosis_years_are_separate_from_delivery_years(observations):
    diagnosed = observations.loc[observations.dated_by.eq("diagnosis")]
    assert diagnosed.period_start.str[:4].astype(int).tolist() == list(
        range(2005, 2015)
    )
    assert diagnosed["count"].astype(int).tolist() == [
        703,
        724,
        682,
        714,
        752,
        689,
        716,
        740,
        699,
        671,
    ]
    assert diagnosed.nation.eq("England").all() and diagnosed.area.isna().all()
    assert diagnosed.outcome.eq("live_birth").all()
    assert diagnosed.figure_type.eq("reported").all()
    assert diagnosed.vintage.eq("unconfirmed").all()


def test_2018_full_trisomy_timing_subset(observations):
    live = observations[
        (observations.release == "ncardrs-2018")
        & (observations.outcome == "live_birth")
    ].set_index("definition")
    assert live.at["ncardrs-including-partial", "count"] == "731"
    assert live.at["ncardrs-full-known-timing", "count"] == "722"
    assert (
        live.loc["ncardrs-full-known-timing", ["denominator", "rate_per_10000"]]
        .isna()
        .all()
    )
    assert live.loc["ncardrs-full", ["count"]].isna().all()
    assert live.at["ncardrs-full", "rate_per_10000"] == "11.6"


def test_restatement_keeps_every_cohort_and_original(observations):
    national = observations[observations.definition == "ncardrs-including-partial"]
    live = national[national.outcome == "live_birth"]
    years = live.pivot(index="period_start", columns="vintage", values="count")
    assert years["first_published"].tolist() == [
        "731",
        "685",
        "673",
        "700",
        "693",
        "649",
    ]
    assert years["restated"].dropna().tolist() == ["746", "691", "678", "697", "698"]
    assert live[live.vintage == "restated"].release.eq("ncardrs-2023").all()
    assert live.loc[
        live.nation == "England and Crown Dependencies", "release"
    ].tolist() == [
        "ncardrs-2019",
        "ncardrs-2020",
        "ncardrs-2021",
    ]
    assert live.loc[live.release == "ncardrs-2020", "denominator"].item() == "587222"
    for _, group in national.groupby(["release", "period_start"]):
        total = group[group.outcome == "total"]["count"].item()
        components = group[group.outcome != "total"]["count"].astype(int)
        assert components.sum() == int(total)
    current = national[
        (national.release == "ncardrs-2023") & (national.vintage == "first_published")
    ].set_index("outcome")
    assert current.at["unknown", "count"] == "1"
    assert current.at["total", "count"] == "1702"
    assert current.loc[
        "live_birth", ["denominator", "rate_per_10000", "ci_low", "ci_high"]
    ].tolist() == ["563227", "11.5", "10.7", "12.4"]


@pytest.mark.parametrize("year", [2020, 2022])
def test_total_births_fallback_only_accepts_labelled_2020_cell(year, monkeypatch):
    from dspopulations_uk_births.sources import ncardrs

    sheet = ncardrs._sheet

    def altered(book, name):
        rows = sheet(book, name)
        if name == "Data table 2a":
            rows[13][1] = "Wessex"
        elif "Total births" in rows[2]:
            rows[2][rows[2].index("Total births")] = "Other births"
        return rows

    monkeypatch.setattr(ncardrs, "_sheet", altered)
    message = (
        "national denominator labels" if year == 2020 else "missing Total births column"
    )
    with pytest.raises(ValueError, match=message):
        parse_release(year, RAW_DIR / "ncardrs")
