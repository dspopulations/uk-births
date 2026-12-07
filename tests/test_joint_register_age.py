# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Check the joint exposure, completeness and count likelihood used for each nation."""

import numpy as np
from scipy.stats import nbinom, norm

from dspopulations_uk_births.joint_register_age import translated_log_weights
from dspopulations_uk_births.models.ukb05 import LOG_LEVEL_MEAN, LOG_LEVEL_SD


def test_joint_weights_match_direct_densities_with_two_eras_and_revised_counts():
    era = np.array([0, 0, 0, 1, 1])
    original_counts = np.array([50, 53, 57, 48, 56])
    revised_counts = original_counts + [0, 2, 1, 2, 0]
    alpha = np.array([[40.0], [90.0], [400.0]])
    mu = np.array([[47, 53, 54, 49, 52], [46, 52, 53, 51, 52], [50, 54, 56, 49, 53]])
    levels = np.log([[0.4, 0.6], [0.5, 0.6], [0.5, 0.4]])
    # Age-based exposure and the two fits' relative recording factors both affect the count mean.
    scale = np.array([0.9, 1, 1.12, 1.08, 0.94]) * np.array([1, 0.99, 0.98, 0.85, 0.95])
    shifts = np.array([np.log(scale[era == i]).mean() for i in (0, 1)])
    new_mu = mu * scale * np.exp(-shifts[era])

    def log_likelihood(counts, mean):
        return nbinom.logpmf(counts, alpha, alpha / (alpha + mean)).sum(axis=1)

    prior = norm(LOG_LEVEL_MEAN, LOG_LEVEL_SD)
    direct = (
        log_likelihood(revised_counts, new_mu)
        - log_likelihood(original_counts, mu)
        + (prior.logpdf(levels - shifts) - prior.logpdf(levels)).sum(axis=1)
    )
    count_change = log_likelihood(revised_counts, mu) - log_likelihood(
        original_counts, mu
    )
    weighted = count_change + translated_log_weights(
        np.log(scale), era, revised_counts, alpha, mu / (alpha + mu), levels
    )
    np.testing.assert_allclose(weighted, direct, rtol=1e-10, atol=1e-10)
