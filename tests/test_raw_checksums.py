# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Check each committed raw file against the checksum in its source record."""

import hashlib
import shutil
import subprocess

import pytest

from dspopulations_uk_births.paths import RAW_DIR, REPO_ROOT, SOURCES_DIR


def _tracked_raw_files() -> list[str]:
    git = shutil.which("git")
    if git is None:
        return []
    listed = subprocess.run(
        [git, "ls-files", "-z", "--", "data/raw"],
        cwd=REPO_ROOT,
        capture_output=True,
        check=False,
    )
    if listed.returncode != 0:
        return []
    names = listed.stdout.decode("utf-8").split("\0")
    return sorted(name for name in names if name and not name.endswith("README.md"))


TRACKED = _tracked_raw_files()
RECORDS = {
    path.name: path.read_text(encoding="utf-8")
    for path in SOURCES_DIR.glob("*.md")
    if path.name != "README.md"
}


def test_raw_files_are_listed():
    if not TRACKED:
        pytest.skip("git is needed to list the committed raw files")
    assert all(name.startswith("data/raw/") for name in TRACKED)


@pytest.mark.parametrize("name", TRACKED)
def test_committed_raw_file_matches_its_source_record(name):
    path = REPO_ROOT / name
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    records = [record for record, text in RECORDS.items() if digest in text]
    assert records, f"No source record gives the SHA-256 of {name}"
    assert any(path.name in RECORDS[record] for record in records), (
        f"{', '.join(records)} gives the checksum of {name} but not its file name"
    )
    assert path.is_relative_to(RAW_DIR)
