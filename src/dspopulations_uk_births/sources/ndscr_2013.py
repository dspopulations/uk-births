# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Extract the numerical rows of the 2013 NDSCR report and map them to the schema."""

import re
from decimal import Decimal
from pathlib import Path

import pandas as pd
from pypdf import PdfReader

from dspopulations_uk_births.schema import REGISTER_COLUMNS
from dspopulations_uk_births.sources import check_raw_file


def extract_figures(path: Path) -> dict[str, list[str]]:
    """Keep selected table rows in printed order, with commas removed from numbers."""
    reader = PdfReader(check_raw_file(path, "ndscr"))

    def page(number: int) -> str:
        # The cover is printed page 0. The printed numbers match the PDF indices.
        lines = reader.pages[number].extract_text(extraction_mode="layout").splitlines()
        return "\n".join(" ".join(line.split()) for line in lines if line.strip())

    extracts = {}
    regions = r"[A-Za-z &]+ [\d,]+ "
    for table, number, pattern, length in (
        (
            1,
            7,
            r"(?:Prenatal |Postnatal )?(?:Termination of pregnancy|Live Birth|Still Birth / Miscarriage|Unknown outcome†|Total) \d",
            7,
        ),
        (5, 10, r"(?:< \d+|\d+-\d+|≥ \d+|missing|Total) \d", 9),
        (9, 14, regions, 11),
        (10, 15, regions, 11),
        (11, 15, regions, 11),
        (13, 18, r"(?:\d{4}|Total) \d", 26),
    ):
        body = page(number).split(f"Table {table}:", 1)[1].split("\n*", 1)[0]
        rows = [
            line.replace(",", "")
            for line in body.splitlines()
            if re.match(pattern, line)
        ]
        if len(rows) != length:
            raise ValueError(
                f"Expected {length} data rows in table {table}, found {len(rows)}"
            )
        extracts[f"table_{table}"] = rows

    # Page 7, paragraph above table 1: "a prevalence of" and
    # "a live birth prevalence of", each followed by its 95% interval per 1,000.
    rates = re.findall(
        r"prevalence of ([\d.]+) \(95% CI: ([\d.]+)\s*[-–]\s*([\d.]+)\) per 1,000",
        page(7).replace("\n", " ").split("Table 1:", 1)[0],
    )
    if len(rates) != 2:
        raise ValueError("Expected two prevalence estimates above table 1")
    extracts["page_7_rates_per_1000"] = [" ".join(rate) for rate in rates]
    return extracts


def _per_10000(rate: str) -> int:
    """Convert a rate per 1,000, which the report prints to one decimal place."""
    scaled = Decimal(rate) * 10
    if scaled != int(scaled):
        raise ValueError(f"Expected a rate with one decimal place, found {rate!r}")
    return int(scaled)


def register_observations(figures: dict[str, list[str]]) -> pd.DataFrame:
    """Build register rows from the verified extract, keeping each source denominator."""
    rows: list[dict] = []

    def observation(year: int, outcome: str, location: str, **values) -> dict:
        return {
            "source": "ndscr",
            "release": "ndscr-2013",
            "published": "2014-12",
            "vintage": "first_published" if year == 2013 else "restated",
            "nation": "England and Wales",
            "period_start": f"{year}-01-01",
            "period_end": f"{year}-12-31",
            "dated_by": "diagnosis",
            "definition": "ndscr-2013",
            "figure_type": "reported",
            "outcome": outcome,
            "location": location,
            "note": "Provisional." if year == 2013 else None,
        } | values

    total_rate, birth_rate = figures["page_7_rates_per_1000"]
    for line in figures["table_13"][:-1]:
        year, total, _, _, live, estimated, unknown, _, _, _ = (
            int(value) for value in re.findall(r"\d+", line)
        )
        for outcome, kind, heading, count in (
            ("total", "reported", "All", total),
            ("live_birth", "reported", "Live births / Reported", live),
            ("live_birth", "estimated", "Live births / Estimated", estimated),
            ("unknown", "reported", "Unknown outcomes", unknown),
        ):
            row = observation(
                year,
                outcome,
                f"p. 18, table 13, {year}, {heading}",
                figure_type=kind,
                count=count,
            )
            if year == 2013 and (outcome == "total" or kind == "estimated"):
                diagnoses = outcome == "total"
                rates = total_rate if diagnoses else birth_rate
                rate, low, high = (_per_10000(value) for value in rates.split())
                row.update(
                    denominator_type="total_births" if diagnoses else "live_births",
                    rate_per_10000=rate,
                    ci_low=low,
                    ci_high=high,
                )
                phrase = (
                    "This gives a prevalence"
                    if diagnoses
                    else "giving a live birth prevalence"
                )
                row["location"] += f"; p. 7, '{phrase}'"
                if diagnoses:
                    row["location"] += "; p. 14, table 9, Total (denominator type)"
            rows.append(row)

    # The two loss rows in table 1 refer to prenatal and postnatal diagnoses.
    loss = sum(
        int(line.split()[4])
        for line in figures["table_1"]
        if line.startswith("Still Birth / Miscarriage ")
    )
    termination = int(figures["table_1"][0].split()[4])
    rows.append(
        observation(
            2013,
            "fetal_death",
            "p. 7, table 1, both Still Birth / Miscarriage rows",
            count=loss,
        )
    )
    rows.append(
        observation(
            2013,
            "termination",
            "p. 7, table 1, Termination of pregnancy",
            count=termination,
        )
    )

    for line in figures["table_5"][:-2]:  # Missing ages have no numerical age band.
        label, count = re.findall(r"^(< \d+|\d+-\d+|≥ \d+) (\d+)", line)[0]
        bounds = [int(age) for age in re.findall(r"\d+", label)]
        low = None if label.startswith("<") else bounds[0]
        high = bounds[-1]
        if label.startswith("<"):
            high -= 1
        elif label.startswith("≥"):
            high = None
        rows.append(
            observation(
                2013,
                "total",
                f"p. 10, table 5, {label}",
                count=int(count),
                mother_age_low=low,
                mother_age_high=high,
            )
        )

    for table, outcome in ((9, "total"), (11, "termination")):
        for line in figures[f"table_{table}"][:-1]:
            match = re.fullmatch(r"([A-Za-z &]+) (\d.*)", line)
            if match is None:
                raise ValueError(f"Unexpected region in table {table}: {line}")
            region, numbers = match.groups()
            values = numbers.split()
            row = observation(
                2013,
                outcome,
                f"p. {14 if table == 9 else 15}, table {table}, {region}",
                nation="Wales" if region == "Wales" else "England",
                area=None if region == "Wales" else region,
            )
            if table == 9:
                row.update(
                    denominator_type="total_births",
                    rate_per_10000=_per_10000(values[2]),
                )
            else:
                row.update(count=int(values[0]))
            rows.append(row)

    return pd.DataFrame(
        rows, columns=[column.name for column in REGISTER_COLUMNS]
    ).astype(
        {
            key: "Int64"
            for key in (
                "count",
                "mother_age_low",
                "mother_age_high",
                "rate_per_10000",
                "ci_low",
                "ci_high",
            )
        }
    )
