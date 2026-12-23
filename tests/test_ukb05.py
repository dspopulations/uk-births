# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Check selection and recover known changes in simulated registers."""

import numpy as np
import pandas as pd
import pytest

from dspopulations_uk_births.comparison import annual_counts
from dspopulations_uk_births.models.ukb05 import build_model
from dspopulations_uk_births.paths import DATA_DIR


def test_annual_counts_use_one_release_and_separate_the_methods():
    comparison = pd.read_csv(DATA_DIR / "recorded-to-expected.csv")
    rows = annual_counts(comparison)
    assert rows.groupby("nation").size().to_dict() == {
        "England": 9,
        "Scotland": 25,
        "Wales": 6,
    }
    assert rows.groupby("nation").definition.nunique().to_dict() == {
        "England": 2,
        "Scotland": 2,
        "Wales": 1,
    }
    with pytest.raises(ValueError, match="More than one"):
        annual_counts(pd.concat([comparison, rows.iloc[:1]]))


@pytest.mark.slow
def test_recover_slope_and_level_changes_with_extra_variation():
    import pymc as pm

    rng = np.random.default_rng(810)
    slopes = {"England": -0.024, "Scotland": 0.016, "Wales": 0.0}
    levels = [0.42, 0.63]
    records = []
    for nation, slope in slopes.items():
        for era, level in enumerate(levels):
            for t in range(20):
                mean = 2000 * level * np.exp(slope * (t - 9.5))
                count = rng.negative_binomial(400, 400 / (400 + mean))
                records.append(
                    (nation, f"{nation}-{era}", 1989 + 20 * era + t, 2000, count)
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
            900,
            tune=700,
            chains=4,
            cores=1,
            nuts_sampler="pymc",
            backend="c",
            target_accept=0.92,
            progressbar=False,
            random_seed=114,
        )
    posterior = trace.children["posterior"].dataset
    for nation, truth in slopes.items():
        draws = posterior.log_trend.sel(trend_group=nation).values
        assert abs(np.median(draws) - truth) < 0.005
        low, high = np.quantile(draws, [0.005, 0.995])
        assert low < truth < high
        for era, level in enumerate(levels):
            recovered = np.exp(posterior.log_level.sel(era=f"{nation}-{era}").values)
            assert abs(np.median(recovered) - level) < 0.04
        cv = np.exp(posterior.log_extra_cv.sel(nation=nation).values)
        assert abs(np.median(cv) - 0.05) < 0.025
