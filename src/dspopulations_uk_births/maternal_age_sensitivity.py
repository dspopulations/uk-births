# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Coherent risk profiles benchmarked against Morris's pointwise limits."""

import numpy as np
import pandas as pd
from scipy.optimize import brentq
from scipy.special import expit, logit

from dspopulations_uk_births.expected import (
    MORRIS_MIDPOINT,
    MORRIS_RATE,
    morris_probability,
)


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
