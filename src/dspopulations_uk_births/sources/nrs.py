# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Read NRS Births Time Series table BT.02 by year of registration."""

from pathlib import Path

import pandas as pd
from python_calamine import CalamineWorkbook

from dspopulations_uk_births.schema import BIRTHS_COLUMNS
from dspopulations_uk_births.sources import excel_column_name
from dspopulations_uk_births.study import STUDY_START_YEAR

# Last registration year, release date, worksheet, year heading row, last single age.
RELEASES = (
    (2023, "2024-07-30", "BT.02", 4, 56),
    (2024, "2025-08-26", "Table_2", 5, 56),
    (2025, "2026-08-25", "Table_BT.02", 5, 58),
)


def _label(value: object) -> str:
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).strip()


def _count(value: object, edition: int) -> int:
    if edition == 2023 and value == "-":
        return 0
    if isinstance(value, (int, float)) and value >= 0 and value == int(value):
        return int(value)
    raise ValueError(f"Unexpected NRS birth count in the {edition} workbook: {value!r}")


def births_by_mother_age(data_dir: Path) -> pd.DataFrame:
    """Return known single ages and the remaining births in each tail per year and release."""
    records = []
    for edition, published, sheet, header, last_age in RELEASES:
        release = f"nrs-births-{edition}"
        with CalamineWorkbook.from_path(
            data_dir / "raw" / "nrs" / f"{release}.xlsx"
        ) as book:
            table = book.get_sheet_by_name(sheet).to_python(skip_empty_area=False)
        headings = [_label(value) for value in table[header - 1]]
        lines = {_label(row[0]): i for i, row in enumerate(table[header:], header)}
        for year in range(STUDY_START_YEAR, edition + 1):
            col = headings.index(str(year))
            column_name = excel_column_name(col + 1)
            ages = range(12, last_age + 1)
            values = {
                key: _count(table[lines[key]][col], edition)
                for key in [
                    *map(str, ages),
                    "under 16",
                    "50 and over",
                    "Not stated",
                    "All",
                ]
            }
            # In two years the published single ages fall short of a tail subtotal.
            # Add only the unresolved births to the known single ages.
            residuals = {}
            selected = [(str(age), str(age), str(age)) for age in ages]
            for group, low, high, members in (
                ("under 16", "", "15", range(12, 16)),
                ("50 and over", "50", "", range(50, last_age + 1)),
            ):
                subtotal = sum(values[str(age)] for age in members)
                if subtotal > values[group]:
                    raise ValueError(
                        f"{release}, {year}: ages exceed subtotal for {group}"
                    )
                if subtotal < values[group]:
                    residuals[group] = (values[group] - subtotal, members)
                    selected.append((group, low, high))
            total = (
                sum(values[str(age)] for age in ages)
                + sum(n for n, _ in residuals.values())
                + values["Not stated"]
            )
            if total != values["All"]:
                raise ValueError(
                    f"{release}, {year}: age counts do not sum to the published total"
                )
            for key, low, high in sorted(selected, key=lambda item: int(item[1] or 0)):
                location = f"{sheet}!{column_name}{lines[key] + 1}"
                count = values[key]
                if key in residuals:
                    count, members = residuals[key]
                    location += f" minus {column_name}{lines[str(members.start)] + 1}:{column_name}{lines[str(members.stop - 1)] + 1}"
                records.append(
                    (
                        "nrs",
                        release,
                        published,
                        "Scotland",
                        year,
                        low,
                        high,
                        count,
                        location,
                        "band_remainder" if key in residuals else None,
                    )
                )
    return pd.DataFrame(records, columns=[c.name for c in BIRTHS_COLUMNS]).astype(
        "string"
    )
