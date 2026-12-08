# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""ONS live birth counts by mother's age at the birth."""

import re
from collections.abc import Iterator
from pathlib import Path

import pandas as pd
from python_calamine import CalamineWorkbook

from dspopulations_uk_births.schema import BIRTHS_COLUMNS
from dspopulations_uk_births.sources import excel_column_name
from dspopulations_uk_births.study import STUDY_START_YEAR

COMBINED = "England and Wales"
COUNTRIES = {"E92000001": "England", "W92000004": "Wales"}
type Observation = tuple[str, int, str, int, str]  # nation, year, age, births, location

# Each edition of table 3 identifies the live births column separately from
# maternities, female live births and stillbirths.
PARENTS = (
    (2014, "2015-11-16", "", "Table 3"),
    (2015, "2016-11-29", "", "Table 3"),
    (2016, "2017-11-27", "", "Table 3"),
    (2017, "2019-01-10", "", "Table 3"),
    (2018, "2019-12-06", "", "Table 3"),
    (2019, "2020-11-16", "", "Table 3"),
    (2020, "2022-01-13", "", "3"),
    (2021, "2023-01-19", "-v1", "3"),
    (2021, "2023-03-06", "-v2", "3"),
    (2021, "2024-05-03", "-v3", "3"),
    (2021, "2024-05-15", "-v4", "3"),
    (2022, "2024-05-17", "", "Table_3"),
)
REGISTRATIONS = (
    (2023, "2024-10-28", ""),
    (2024, "2025-07-01", "-v2"),
    (2024, "2025-08-27", "-v3"),
    (2025, "2026-06-01", "-v1"),
    (2025, "2026-09-08", "-v2"),
)
# From 2018 the tables count a few births with the mother's age not stated, so
# the ages can sum to less than the all-age total. Earlier tables reconcile.
FIRST_YEAR_WITH_UNSTATED_AGES = 2018
# Published totals that the ages cannot match. The source record explains each.
KNOWN_TOTAL_ERRORS = {
    # Darlington's 2013 ages are shifted one column. The revised release corrects it.
    ("ons-districts-1993-2021", 2013, "England"),
}


def _count(value: object) -> int:
    if not isinstance(value, (int, float)) or value < 0 or value != int(value):
        raise ValueError(f"Expected a whole ONS live birth count, found {value!r}")
    return int(value)


def _age_label(value: object) -> str:
    if isinstance(value, (int, float)):
        return str(_count(value))
    # Earlier editions put plain or bracketed footnote numbers on ages 14 and 15.
    label = str(value).strip()
    footnoted = re.fullmatch(r"(Under 14|14|15) (?:\d+|\[note \d+\])", label)
    if footnoted:
        return footnoted[1]
    return label.replace("<20", "Under 20").replace("40+", "40 and over")


def _check_total(ages: int, total: int, year: int, where: str) -> None:
    """Stop if the age counts exceed the published total or, before 2018, fall short."""
    if ages > total or (year < FIRST_YEAR_WITH_UNSTATED_AGES and ages != total):
        raise ValueError(
            f"Age counts sum to {ages:,} but the published total is {total:,} in {where}"
        )


def _check_bands(labels: list[str], where: str) -> None:
    """Stop unless the age bands run without gaps or overlaps from an open low band."""
    bounds = [_bounds(label) for label in labels]
    bounds.sort(key=lambda b: -1 if b[0] == "" else int(b[0]))
    joined = all(
        high != "" and low != "" and int(low) == int(high) + 1
        for (_, high), (low, _) in zip(bounds, bounds[1:], strict=False)
    )
    if not bounds or bounds[0][0] != "" or bounds[-1][1] != "" or not joined:
        raise ValueError(f"Maternal-age bands have a gap or overlap in {where}")


def _bounds(label: str) -> tuple[str, str]:
    if label.isdecimal():
        return label, label
    if label.startswith("Under "):
        return "", str(int(label.removeprefix("Under ")) - 1)
    if label.endswith(" and over"):
        return str(int(label.removesuffix(" and over"))), ""
    low, high = label.split(" to ")
    return str(int(low)), str(int(high))


def _historic(path: Path, years: range) -> Iterator[Observation]:
    with CalamineWorkbook.from_path(path) as book:
        for year in years:
            table = book.get_sheet_by_name(str(year)).to_python(skip_empty_area=False)
            col = table[4].index(
                "Total"
            )  # Across all ages of father, including unstated.
            if col != 44 or table[37][0] != "Total":
                raise ValueError(f"Unexpected layout in {path.name}, {year}")
            total = 0
            for line, row in enumerate(table[5:37], 6):
                value = _count(row[col])
                total += value
                yield COMBINED, year, _age_label(row[0]), value, f"{year}!AS{line}"
            if total != _count(table[37][col]):
                raise ValueError(f"Age counts do not sum to the ONS total for {year}")


def _parents(path: Path, year: int, sheet: str) -> Iterator[Observation]:
    with CalamineWorkbook.from_path(path) as book:
        table = book.get_sheet_by_name(sheet).to_python(skip_empty_area=False)
    if year == 2013:
        # Table 3, total across all numbers of previous live-born children.
        col = 1
        if "Live births:" not in str(table[2][1]) or table[8][1] != "Total":
            raise ValueError(f"Unexpected live birth heading in {path.name}")
        ages = ["Under 20", *map(str, range(20, 49)), "49 and over"]
        table = table[:55]  # The footnotes below the table also contain numbers.
    else:
        col = 4
        ages = ["Under 14", *map(str, range(14, 49)), "49 and over"]
    if year > 2013 and not any(
        str(r[col]).strip().lower() in {"live births", "total live births"}
        for r in table[:11]
    ):
        raise ValueError(f"Expected live births in column E of {path.name}")
    seen = []
    totals = [
        _count(row[col])
        for row in table
        if re.match(r"All ages\b", str(row[0]).strip())
    ]
    if len(totals) != 1:
        raise ValueError(f"Expected one all-age row in {path.name}")
    counted = 0
    for line, row in enumerate(table, 1):
        age = _age_label(row[0])
        if age in ages:
            seen.append(age)
            counted += _count(row[col])
            yield (
                COMBINED,
                year,
                age,
                _count(row[col]),
                f"{sheet}!{excel_column_name(col + 1)}{line}",
            )
    if seen != ages:
        raise ValueError(f"Incomplete or repeated maternal ages in {path.name}")
    _check_total(counted, totals[0], year, path.name)


def _districts(path: Path, years: range, shared_sheet: bool) -> Iterator[Observation]:
    with CalamineWorkbook.from_path(path) as book:
        for year in years:
            sheet = "Table 1" if shared_sheet else str(year)
            table = book.get_sheet_by_name(sheet).to_python(skip_empty_area=False)
            header = 5 if shared_sheet else 4
            ages = [_age_label(v) for v in table[header][3:25]]
            if ages != ["Under 20", *map(str, range(20, 40)), "40 and over"]:
                raise ValueError(f"Unexpected age headings in {path.name}, {sheet}")
            # The shared sheet has no all-age column.
            has_total = not shared_sheet
            if has_total and str(table[header][2]).strip() != "Total Live Births":
                raise ValueError(f"Unexpected total column in {path.name}, {sheet}")
            for prefix, nation in (("E", "England"), ("W", "Wales")):
                areas = {}
                for row in table[header + 1 :]:
                    if shared_sheet and row[0] != year:
                        continue
                    code = str(row[1] if shared_sheet else row[0]).strip()
                    if code.startswith(prefix):
                        if code in areas:
                            raise ValueError(
                                f"Repeated local authority {code} in {year}"
                            )
                        areas[code] = row
                expected = 22 if prefix == "W" else (294 if shared_sheet else 309)
                if len(areas) != expected:
                    raise ValueError(
                        f"Incomplete local authority coverage for {nation}, {year}"
                    )
                if has_total and (path.stem, year, nation) not in KNOWN_TOTAL_ERRORS:
                    _check_total(
                        sum(_count(v) for row in areas.values() for v in row[3:25]),
                        sum(_count(row[2]) for row in areas.values()),
                        year,
                        f"{path.name}, {nation} {year}",
                    )
                for col, age in enumerate(ages, 3):
                    count = sum(_count(row[col]) for row in areas.values())
                    location = f"{sheet}!{excel_column_name(col + 1)}; {year}, sum of {len(areas)} {prefix} codes"
                    yield nation, year, age, count, location


def _registrations(path: Path, year: int) -> Iterator[Observation]:
    with CalamineWorkbook.from_path(path) as book:
        detail = book.get_sheet_by_name("Table_5").to_python(skip_empty_area=False)
        by_country = book.get_sheet_by_name("Table_2").to_python(skip_empty_area=False)
    if not all(
        str(detail[5][col]).lower().endswith(f"live births {sex}")
        for col, sex in ((4, "male"), (5, "female"))
    ):
        raise ValueError(f"Unexpected live birth columns in {path.name}, table 5")
    total = None
    counted = 0
    for line, row in enumerate(detail[6:], 7):
        if row[1:3] != ["All ages", "All registration types"]:
            continue
        value = _count(row[4]) + _count(row[5])
        if row[0] == "All ages":
            total = value
            continue
        counted += value
        if row[0] != "Not stated":
            yield COMBINED, year, _age_label(row[0]), value, f"Table_5!E{line}+F{line}"
    if counted != total:
        raise ValueError(
            f"Age counts including unstated do not reconcile in {path.name}"
        )
    if not str(by_country[5][4]).lower().endswith("live births"):
        raise ValueError(f"Unexpected live birth column in {path.name}, table 2")
    bands: dict[str, list[tuple[int, str, int]]] = {code: [] for code in COUNTRIES}
    country_totals: dict[str, int] = {}
    for line, row in enumerate(by_country[6:], 7):
        code = str(row[0])
        if code not in COUNTRIES:
            continue
        if row[3] == "All ages":
            country_totals[code] = _count(row[4])
        else:
            bands[code].append((line, _age_label(row[3]), _count(row[4])))
    for code, nation in COUNTRIES.items():
        where = f"{path.name}, table 2, {nation}"
        _check_bands([age for _, age, _ in bands[code]], where)
        _check_total(
            sum(value for *_, value in bands[code]),
            country_totals[code],
            year,
            where,
        )
    # Keep the workbook's row order, which alternates between the countries.
    rows = sorted(
        (line, code, age, value) for code in bands for line, age, value in bands[code]
    )
    for line, code, age, value in rows:
        yield COUNTRIES[code], year, age, value, f"Table_2!E{line}"


def births_by_mother_age(data_dir: Path) -> pd.DataFrame:
    """Build counts from each published file, preserving geography and release."""
    raw = data_dir / "raw" / "ons"
    records = []

    def collect(path: Path, published: str, rows: Iterator[Observation]) -> None:
        for nation, year, age, value, location in rows:
            low, high = _bounds(age)
            records.append(
                (
                    "ons",
                    path.stem,
                    published,
                    nation,
                    year,
                    low,
                    high,
                    value,
                    location,
                    None,
                )
            )

    for first, last in [(1980, 1999), (2000, 2016)]:
        path = raw / f"ons-ages-{first}-{last}.xls"
        collect(
            path,
            "2018-02-13",
            _historic(path, range(max(first, STUDY_START_YEAR), last + 1)),
        )
    path = raw / "ons-mother-2013.xls"
    collect(path, "2014-12-04", _parents(path, 2013, "Table 3"))
    for year, date, version, sheet in PARENTS:
        suffix = "xls" if year < 2020 else "xlsx"
        path = raw / f"ons-parents-{year}{version}.{suffix}"
        collect(path, date, _parents(path, year, sheet))
    for first, last, date, suffix in (
        (1993, 2021, "2023-06-27", ""),
        (1993, 2021, "2025", "-revised"),
        (2022, 2023, "2025-01-31", ""),
    ):
        path = raw / f"ons-districts-{first}-{last}{suffix}.xlsx"
        collect(path, date, _districts(path, range(first, last + 1), first == 2022))
    for year, date, version in REGISTRATIONS:
        path = raw / f"ons-registrations-{year}{version}.xlsx"
        collect(path, date, _registrations(path, year))
    return pd.DataFrame(records, columns=[col.name for col in BIRTHS_COLUMNS]).astype(
        "string"
    )
