# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Check each committed raw file against the checksum in its source record."""

import shutil
import subprocess

import pytest
from dse_research_utils.metadata.provenance import sha256_file

from dspopulations_uk_births.paths import RAW_DIR, REPO_ROOT
from dspopulations_uk_births.sources import check_raw_file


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


def test_git_lists_the_committed_raw_files():
    if shutil.which("git") is None or not (REPO_ROOT / ".git").exists():
        pytest.skip("Only a git checkout lists its committed raw files")
    assert TRACKED


@pytest.mark.parametrize("name", TRACKED)
def test_committed_raw_file_matches_its_source_record(name):
    path = REPO_ROOT / name
    source = path.relative_to(RAW_DIR).parts[0]
    assert check_raw_file(path, source) == path


def test_a_file_swapped_with_another_release_is_refused(tmp_path):
    """Both files are genuine, so only the name beside each checksum tells them apart."""
    swapped = tmp_path / "2023-02-14.xlsx"
    shutil.copy(RAW_DIR / "sliccd" / "2023-08-01.xlsx", swapped)
    with pytest.raises(ValueError, match="2023-02-14.xlsx does not match a checksum"):
        check_raw_file(swapped, "sliccd")


def test_a_name_that_appears_only_in_a_web_address_is_refused(tmp_path):
    path = tmp_path / "2019.pdf"
    path.write_bytes(b"tables")
    digest = sha256_file(path)
    record = tmp_path / "agency.md"
    record.write_text(
        f"| [2018.pdf](https://example.org/Dec%202019.pdf) | `{digest}` |"
    )
    with pytest.raises(ValueError, match="2019.pdf does not match a checksum"):
        check_raw_file(path, "agency", tmp_path)
    record.write_text(f"| [2019.pdf](https://example.org/a.pdf) | `{digest}` |")
    assert check_raw_file(path, "agency", tmp_path) == path
