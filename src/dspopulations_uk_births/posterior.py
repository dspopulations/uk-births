# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Read, summarise and reweight saved posterior draws."""

from collections.abc import Sequence
from itertools import combinations
from pathlib import Path

import numpy as np
import xarray as xr
from scipy.special import softmax

from dspopulations_uk_births.comparison import NATIONS

MIN_WEIGHT_SHARE = 0.1
"""Smallest effective sample size that weights may leave, as a share of the draws."""

QUANTILES = (0.025, 0.5, 0.975)


def open_posterior(folder: Path) -> xr.Dataset:
    """Open the posterior draws of a UKB02 or UKB05 fit."""
    return xr.open_dataset(folder / "fit.nc", group="posterior", engine="h5netcdf")


def interval_summary(draws: np.ndarray) -> dict[str, float]:
    low, median, high = np.quantile(draws, QUANTILES)
    return {"median": float(median), "lower_95": float(low), "upper_95": float(high)}


def annual_changes(p: xr.Dataset) -> dict[str, np.ndarray]:
    """UKB02's annual changes in percent, and national differences in percentage points."""
    rates = {n: 100 * np.expm1(p.slope.sel(nation=n).values) for n in NATIONS}
    differences = {
        f"{a} minus {b}": rates[a] - rates[b] for a, b in combinations(NATIONS, 2)
    }
    return {"Shared": 100 * np.expm1(p.shared.values), **rates, **differences}


def normalised_weights(log_weights: np.ndarray) -> tuple[np.ndarray, float]:
    """Return weights that sum to one, and their effective sample size."""
    weights = softmax(log_weights)
    ess = float(1 / np.square(weights).sum())
    if not np.isfinite(ess):
        raise ValueError("Posterior weights are not finite")
    return weights, ess


def enough_support(ess: float, draws: int) -> bool:
    """Say whether weighted draws can stand in for a direct fit."""
    return ess >= MIN_WEIGHT_SHARE * draws


def require_support(ess: float, draws: int, label: str) -> None:
    if not enough_support(ess, draws):
        raise ValueError(
            f"Insufficient weight overlap for {label}: "
            f"effective sample size {ess:.0f} of {draws} draws. Fit this scenario."
        )


class SortedDraws:
    """One quantity's draws, sorted once so that many sets of weights can use them."""

    def __init__(self, draws: np.ndarray) -> None:
        self.values = draws.ravel()
        self._order = self.values.argsort()
        self._sorted = self.values[self._order]

    def mean(self, weights: np.ndarray) -> float:
        return float(weights.ravel() @ self.values)

    def quantiles(
        self, weights: np.ndarray, probabilities: Sequence[float] = QUANTILES
    ) -> np.ndarray:
        """Return the first draws at which the cumulative weight reaches each probability."""
        cumulative = np.cumsum(weights.ravel()[self._order])
        targets = cumulative[-1] * np.asarray(probabilities)
        return self._sorted[np.searchsorted(cumulative, targets)]

    def probability_negative(self, weights: np.ndarray) -> float:
        return float(weights.ravel() @ (self.values < 0))


def batch_mean_se(influence: np.ndarray) -> float:
    """Estimate simulation error from consecutive batches within each chain."""
    blocks = [
        part.mean()
        for chain in influence
        for part in np.array_split(chain, min(10, len(chain)))
    ]
    return float(np.std(blocks, ddof=1) / np.sqrt(len(blocks)))


def paired_mean(draws: np.ndarray, weights: np.ndarray) -> tuple[float, float, float]:
    """Return the weighted mean, its shift from the plain mean and the shift's error.

    Both arrays have one row per chain. Using the same draws for both means resolves
    shifts smaller than the simulation error of two separate fits.
    """
    source = draws.mean()
    target = (weights * draws).sum()
    influence = weights * weights.size * (draws - target) - (draws - source)
    return float(target), float(target - source), batch_mean_se(influence)
