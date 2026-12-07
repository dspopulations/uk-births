# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Checks on the tidy table schema and its validation."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from dspopulations_uk_births.schema import (
    BIRTHS_COLUMNS,
    BIRTHS_FILE,
    REGISTER_COLUMNS,
    REGISTER_FILE,
    check_births_by_mother_age,
    check_register_observations,
    validate_data_dir,
)


def _register_row(**overrides: object) -> dict[str, object]:
    row: dict[str, object] = {
        "source": "example",
        "release": "example-2023",
        "published": "2025-11-05",
        "vintage": "first_published",
        "nation": "England",
        "area": "",
        "period_start": "2023-01-01",
        "period_end": "2023-12-31",
        "dated_by": "pregnancy_end",
        "mother_age_low": None,
        "mother_age_high": None,
        "outcome": "live_birth",
        "definition": "example-2020",
        "figure_type": "reported",
        "count": 600,
        "denominator_type": "live_births",
        "denominator": 520_000,
        "rate_per_10000": 11.5,
        "ci_low": 10.7,
        "ci_high": 12.4,
        "location": "Table 1",
        "note": "",
    }
    row.update(overrides)
    return row


def _births_row(**overrides: object) -> dict[str, object]:
    row: dict[str, object] = {
        "source": "example",
        "release": "example-2023",
        "published": "2024-10-01",
        "nation": "England",
        "year": 2023,
        "mother_age_low": 30,
        "mother_age_high": 30,
        "births": 40_000,
        "location": "Table 2",
    }
    row.update(overrides)
    return row


def _register(*rows: dict[str, object]) -> pd.DataFrame:
    return pd.DataFrame(list(rows), columns=[c.name for c in REGISTER_COLUMNS])


def _births(*rows: dict[str, object]) -> pd.DataFrame:
    return pd.DataFrame(list(rows), columns=[c.name for c in BIRTHS_COLUMNS])


def test_valid_register_rows_pass():
    restated = _register_row(
        release="example-2024",
        published="2026-11-05",
        vintage="restated",
        count=610,
        rate_per_10000=11.7,
        ci_low=10.9,
        ci_high=12.6,
    )
    assert check_register_observations(_register(_register_row(), restated)) == []


def test_register_rows_may_omit_optional_values():
    rate_only = _register_row(count=None, denominator=None, ci_low=None, ci_high=None)
    count_only = _register_row(
        outcome="total",
        denominator_type=None,
        denominator=None,
        rate_per_10000=None,
        ci_low=None,
        ci_high=None,
    )
    assert check_register_observations(_register(rate_only, count_only)) == []


def test_register_allows_one_count_over_two_denominators():
    over_total = _register_row(
        denominator_type="total_births", denominator=522_000, rate_per_10000=11.5
    )
    assert check_register_observations(_register(_register_row(), over_total)) == []


def test_register_keeps_reported_and_estimated_figures():
    # A financial year of diagnosis, with the count the register recorded and
    # the source's estimate allowing for unknown outcomes.
    financial_year = {
        "period_start": "2007-04-01",
        "period_end": "2008-03-31",
        "dated_by": "diagnosis",
        "denominator_type": None,
        "denominator": None,
        "rate_per_10000": None,
        "ci_low": None,
        "ci_high": None,
    }
    reported = _register_row(**financial_year, count=730)
    estimated = _register_row(**financial_year, count=743, figure_type="estimated")
    assert check_register_observations(_register(reported, estimated)) == []


def test_register_keeps_maternal_age_bands():
    bands = [(None, 19), (20, 24), (25, 29), (30, 34), (35, 39), (40, 44), (45, None)]
    pooled = {
        "period_start": "2018-01-01",
        "period_end": "2022-12-31",
        "outcome": "total",
        "denominator_type": "total_births",
        "denominator": None,
        "rate_per_10000": None,
        "ci_low": None,
        "ci_high": None,
    }
    rows = [
        _register_row(**pooled, mother_age_low=low, mother_age_high=high, count=10)
        for low, high in bands
    ]
    rows.append(_register_row(**pooled, count=175))
    assert check_register_observations(_register(*rows)) == []


@pytest.mark.parametrize("rate", ["12", "11.5", "11.54"])
def test_register_rate_tolerance_follows_published_digits(rate: str):
    # 600 / 520,000 births is 11.538 per 10,000.
    row = _register_row(rate_per_10000=rate, ci_low=None, ci_high=None)
    assert check_register_observations(_register(row)) == []


@pytest.mark.parametrize(
    ("overrides", "expected"),
    [
        ({"nation": "Cornwall"}, "nation: not one of"),
        ({"outcome": "antenatal_diagnosis"}, "outcome: not one of"),
        ({"vintage": "revised"}, "vintage: not one of"),
        ({"published": "5 Nov 2025"}, "published: not a YYYY-MM-DD date"),
        ({"period_end": "2022-12-31"}, "period_end before period_start"),
        ({"period_start": "2023"}, "period_start: not a YYYY-MM-DD date"),
        ({"dated_by": "registration"}, "dated_by: not one of"),
        ({"figure_type": "modelled"}, "figure_type: not one of"),
        (
            {"mother_age_low": 40, "mother_age_high": 35},
            "mother_age_high below mother_age_low",
        ),
        ({"mother_age_low": 30.5}, "mother_age_low: not a whole number"),
        ({"count": 600.5}, "count: not a whole number"),
        ({"count": -1, "rate_per_10000": None}, "count: negative"),
        ({"denominator_type": None}, "denominator_type: empty beside a denominator"),
        (
            {"denominator_type": None, "denominator": None, "count": None},
            "denominator_type: empty beside a denominator or rate",
        ),
        ({"rate_per_10000": 12.5, "ci_high": 13.0}, "rate_per_10000: differs"),
        ({"rate_per_10000": "11.50"}, "rate_per_10000: differs"),
        ({"rate_per_10000": "13"}, "rate_per_10000: differs"),
        ({"ci_high": None}, "only one given"),
        ({"ci_low": 11.6}, "outside its interval"),
        ({"ci_low": 12.4, "ci_high": 10.7}, "ci_low above ci_high"),
        (
            {"ci_low": 12.4, "ci_high": 10.7, "rate_per_10000": None},
            "ci_low above ci_high",
        ),
        (
            {"count": None, "rate_per_10000": -1.0, "ci_low": None, "ci_high": None},
            "rate_per_10000: negative",
        ),
        ({"location": ""}, "location: empty on lines 2"),
    ],
)
def test_register_problems_are_reported(overrides: dict[str, object], expected: str):
    problems = check_register_observations(_register(_register_row(**overrides)))
    assert any(expected in p for p in problems), problems


def test_register_reports_missing_and_unexpected_columns():
    frame = _register(_register_row()).drop(columns="definition").assign(extra=1)
    problems = check_register_observations(frame)
    assert problems == ["missing columns: definition", "unexpected columns: extra"]


def test_register_rejects_repeated_keys():
    frame = _register(_register_row(), _register_row())
    assert any("repeat the key" in p for p in check_register_observations(frame))


def test_register_compares_keys_by_value():
    frame = _register(
        _register_row(mother_age_low=30, mother_age_high=34),
        _register_row(mother_age_low="30.0", mother_age_high="34"),
    )
    assert any("repeat the key" in p for p in check_register_observations(frame))


def test_register_rejects_two_dates_for_one_release():
    other = _register_row(outcome="total", published="2025-12-01", count=None)
    frame = _register(_register_row(), other)
    assert any(
        "more than one published date" in p for p in check_register_observations(frame)
    )


def test_valid_births_rows_pass():
    frame = _births(
        _births_row(mother_age_low=None, mother_age_high=19, births=10_000),
        _births_row(),
        _births_row(mother_age_low=45, mother_age_high=None, births=3_000),
    )
    assert check_births_by_mother_age(frame) == []


@pytest.mark.parametrize(
    ("overrides", "expected"),
    [
        ({"mother_age_low": None, "mother_age_high": None}, "both bounds empty"),
        ({"mother_age_low": 31}, "mother_age_high below mother_age_low"),
        ({"births": -5}, "births: negative"),
        ({"year": "2023a"}, "year: not a number"),
    ],
)
def test_births_problems_are_reported(overrides: dict[str, object], expected: str):
    problems = check_births_by_mother_age(_births(_births_row(**overrides)))
    assert any(expected in p for p in problems), problems


def test_births_rejects_overlapping_bands():
    frame = _births(
        _births_row(mother_age_low=None, mother_age_high=19, births=10_000),
        _births_row(mother_age_low=None, mother_age_high=17, births=2_000),
        _births_row(mother_age_low=20, mother_age_high=24),
        _births_row(mother_age_low=24, mother_age_high=28),
        _births_row(year=2022, mother_age_low=None, mother_age_high=17),
    )
    problems = check_births_by_mother_age(frame)
    assert any("bands overlap" in p and "lines 2, 3, 4, 5" in p for p in problems), (
        problems
    )


def test_births_compares_years_by_value():
    repeated = _births(_births_row(), _births_row(year="2023.0"))
    assert any("repeat the key" in p for p in check_births_by_mother_age(repeated))

    overlapping = _births(
        _births_row(mother_age_low=20, mother_age_high=24),
        _births_row(year="2023.0", mother_age_low=22, mother_age_high=26),
    )
    assert any("bands overlap" in p for p in check_births_by_mother_age(overlapping))


def _record(sources_dir: Path, name: str) -> None:
    sources_dir.mkdir(exist_ok=True)
    (sources_dir / f"{name}.md").write_text(f"# {name}\n", encoding="utf-8")


def test_validate_data_dir_reads_tables_as_written(tmp_path: Path):
    assert validate_data_dir(tmp_path) == {}

    _record(tmp_path / "sources", "example")
    _register(_register_row()).to_csv(tmp_path / REGISTER_FILE, index=False)
    _births(_births_row(births=-1)).to_csv(tmp_path / BIRTHS_FILE, index=False)

    results = validate_data_dir(tmp_path)
    assert results[REGISTER_FILE] == []
    assert any("births: negative" in p for p in results[BIRTHS_FILE])


def test_validate_data_dir_needs_a_record_for_each_source(tmp_path: Path):
    _record(tmp_path / "sources", "example")
    frame = _register(_register_row(), _register_row(source="ncards"))
    frame.to_csv(tmp_path / REGISTER_FILE, index=False)

    problems = validate_data_dir(tmp_path)[REGISTER_FILE]
    assert any("no record" in p and "ncards on lines 3" in p for p in problems), (
        problems
    )


def test_validate_data_dir_counts_blank_lines(tmp_path: Path):
    _record(tmp_path / "sources", "example")
    good = _register(_register_row()).to_csv(index=False, lineterminator="\n")
    bad = _register(_register_row(nation="Cornwall")).to_csv(
        index=False, header=False, lineterminator="\n"
    )
    (tmp_path / REGISTER_FILE).write_text("﻿" + good + "\n" + bad, encoding="utf-8")

    problems = validate_data_dir(tmp_path)[REGISTER_FILE]
    assert any(p.startswith("source: empty on lines 3") for p in problems), problems
    assert any("nation: not one of" in p and "lines 4" in p for p in problems), problems


def test_every_column_is_described():
    for column in (*REGISTER_COLUMNS, *BIRTHS_COLUMNS):
        assert column.description.strip(), column.name


def test_invalid_months_in_case_period_and_publication():
    frame = pd.DataFrame([_register_row(published="2014-12")])
    assert not check_register_observations(frame)
    frame.loc[0, "period_start"] = "2013-00"
    frame.loc[0, "published"] = "2014-13"
    problems = check_register_observations(frame)
    assert any(p.startswith("period_start:") for p in problems)
    assert any(p.startswith("published:") for p in problems)


def test_publication_year_does_not_shorten_case_periods():
    frame = pd.DataFrame([_register_row(published="2006", vintage="unconfirmed")])
    assert not check_register_observations(frame)
    frame.loc[0, "period_end"] = "2005"
    assert any(p.startswith("period_end:") for p in check_register_observations(frame))


def test_month_only_period_preserves_precision_and_order():
    rows = _register(
        _register_row(period_start="1987-11", period_end="1989-11"),
        _register_row(period_start="1987-11-01", period_end="1989-11"),
    )
    assert not check_register_observations(rows)
    rows.loc[1, "period_start"] = "1989-11-30"
    assert not check_register_observations(rows)
    rows.loc[1, "period_start"] = "1989-12"
    assert any(
        "period_end before period_start" in p for p in check_register_observations(rows)
    )
