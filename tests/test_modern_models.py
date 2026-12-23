# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

import numpy as np
import pandas as pd
import pymc as pm
import pytest

from dspopulations_uk_births.models import modern


@pytest.mark.slow
@pytest.mark.parametrize("model_id", ["UKB01", "UKB03"])
def test_recovery_of_trend_and_validated_capture(model_id):
    rng = np.random.default_rng(2608)
    rows = pd.MultiIndex.from_product(
        [modern.NATIONS, range(2015, 2024)], names=["nation", "year"]
    ).to_frame(index=False)
    rows["source"] = rows.nation.map(
        {"England": "ncardrs", "Wales": "caris", "Scotland": "sliccd"}
    )
    rows.loc[rows.nation.eq("Scotland") & rows.year.gt(2020), "source"] = "cardriss"
    rows["definition"] = rows.source
    rows["recording_midyear"] = rows.groupby("definition").year.transform("mean")
    rows["known_fraction"] = 1.0
    rows["register_expected"] = 10_000.0
    validated = rows.nation.eq("Scotland") & rows.year.isin([2019, 2020])
    rows["assumed_capture"] = np.where(validated, 0.75, 0.9)
    rows["assumed_confirmed_share"] = np.where(validated, 0.95, 1.0)
    t = rows.year - 2019
    before, after = -0.04, 0.045
    ratio = 0.5 * np.exp(before * t + (after - before) * np.maximum(t, 0))
    mean = (
        rows.register_expected
        * ratio
        * rows.assumed_capture
        / rows.assumed_confirmed_share
    )
    rows["recorded"] = rng.negative_binomial(2500, 2500 / (2500 + mean))
    with modern.build_model(rows, model_id, validation=(2850, 950, 150)):
        trace = pm.sample(
            800,
            tune=800,
            chains=4,
            cores=1,
            nuts_sampler="pymc",
            backend="c",
            target_accept=0.95,
            random_seed=609,
            progressbar=False,
        )
    posterior = trace.children["posterior"].dataset
    # Aggregate count data identify the product much better than its two factors.
    fitted = posterior.ratio.values * posterior.capture.values
    truth = ratio * rows.assumed_capture
    assert np.max(np.abs(np.median(fitted, axis=(0, 1)) - truth)) < 0.045
    for draws, true_slope in [
        (posterior.slope, before),
        (posterior.slope + posterior.bend, after),
    ]:
        for nation in modern.NATIONS:
            slopes = draws.sel(nation=nation)
            low, high = np.quantile(slopes, [0.005, 0.995])
            assert low < true_slope < high
            assert abs(np.median(slopes) - true_slope) < 0.025
    if model_id == "UKB03":
        capture = posterior.capture.values[:, :, np.flatnonzero(validated)[0]]
        assert abs(np.median(capture) - 0.75) < 0.02


def test_overlap_exclusion_keeps_other_years_and_reference_midpoints():
    rows = pd.DataFrame(
        {
            "nation": ["Scotland"] * 4 + ["England"],
            "source": ["sliccd"] * 3 + ["cardriss", "ncardrs"],
            "year": [2018, 2019, 2020, 2021, 2019],
            "recording_midyear": [2019, 2019, 2019, 2021, 2019],
        }
    )
    pd.testing.assert_frame_equal(
        modern.scenario_rows(rows, modern.OMIT_OVERLAP), rows.iloc[[0, 3, 4]]
    )
    pd.testing.assert_frame_equal(modern.scenario_rows(rows, "reference"), rows)
    with pytest.raises(ValueError, match="both Scottish annual counts"):
        modern.scenario_rows(rows.drop(index=1), modern.OMIT_OVERLAP)
