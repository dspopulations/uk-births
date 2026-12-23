# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Write text, tables and JSON atomically with ordinary file permissions.

A reader never sees a half-written file, and a failed write leaves the previous
file intact. ``dse_research_utils.storage.files.atomic_write`` creates its
temporary file for the owner only. ``mode="default"`` gives the finished file the
permissions of any other new file, which report tooling and other readers need.
Text is UTF-8 with ``\\n`` line endings on every platform, so checksums agree.
"""

import json
from collections.abc import Callable
from pathlib import Path

import pandas as pd
from dse_research_utils.storage.files import atomic_write


def write_atomically(path: Path | str, writer: Callable[[Path], object]) -> Path:
    """Replace ``path`` with whatever ``writer`` puts at the temporary path."""
    atomic_write(path, writer, mode="default")
    return Path(path)


def write_text_atomically(path: Path | str, text: str) -> Path:
    """Replace ``path`` with ``text``."""
    return write_atomically(
        path,
        lambda temporary: temporary.write_text(text, encoding="utf-8", newline="\n"),
    )


def save_table(
    frame: pd.DataFrame, path: Path | str, *, float_format: str | None = None
) -> Path:
    """Replace ``path`` with ``frame`` as CSV, without its index."""
    return write_atomically(
        path,
        lambda temporary: frame.to_csv(
            temporary, index=False, float_format=float_format, lineterminator="\n"
        ),
    )


def save_json(value: object, path: Path | str, *, sort_keys: bool = False) -> Path:
    """Replace ``path`` with indented JSON. NaN and infinity raise ``ValueError``."""
    text = json.dumps(
        value, indent=2, ensure_ascii=False, allow_nan=False, sort_keys=sort_keys
    )
    return write_text_atomically(path, text + "\n")
