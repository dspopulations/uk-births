# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Read NCARDRS counts by the event and period used in each publication."""

import hashlib
import re
from pathlib import Path

import pandas as pd
from pypdf import PdfReader
from python_calamine import CalamineWorkbook

from dspopulations_uk_births.paths import SOURCES_DIR
from dspopulations_uk_births.schema import REGISTER_COLUMNS, read_table
from dspopulations_uk_births.sources import excel_column_name

FILES = {
    2015: ("2015.pdf", "2017-07-20"),
    2016: ("2016-tables.pdf", "2018-10-19"),
    2017: ("2017-tables.ods", "2019-08-02"),
    2018: ("2018-tables.ods", "2020-08-12"),
    2019: ("2019-tables.xlsx", "2021-09-29"),
    2020: ("2020.xlsx", "2022-12-01"),
    2021: ("2021.xlsx", "2024-03-28"),
    2022: ("2022.xlsx", "2025-10-23"),
    2023: ("2023.xlsx", "2026-11-05"),
}
LOCAL_ONLY = (2015, 2016, 2021)
OUTCOMES = ("live_birth", "stillbirth", "late_miscarriage", "termination", "total")
SEVEN_REGIONS = "Seven NCARDRS reporting regions"
# A file link in the releases table, followed by its SHA-256 in the same row.
CHECKSUM_ROW = re.compile(r"\[([\w.-]+)\]\(https?://[^)]+\)[^|]*\|\s*`([\da-f]{64})`")


def recorded_checksums(sources: Path = SOURCES_DIR) -> dict[str, str]:
    """Return the SHA-256 that the source record gives for each NCARDRS file."""
    record = (sources / "ncardrs.md").read_text(encoding="utf-8")
    return dict(CHECKSUM_ROW.findall(record))


def check_file(path: Path, sources: Path = SOURCES_DIR) -> None:
    """Stop unless a file matches the checksum in the NCARDRS source record."""
    expected = recorded_checksums(sources).get(path.name)
    if expected is None:
        raise ValueError(f"The NCARDRS source record gives no checksum for {path.name}")
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError(f"NCARDRS checksum mismatch for {path.name}")


def _observation(release, year, outcome, definition, location, **fields):
    return {
        "source": "ncardrs",
        "release": f"ncardrs-{release}",
        "published": FILES[release][1],
        "vintage": "restated" if release == 2023 and year < 2023 else "first_published",
        "nation": "England and Crown Dependencies"
        if release in (2019, 2020, 2021)
        else "England",
        "period_start": f"{year}-01-01",
        "period_end": f"{year}-12-31",
        "dated_by": "pregnancy_end",
        "definition": definition,
        "outcome": outcome,
        "figure_type": "reported",
        "location": location,
        **fields,
    }


def _rates(cells):
    rate, low, high = cells
    return dict(
        rate_per_10000=f"{float(rate):.1f}",
        ci_low=f"{float(low):.1f}",
        ci_high=f"{float(high):.1f}",
    )


def _interval(cell):
    return _rates(re.findall(r"\d+(?:\.\d+)?", cell))


def _main_phe_rows(year, counts, rate, births, area, location):
    definition = "ncardrs-regional" if year < 2018 else "ncardrs-including-partial"
    rows = []
    for outcome, count in zip(OUTCOMES, counts, strict=True):
        row = _observation(
            year, year, outcome, definition, location, area=area, count=int(count)
        )
        if outcome == "live_birth":
            row.update(denominator_type="live_births", denominator=int(births[0]))
        if outcome == "total":
            row.update(
                denominator_type="total_births",
                denominator=int(births[1]),
                **_interval(rate),
            )
        rows.append(row)
    return rows


def _early_pdf(year, path):
    doc = PdfReader(path)
    case_page, births_page, table, area = (
        (25, 25, "1.2", "Four NCARDRS reporting regions")
        if year == 2015
        else (5, 3, "1", SEVEN_REGIONS)
    )

    def line(page, label):
        text = doc.pages[page - 1].extract_text(extraction_mode="layout")
        return next(s.strip() for s in text.splitlines() if s.strip().startswith(label))

    case_line = line(case_page, "Down’s syndrome")
    counts, rate = re.split(r"(?=\d+\.\d+\s*[\[(])", case_line, maxsplit=1)
    counts = counts.split()[-5:]
    denoms = re.findall(r"\d+", line(births_page, "Total births").replace(",", ""))
    rows = _main_phe_rows(
        year,
        counts,
        rate.split("..")[0].split("z")[0],
        (denoms[0], denoms[2]),
        area,
        f"Table {table}, p. {case_page}, Down's syndrome; p. {births_page}, Total births",
    )
    if year == 2015:
        text = doc.pages[38].extract_text(extraction_mode="layout")
        if "Table 5.2:" not in text or "live births" not in text:
            raise ValueError("Expected the national trisomy table on page 39")
        # The first count is all Down syndrome diagnoses. The second counts
        # diagnoses with a recorded live birth outcome.
        matches = re.findall(
            r"^\s*(20\d\d)\s+[\d,]+\s+[\d.]+\s+\[[^\]\n]+\]\s+([\d,]+)\s+[\d.]+\s+\[",
            text,
            flags=re.MULTILINE,
        )
        if [int(y) for y, _ in matches] != list(range(2005, 2015)):
            raise ValueError(
                "Expected one live birth count per diagnosis year, 2005 to 2014"
            )
        for diagnosis_year, count in matches:
            rows.append(
                _observation(
                    year,
                    int(diagnosis_year),
                    "live_birth",
                    "ncardrs-cytogenetic-diagnosis",
                    f"Table 5.2, p. 39, {diagnosis_year}, Down's syndrome live births, Number",
                    dated_by="diagnosis",
                    count=int(count.replace(",", "")),
                    vintage="unconfirmed",
                )
            )
    return rows


def _sheet(book, name):
    return book.get_sheet_by_name(name).to_python(skip_empty_area=False)


def _phe_workbook(year, book):
    general = _sheet(book, "Table_1")
    index, main = next(
        (i, r) for i, r in enumerate(general, 1) if str(r[0]).strip().startswith("Down")
    )
    b_index, births = next(
        (i, r) for i, r in enumerate(general, 1) if r[0] == "Total births"
    )
    rows = _main_phe_rows(
        year,
        main[1:6],
        main[6],
        (births[1], births[5]),
        SEVEN_REGIONS if year == 2017 else None,
        f"Table_1!B{index}:G{index}; Table_1!B{b_index}:F{b_index} (births)",
    )
    if year == 2017:
        rows.extend(_trisomies_2017(book))
    else:
        rows.extend(_trisomies_2018_2019(year, book, b_index, births))
    return rows


def _trisomies_2017(book):
    """Sum both diagnosis stages within each published area and period."""
    rows = []
    rates = _sheet(book, "Table_17")
    for sheet, area in (("Table_11", None), ("Table_14", SEVEN_REGIONS)):
        data = _sheet(book, sheet)
        for col, start, end in (
            (2, 2015, 2015),
            (4, 2016, 2016),
            (6, 2017, 2017),
            (8, 2015, 2017),
        ):
            letter = excel_column_name(col + 1)
            for outcome, indices in (
                ("total", [6]),
                ("live_birth", [11, 17]),
                ("stillbirth", [10, 16]),
                ("late_miscarriage", [9, 15]),
                ("termination", [8, 14]),
                ("unknown", [12, 18]),
            ):
                refs = ", ".join(f"{letter}{i}" for i in indices)
                row = _observation(
                    2017,
                    start,
                    outcome,
                    "ncardrs-full-2015-17",
                    f"{sheet}!{refs}",
                    count=sum(int(data[i - 1][col]) for i in indices),
                    area=area,
                    period_end=f"{end}-12-31",
                )
                if area is None and outcome in ("total", "live_birth"):
                    i = 6 if outcome == "total" else 7
                    j = col // 2
                    row.update(
                        denominator_type="total_births" if i == 6 else "live_births",
                        **_interval(rates[i - 1][j]),
                    )
                    row["location"] += f"; Table_17!{excel_column_name(j + 1)}{i}"
                rows.append(row)
    return rows


def _trisomies_2018_2019(year, book, b_index, births):
    rows = []
    # Dedicated trisomy tables exclude partial trisomies. In 2018 outcomes are
    # tabulated only for babies with known timing of diagnosis (8 others).
    detail = _sheet(book, "Table_10")
    rates = _sheet(book, "Table_13")
    rate_index = next(i for i, r in enumerate(rates) if r[0] == "Down’s")
    total_index = next(i for i, r in enumerate(detail) if str(r[0]).startswith("Total"))
    for outcome, prefix in (
        ("total", None),
        ("live_birth", "Live birth"),
        ("stillbirth", "Stillbirth"),
        ("late_miscarriage", "Miscarriage"),
        ("termination", "TOPFA"),
    ):
        indices = (
            [total_index]
            if prefix is None
            else [i for i, r in enumerate(detail) if str(r[1]).startswith(prefix)]
        )
        if len(indices) != (1 if prefix is None else 2):
            raise ValueError(f"Unexpected {outcome} rows in {year} table 10")
        refs = ", ".join(f"C{i + 1}" for i in indices)
        known = year == 2018 and outcome != "total"
        row = _observation(
            year,
            year,
            outcome,
            "ncardrs-full-known-timing" if known else "ncardrs-full",
            f"Table_10!{refs}",
            count=sum(int(detail[i][2]) for i in indices),
        )
        rows.append(row)
        if outcome in ("total", "live_birth"):
            j = 1 if outcome == "total" else 2
            location = f"Table_13!{excel_column_name(j + 1)}{rate_index + 1}; Table_1!{'F' if j == 1 else 'B'}{b_index}"
            if known:
                row = _observation(year, year, outcome, "ncardrs-full", location)
                rows.append(row)
            else:
                row["location"] += "; " + location
            row.update(
                denominator_type="total_births" if j == 1 else "live_births",
                denominator=int(births[5 if j == 1 else 1]),
                **_interval(rates[rate_index][j]),
            )
    return rows


def _nhs_workbook(release, book):
    sheets = (
        ["Data table 1"]
        if release < 2023
        else ["Data table 1a 2023", "Data table 3a 2018-2022"]
    )
    rows = []
    for sheet in sheets:
        data = _sheet(book, sheet)
        columns = {str(label).strip(): i for i, label in enumerate(data[2])}
        condition = (
            "Congenital anomaly"
            if "Congenital anomaly" in columns
            else "Congenital condition"
        )
        for line, cells in enumerate(data[3:], 4):
            if "trisomy 21" not in str(cells[columns[condition]]).lower():
                continue
            year = int(cells[columns["Birth year"]]) if release == 2023 else release
            pairs = [
                ("live_birth", "Number of live births"),
                ("stillbirth", "Number of stillbirths"),
                ("late_miscarriage", "Number of late miscarriages (20-23 weeks)"),
                ("termination", "Number of terminations"),
                ("total", "Total" if release == 2020 else "Total babies"),
            ]
            if release == 2023:
                pairs.append(("unknown", "Number of not known birth outcome"))
            for outcome, heading in pairs:
                value = cells[columns[heading]]
                row = _observation(
                    release,
                    year,
                    outcome,
                    "ncardrs-including-partial",
                    f"{sheet}, row {line}, {heading}",
                    count=0 if value == "No cases confirmed" else int(value),
                )
                if outcome in ("total", "live_birth"):
                    denom = (
                        "Total births" if outcome == "total" else "Total live births"
                    )
                    rate = (
                        "Prevalence (per 10,000 total births)"
                        if outcome == "total"
                        else "Live birth prevalence (per 10,000 live births)"
                    )
                    i = columns[rate]
                    row.update(
                        denominator_type="total_births"
                        if outcome == "total"
                        else "live_births",
                        **_rates(cells[i : i + 3]),
                    )
                    if denom in columns:
                        row["denominator"] = int(cells[columns[denom]])
                    elif outcome == "total":
                        if release != 2020:
                            raise ValueError(
                                f"{release} {sheet}: missing Total births column"
                            )
                        national = _sheet(book, "Data table 2a")
                        if national[2][3] != "Total births (denominator)" or national[
                            13
                        ][:2] != ["All anomalies", "National"]:
                            raise ValueError(
                                "2020 Data table 2a: unexpected national denominator labels for D14"
                            )
                        row["denominator"] = int(national[13][3])
                        row["location"] += "; Data table 2a!D14"
                rows.append(row)
    return rows


def parse_release(year: int, directory: Path) -> pd.DataFrame:
    path = directory / FILES[year][0]
    if year < 2017:
        rows = _early_pdf(year, path)
    else:
        with CalamineWorkbook.from_path(str(path)) as book:
            rows = (
                _phe_workbook(year, book) if year < 2020 else _nhs_workbook(year, book)
            )
    if not rows:
        raise ValueError(f"No Down syndrome rows found for {year}")
    frame = pd.DataFrame(rows, columns=[c.name for c in REGISTER_COLUMNS])
    for col in ("count", "denominator"):
        frame[col] = frame[col].astype("Int64")
    return frame.astype("string")


def register_observations(data_dir: Path) -> pd.DataFrame:
    frame = pd.concat(
        [
            read_table(data_dir / "extracted" / f"ncardrs-{year}.csv")
            if year in LOCAL_ONLY
            else parse_release(year, data_dir / "raw" / "ncardrs")
            for year in FILES
        ],
        ignore_index=True,
    )
    live_2020 = (frame["release"] == "ncardrs-2020") & (
        frame["outcome"] == "live_birth"
    )
    frame.loc[live_2020, "denominator"] = (
        (data_dir / "extracted" / "ncardrs-2020-live-births.txt").read_text().strip()
    )
    frame.loc[live_2020, "location"] += (
        "; release page, Key facts, infant mortality paragraph"
    )
    return frame
