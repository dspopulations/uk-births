# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Repository and output locations."""

from __future__ import annotations

import os
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
"""The repository root, for an editable install from a checkout."""

DATA_DIR = REPO_ROOT / "data"
"""Tidy tables built from the raw files."""

RAW_DIR = DATA_DIR / "raw"
"""Published files, unchanged, one directory per source."""

SOURCES_DIR = DATA_DIR / "sources"
"""One record per source."""

OUTPUT_ROOT_VARIABLE = "DSPOP_UK_BIRTHS_OUTPUT_ROOT"


def resolve_output_root(root: Path | str | None = None) -> Path:
    """Use an explicit root, then ``DSPOP_UK_BIRTHS_OUTPUT_ROOT``, then ``output/``.

    An unset or empty environment variable keeps the default. ``~`` is
    expanded, and relative paths stay relative to the working directory. The
    environment is read at call time and no directory is created.
    """
    if root is None:
        root = os.environ.get(OUTPUT_ROOT_VARIABLE) or "output"
    return Path(root).expanduser()
