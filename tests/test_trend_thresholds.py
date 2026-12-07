# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Thresholds must cross zero in the specified direction on the growth-factor scale."""

import numpy as np
import pandas as pd
import pytest

from dspopulations_uk_births.paths import REPO_ROOT


@pytest.mark.parametrize("posterior_written", [False, True])
def test_resume_partial_threshold_fit(tmp_path, monkeypatch, posterior_written):
    monkeypatch.syspath_prepend(str(REPO_ROOT / "scripts"))
    import fit_recording_thresholds as thresholds

    rows = pd.DataFrame({"year": [2018]})
    folder = tmp_path / "fit-2.00-784"
    folder.mkdir()
    rows.to_csv(folder / "observations.csv", index=False)
    if posterior_written:
        (folder / "fit.nc").touch()  # Older run stopped before its final summary.

    attempts = []

    def fit(data, directory, scale, target):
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

    monkeypatch.setattr(thresholds, "fit", fit)
    monkeypatch.setattr(thresholds, "checked_observations", validate)
    with pytest.raises(KeyboardInterrupt):
        thresholds.resume_threshold_fit(rows, folder)
    assert not folder.exists()
    assert len(list(tmp_path.glob(".incomplete-*/*/observations.csv"))) == 1
    thresholds.resume_threshold_fit(rows, folder)
    thresholds.resume_threshold_fit(rows, folder)
    with pytest.raises(AssertionError):
        thresholds.resume_threshold_fit(rows.assign(year=2019), folder)
    assert len(attempts) == 2


def test_recording_thresholds_on_opposed_national_rates(monkeypatch):
    monkeypatch.syspath_prepend(str(REPO_ROOT / "scripts"))
    from check_trend_thresholds import thresholds

    shared = [-0.01, -0.04]
    bounds = [(-0.07, 0.02), (0.01, 0.08), (-0.05, -0.03)]
    median, lower, a, b, already_a, _, _, already_b = thresholds(shared, bounds) / 100
    np.testing.assert_allclose(np.exp(shared) / (1 - np.array([median, lower])), 1)
    # Adjust each country's growth factor separately and compare the two.
    np.testing.assert_allclose(np.exp(-0.07) / (1 - a), 1 / (1 + a))
    np.testing.assert_allclose(np.exp(0.02) / (1 + b), 1 / (1 - b))
    assert already_a == already_b == 0


def test_in_model_shift_preserves_scottish_means_and_all_national_differences(
    monkeypatch,
):
    monkeypatch.syspath_prepend(str(REPO_ROOT / "scripts"))
    from fit_recording_thresholds import at_rate, translated_recording

    times = np.tile([-3.0, 0.0, 3.0], 3)
    slopes = np.repeat([0.02, -0.03, -0.01], 3)
    for signs in (np.repeat([1, 0, -1], 3), np.full(9, -1)):
        shift, relative = translated_recording(4.2, 1.5, signs, times, signs[-1])
        direct = np.exp((slopes + shift) * times) * at_rate(4.2, signs, times)
        np.testing.assert_allclose(np.exp(slopes * times) * relative, direct)
        np.testing.assert_allclose(relative[-3:], at_rate(1.5, signs, times)[-3:])
        np.testing.assert_allclose(np.diff(slopes + shift), np.diff(slopes))
        if (signs == -1).all():
            np.testing.assert_allclose(relative, at_rate(1.5, signs, times))


def test_batch_error_keeps_uneven_batches_in_their_own_chain(monkeypatch):
    monkeypatch.syspath_prepend(str(REPO_ROOT / "scripts"))
    from summarise_ratio_revisions import batch_mean_se

    draws = np.broadcast_to(np.arange(3)[:, None], (3, 23))
    blocks = np.repeat(np.arange(3), 10)
    assert batch_mean_se(draws) == pytest.approx(
        blocks.std(ddof=1) / np.sqrt(len(blocks))
    )


def test_wrong_welsh_workbook_fails_before_reading_cells(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(REPO_ROOT / "scripts"))
    import check_threshold_age_evidence as evidence

    wrong = tmp_path / "reissued.ods"
    wrong.write_bytes(b"different edition")
    monkeypatch.setattr(evidence, "WELSH", wrong)
    with pytest.raises(ValueError, match="checksum mismatch"):
        evidence.published_bounds()
