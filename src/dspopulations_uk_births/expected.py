# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Expected births with Down syndrome from births by mother's age.

Expected births are births in each maternal-age band multiplied by the chance
of a live birth with Down syndrome at that age, summed over the bands. With
the Morris curve, they are the live births with Down syndrome that mothers'
ages alone would give without prenatal screening and selective termination.
The curve counts live births, so it already leaves out affected pregnancies
that would end in miscarriage or stillbirth. Expected births are not an
estimate of true prevalence.

The chance rises steeply with age, so the result for a band wider than one
year depends on how births spread across the ages within it. Births fall
with age above the early thirties, so spreading them evenly across a band
overstates its chance. Wu and Morris (2013) used 15.2 per 1,000 for mothers
aged 40 to 44, where an even spread gives 18.3. Use births by single year of
age where a source gives them. Otherwise, weight each band by births by
single year of age from a reference population, and say which.

The annual series uses the corrected Morris curve. The calculation also
accepts other curves for sensitivity analyses.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence

import numpy as np
import pandas as pd

RiskCurve = Callable[[np.ndarray], np.ndarray]
"""Maps mothers' ages in completed years to the chance of a live birth with
Down syndrome, without prenatal screening and selective termination."""


MORRIS_MIDPOINT = 37.23
MORRIS_RATE = 0.2815


def morris_probability(ages: np.ndarray) -> np.ndarray:
    """Live birth probability at maternal age in completed years (Morris et al., 2005).

    https://doi.org/10.1258/096914105775220679
    """
    return 1 / (
        1
        + np.exp(7.330 - 4.211 / (1 + np.exp(-MORRIS_RATE * (ages - MORRIS_MIDPOINT))))
    )


def _chance(risk: RiskCurve, ages: np.ndarray) -> np.ndarray:
    chance = np.asarray(risk(ages), dtype=float)
    if chance.shape != ages.shape:
        raise ValueError("The risk curve must return one value for each age")
    if not np.all((chance >= 0) & (chance < 1)):
        raise ValueError("The risk curve must return values from 0 to below 1")
    return chance


def _rows(mask: pd.Series) -> str:
    return ", ".join(str(i) for i in mask[mask].index[:5])


def _check_weights(age_weights: pd.Series) -> pd.Series:
    weights = pd.to_numeric(age_weights, errors="raise").astype(float)
    ages = np.asarray(weights.index, dtype=float)
    if weights.empty or weights.isna().any() or (weights < 0).any():
        raise ValueError("age_weights must be non-negative numbers")
    if np.any(ages % 1 != 0) or len(set(ages)) != len(ages):
        raise ValueError("age_weights must be indexed by distinct whole ages")
    return pd.Series(weights.to_numpy(), index=ages.astype(int)).sort_index()


def band_chance(
    low: pd.Series,
    high: pd.Series,
    risk: RiskCurve,
    *,
    age_weights: pd.Series | None = None,
) -> np.ndarray:
    """Return the chance of a live birth with Down syndrome in each band.

    Parameters
    ----------
    low, high
        The lowest and highest maternal age in each band, in completed years.
        An empty bound marks an open band, such as under 20 or 45 and over.
    risk
        The chance at each age.
    age_weights
        Births by single year of age in a reference population, indexed by
        age. Without them, every band must be one year of age. With them,
        the chance in a band is the mean over its ages, weighted by these
        births. An open band covers every age in ``age_weights`` beyond its
        bound.
    """
    low = pd.to_numeric(low, errors="raise").astype(float)
    high = pd.to_numeric(high, errors="raise").astype(float)
    if (low.isna() & high.isna()).any():
        raise ValueError("Every band needs at least one bound")

    if age_weights is None:
        wide = low.isna() | high.isna() | (low != high)
        if wide.any():
            raise ValueError(
                "Bands must be single years of age unless age_weights are "
                f"given; rows {_rows(wide)} are wider or open"
            )
        return _chance(risk, low.to_numpy())

    weights = _check_weights(age_weights)
    ages = weights.index.to_numpy()
    weighted = weights.to_numpy() * _chance(risk, ages.astype(float))
    start = low.fillna(-np.inf).to_numpy()
    stop = high.fillna(np.inf).to_numpy()
    inside = (ages[None, :] >= start[:, None]) & (ages[None, :] <= stop[:, None])
    total = inside @ weights.to_numpy()
    empty = pd.Series(total <= 0, index=low.index)
    if empty.any():
        raise ValueError(
            f"age_weights give no births in the bands on rows {_rows(empty)}"
        )
    return (inside @ weighted) / total


def expected_births(
    births: pd.DataFrame,
    risk: RiskCurve,
    *,
    by: Sequence[str] = ("source", "release", "nation", "year"),
    age_weights: pd.Series | None = None,
) -> pd.DataFrame:
    """Sum births and expected births with Down syndrome over maternal-age bands.

    Parameters
    ----------
    births
        Rows of the births by mother's age table, with ``mother_age_low``,
        ``mother_age_high``, ``births`` and the columns in ``by``.
    risk
        The chance of a live birth with Down syndrome at each age.
    by
        Columns that identify one total.
    age_weights
        Births by single year of age in a reference population, needed for
        bands wider than one year. See `band_chance`.

    Returns
    -------
    pandas.DataFrame
        One row for each combination of ``by``, with ``births`` and
        ``expected``.
    """
    unkeyed = [column for column in by if births[column].isna().any()]
    if unkeyed:
        raise ValueError(
            "Every row needs a value in each column of `by`; missing in "
            + ", ".join(unkeyed)
        )
    counts = pd.to_numeric(births["births"], errors="raise").astype(float)
    if counts.isna().any():
        raise ValueError(f"Births are missing on rows {_rows(counts.isna())}")
    if (counts < 0).any():
        raise ValueError(f"Births are negative on rows {_rows(counts < 0)}")

    chance = band_chance(
        births["mother_age_low"],
        births["mother_age_high"],
        risk,
        age_weights=age_weights,
    )
    frame = births[list(by)].assign(births=counts, expected=counts * chance)
    return frame.groupby(list(by), as_index=False, sort=True)[
        ["births", "expected"]
    ].sum()
