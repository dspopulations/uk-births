# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Checks on repository and output locations."""

from __future__ import annotations

from pathlib import Path

import pytest

from dspopulations_uk_births.paths import (
    DATA_DIR,
    OUTPUT_ROOT_VARIABLE,
    REPO_ROOT,
    resolve_output_root,
)


def test_repo_root_holds_the_project_files():
    assert (REPO_ROOT / "pyproject.toml").is_file()
    assert DATA_DIR == REPO_ROOT / "data"


def test_output_root_prefers_argument_then_environment(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
):
    monkeypatch.delenv(OUTPUT_ROOT_VARIABLE, raising=False)
    assert resolve_output_root() == Path("output")

    monkeypatch.setenv(OUTPUT_ROOT_VARIABLE, "")
    assert resolve_output_root() == Path("output")

    monkeypatch.setenv(OUTPUT_ROOT_VARIABLE, str(tmp_path))
    assert resolve_output_root() == tmp_path
    assert resolve_output_root("elsewhere") == Path("elsewhere")
