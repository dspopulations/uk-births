# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Check that written files are complete, readable by others and the same everywhere."""

import json
import os
import stat

import pandas as pd
import pytest

from dspopulations_uk_births.file_io import (
    save_json,
    save_table,
    write_atomically,
    write_text_atomically,
)


def test_text_is_utf8_with_unix_line_endings(tmp_path):
    path = write_text_atomically(tmp_path / "new" / "note.txt", "Cymru – ≥ 45\n")
    assert path.read_bytes() == "Cymru – ≥ 45\n".encode()


@pytest.mark.skipif(os.name == "nt", reason="Windows has no POSIX permission bits")
def test_files_get_ordinary_permissions(tmp_path):
    plain = tmp_path / "plain.txt"
    plain.write_text("x", encoding="utf-8")
    written = write_text_atomically(tmp_path / "written.txt", "x")
    assert stat.S_IMODE(written.stat().st_mode) == stat.S_IMODE(plain.stat().st_mode)


def test_a_failed_write_keeps_the_previous_file(tmp_path):
    path = write_text_atomically(tmp_path / "table.csv", "before")

    def fail(temporary):
        temporary.write_text("half", encoding="utf-8")
        raise RuntimeError("stopped")

    with pytest.raises(RuntimeError, match="stopped"):
        write_atomically(path, fail)
    assert path.read_text(encoding="utf-8") == "before"
    assert list(tmp_path.iterdir()) == [path]


def test_tables_drop_the_index_and_can_fix_decimals(tmp_path):
    frame = pd.DataFrame({"year": [2023], "ratio": [1 / 3]}, index=[7])
    path = save_table(frame, tmp_path / "table.csv", float_format="%.4f")
    assert path.read_bytes() == b"year,ratio\n2023,0.3333\n"


def test_json_refuses_nan(tmp_path):
    path = save_json({"b": 1, "a": "≥ 45"}, tmp_path / "manifest.json")
    assert json.loads(path.read_text(encoding="utf-8")) == {"b": 1, "a": "≥ 45"}
    with pytest.raises(ValueError, match="not JSON compliant"):
        save_json({"a": float("nan")}, path)
    assert json.loads(path.read_text(encoding="utf-8"))["b"] == 1
