# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Extract outcomes after prenatal confirmation from the English trisomy tables."""

import re

import pandas as pd
from dse_research_utils.environment.setup import init_script
from pypdf import PdfReader
from python_calamine import CalamineWorkbook

from dspopulations_uk_births.file_io import write_atomically
from dspopulations_uk_births.paths import DATA_DIR, RAW_DIR
from dspopulations_uk_births.sources.ncardrs import FILES

COLUMNS = [
    "year",
    "dated_by",
    "release",
    "table",
    "total",
    "live_birth",
    "termination",
    "loss",
    "unknown",
]


def reported_count(value: object) -> int:
    if not isinstance(value, (float, int)) or value < 0 or int(value) != value:
        raise ValueError(f"Expected a recorded whole count, got {value!r}")
    return int(value)


def extract(folder):
    # Table 5.1, printed page 38. The first six outcome rows are prenatal.
    page = (
        PdfReader(folder / FILES[2015][0])
        .pages[37]
        .extract_text(extraction_mode="layout")
    )
    body = page.split("Table 5.1:")[1].split("The birth prevalence")[0]
    counts = re.findall(r"^.*?\s([\d,]+) \([\d.]+\)", body, re.MULTILINE)
    miscarriage, termination, stillbirth, live, unknown, total = [
        int(n.replace(",", "")) for n in counts[:6]
    ]
    result = [
        [
            2014,
            "diagnosis",
            2015,
            "5.1",
            total,
            live,
            termination,
            miscarriage + stillbirth,
            unknown,
        ]
    ]
    for release, sheet in [
        (2017, "Table_11"),
        (2018, "Table_10"),
        (2019, "Table_10"),
        (2020, "Data table 6"),
        (2021, "Data table 5"),
        (2022, "Data table 6"),
    ]:
        with CalamineWorkbook.from_path(folder / FILES[release][0]) as book:
            rows = book.get_sheet_by_name(sheet).to_python(skip_empty_area=False)
        start = next(i for i, row in enumerate(rows) if row[0] == "Antenatal")
        years = range(2015, 2018) if release == 2017 else [release]
        for index, year in enumerate(years):
            column = 2 + 2 * index
            values = [reported_count(rows[start + n][column]) for n in range(5)]
            if release <= 2019:
                total, termination, miscarriage, stillbirth, live = values
            else:
                total, live, stillbirth, miscarriage, termination = values
            unknown = reported_count(rows[start + 5][column]) if release == 2017 else 0
            result.append(
                [
                    year,
                    "delivery",
                    release,
                    sheet,
                    total,
                    live,
                    termination,
                    miscarriage + stillbirth,
                    unknown,
                ]
            )
    frame = pd.DataFrame(result, columns=COLUMNS)
    if not frame.total.eq(
        frame[["live_birth", "termination", "loss", "unknown"]].sum(axis=1)
    ).all():
        raise ValueError("Prenatal outcomes do not sum to each published total")
    return frame


def main():
    init_script()
    counts = extract(RAW_DIR / "ncardrs")
    write_atomically(
        DATA_DIR / "extracted/ncardrs-prenatal-outcomes.csv",
        lambda path: counts.to_csv(path, index=False),
    )


if __name__ == "__main__":
    main()
