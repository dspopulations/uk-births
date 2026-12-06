# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Expected births with Down syndrome from births by mother's age.

Expected births are births in each maternal-age band multiplied by the chance
of a live birth with Down syndrome at that age, summed over the bands. They
show what mothers' ages alone would give if no affected pregnancy ended before
birth. They are not an estimate of true prevalence.

The risk curve is passed in rather than fixed here. The study plans to use the
Morris maternal-age curve from ``dse-research-utils`` once it moves there from
the US births study.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence

import numpy as np
import pandas as pd

RiskCurve = Callable[[np.ndarray], np.ndarray]
"""Maps mothers' ages in years to the chance of a live birth with Down
syndrome, before any prenatal reduction."""


def representative_age(low: pd.Series, high: pd.Series) -> pd.Series:
    """Return the age at which to read a risk curve for each band.

    A closed band uses its midpoint, so a single year of age uses that year.
    An open top band, such as 45 and over, uses its lower bound. An open
    bottom band, such as under 20, uses its upper bound.
    """
    low = pd.to_numeric(low, errors="raise").astype(float)
    high = pd.to_numeric(high, errors="raise").astype(float)
    if (low.isna() & high.isna()).any():
        raise ValueError("Every band needs at least one bound")
    return ((low + high) / 2).fillna(low).fillna(high)


def expected_births(
    births: pd.DataFrame,
    risk: RiskCurve,
    *,
    by: Sequence[str] = ("source", "release", "nation", "year"),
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
    ages = representative_age(births["mother_age_low"], births["mother_age_high"])
    chance = np.asarray(risk(ages.to_numpy()), dtype=float)
    if chance.shape != ages.shape:
        raise ValueError("The risk curve must return one value for each age")
    if not np.all((chance >= 0) & (chance < 1)):
        raise ValueError("The risk curve must return values from 0 to below 1")

    counts = pd.to_numeric(births["births"], errors="raise").astype(float)
    frame = births[list(by)].assign(births=counts, expected=counts * chance)
    return frame.groupby(list(by), as_index=False, sort=True)[
        ["births", "expected"]
    ].sum()
