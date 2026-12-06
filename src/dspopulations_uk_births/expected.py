# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Expected births with Down syndrome from births by mother's age.

Expected births are births in each maternal-age band multiplied by the chance
of a live birth with Down syndrome at that age, summed over the bands. With
the Morris curve, they are the live births with Down syndrome that mothers'
ages alone would give without prenatal screening and selective termination.
The curve estimates live births, so it already leaves out affected
pregnancies that would end in miscarriage or stillbirth. Expected births are
not an estimate of true prevalence.

The chance rises steeply with age, so the result for a band wider than one
year depends on how births spread across the ages within it. Use births by
single year of age where a source gives them. For wider bands, the caller
must choose an assumption about the spread.

The risk curve is passed in rather than fixed here. The study plans to use the
Morris maternal-age curve from ``dse-research-utils`` once it moves there from
the US births study.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Literal

import numpy as np
import pandas as pd

RiskCurve = Callable[[np.ndarray], np.ndarray]
"""Maps mothers' ages in completed years to the chance of a live birth with
Down syndrome, without prenatal screening and selective termination."""

WithinBand = Literal["single_year", "uniform"]
"""How births spread across the ages within a band.

- ``single_year``: every band is one year of age. Wider or open bands are an
  error.
- ``uniform``: births are spread evenly across the years of age in each band.
  Open bands are closed at ``youngest`` and ``oldest``.
"""


def _chance(risk: RiskCurve, ages: np.ndarray) -> np.ndarray:
    chance = np.asarray(risk(ages), dtype=float)
    if chance.shape != ages.shape:
        raise ValueError("The risk curve must return one value for each age")
    if not np.all((chance >= 0) & (chance < 1)):
        raise ValueError("The risk curve must return values from 0 to below 1")
    return chance


def _rows(mask: pd.Series) -> str:
    return ", ".join(str(i) for i in mask[mask].index[:5])


def band_chance(
    low: pd.Series,
    high: pd.Series,
    risk: RiskCurve,
    *,
    within_band: WithinBand = "single_year",
    youngest: int | None = None,
    oldest: int | None = None,
) -> np.ndarray:
    """Return the mean chance of a live birth with Down syndrome in each band.

    Parameters
    ----------
    low, high
        The lowest and highest maternal age in each band, in completed years.
        An empty bound marks an open band, such as under 20 or 45 and over.
    risk
        The chance at each age.
    within_band
        How births spread across the ages within a band. See `WithinBand`.
    youngest, oldest
        With ``uniform``, the ages that close open bands. Each is needed only
        if an open band of its kind is present.
    """
    low = pd.to_numeric(low, errors="raise").astype(float)
    high = pd.to_numeric(high, errors="raise").astype(float)
    if (low.isna() & high.isna()).any():
        raise ValueError("Every band needs at least one bound")

    if within_band == "single_year":
        wide = low.isna() | high.isna() | (low != high)
        if wide.any():
            raise ValueError(
                "Bands must be single years of age unless within_band is "
                f"'uniform'; rows {_rows(wide)} are wider or open"
            )
        return _chance(risk, low.to_numpy())
    if within_band != "uniform":
        raise ValueError(f"Unknown within_band: {within_band!r}")

    if low.isna().any():
        if youngest is None:
            raise ValueError("An open band such as under 20 needs youngest")
        low = low.fillna(float(youngest))
    if high.isna().any():
        if oldest is None:
            raise ValueError("An open band such as 45 and over needs oldest")
        high = high.fillna(float(oldest))
    if ((low % 1 != 0) | (high % 1 != 0)).any():
        raise ValueError("Band bounds must be whole years of age")
    if (high < low).any():
        raise ValueError(
            f"Bands end below their start on rows {_rows(high < low)}; "
            "check youngest and oldest"
        )

    first, last = int(low.min()), int(high.max())
    ages = np.arange(first, last + 1, dtype=float)
    cumulative = np.concatenate(([0.0], np.cumsum(_chance(risk, ages))))
    start = low.to_numpy(dtype=int) - first
    stop = high.to_numpy(dtype=int) - first + 1
    return (cumulative[stop] - cumulative[start]) / (stop - start)


def expected_births(
    births: pd.DataFrame,
    risk: RiskCurve,
    *,
    by: Sequence[str] = ("source", "release", "nation", "year"),
    within_band: WithinBand = "single_year",
    youngest: int | None = None,
    oldest: int | None = None,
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
    within_band, youngest, oldest
        How births spread across the ages within a band. See `band_chance`.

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
        within_band=within_band,
        youngest=youngest,
        oldest=oldest,
    )
    frame = births[list(by)].assign(births=counts, expected=counts * chance)
    return frame.groupby(list(by), as_index=False, sort=True)[
        ["births", "expected"]
    ].sum()
