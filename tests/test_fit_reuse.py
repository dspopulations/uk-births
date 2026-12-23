# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""A saved UKB02 fit may be reused only while its code, data and sampler checks stand."""

import fit_shared_ratio_trend as shared
import pandas as pd
import pytest
from dse_research_utils.metadata.provenance import sha256_file
from dse_research_utils.statistics.sampling_quality import SamplingQuality

from dspopulations_uk_births.file_io import save_json
from dspopulations_uk_births.models import ukb02
from dspopulations_uk_births.models.fitting import diagnostics_record
from dspopulations_uk_births.paths import REPO_ROOT
from dspopulations_uk_births.runs import diagnostics_pass, file_hashes

ROWS = pd.DataFrame({"nation": ["England"], "year": [2018], "count": [3]})


@pytest.fixture
def saved_fit(tmp_path):
    folder = tmp_path / "stable"
    folder.mkdir()
    ROWS.to_csv(folder / "observations.csv", index=False)
    manifest = {
        "model": "UKB02",
        "scenario": "stable",
        "spread_prior_scale": ukb02.SPREAD_SCALE,
        "diagnostics": diagnostics_record(SamplingQuality(1.001, 900.0, 0.8, 0)),
        "sha256": file_hashes([REPO_ROOT / "uv.lock"]),
        "input_observations_sha256": sha256_file(folder / "observations.csv"),
    }
    return folder, manifest


def test_accept_an_unchanged_fit(saved_fit):
    folder, manifest = saved_fit
    save_json(manifest, folder / "manifest.json")
    pd.testing.assert_frame_equal(shared.checked_observations(folder), ROWS)
    shared.checked_observations(folder, ROWS)
    with pytest.raises(AssertionError):
        shared.checked_observations(folder, ROWS.assign(count=4))


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"model": "UKB05"}, "Unexpected baseline model"),
        ({"spread_prior_scale": 0.08}, "Unexpected baseline model"),
        ({"sha256": {"uv.lock": "0" * 64}}, "Input has changed"),
        ({"input_observations_sha256": "0" * 64}, "Input has changed"),
        (
            {"diagnostics": diagnostics_record(SamplingQuality(1.001, 900.0, 0.8, 2))},
            "Failed sampler checks",
        ),
        # Divergences that could not be counted are not zero divergences.
        (
            {
                "diagnostics": diagnostics_record(
                    SamplingQuality(1.001, 900.0, 0.8, None)
                )
            },
            "Failed sampler checks",
        ),
    ],
)
def test_reject_a_fit_that_later_analysis_cannot_reuse(saved_fit, change, message):
    folder, manifest = saved_fit
    save_json(manifest | change, folder / "manifest.json")
    with pytest.raises(ValueError, match=message):
        shared.checked_observations(folder)


def test_diagnostics_that_cannot_be_computed_are_saved_and_fail(tmp_path):
    nan = float("nan")
    record = diagnostics_record(SamplingQuality(nan, nan, None, 0, ("shared",)))
    save_json(record, tmp_path / "diagnostics.json")
    assert record["max_rhat"] is None
    assert not diagnostics_pass(record)


@pytest.mark.parametrize("posterior_written", [False, True])
def test_resume_after_an_interrupted_fit(tmp_path, monkeypatch, posterior_written):
    rows = pd.DataFrame({"year": [2018]})
    folder = tmp_path / "fit-2.00-784"
    folder.mkdir()
    rows.to_csv(folder / "observations.csv", index=False)
    if posterior_written:
        (folder / "fit.nc").touch()  # The run stopped before its final summary.

    attempts = []

    def fit(data, directory, *, target):
        attempts.append(directory)
        directory.mkdir()
        data.to_csv(directory / "observations.csv", index=False)
        if len(attempts) == 1:
            raise KeyboardInterrupt
        (directory / "fit.nc").touch()
        (directory / "annual-fit.csv").touch()

    def validate(directory, expected):
        pd.testing.assert_frame_equal(
            pd.read_csv(directory / "observations.csv"), expected
        )

    monkeypatch.setattr(shared, "fit", fit)
    monkeypatch.setattr(shared, "checked_observations", validate)
    with pytest.raises(KeyboardInterrupt):
        shared.resume_fit(rows, folder, target=0.995)
    assert not folder.exists()
    assert len(list(tmp_path.glob(".incomplete-*/*/observations.csv"))) == 1
    shared.resume_fit(rows, folder, target=0.995)
    shared.resume_fit(rows, folder, target=0.995)
    with pytest.raises(AssertionError):
        shared.resume_fit(rows.assign(year=2019), folder, target=0.995)
    assert len(attempts) == 2
