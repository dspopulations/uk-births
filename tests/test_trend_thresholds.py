# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Thresholds must cross zero in the specified direction on the growth-factor scale."""

import fit_recording_thresholds as recording
import numpy as np
import pytest
from check_fitted_recording_thresholds import direct_threshold
from check_trend_thresholds import thresholds

from dspopulations_uk_births import age_evidence
from dspopulations_uk_births.posterior import normalised_weights


def test_recording_thresholds_on_opposed_national_rates():
    shared = [-0.01, -0.04]
    bounds = [(-0.07, 0.02), (0.01, 0.08), (-0.05, -0.03)]
    median, lower, a, b, already_a, _, _, already_b = thresholds(shared, bounds) / 100
    np.testing.assert_allclose(np.exp(shared) / (1 - np.array([median, lower])), 1)
    # Adjust each country's growth factor separately and compare the two.
    np.testing.assert_allclose(np.exp(-0.07) / (1 - a), 1 / (1 + a))
    np.testing.assert_allclose(np.exp(0.02) / (1 + b), 1 / (1 - b))
    assert already_a == already_b == 0


def test_in_model_shift_preserves_scottish_means_and_all_national_differences():
    times = np.tile([-3.0, 0.0, 3.0], 3)
    slopes = np.repeat([0.02, -0.03, -0.01], 3)
    for signs in (np.repeat([1, 0, -1], 3), np.full(9, -1)):
        shift, relative = recording.translated_recording(
            4.2, 1.5, signs, times, signs[-1]
        )
        direct = np.exp((slopes + shift) * times) * recording.at_rate(4.2, signs, times)
        np.testing.assert_allclose(np.exp(slopes * times) * relative, direct)
        np.testing.assert_allclose(
            relative[-3:], recording.at_rate(1.5, signs, times)[-3:]
        )
        np.testing.assert_allclose(np.diff(slopes + shift), np.diff(slopes))
        if (signs == -1).all():
            np.testing.assert_allclose(relative, recording.at_rate(1.5, signs, times))


def simulated_fit(rate: float, slope: float):
    """A normal posterior for one slope, which moves by 0.1 for each unit of change."""
    draws = np.random.default_rng(12).normal(slope + 0.1 * rate, 1, (4, 5000))

    def probability(change):
        shift = 0.1 * (change - rate)
        weights, ess = normalised_weights(shift * (draws - slope - 0.1 * rate))
        return float((weights * (draws > 0)).sum()), weights, ess

    return probability, draws > 0


def test_direct_check_finds_a_known_crossing():
    # The median of a slope of -0.3 + 0.1 * change is zero at a change of three.
    probability, positive = simulated_fit(2.9, slope=-0.3)
    root, ess, error = direct_threshold(probability, positive, 2.9, 0.5, "a trend")
    assert 0.05 < error < 0.2
    assert abs(root - 3) < 4 * error
    assert ess > 0.9 * positive.size


def test_direct_check_accepts_a_threshold_of_no_change():
    probability, positive = simulated_fit(0, slope=0.4)
    root, ess, error = direct_threshold(probability, positive, 0, 0.5, "a trend")
    assert (root, ess) == (0, positive.size)
    assert np.isnan(error)
    probability, positive = simulated_fit(0, slope=-0.4)
    with pytest.raises(ValueError, match="needs a change in recording for a trend"):
        direct_threshold(probability, positive, 0, 0.5, "a trend")
    probability, positive = simulated_fit(0.1, slope=0.4)
    with pytest.raises(ValueError, match="needs no change in recording for a trend"):
        direct_threshold(probability, positive, 0.1, 0.5, "a trend")


def test_wrong_welsh_workbook_fails_before_reading_cells(tmp_path, monkeypatch):
    wrong = tmp_path / "reissued.ods"
    wrong.write_bytes(b"different edition")
    monkeypatch.setattr(age_evidence, "WELSH", wrong)
    with pytest.raises(ValueError, match="does not match a checksum"):
        age_evidence.published_bounds()
