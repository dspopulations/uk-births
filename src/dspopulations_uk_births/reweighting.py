# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Log density ratios that move UKB02 and UKB05 draws to other counts or exposures.

UKB02 and UKB05 share a negative binomial likelihood and one normal prior for each
register period's level. A change in expected births that is common to a period shifts
that period's level, which costs only a change in its prior. The rest changes the
likelihood. Each function returns the log ratio of target to source density for each
draw, up to a constant.
"""

from collections.abc import Callable, Mapping
from functools import cache

import numpy as np
import pandas as pd
import xarray as xr
from scipy.stats import nbinom

from dspopulations_uk_births.models.ukb05 import LOG_LEVEL_MEAN, LOG_LEVEL_SD


def _dispersion(p: xr.Dataset, rows: pd.DataFrame) -> np.ndarray:
    """Return the negative binomial alpha for each draw and observation."""
    return np.exp(-2 * p.log_extra_cv.sel(nation=rows.nation.to_numpy()).values)


def _require_same_order(p: xr.Dataset, rows: pd.DataFrame) -> None:
    labels = (rows.nation + " " + rows.year.astype(str)).tolist()
    if labels != p.observation.values.tolist():
        raise ValueError("Posterior and observed years are out of order")


def relative_recording(rows: pd.DataFrame) -> np.ndarray:
    """Return the recording factors in a fit's observations, or ones if it has none."""
    if "relative_recording" in rows:
        return rows.relative_recording.to_numpy(dtype=float)
    return np.ones(len(rows))


def count_log_weights(
    p: xr.Dataset, source: pd.DataFrame, target: pd.DataFrame
) -> np.ndarray:
    """Return the change in log likelihood for each draw and observed year."""
    keys = ["nation", "year", "definition", "expected_live_births"]
    pd.testing.assert_frame_equal(source[keys], target[keys])
    _require_same_order(p, source)
    mu = p.ratio.values * source.expected_live_births.to_numpy()
    alpha = _dispersion(p, source)
    prob = alpha / (alpha + mu)
    return nbinom.logpmf(
        target.recorded_live_births.to_numpy(), alpha, prob
    ) - nbinom.logpmf(source.recorded_live_births.to_numpy(), alpha, prob)


def translated_log_weights(
    log_scale: np.ndarray,
    era: np.ndarray,
    counts: np.ndarray,
    alpha: np.ndarray,
    prob_event: np.ndarray,
    levels: np.ndarray,
) -> np.ndarray:
    """Return the change in log likelihood at these counts plus the level prior's change.

    ``log_scale`` is the log change in each observation's exposure and ``era`` numbers
    its register period. ``prob_event`` is mu / (alpha + mu). ``alpha``, ``prob_event``
    and ``levels`` have one row per draw. ``count_log_weights`` covers a change of counts.
    """
    shift = np.bincount(era, weights=log_scale) / np.bincount(era)
    within = log_scale - shift[era]
    # Negative binomial log likelihood ratio for mu -> mu * exp(within).
    log_likelihood = counts @ within - (
        (alpha + counts) * np.log1p(prob_event * np.expm1(within))
    ).sum(axis=1)
    log_prior = ((levels - LOG_LEVEL_MEAN) * shift - 0.5 * shift**2).sum(
        axis=1
    ) / LOG_LEVEL_SD**2
    return log_likelihood + log_prior


def exposure_log_weights(
    p: xr.Dataset, rows: pd.DataFrame, expected: np.ndarray
) -> np.ndarray:
    """Replace the expected births in ``rows``. Return one row per chain."""
    _require_same_order(p, rows)
    era, names = pd.factorize(rows.definition)
    source = rows.expected_live_births.to_numpy()
    alpha = _dispersion(p, rows).reshape(-1, len(rows))
    mean = p.ratio.values.reshape(-1, len(rows)) * source
    return translated_log_weights(
        np.log(expected / source),
        era,
        rows.recorded_live_births.to_numpy(),
        alpha,
        mean / (mean + alpha),
        p.log_level.sel(era=names.tolist()).values.reshape(-1, len(names)),
    ).reshape(p.sizes["chain"], p.sizes["draw"])


def nation_log_weights(
    p: xr.Dataset,
    source: pd.DataFrame,
    versions: Mapping[str, pd.DataFrame],
    lookup: Mapping,
    relative: np.ndarray,
    nation: str,
) -> Callable[..., np.ndarray]:
    """Return a cached function of an exposure key and a count version for one nation.

    ``source`` holds the observations that the draws were fitted to. ``lookup`` gives the
    nation's expected births for each key, and ``relative`` the target recording factors.
    The nations' log weights add, because the likelihood and priors are separate.
    """
    mask = source.nation.eq(nation).to_numpy()
    rows = source.loc[mask]
    era, names = pd.factorize(rows.definition)
    alpha = np.exp(-2 * p.log_extra_cv.sel(nation=nation).values.reshape(-1, 1))
    exposure = rows.expected_live_births.to_numpy()
    mean = p.ratio.values.reshape(-1, len(source))[:, mask] * exposure
    prob = mean / (mean + alpha)
    levels = p.log_level.sel(era=names.tolist()).values.reshape(-1, len(names))
    adjustment = relative[mask] / relative_recording(rows)
    count_weights = {
        version: count_log_weights(
            p,
            source,
            source.assign(recorded_live_births=target.recorded_live_births.to_numpy()),
        )[:, :, mask]
        .sum(axis=-1)
        .ravel()
        for version, target in versions.items()
    }

    @cache
    def weights(key, version: str) -> np.ndarray:
        log_scale = np.log(lookup[key] / exposure * adjustment)
        observed = versions[version].recorded_live_births.to_numpy()[mask]
        return count_weights[version] + translated_log_weights(
            log_scale, era, observed, alpha, prob, levels
        )

    return weights
