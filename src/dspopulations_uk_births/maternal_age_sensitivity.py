# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Coherent risk profiles benchmarked against Morris's pointwise limits."""

import numpy as np
import pandas as pd
import xarray as xr
from scipy.optimize import brentq
from scipy.special import expit, logit, logsumexp
from scipy.stats import nbinom

from dspopulations_uk_births.expected import (
    MORRIS_MIDPOINT,
    MORRIS_RATE,
    morris_probability,
)
from dspopulations_uk_births.models.ukb05 import LOG_LEVEL_MEAN, LOG_LEVEL_SD


def risk_profiles(ages: np.ndarray, limits: pd.DataFrame) -> dict[str, np.ndarray]:
    """Use a single age schedule throughout the study for each scenario."""
    grid = limits.age.to_numpy(dtype=float)
    if not np.array_equal(grid, np.arange(11, 56)):
        raise ValueError("Expected ages 11 to 55 from corrected table 2")
    lower = -np.log(limits.larger_denominator.to_numpy())
    upper = -np.log(limits.smaller_denominator.to_numpy())
    central = logit(morris_probability(grid))
    if not ((lower < central) & (central < upper)).all():
        raise ValueError("Corrected central curve must be inside both limits")
    base = logit(morris_probability(ages))
    curves = {"central": morris_probability(ages)}
    # Outside the published ages, retain the end age's shift from the central log odds.
    for name, boundary in [("lower-risk", lower), ("higher-risk", upper)]:
        curves[name] = expit(base + np.interp(ages, grid, boundary - central))
    for name, sign in [("steeper", 1), ("flatter", -1)]:
        # Alter the span between the two limiting log odds about its midpoint.
        direction = sign * (2 * expit(MORRIS_RATE * (grid - MORRIS_MIDPOINT)) - 1)
        distance = np.where(direction > 0, upper - central, central - lower)
        amplitude = np.min(distance / np.abs(direction))
        curves[name] = expit(
            base
            + sign * amplitude * (2 * expit(MORRIS_RATE * (ages - MORRIS_MIDPOINT)) - 1)
        )

    def boundary_error(delta: float, sign: int) -> float:
        shifted = logit(morris_probability(grid - sign * delta))
        return float(max(np.max(lower - shifted), np.max(shifted - upper)))

    for name, sign in [("earlier-rise", -1), ("later-rise", 1)]:
        delta = brentq(boundary_error, 0, 10, args=(sign,))
        curves[name] = morris_probability(ages - sign * delta)
    return curves


def exposure_weights(
    p: xr.Dataset, rows: pd.DataFrame, expected: np.ndarray
) -> np.ndarray:
    """Translate each register level and weight by the exact posterior density ratio."""
    if (
        p.observation.values.tolist()
        != (rows.nation + " " + rows.year.astype(str)).tolist()
    ):
        raise ValueError("Posterior and observed years are out of order")
    log_change = np.log(expected / rows.expected_live_births.to_numpy())
    groups = pd.Series(log_change).groupby(rows.definition.to_numpy()).mean()
    adjustment = groups.loc[rows.definition].to_numpy()
    scale = np.exp(log_change - adjustment)
    mean = p.ratio.values * rows.expected_live_births.to_numpy()
    alpha = np.exp(-2 * p.log_extra_cv.sel(nation=rows.nation.to_numpy()).values)
    observed = rows.recorded_live_births.to_numpy()
    new = nbinom.logpmf(observed, alpha, alpha / (alpha + mean * scale))
    old = nbinom.logpmf(observed, alpha, alpha / (alpha + mean))
    level = p.log_level.values - LOG_LEVEL_MEAN
    shift = groups.loc[p.era.values].to_numpy()
    log_prior_change = (level * shift - 0.5 * shift**2).sum(axis=2) / LOG_LEVEL_SD**2
    lw = (new - old).sum(axis=2) + log_prior_change
    return np.exp(lw - logsumexp(lw)) * lw.size
