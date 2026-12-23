# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Welsh CARIS live birth counts by the period printed in each release."""

import hashlib
import json
import os
import re
import struct
from importlib import import_module
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import pandas as pd
from pypdf import PdfReader
from python_calamine import CalamineWorkbook

from dspopulations_uk_births.schema import REGISTER_COLUMNS
from dspopulations_uk_births.sources import excel_column_name

# The release identifier follows the publication year, including for the early
# reviews whose title and original filename do not give the same year.
PUBLICATIONS = {
    2000: ("2000", 1999, "caris-karyotyped"),
    2006: ("2006", 2005, "caris-trisomy21"),
    2008: ("2008", 2007, "caris-trisomy21"),
    2010: ("2010", 2009, "caris-trisomy21"),
    2011: ("2011", 2010, "caris-trisomy21"),
    2012: ("2012", 2011, "caris-trisomy21"),
    2013: ("2013", 2006, "caris-trisomy21"),
    2021: ("2021", 2020, "caris-q90"),
    2022: ("2022-11", 2021, "caris-q90"),
    2023: ("2023-11-13", 2022, "caris-q90"),
    2024: ("2024-11-11", 2023, "caris-q90"),
    2025: ("2025-11-10", 2024, "caris-q90"),
}

SHA256 = {
    "tables-2024-web-copy.xlsx": "c3c8960ffcfc061b3ea5345735065b1d5c98c07954fc26447552b8bc161bfd81",
    "tables-2021-first.xlsx": "db44093fdfa256ba39d64ab8493be4ce720f1c235107d59bc5ce9a1c0b3a3634",
    "annual-meeting-2018.pptx": "b3a07efc2a6707b0b75d79f88a4d19edaefde5f7f598a75455bf13c91f4f98bb",
    "screening-2022.pdf": "8f332e1c7cf5b48319c0e3ae9cc3c64e87d61fcf37c307a2a8413157aacd6db5",
    "review-2000-down-syndrome.pdf": "94ae85060817e2c3c789db1deccbe07328115c65bd032a6828570b28c0204019",
    "tables-2006.xls": "b42381ff0c450658577491d4645b7d95d8c0196fa6635a80197531862fec21e6",
    "review-2008.pdf": "6bd5e781d9f63b0c0876db8e26a84a4fe52fa42e5b4fc1f4cc189661d8cb50d1",
    "review-2010.pdf": "f1227fad45792a42eeffb8202e359b2309031abd0118ff5e7d4a9a147bb43113",
    "review-2011.pdf": "27e316f13232eb4a32f420aca803ddf931c9cc3a13dd772b435c9689d401bba1",
    "review-2012.pdf": "c6c6fe0a7bd9097c0803cc2505ada7c8d9f26b68a3894c1a9ba239a6ec8d987d",
    "review-2013.pdf": "618569a6d5ec4396da43af5df0e4d34000fa29d039d3742444801d5acdf96834",
    "tables-2020-cy.xlsx": "bec38c2f734f2714c9f364a892989568239123022a133e4ff0f1b61807dc867c",
    "tables-2021.xlsx": "ff645e0de438df817e9d8f44fc1c86c45d2039abb68124e114d48e8f312a6c62",
    "tables-2022-cy.xlsx": "77609e491d5383a0ac056c74ae83109a4dfd97bfa5a127c3a73c1ef70aa7ddde",
    "tables-2023.xlsx": "ea810c0788c7694c704de6da44ece445bb4cde1dd22238e510ea4d3859c78e28",
    "tables-2024.xlsx": "8e1a1aed712051c259e539898e2e53d306413449e0c51c3d799026e80bb318b7",
}

# PDF page (counting the cover), text identifying the count, printed location.
PDF_ROWS = {
    2000: (
        1,
        r"stillborn\s+liveborn\s+1 case\s+(\d+) cases",
        "p. 20, figure 16, liveborn",
    ),
    2008: (
        33,
        r"Trisomy 21 \(Down syndrome\)\s+\d+\s+[\d.]+\s+(\d+)",
        "p. 33, appendix B, Trisomy 21, number of live born cases",
    ),
    2010: (
        19,
        r"Trisomy 21\s+\d+\s+[\d.]+\s+(\d+)",
        "p. 19, appendix A, Trisomy 21, number of liveborn cases",
    ),
    2011: (
        6,
        r"Trisomy 21\s+\(Down syndrome\)\s+\d+\s+[\d.]+\s+(\d+)",
        "p. 4, table 1, Trisomy 21, number of liveborn cases",
    ),
    2012: (
        6,
        r"Trisomy 21 \(Down\s+[\d,]+\s+[\d.]+\s+(\d+)",
        "p. 4, table 1, Trisomy 21, number of liveborn cases",
    ),
    2013: (
        2,
        r"\d+\s+(\d+) \(\d+%\)\s+[\d.]+\s+Down syndrome",
        "p. 2, survival to age five, Down syndrome, liveborn cases",
    ),
}

# Each entry identifies a national table, its row label and the column for a
# count of live births. In the 2006 table the period is above the year columns.
SHEETS = {
    2006: ("tables-2006.xls", "Table 1", "trisomy 21- Down syndrome", "live-born"),
    2021: (
        "tables-2020-cy.xlsx",
        "Cases by year",
        "Trisomedd 21 - Syndrom Down",
        "Nifer yr achosion a anwyd yn fyw 1998-2020",
    ),
    2022: (
        "tables-2021-first.xlsx",
        "Cases by year",
        "Trisomy 21- Down syndrome",
        "No. cases liveborn 1998-2021",
    ),
    2023: (
        "tables-2022-cy.xlsx",
        "Tabl_4",
        "Syndrom Down / trisomedd 21",
        "Nifer yr achosion a anwyd yn fyw 1998-2022",
    ),
    2024: (
        "tables-2023.xlsx",
        "Table_4",
        "Down syndrome/trisomy 21",
        "No. cases liveborn 1998-2023",
    ),
    2025: (
        "tables-2024.xlsx",
        "Table_4",
        "Down syndrome/trisomy 21",
        "No. cases liveborn 1998-2024",
    ),
}


def _check_file(path: Path) -> None:
    if hashlib.sha256(path.read_bytes()).hexdigest() != SHA256[path.name]:
        raise ValueError(f"CARIS checksum mismatch for {path.name}")


def _capture(text: str, pattern: str) -> str:
    matches = re.findall(pattern, text)
    if len(matches) != 1:
        raise ValueError(f"Expected one CARIS count matching {pattern!r}")
    return matches[0]


def _pdf_figure(raw: Path, year: int) -> dict[str, str]:
    name = "review-2000-down-syndrome.pdf" if year == 2000 else f"review-{year}.pdf"
    path = raw / name
    _check_file(path)
    pdf = PdfReader(path)
    page, pattern, location = PDF_ROWS[year]
    count = _capture(
        pdf.pages[page - 1].extract_text(extraction_mode="layout"), pattern
    )
    figure = {"count": count, "location": location}
    if year == 2012:
        narrative = pdf.pages[11].extract_text(extraction_mode="layout")
        other = _capture(narrative, r"CARIS has reports of (\d+) live born babies")
        figure["note"] = f"The same review gives {other} in its survival text on p. 10."
    return figure


def _workbook_figure(
    raw: Path, year: int, *, filename: str | None = None
) -> dict[str, str]:
    name, sheet_name, subgroup, heading = SHEETS[year]
    path = raw / (filename or name)
    _check_file(path)
    sheet = CalamineWorkbook.from_path(str(path)).get_sheet_by_name(sheet_name)
    rows = sheet.to_python(skip_empty_area=False)
    (col,) = [i for row in rows for i, value in enumerate(row) if value == heading]
    (row_number,) = [i for i, row in enumerate(rows) if subgroup in row]
    value = str(rows[row_number][col])
    if not re.fullmatch(r"[0-9]+(?:\.0)?", value):
        raise ValueError(
            f"Expected a whole live birth count in {name}, found {value!r}"
        )
    cell = f"{excel_column_name(col + 1)}{row_number + 1}"
    return {
        "count": value.split(".")[0],
        "location": f"{sheet_name}!{cell}, {subgroup}, {heading}",
    }


def _meeting_2018(raw: Path) -> list[dict[str, str]]:
    """Read printed text in the two vector tables embedded in the slides."""
    path = raw / "annual-meeting-2018.pptx"
    _check_file(path)
    figures = []
    with ZipFile(path) as slides:
        for slide, image, end in ((8, 7, 2012), (15, 14, 2016)):
            data = slides.read(f"ppt/media/image{image}.emf")
            labels = []
            offset = 0
            while offset < len(data):
                kind, size = struct.unpack_from("<II", data, offset)
                if size < 8 or offset + size > len(data):
                    raise ValueError(f"Invalid metafile record on CARIS slide {slide}")
                if kind == 84:  # EMR_EXTTEXTOUTW, the printed UTF-16 text.
                    length, start = struct.unpack_from("<II", data, offset + 44)
                    start += offset
                    labels.append(data[start : start + 2 * length].decode("utf-16-le"))
                offset += size
            count = _capture(" ".join(labels), r"Down syndrome [\d,]+ (\d+) ")
            figures.append(
                _observation(
                    "2018-meeting",
                    "2018-11",
                    1998,
                    end,
                    "caris-trisomy21",
                    "unconfirmed",
                    {
                        "count": count,
                        "location": f"Annual meeting, slide {slide}, Down syndrome, liveborn cases",
                    },
                )
            )
    return figures


def _screening_2022(raw: Path) -> list[dict[str, str]]:
    """Read the year and live birth rows of the image on slide 14."""
    from PIL import Image, ImageOps

    path = raw / "screening-2022.pdf"
    _check_file(path)
    image_data = PdfReader(path).pages[13].images["/Image158"].data
    if image_data is None:
        raise ValueError("Could not read the live birth table image on CARIS slide 14")
    table = Image.open(BytesIO(image_data))
    if table.size != (582, 120):
        raise ValueError("Expected the live birth table on CARIS slide 14")
    # Tesseract is only needed to refresh this extract. Restrict OCR to the
    # six numeric columns. The other image on the slide is the publisher's logo.
    tesserocr = import_module("tesserocr")
    lines = []
    with tesserocr.PyTessBaseAPI(
        path=os.environ["TESSDATA_PREFIX"], psm=tesserocr.PSM.SINGLE_LINE
    ) as ocr:
        ocr.SetVariable("tessedit_char_whitelist", "0123456789 ")
        for top, bottom in ((4, 24), (24, 43), (54, 71)):
            line = table.convert("RGB").getchannel("R").crop((100, top, 560, bottom))
            line = line.resize(
                (line.width * 5, line.height * 5), Image.Resampling.LANCZOS
            )
            ocr.SetImage(ImageOps.expand(line, 20, fill=255))
            lines.append(ocr.GetUTF8Text().split())
    years, counts, totals = lines
    if years != [str(y) for y in range(2015, 2021)] or len(counts) != len(years):
        raise ValueError("Expected the six annual live birth columns on slide 14")
    return [
        _observation(
            "2022-screening",
            "2022-11-15",
            int(year),
            int(year),
            "caris-screening-table",
            "unconfirmed",
            {
                "count": count,
                "denominator": total,
                "denominator_type": "live_births",
                "location": f"Annual meeting, NIPT evaluation, slide 14, live births with Down's syndrome and total live births, {year}",
            },
        )
        for year, count, total in zip(years, counts, totals, strict=True)
    ]


def _observation(
    release: str,
    published: str,
    start: int,
    end: int,
    definition: str,
    vintage: str,
    figure: dict[str, str],
) -> dict[str, str]:
    return {
        "source": "caris",
        "release": f"caris-{release}",
        "published": published,
        "vintage": vintage,
        "nation": "Wales",
        "period_start": f"{start}-01-01",
        "period_end": f"{end}-12-31",
        "dated_by": "pregnancy_end",
        "outcome": "live_birth",
        "definition": definition,
        "figure_type": "reported",
        **figure,
    }


def _annual_review(raw: Path, year: int) -> dict[str, str]:
    published, end, definition = PUBLICATIONS[year]
    figure = _pdf_figure(raw, year) if year in PDF_ROWS else _workbook_figure(raw, year)
    vintage = "unconfirmed" if year == 2013 else "first_published"
    return _observation(str(year), published, 1998, end, definition, vintage, figure)


def extract_local_files(raw: Path) -> list[dict[str, str]]:
    """Read the local originals. The recent OGL workbooks ship with the data."""
    rows = [_annual_review(raw, year) for year in PUBLICATIONS if year < 2023]
    rows.append(
        _observation(
            "2022-updated",
            "2022-11",
            1998,
            2021,
            "caris-q90",
            "restated",
            _workbook_figure(raw, 2022, filename="tables-2021.xlsx"),
        )
    )
    return rows + _meeting_2018(raw) + _screening_2022(raw)


def register_observations(data_dir: Path) -> pd.DataFrame:
    rows = json.loads(
        (data_dir / "extracted" / "caris.json").read_text(encoding="utf-8")
    )
    rows.extend(
        _annual_review(data_dir / "raw" / "caris", year)
        for year in PUBLICATIONS
        if year >= 2023
    )
    rows.append(
        _observation(
            "2025-web-copy",
            "2025-11-10",
            1998,
            2024,
            "caris-q90",
            "restated",
            _workbook_figure(
                data_dir / "raw" / "caris", 2025, filename="tables-2024-web-copy.xlsx"
            ),
        )
    )
    return pd.DataFrame(
        rows, columns=[c.name for c in REGISTER_COLUMNS], dtype="string"
    ).sort_values(["published", "release", "period_end"], ignore_index=True)
