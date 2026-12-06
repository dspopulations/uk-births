# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Check that the notes index lists every dated note and no missing files.

Standard library only, so CI can run it without the Python environment:
``python3 tests/test_notes_index.py``.
"""

import re
from pathlib import Path

ROOT = Path(__file__).parents[1]
NOTES = ROOT / "notes"
INDEX = NOTES / "README.md"

NOTE_NAME = re.compile(r"^\d{12}-.+\.md$")
"""A dated note, named YYYYMMDDHHMM-slug.md."""

INDEX_ROW = re.compile(r"^\| \[(\d{12})[a-z]?\]\((\d{12}-[^)]+\.md)\)")
"""A table row: | [202612051600](202612051600-slug.md) | ... |. A trailing
letter in the link text separates two notes written in the same minute."""


def _note_files() -> set[str]:
    return {p.name for p in NOTES.glob("*.md") if NOTE_NAME.match(p.name)}


def _index_rows() -> list[re.Match[str]]:
    lines = INDEX.read_text(encoding="utf-8").splitlines()
    return [m for m in (INDEX_ROW.match(line) for line in lines) if m is not None]


def test_every_note_is_named_by_date():
    # Files starting with __ are local drafts, which git ignores.
    misnamed = sorted(
        p.name
        for p in NOTES.glob("*.md")
        if p.name != INDEX.name
        and not p.name.startswith("__")
        and not NOTE_NAME.match(p.name)
    )
    assert not misnamed, (
        "notes/ contains files not named YYYYMMDDHHMM-slug.md: " + ", ".join(misnamed)
    )


def test_every_note_has_an_index_row():
    indexed = {m.group(2) for m in _index_rows()}
    missing = sorted(_note_files() - indexed)
    assert not missing, (
        "notes/ contains files with no row in notes/README.md: " + ", ".join(missing)
    )


def test_every_index_row_points_at_a_note_that_exists():
    present = _note_files()
    dangling = sorted(m.group(2) for m in _index_rows() if m.group(2) not in present)
    assert not dangling, (
        "notes/README.md rows point at files that do not exist: " + ", ".join(dangling)
    )


def test_index_rows_are_unique_and_self_consistent():
    rows = _index_rows()
    mismatched = [
        f"[{m.group(1)}] -> {m.group(2)}"
        for m in rows
        if not m.group(2).startswith(m.group(1))
    ]
    assert not mismatched, (
        "Index rows whose link text and target disagree: " + ", ".join(mismatched)
    )
    targets = [m.group(2) for m in rows]
    repeated = sorted({t for t in targets if targets.count(t) > 1})
    assert not repeated, "Notes indexed more than once: " + ", ".join(repeated)


if __name__ == "__main__":
    failures = 0
    for name, case in sorted(globals().items()):
        if name.startswith("test_") and callable(case):
            try:
                case()
            except AssertionError as error:
                failures += 1
                print(f"FAIL {name}: {error}")
    raise SystemExit(1 if failures else 0)
