# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Run records must name their inputs, notice changes and apply one sampler rule."""

import re

import pytest

from dspopulations_uk_births import paths, runs
from dspopulations_uk_births.runs import diagnostics_pass

CHECKS = dict(
    unassessable=[], n_divergences=0, max_rhat=1.001, min_ess=1000, min_bfmi=0.9
)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("n_divergences", None),
        ("n_divergences", 1),
        ("n_divergences", False),
        ("n_divergences", 0.0),
        ("max_rhat", -12),
        ("max_rhat", 0),
        ("max_rhat", True),
        ("max_rhat", 1.0101),
        ("max_rhat", float("nan")),
        ("min_ess", 399.9),
        ("min_ess", float("inf")),
        ("min_ess", None),
        ("min_bfmi", True),
        ("min_bfmi", 0.29),
        ("unassessable", ["slope"]),
    ],
)
def test_reject_incomplete_or_failed_sampler_checks(field, value):
    assert diagnostics_pass(CHECKS)
    assert diagnostics_pass(dict(CHECKS, unassessable=()))
    assert not diagnostics_pass(CHECKS | {field: value})
    without = {name: value for name, value in CHECKS.items() if name != field}
    assert not diagnostics_pass(without)


def test_create_run_under_the_selected_output_root(tmp_path, monkeypatch):
    monkeypatch.setenv(paths.OUTPUT_ROOT_VARIABLE, str(tmp_path))
    first, second = runs.create_run("UKB02"), runs.create_run("UKB02")
    assert first.parent == tmp_path / "UKB02"
    assert first.is_dir()
    assert re.fullmatch(r"\d{8}T\d{12}Z", first.name)
    assert first.name < second.name


def test_label_files_by_repository_path_or_in_full(tmp_path, monkeypatch):
    outside = tmp_path / "counts.csv"
    outside.write_text("1\n")
    inside = paths.REPO_ROOT / "uv.lock"
    monkeypatch.chdir(paths.REPO_ROOT)
    hashes = runs.file_hashes([inside, "pyproject.toml", outside])
    assert list(hashes) == ["uv.lock", "pyproject.toml", outside.resolve().as_posix()]
    runs.verify_hashes(hashes)


def test_verify_names_a_changed_or_missing_input(tmp_path):
    (tmp_path / "fit").mkdir()
    file = tmp_path / "fit/observations.csv"
    file.write_text("year,count\n2018,3\n")
    hashes = runs.file_hashes([file], base=tmp_path)
    assert list(hashes) == ["fit/observations.csv"]
    runs.verify_hashes(hashes, base=tmp_path)
    file.write_text("year,count\n2018,4\n")
    with pytest.raises(ValueError, match="Input has changed.*observations.csv"):
        runs.verify_hashes(hashes, base=tmp_path)
    file.unlink()
    with pytest.raises(ValueError, match="Recorded input is missing.*observations.csv"):
        runs.verify_hashes(hashes, base=tmp_path)


def test_project_code_lists_loaded_repository_modules_only():
    import check_trend_thresholds

    code = runs.project_code()
    names = {runs.file_label(path) for path in code}
    assert "src/dspopulations_uk_births/runs.py" in names
    # A script reached only through another script's imports.
    assert check_trend_thresholds.likelihood_for_nation is not None
    assert "scripts/check_joint_register_age.py" in names
    assert not [name for name in names if not name.startswith(("src/", "scripts/"))]
