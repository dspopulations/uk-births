# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Check geographic weights and interaction terms in the paper contrasts."""

import numpy as np
import pandas as pd

from dspopulations_uk_births.paths import REPO_ROOT


def test_equal_order_weights_and_rate_denominator(monkeypatch):
    monkeypatch.syspath_prepend(str(REPO_ROOT / "scripts"))
    from estimate_period_contrasts import decompose

    # One geography, with all three factors changing. For the total-birth
    # contribution, the two mixed products each appear in one of six orders.
    b0, e0, r0 = 1000, 0.002, 0.6
    b1, e1, r1 = 800, 0.003, 0.4
    early = [np.array([[v]]) for v in (b0, e0, r0)]
    late = [np.array([[v]]) for v in (b1, e1, r1)]
    result = decompose(early, late)
    expected = (b1 - b0) * (2 * e0 * r0 + e0 * r1 + e1 * r0 + 2 * e1 * r1) / 6
    np.testing.assert_allclose(result[3, :, 0], [expected, 0], atol=1e-12)
    # Births per year do change, while prevalence for this example is constant.
    np.testing.assert_allclose(result[2, :, 0], [-0.24, 0], atol=1e-12)
    # Changing only the mix of two populations changes their combined rate.
    early = [np.array([[100], [300]]), np.array([[0.001], [0.003]]), np.ones((2, 1))]
    late = [np.array([[300], [100]]), *early[1:]]
    result = decompose(early, late)
    np.testing.assert_allclose(result[3, :, 0], [-0.4, -10])
    np.testing.assert_allclose(result[4:6], 0)


def test_missing_nation_inherits_one_pooled_historical_ratio(monkeypatch):
    monkeypatch.syspath_prepend(str(REPO_ROOT / "scripts"))
    from estimate_period_contrasts import period_factors

    data = pd.DataFrame(
        {
            "year": [1989, 1989, 1990, 1990],
            "nation": ["England and Wales", "Scotland"] * 2,
            "source": ["ndscr", None] * 2,
            "births": [1000, 200, 2000, 300],
            "expected": [10.0, 3.0, 30.0, 7.0],
            "older_expected": [5.0, 1.0, 10.0, 3.0],
            "register_expected": [12.0, np.nan, 38.0, np.nan],
        }
    )
    draws = np.array([[8.0, 6.0], [0.0, 0.0], [12.0, 9.0], [0.0, 0.0]])
    names, (births, risk, ratio) = period_factors(data, draws, (1989, 1990), True)
    assert list(names) == ["England and Wales", "Scotland"]
    # Covered totals are (20,15)*40/50. The missing totals use 10/40 times those.
    np.testing.assert_allclose(births * risk * ratio, [[8, 6], [2, 1.5]])
