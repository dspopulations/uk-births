# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Extract English trisomy 21 outcomes after prenatal confirmation and at any time."""

import re

import pandas as pd
from dse_research_utils.environment.setup import init_script
from pypdf import PdfReader
from python_calamine import CalamineWorkbook

from dspopulations_uk_births.file_io import write_atomically
from dspopulations_uk_births.paths import DATA_DIR, RAW_DIR
from dspopulations_uk_births.sources.ncardrs import FILES, check_file

COLUMNS = [
    "year",
    "dated_by",
    "release",
    "table",
    "definition",
    "total",
    "live_birth",
    "termination",
    "loss",
    "unknown",
]
OUTCOMES = ["live_birth", "termination", "loss", "unknown"]
TIMINGS = ("Antenatal", "Postnatal", "Unknown")
# Row labels differ between releases. Loss sums late miscarriage and stillbirth.
OUTCOME_LABELS = {
    "Total": "total",
    "All outcomes": "total",
    "TOPFA1": "termination",
    "Termination": "termination",
    "Miscarriage (20-23 weeks)": "loss",
    "Late miscarriage (20-23 weeks)": "loss",
    "Stillbirth (24+ weeks)": "loss",
    "Stillbirth": "loss",
    "Live birth": "live_birth",
    "Unknown": "unknown",
}
TABLES = [
    (2017, "Table_11", "ncardrs-full-2015-17"),
    (2018, "Table_10", "ncardrs-full"),
    (2019, "Table_10", "ncardrs-full"),
    (2020, "Data table 6", "ncardrs-including-partial"),
    (2021, "Data table 5", "ncardrs-including-partial"),
    (2022, "Data table 6", "ncardrs-including-partial"),
]


def reported_count(value: object) -> int:
    if not isinstance(value, (float, int)) or value < 0 or int(value) != value:
        raise ValueError(f"Expected a recorded whole count, got {value!r}")
    return int(value)


def empty_counts() -> dict[str, int]:
    return dict.fromkeys(["total", *OUTCOMES], 0)


def check_sums(groups: dict[str, dict[str, int]]) -> None:
    for name, counts in groups.items():
        if sum(counts[o] for o in OUTCOMES) != counts["total"]:
            raise ValueError(f"{name} outcomes do not sum to the published total")


def timing_groups(rows: list[list], column: int) -> dict[str, dict[str, int]]:
    """Return outcome counts by timing of confirmation from one column of a table."""
    start = next(i for i, row in enumerate(rows) if row[0] == "Antenatal")
    groups: dict[str, dict[str, int]] = {}
    timing = None
    for row in rows[start:]:
        if row[0]:
            if row[0] not in TIMINGS:
                break
            if row[0] != timing and row[0] in groups:
                raise ValueError(f"{row[0]} rows appear in two places")
            timing = row[0]
        elif not row[1]:
            break
        counts = groups.setdefault(str(timing), empty_counts())
        counts[OUTCOME_LABELS[row[1]]] += reported_count(row[column])
    if list(groups)[:2] != ["Antenatal", "Postnatal"]:
        raise ValueError("Expected antenatal rows followed by postnatal rows")
    unknown = groups.get("Unknown")
    if unknown and unknown["total"] and not any(unknown[o] for o in OUTCOMES):
        # The 2018 table gives only a total for cases with unknown timing.
        unknown["unknown"] = unknown["total"]
    check_sums(groups)
    # Where a table prints an overall total above the timing rows, check against it.
    above = rows[start - 1]
    if str(above[0]).startswith("Total"):
        published = reported_count(above[column])
        if published != sum(counts["total"] for counts in groups.values()):
            raise ValueError("Timing groups do not sum to the published total")
    return groups


def combined(groups: dict[str, dict[str, int]]) -> dict[str, int]:
    return {
        key: sum(counts[key] for counts in groups.values()) for key in empty_counts()
    }


def table_5_1(path) -> dict[str, dict[str, int]]:
    """Read the Down syndrome column of table 5.1 on printed page 38 of the 2015 report."""
    page = PdfReader(path).pages[37].extract_text(extraction_mode="layout")
    body = page.split("Table 5.1:")[1].split("The birth prevalence")[0]
    counts = [
        int(n.replace(",", ""))
        for n in re.findall(r"^.*?\s([\d,]+) \([\d.]+\)", body, re.MULTILINE)
    ]
    if len(counts) != 11:
        raise ValueError("Expected six prenatal, four postnatal and one total row")
    miscarriage, termination, stillbirth, live, unknown, total = counts[:6]
    post_miscarriage, post_stillbirth, post_live, post_total = counts[6:10]
    groups = {
        "Antenatal": dict(
            total=total,
            live_birth=live,
            termination=termination,
            loss=miscarriage + stillbirth,
            unknown=unknown,
        ),
        "Postnatal": dict(
            total=post_total,
            live_birth=post_live,
            termination=0,
            loss=post_miscarriage + post_stillbirth,
            unknown=0,
        ),
    }
    check_sums(groups)
    if counts[10] != total + post_total:
        raise ValueError("Table 5.1 timing groups do not sum to its total")
    return groups


def extract(folder) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return outcomes after prenatal confirmation and across all timings."""
    for release in (2015, 2017, 2018, 2019, 2020, 2021, 2022):
        check_file(folder / FILES[release][0])
    cohorts = [
        (
            2014,
            "diagnosis",
            2015,
            "5.1",
            "ncardrs-cytogenetic-diagnosis",
            table_5_1(folder / FILES[2015][0]),
        )
    ]
    for release, sheet, definition in TABLES:
        with CalamineWorkbook.from_path(folder / FILES[release][0]) as book:
            rows = book.get_sheet_by_name(sheet).to_python(skip_empty_area=False)
        years = range(2015, 2018) if release == 2017 else [release]
        for index, year in enumerate(years):
            groups = timing_groups(rows, 2 + 2 * index)
            cohorts.append((year, "pregnancy_end", release, sheet, definition, groups))
    frames = []
    for select in (lambda groups: groups["Antenatal"], combined):
        frames.append(
            pd.DataFrame(
                [
                    [*labels, *(select(groups)[key] for key in ["total", *OUTCOMES])]
                    for *labels, groups in cohorts
                ],
                columns=COLUMNS,
            )
        )
    prenatal, all_timings = frames
    return prenatal, all_timings


def main():
    init_script()
    prenatal, all_timings = extract(RAW_DIR / "ncardrs")
    for name, frame in [
        ("ncardrs-prenatal-outcomes.csv", prenatal),
        ("ncardrs-all-timing-outcomes.csv", all_timings),
    ]:
        write_atomically(
            DATA_DIR / "extracted" / name,
            lambda path, frame=frame: frame.to_csv(
                path, index=False, lineterminator="\n"
            ),
        )


if __name__ == "__main__":
    main()
