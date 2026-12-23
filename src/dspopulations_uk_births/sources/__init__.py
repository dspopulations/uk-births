# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Parsers that turn each source's raw files into the tidy tables.

Name a module after the source's identifier in ``data/sources/``, such as
``ncardrs.py``. ``cardriss.py`` also reads SLiCCD, which has the same publisher.
``ndscr.py`` reads the 2009 article and ``ndscr_2013.py`` the 2013 report. Each
module checks its files in ``data/raw/<source>/`` with :func:`check_raw_file`
and returns frames with the columns in :mod:`dspopulations_uk_births.schema`.
It records in the ``location`` column where each figure was read.
"""

import re
from pathlib import Path

from dse_research_utils.metadata.provenance import sha256_file
from python_calamine import CalamineWorkbook

from dspopulations_uk_births.paths import SOURCES_DIR


def check_raw_file(path: Path, source: str, sources: Path = SOURCES_DIR) -> Path:
    """Return the path, or stop unless its source record gives its name and SHA-256.

    Release and vintage labels come from file names, so a replaced or misnamed
    file would otherwise be read under the wrong label.
    """
    record = (sources / f"{source}.md").read_text(encoding="utf-8")
    digest = sha256_file(path)
    # Records give a name as link text or as code. A web address does not count.
    name = re.compile(rf"[\[`/]{re.escape(path.name)}[\]`]")
    if not any(name.search(line) and digest in line for line in record.splitlines()):
        raise ValueError(
            f"{path.name} does not match a checksum in the {source} source record"
        )
    return path


def read_sheet(book: CalamineWorkbook, name: str) -> list[list]:
    """Return a worksheet with its empty first rows and columns, so positions match cells."""
    return book.get_sheet_by_name(name).to_python(skip_empty_area=False)


def whole_number(value: object, where: str) -> int:
    """Return a non-negative whole number, or stop and say where it was read.

    Some workbooks hold counts as text, so a string of digits is accepted.
    """
    if isinstance(value, str) and value.isdecimal():
        return int(value)
    if isinstance(value, (int, float)) and value >= 0 and value == int(value):
        return int(value)
    raise ValueError(f"Expected a whole number in {where}, found {value!r}")


def excel_column_name(number: int) -> str:
    """Return the Excel column label for a one-based column number."""
    name = ""
    while number:
        number, remainder = divmod(number - 1, 26)
        name = chr(ord("A") + remainder) + name
    return name
