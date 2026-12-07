# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Check the three-nation trend and contrasts against known simulated changes."""

import numpy as np
import pandas as pd
import pymc as pm
import pytest

from dspopulations_uk_births.models.ukb02 import build_model
from dspopulations_uk_births.models.ukb05 import NATIONS


@pytest.mark.slow
def test_recover_shared_slope_and_national_differences_across_register_breaks():
    rng = np.random.default_rng(91408)
    slopes = {"England": -0.015, "Wales": 0.015, "Scotland": -0.045}
    records = []
    for nation in NATIONS:
        for period, level in enumerate([0.38, 0.57]):
            for t in range(16):
                mean = 1600 * level * np.exp(slopes[nation] * (t - 7.5))
                count = rng.negative_binomial(625, 625 / (625 + mean))
                records.append(
                    (nation, f"{nation}-{period}", 1989 + 16 * period + t, 1600, count)
                )
    rows = pd.DataFrame(
        records,
        columns=[
            "nation",
            "definition",
            "year",
            "expected_live_births",
            "recorded_live_births",
        ],
    )
    with build_model(rows):
        trace = pm.sample(
            1000,
            tune=900,
            chains=4,
            cores=1,
            nuts_sampler="pymc",
            backend="c",
            target_accept=0.98,
            progressbar=False,
            random_seed=819,
        )
    posterior = trace.children["posterior"].dataset
    np.testing.assert_allclose(
        posterior.slope.mean("nation").values, posterior.shared.values, atol=1e-10
    )
    assert (
        abs(float(posterior.shared.median()) - np.mean(list(slopes.values()))) < 0.005
    )
    for nation, truth in slopes.items():
        slope = posterior.slope.sel(nation=nation)
        assert abs(float(slope.median()) - truth) < 0.007
        low, high = slope.quantile([0.005, 0.995]).values
        assert low < truth < high
        for period, level in enumerate([0.38, 0.57]):
            estimate = np.exp(posterior.log_level.sel(era=f"{nation}-{period}"))
            assert abs(float(estimate.median()) - level) < 0.04
    gap = posterior.slope.sel(nation="Wales") - posterior.slope.sel(nation="Scotland")
    assert float(gap.quantile(0.025)) > 0
    assert abs(float(gap.median()) - 0.060) < 0.010


def test_relative_recording_scales_the_recorded_ratio_and_leaves_the_slope_adjusted():
    rows = pd.DataFrame(
        {
            "nation": np.repeat(NATIONS, 2),
            "definition": np.repeat(["English", "Welsh", "Scottish"], 2),
            "year": [2020, 2021] * 3,
            "expected_live_births": [100] * 6,
            "recorded_live_births": [50] * 6,
            "relative_recording": [0.97, 1.03, 1, 1, 1.02, 0.98],
        }
    )
    model = build_model(rows)
    level, slope, fitted = pm.draw(
        [model["log_level"], model["slope"], model["ratio"]], draws=5, random_seed=416
    )
    typical = np.exp(
        level.repeat(2, axis=-1) + slope.repeat(2, axis=-1) * np.tile([-0.5, 0.5], 3)
    )
    np.testing.assert_allclose(fitted, typical * rows.relative_recording.to_numpy())
    with pytest.raises(ValueError, match="finite and positive"):
        build_model(rows.assign(relative_recording=0))


def test_shared_model_uses_only_explicitly_selected_nations():
    nations = ("England", "Scotland")
    rows = pd.DataFrame(
        {
            "nation": np.repeat(nations, 2),
            "definition": np.repeat(["English", "Scottish"], 2),
            "year": [2020, 2021] * 2,
            "expected_live_births": [100] * 4,
            "recorded_live_births": [50] * 4,
        }
    )
    assert build_model(rows, nations=nations).coords["nation"] == nations
    with pytest.raises(ValueError, match="at least two"):
        build_model(rows)
    with pytest.raises(ValueError, match="at least two"):
        build_model(rows.iloc[:2], nations=("England",))
