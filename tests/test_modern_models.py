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
    rows["definition"] = rows.source
    rows["known_fraction"] = 1.0
    rows["register_expected"] = 10_000.0
    validated = rows.nation.eq("Scotland") & rows.year.ge(2019)
    rows["assumed_capture"] = np.where(validated, 0.75, 0.9)
    rows["assumed_confirmed_share"] = np.where(validated, 0.95, 1.0)
    ratio = 0.5 * np.exp(-0.03 * (rows.year - 2019))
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
    for slopes in posterior.slope.values.transpose(2, 0, 1):
        low, high = np.quantile(slopes, [0.005, 0.995])
        assert low < -0.03 < high
        assert abs(np.median(slopes) + 0.03) < 0.02
    if model_id == "UKB03":
        capture = posterior.capture.values[:, :, np.flatnonzero(validated)[0]]
        assert abs(np.median(capture) - 0.75) < 0.02
