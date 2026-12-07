# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Recorded live births in published Northern Ireland clinical and register studies."""

import hashlib
import json
import re
from pathlib import Path

import pandas as pd
from pypdf import PdfReader

from dspopulations_uk_births.schema import REGISTER_COLUMNS

SHA256 = {
    "little-1989": "f56974b55c3daf91dc482ce551e93c18f19f2d17b09f5bdf4af54f3ff0250d24",
    "tubman-1991": "cbaa9140fa889a68a4bfd6b86e986df7dbe61cdddbbeb0ac95f2745613736113",
    "dean-2000": "be9b11a7be74b627670480ec9b5552df773e3927b6395009be19269f408e4605",
    "devlin-2004-05": "666b26a1dfcf2c69f9711ebf7b6041338c5ca75fc20888980a51315afd4e48fc",
}
DATES = {
    "little-1989": "1989-04",
    "tubman-1991": "1991-06-15",
    "dean-2000": "2000-12",
    "devlin-2004-05": "2004-05",
}


def _pdf(raw: Path, release: str) -> PdfReader:
    path = raw / f"{release}.pdf"
    if hashlib.sha256(path.read_bytes()).hexdigest() != SHA256[release]:
        raise ValueError(f"Checksum mismatch for {path.name}")
    return PdfReader(path)


def _number(text: str, pattern: str) -> str:
    (value,) = re.findall(pattern, text)
    return value.replace(",", "").replace(" ", "")


def _row(
    release: str,
    definition: str,
    start: str,
    end: str,
    count: str,
    location: str,
    **fields: str,
) -> dict[str, str]:
    return {
        "source": "ni-studies",
        "release": release,
        "published": DATES[release],
        "vintage": "unconfirmed" if release == "dean-2000" else "first_published",
        "nation": "Northern Ireland",
        "period_start": start,
        "period_end": end,
        "dated_by": "pregnancy_end",
        "outcome": "live_birth",
        "definition": definition,
        "figure_type": "reported",
        "count": count,
        "location": location,
        **fields,
    }


def _district(
    start: int, end: int, count: str, location: str, **fields: str
) -> dict[str, str]:
    return _row(
        "dean-2000",
        "dean-district",
        f"{start}-01-01",
        f"{end}-12-31",
        count,
        location,
        area="Newry and Mourne District",
        **fields,
    )


def _dean(pdf: PdfReader) -> list[dict[str, str]]:
    results = pdf.pages[4].extract_text(extraction_mode="layout")
    table4 = pdf.pages[5].extract_text(extraction_mode="layout")
    table6 = pdf.pages[7].extract_text(extraction_mode="layout")
    rows = [
        _row(
            "dean-2000",
            "dean-ni",
            "1974-01-01",
            "1997-12-31",
            _number(table6, r"†Includes (\d+) live births and"),
            "p. 800, table 6, Northern Ireland, footnote to the 1974-97 column",
        ),
        _district(
            1961,
            1970,
            _number(results, r"Among\s+these\s+births\s+were\s+(\d+)\s+babies"),
            "p. 797, results for Newry and Mourne District, 1961-70",
        ),
        _district(
            1971,
            1980,
            _number(results, r"were (\d+) births with Down’s syndrome among"),
            "p. 797, results for Newry and Mourne District, 1971-80",
        ),
    ]
    district = table4.split("Newry and Mourne District:†")[1].split("*Maternal age")[0]
    # The PDF text layer drops the lower stroke of the printed ≥ sign at age 45.
    bands = {
        "<20": ("", "19"),
        "20–24": ("20", "24"),
        "25–29": ("25", "29"),
        "30–34": ("30", "34"),
        "35–39": ("35", "39"),
        "40–44": ("40", "44"),
        ">45": ("45", ""),
    }
    for band, (low, high) in bands.items():
        (line4,) = re.findall(
            r"^\s*(" + re.escape(band) + r"\s+[^\n]+)$", district, re.MULTILINE
        )
        _, _, _, count1, _, _, count2, _ = line4.split()
        (line6,) = re.findall(
            r"^\s*(" + re.escape(band) + r"\s+[^\n]+)$", table6, re.MULTILINE
        )
        # The first parenthesised count belongs to County Louth, the second to Newry and Mourne.
        combined = re.findall(r"\((\d+)\)", line6)[1]
        if int(combined) != int(count1) + int(count2):
            raise ValueError(f"Newry and Mourne counts disagree for age band {band}")
        for start, end, count, location in [
            (1961, 1970, count1, "p. 798, table 4"),
            (1971, 1980, count2, "p. 798, table 4"),
            (1961, 1980, combined, "p. 800, table 6"),
        ]:
            label = "45 and over" if low == "45" else band
            rows.append(
                _district(
                    start,
                    end,
                    count,
                    f"{location}, Newry and Mourne, maternal age {label}, {start}-{end}",
                    mother_age_low=low,
                    mother_age_high=high,
                )
            )
    return rows


def _little(pdf: PdfReader) -> list[dict[str, str]]:
    table = pdf.pages[13].extract_text(extraction_mode="layout")
    # The four columns alternate Northern Ireland and Atlanta for each group.
    (cases,) = re.findall(r"Down syndrome[ ]+([0-9. ]+)\n", table)
    (births,) = re.findall(r"Total livebirths[ ]+([0-9, ]+)\n", table)
    rows = []
    for group, column in (("singleton", 0), ("twin", 2)):
        rows.append(
            _row(
                "little-1989",
                f"little-{group}",
                "1974-01-01",
                "1979-12-31",
                cases.split()[2 * column],
                f"p. 14, table 8, Down syndrome, Northern Ireland, {group} births",
                denominator=births.split()[column].replace(",", ""),
                denominator_type="live_births",
                note=f"Babies born alive from {group} pregnancies only.",
            )
        )
    return rows


def extract_local_files(raw: Path) -> list[dict[str, str]]:
    tubman = _pdf(raw, "tubman-1991").pages[1].extract_text(extraction_mode="layout")
    devlin = _pdf(raw, "devlin-2004-05").pages[6].extract_text(extraction_mode="layout")
    return [
        *_little(_pdf(raw, "little-1989")),
        _row(
            "tubman-1991",
            "tubman-newborn",
            "1987-11",
            "1989-11",
            _number(tubman, r"two year study period a total of\s*(\d+) babies"),
            "pp. 1425-1426, patients and methods and opening paragraph of results",
            denominator=_number(tubman, r"There were (\d+ \d{3})\b"),
            denominator_type="live_births",
            note="Two years. The boundary days were not published.",
        ),
        *_dean(_pdf(raw, "dean-2000")),
        _row(
            "devlin-2004-05",
            "devlin-neonatal",
            "1997-01-01",
            "2001-12-31",
            _number(devlin, r"5-yearperiod having identified (\d+)"),
            "p. 10, discussion, births identified in the neonatal period",
            dated_by="diagnosis",
            denominator=_number(devlin, r"of ([\d,]+) live births"),
            denominator_type="live_births",
            note="Neonatal diagnoses dated by receipt of the sample.",
        ),
    ]


def register_observations(data_dir: Path) -> pd.DataFrame:
    rows = json.loads(
        (data_dir / "extracted" / "ni-studies.json").read_text(encoding="utf-8")
    )
    return pd.DataFrame(
        rows, columns=[column.name for column in REGISTER_COLUMNS], dtype="string"
    )
