# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""UKB02: a mean annual log change with partially pooled national deviations."""

import numpy as np
import pandas as pd
import pymc as pm

from dspopulations_uk_births.comparison import NATIONS
from dspopulations_uk_births.models.ukb05 import LOG_LEVEL_MEAN, LOG_LEVEL_SD

SHARED_SLOPE_SD = 0.10
SPREAD_SCALE = 0.03  # Prior scale of the spread between national slopes.

PARAMETERS = ["shared", "spread", "deviation_z", "slope", "log_level", "log_extra_cv"]


def build_model(
    rows: pd.DataFrame,
    spread_scale: float = SPREAD_SCALE,
    *,
    nations: tuple[str, ...] = NATIONS,
) -> pm.Model:
    """Allow free register levels and give each selected nation equal weight in the mean slope."""
    if len(nations) < 2 or set(rows.nation) != set(nations):
        raise ValueError(
            "A shared trend needs observations for each of at least two selected nations"
        )
    nation = pd.Categorical(rows.nation, categories=nations).codes
    era, names = pd.factorize(rows.definition)
    time = (rows.year - rows.year.groupby(era).transform("mean")).to_numpy()
    coords = {
        "nation": list(nations),
        "era": names.tolist(),
        "observation": (rows.nation + " " + rows.year.astype(str)).tolist(),
    }
    with pm.Model(coords=coords) as model:
        shared = pm.Normal("shared", 0, SHARED_SLOPE_SD)
        spread = pm.HalfNormal("spread", spread_scale)
        deviation = pm.ZeroSumNormal("deviation_z", sigma=1, dims="nation")
        slope = pm.Deterministic("slope", shared + spread * deviation, dims="nation")
        log_level = pm.Normal("log_level", LOG_LEVEL_MEAN, LOG_LEVEL_SD, dims="era")
        log_extra_cv = pm.Normal("log_extra_cv", np.log(0.06), 0.8, dims="nation")
        fitted = pm.math.exp(log_level[era] + slope[nation] * time)
        if "relative_recording" in rows:
            relative = rows.relative_recording.to_numpy(dtype=float)
            if not np.all(np.isfinite(relative) & (relative > 0)):
                raise ValueError("Relative recording must be finite and positive")
            fitted = fitted * relative
        ratio = pm.Deterministic(
            "ratio",
            fitted,
            dims="observation",
        )
        pm.NegativeBinomial(
            "count",
            mu=rows.expected_live_births.to_numpy() * ratio,
            alpha=pm.math.exp(-2 * log_extra_cv[nation]),
            observed=rows.recorded_live_births.to_numpy(dtype=int),
            dims="observation",
        )
    return model
