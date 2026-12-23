# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Read the annual counts in Morris and Alberman (BMJ, 2009), table 1."""

import json
from pathlib import Path
from xml.etree import ElementTree

import pandas as pd

from dspopulations_uk_births.schema import REGISTER_COLUMNS
from dspopulations_uk_births.sources import check_raw_file, ndscr_2013


def parse_bmj_2009(path: Path) -> pd.DataFrame:
    """Return all diagnoses and both live birth columns by year of diagnosis."""
    table = ElementTree.parse(check_raw_file(path, "ndscr")).find(
        ".//table-wrap[@id='tbl1']/table"
    )
    if table is None:
        raise ValueError(f"Table 1 missing from {path}")

    rows = []
    for row in table.findall("tbody/tr"):
        cells = [cell.text or "" for cell in row.findall("td")]
        period = cells[0]
        if period == "Total":
            continue
        first, last = period.split("-")
        end_year = int(first) + 1
        if not str(end_year).endswith(last) or not last.isdigit():
            raise ValueError(f"Unexpected financial year in table 1: {period}")

        for column, outcome, figure_type, heading in (
            (1, "total", "reported", "Diagnoses / All"),
            (3, "live_birth", "reported", "Live births / Reported"),
            (4, "live_birth", "estimated", "Live births / Estimated"),
        ):
            rows.append(
                {
                    "source": "ndscr",
                    "release": "ndscr-bmj-2009",
                    "published": "2009-10-27",
                    "vintage": "first_published",
                    "nation": "England and Wales",
                    "period_start": f"{first}-04-01",
                    "period_end": f"{end_year}-03-31",
                    "dated_by": "diagnosis",
                    "definition": "ndscr-bmj-2009",
                    "outcome": outcome,
                    "figure_type": figure_type,
                    "count": int(cells[column]),
                    "location": f"Table 1, {period}, {heading}",
                }
            )
    if len(rows) != 19 * 3:
        raise ValueError("Expected 19 financial years in table 1")
    return pd.DataFrame(rows, columns=[column.name for column in REGISTER_COLUMNS])


def register_observations(data_dir: Path) -> pd.DataFrame:
    """Return the 2009 article's counts, then those of the 2013 report."""
    article = parse_bmj_2009(data_dir / "raw" / "ndscr" / "PMC2767483.xml")
    figures = json.loads(
        (data_dir / "extracted" / "ndscr-2013.json").read_text(encoding="utf-8")
    )
    report = ndscr_2013.register_observations(figures)
    return pd.concat(
        [article.astype("string"), report.astype("string")], ignore_index=True
    )
