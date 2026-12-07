# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""National Scottish live birth counts from SLiCCD and CARDRISS workbooks."""

import re
from collections.abc import Iterator
from pathlib import Path

import pandas as pd
from python_calamine import CalamineWorkbook

from dspopulations_uk_births.schema import REGISTER_COLUMNS
from dspopulations_uk_births.sources import excel_column_name

# Publication date, first and last calendar years of pregnancy end, sheet name.
# The first two editions have one sheet per calendar year.
RELEASES = {
    "sliccd": (
        ("2019-11-26", 2012, 2017, ""),
        ("2020-10-06", 2000, 2018, ""),
        ("2021-10-05", 2000, 2019, "Data_table1"),
        ("2023-02-14", 2000, 2020, "Data_table1"),
        ("2023-08-01", 2000, 2020, "Data_table1"),
        ("2023-12-19", 2000, 2021, "Data_table1"),
        ("2025-02-25", 2000, 2021, "Data_table1"),
    ),
    "cardriss": (
        ("2025-02-25", 2021, 2022, "Table 1a Prevalence"),
        ("2025-10-28", 2021, 2023, "Table 1c Prevalence"),
        ("2026-10-27", 2021, 2024, "Table 1c Prevalence"),
    ),
}

_LABELS = {
    "Down syndrome",
    "Down's syndrome",
    "Down syndrome / trisomy 21",
    "Down's syndrome / trisomy 21",
}


def _sheet_counts(
    workbook: CalamineWorkbook, sheet: str, path: Path
) -> Iterator[tuple[int, str, str, str | None]]:
    rows = workbook.get_sheet_by_name(sheet).to_python(skip_empty_area=False)
    denominators = {}
    denom_col = None
    if sheet.isdecimal():
        label_col, count_col = 0, 1
        count_header = str(rows[3][count_col]).split("(")[0].strip()
        footnotes = [
            (int(match[1].replace(",", "")), f"{sheet}!A{i}")
            for i, row in enumerate(rows, 1)
            if (
                match := re.fullmatch(
                    rf"Number of live births in {sheet}: ([\d,]+)", str(row[0]).strip()
                )
            )
        ]
        if len(footnotes) != 1:
            raise ValueError(
                f"{sheet}: expected one live birth total for the sheet year"
            )
        denominators[int(sheet)] = footnotes[0]
    elif sheet == "Data_table1":
        label_col, count_col = 2, 3
        count_header = rows[0][count_col]
        tab = "Live and Stillbirths"
        totals = workbook.get_sheet_by_name(tab).to_python(skip_empty_area=False)
        if [str(c).strip() for c in totals[0][1:3]] != [
            "Year",
            "Number of live births",
        ]:
            raise ValueError(f"{tab}: unexpected denominator headers")
        for i, r in enumerate(totals[1:], 2):
            y = r[1]
            if not isinstance(y, (int, float)) or int(y) != y or int(y) in denominators:
                raise ValueError(f"{tab}!B{i}: invalid or repeated denominator year")
            denominators[int(y)] = (r[2], f"{tab}!C{i}")
    else:
        header = next(
            (row for row in rows if row and row[0] == "Year pregnancy ended"), None
        )
        if header is None:
            raise ValueError(
                f"{path.name}, sheet {sheet}: missing Year pregnancy ended header"
            )
        label_col, count_col = 3, 4
        count_header = header[count_col]
        if sheet == "Table 1c Prevalence":
            denom_col = header.index("Live births")
    if count_header not in {
        "Live birth",
        "Number of live births",
        "Number of live births with stated congenital condition",
    }:
        raise ValueError(f"{sheet}: unexpected live birth column {count_header!r}")
    for line, row in enumerate(rows, start=1):
        if str(row[label_col]).lstrip(" -") not in _LABELS:
            continue
        count = row[count_col]
        if not isinstance(count, (int, float)) or count < 0 or int(count) != count:
            raise ValueError(f"{sheet} row {line}: expected a whole live birth count")
        value = int(sheet) if sheet.isdecimal() else row[0]
        if not isinstance(value, (float, int)) or int(value) != value:
            raise ValueError(f"{sheet} row {line}: invalid year of pregnancy end")
        year = int(value)
        column = excel_column_name(count_col + 1)
        location = f"{sheet}!{column}{line}"
        total, cell = (
            denominators[year]
            if sheet.isdecimal() or sheet == "Data_table1"
            else (None, "")
        )
        if denom_col is not None:
            total, cell = (
                row[denom_col],
                f"{sheet}!{excel_column_name(denom_col + 1)}{line}",
            )
        if total is not None:
            if (
                not isinstance(total, (float, int))
                or int(total) != total
                or total < count
                or total <= 0
            ):
                raise ValueError(f"{cell}: invalid live birth denominator")
            location += f"; {cell}"
        yield (
            year,
            str(int(count)),
            location,
            str(int(total)) if total is not None else None,
        )


def register_observations(data_dir: Path) -> pd.DataFrame:
    """Keep each workbook's version of each year, including unchanged counts."""
    observations = []
    for source, releases in RELEASES.items():
        seen = set()
        for published, first, last, sheet in releases:
            path = data_dir / "raw" / source / f"{published}.xlsx"
            with CalamineWorkbook.from_path(str(path)) as workbook:
                sheets = (
                    [sheet]
                    if sheet
                    else [name for name in workbook.sheet_names if name.isdecimal()]
                )
                counts = sorted(
                    entry
                    for name in sheets
                    for entry in _sheet_counts(workbook, name, path)
                )
            if [entry[0] for entry in counts] != list(range(first, last + 1)):
                raise ValueError(f"{path.name}: expected one observation per year")
            for year, count, location, denominator in counts:
                observations.append(
                    {
                        "source": source,
                        "release": f"{source}-{published}",
                        "published": published,
                        "vintage": "restated" if year in seen else "first_published",
                        "nation": "Scotland",
                        "period_start": f"{year}-01-01",
                        "period_end": f"{year}-12-31",
                        "dated_by": "pregnancy_end",
                        "outcome": "live_birth",
                        "definition": f"{source}-q90",
                        "figure_type": "reported",
                        "count": count,
                        "location": location,
                        "denominator": denominator,
                        "denominator_type": "live_births" if denominator else None,
                    }
                )
                seen.add(year)
    return pd.DataFrame(
        observations,
        columns=[column.name for column in REGISTER_COLUMNS],
        dtype="string",
    )
