# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Parsers that turn each source's raw files into the tidy tables.

Add one module per source, named after its identifier in ``data/sources/``,
such as ``ncardrs.py``. Each module reads files from ``data/raw/<source>/`` and
returns frames with the columns in :mod:`dspopulations_uk_births.schema`. It
records in the ``location`` column where each figure was read.
"""


def excel_column_name(number: int) -> str:
    """Return the Excel column label for a one-based column number."""
    name = ""
    while number:
        number, remainder = divmod(number - 1, 26)
        name = chr(ord("A") + remainder) + name
    return name
