# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Read live births registered to Northern Ireland residents by mother's age."""

from itertools import groupby
from operator import itemgetter
from pathlib import Path

import pandas as pd
from python_calamine import CalamineWorkbook

from dspopulations_uk_births.schema import BIRTHS_COLUMNS
from dspopulations_uk_births.sources import excel_column_name
from dspopulations_uk_births.study import STUDY_START_YEAR

# Last registration year, edition date, sheet and one-based heading row.
ANNUAL = (
    (2021, "2022-11-21", "All Births", 4),
    (2022, "2023-11-24", "Table 3.3", 5),
    (2023, "2024-11-21", "Table 3.3", 4),
    (2024, "2025-11-20", "Table 3.3", 5),
    (2025, "2026-11-19", "Table 3.3", 5),
)
type AgeCount = tuple[int, int, int | None, int, str]


def _integer(value: object) -> int:
    if isinstance(value, (float, int)) and value >= 0 and value == int(value):
        return int(value)
    raise ValueError(
        f"Expected a whole non-negative value in the NISRA table, found {value!r}"
    )


def _annual(path: Path, edition: int, sheet: str, header: int) -> list[AgeCount]:
    with CalamineWorkbook.from_path(path) as book:
        table = book.get_sheet_by_name(sheet).to_python(skip_empty_area=False)
    headings = list(map(str, table[header - 1][1:]))
    if headings != ["All Ages", *map(str, range(12, 50)), "50+"]:
        raise ValueError(f"Unexpected maternal age headings in {path.name}")
    records = []
    years = []
    for line, row in enumerate(table[header:], header + 1):
        year_cell = row[0]
        if isinstance(year_cell, str) and year_cell.isdecimal():
            year = int(year_cell)
        elif isinstance(year_cell, (float, int)):
            year = _integer(year_cell)
        else:
            continue  # Footnotes below the table.
        if year < STUDY_START_YEAR:
            continue
        years.append(year)
        total = 0
        for column, label in enumerate(headings[1:], 3):
            value = row[column - 1]
            # These dashes agree with explicit zeros in later editions.
            count = 0 if edition <= 2022 and value == "-" else _integer(value)
            low = int(label.rstrip("+"))
            high = None if label.endswith("+") else low
            records.append(
                (year, low, high, count, f"{sheet}!{excel_column_name(column)}{line}")
            )
            total += count
        if total != _integer(row[1]):
            raise ValueError(
                f"Age counts do not sum to All Ages in {path.name} for {year}"
            )
    if years != list(range(STUDY_START_YEAR, edition + 1)):
        raise ValueError(f"Incomplete registration years in {path.name}")
    return records


def _vs1048(path: Path, annual: list[AgeCount]) -> list[AgeCount]:
    with CalamineWorkbook.from_path(path) as book:
        table = book.get_sheet_by_name("Table_1.1").to_python(skip_empty_area=False)
    if table[7][1:] != ["Mother's Age", "Total Live Births", "Number of Births"]:
        raise ValueError("Unexpected VS1048 heading")
    # Rows are ordered by year and mother's age. Column C counts previous
    # children. Column D counts babies in that category at this registration.
    records = []
    line = 9
    band_totals: dict[tuple[int, int], int] = {}
    for (year_cell, age_cell), rows in groupby(table[8:], key=itemgetter(0, 1)):
        year, age = _integer(year_cell), _integer(age_cell)
        group = list(rows)
        births = sum(_integer(row[3]) for row in group)
        last = line + len(group) - 1
        location = (
            f"Table_1.1!D{line}" if last == line else f"Table_1.1!D{line}:D{last}"
        )
        records.append((year, age, age, births, location))
        band = (year, min(age, 50))
        band_totals[band] = band_totals.get(band, 0) + births
        line = last + 1
    for year, low, _, births, _ in annual:
        if year in (2021, 2022) and band_totals.pop((year, low), 0) != births:
            raise ValueError(f"VS1048 disagrees with table 3.3 for {year}, age {low}")
    if band_totals:
        raise ValueError("VS1048 has ages or years outside table 3.3")
    return records


def births_by_mother_age(data_dir: Path) -> pd.DataFrame:
    raw = data_dir / "raw" / "nisra"
    releases = []
    for edition, published, sheet, header in ANNUAL:
        name = f"nisra-births-{edition}"
        rows = _annual(raw / f"{name}.xlsx", edition, sheet, header)
        releases.append((name, published, rows))
    name = "nisra-vs1048"
    releases.append(
        (name, "2024-03-22", _vs1048(raw / f"{name}.xlsx", releases[-1][2]))
    )
    records = [
        (
            "nisra",
            release,
            date,
            "Northern Ireland",
            year,
            low,
            str(high) if high is not None else None,
            count,
            location,
            None,
        )
        for release, date, ages in releases
        for year, low, high, count, location in ages
    ]
    return pd.DataFrame(
        records, columns=[c.name for c in BIRTHS_COLUMNS], dtype="string"
    )
