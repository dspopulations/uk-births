# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Check the shared summaries of plain and weighted posterior draws."""

import numpy as np
import pytest

from dspopulations_uk_births.posterior import (
    SortedDraws,
    batch_mean_se,
    enough_support,
    interval_summary,
    normalised_weights,
    paired_mean,
    require_support,
)


def test_weights_sum_to_one_and_require_support_across_draws():
    weights, ess = normalised_weights(np.full((2, 15), -900.0))
    np.testing.assert_allclose(weights, 1 / 30)
    assert ess == pytest.approx(30)
    require_support(ess, 30, "uniform")
    _, single = normalised_weights(np.r_[0.0, np.full(29, -1000.0)])
    assert single == pytest.approx(1)
    with pytest.raises(ValueError, match="Insufficient weight overlap for revised"):
        require_support(single, 30, "revised counts")
    with pytest.raises(ValueError, match="not finite"):
        normalised_weights(np.full(30, np.nan))
    assert enough_support(1000, 10_000) and not enough_support(999, 10_000)


def test_sorted_draws_match_numpy_weighted_statistics():
    rng = np.random.default_rng(8)
    draws = rng.normal(-0.3, 1, (4, 500))
    weights, _ = normalised_weights(rng.normal(0, 0.7, draws.shape))
    values = SortedDraws(draws)
    np.testing.assert_array_equal(
        values.quantiles(weights),
        np.quantile(
            draws.ravel(),
            [0.025, 0.5, 0.975],
            weights=weights.ravel(),
            method="inverted_cdf",
        ),
    )
    assert values.mean(weights) == pytest.approx(np.average(draws, weights=weights))
    assert values.probability_negative(weights) == pytest.approx(
        np.average(draws < 0, weights=weights)
    )
    assert list(interval_summary(draws)) == ["median", "lower_95", "upper_95"]


def test_paired_mean_gives_the_shift_from_the_unweighted_draws():
    draws = np.array([[1.0, 2.0, 3.0, 4.0], [2.0, 2.0, 3.0, 5.0]])
    uniform = np.full(draws.shape, 1 / draws.size)
    mean, shift, error = paired_mean(draws, uniform)
    assert (mean, shift, error) == pytest.approx((draws.mean(), 0, 0))
    weights = draws / draws.sum()
    mean, shift, _ = paired_mean(draws, weights)
    assert mean == pytest.approx(np.average(draws, weights=weights))
    assert shift == pytest.approx(mean - draws.mean())
    assert shift > 0


def test_batch_error_keeps_uneven_batches_in_their_own_chain():
    draws = np.broadcast_to(np.arange(3)[:, None], (3, 23))
    blocks = np.repeat(np.arange(3), 10)
    assert batch_mean_se(draws) == pytest.approx(
        blocks.std(ddof=1) / np.sqrt(len(blocks))
    )
