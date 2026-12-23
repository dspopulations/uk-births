# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Every weight must equal the ratio of the target and source posterior densities."""

import numpy as np
import pandas as pd
import pytensor.tensor as pt
import pytest
import xarray as xr
from fit_recording_thresholds import at_rate, recording_sign, translated_recording
from pymc.distributions.transforms import ZeroSumTransform
from scipy.stats import nbinom, norm

from dspopulations_uk_births.comparison import NATIONS, annual_counts
from dspopulations_uk_births.models import ukb02
from dspopulations_uk_births.models.ukb05 import LOG_LEVEL_MEAN, LOG_LEVEL_SD
from dspopulations_uk_births.paths import DATA_DIR
from dspopulations_uk_births.revisions import original_counts
from dspopulations_uk_births.reweighting import (
    count_log_weights,
    exposure_log_weights,
    nation_log_weights,
    translated_log_weights,
)


def test_uniform_exposure_change_within_each_era_only_changes_level_prior():
    rows = pd.DataFrame(
        {
            "nation": ["Wales", "Wales", "England"],
            "year": [2015, 2016, 2015],
            "definition": ["CARIS", "CARIS", "NCARDRS"],
            "expected_live_births": [70, 68, 1400],
            "recorded_live_births": [36, 35, 740],
        }
    )
    levels = np.log([[[0.43, 0.55], [0.51, 0.6]]])
    posterior = xr.Dataset(
        {
            "log_level": (("chain", "draw", "era"), levels),
            "log_extra_cv": (("chain", "draw", "nation"), np.full_like(levels, -2.5)),
            "ratio": (
                ("chain", "draw", "observation"),
                np.exp(levels[:, :, [1, 1, 0]]),
            ),
        },
        coords={
            "observation": ["Wales 2015", "Wales 2016", "England 2015"],
            "era": ["NCARDRS", "CARIS"],
            "nation": ["England", "Wales"],
        },
    )
    expected = rows.expected_live_births.to_numpy()
    np.testing.assert_allclose(exposure_log_weights(posterior, rows, expected), 0)
    log_weights = exposure_log_weights(posterior, rows, expected * [0.9, 0.9, 1.15])
    prior = norm(loc=LOG_LEVEL_MEAN, scale=LOG_LEVEL_SD)
    changed = levels - np.log([1.15, 0.9])
    ratio = (prior.pdf(changed) / prior.pdf(levels)).prod(axis=-1)
    np.testing.assert_allclose(log_weights, np.log(ratio))
    with pytest.raises(ValueError, match="out of order"):
        exposure_log_weights(posterior, rows.iloc[::-1], expected)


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


@pytest.fixture(scope="module")
def registers():
    """The study's 40 counts, their first published versions and other expected births."""
    latest = annual_counts(pd.read_csv(DATA_DIR / "recorded-to-expected.csv"))
    original, _ = original_counts(
        latest, pd.read_csv(DATA_DIR / "register-observations.csv")
    )
    change = np.random.default_rng(3).normal(0, 0.05, len(latest))
    return latest, original, latest.expected_live_births.to_numpy() * np.exp(change)


def scattered_draws(rows: pd.DataFrame) -> xr.Dataset:
    """Plausible UKB02 parameters in the layout of a saved posterior."""
    rng = np.random.default_rng(20261223)
    shape = (2, 6)
    eras = pd.unique(rows.definition).tolist()
    deviation = rng.normal(size=(*shape, 3))
    deviation -= deviation.mean(axis=-1, keepdims=True)
    shared, spread = rng.normal(-0.01, 0.02, shape), np.abs(rng.normal(0, 0.03, shape))
    slope = shared[..., None] + spread[..., None] * deviation
    level = rng.normal(np.log(0.5), 0.15, (*shape, len(eras)))
    time = (rows.year - rows.groupby("definition").year.transform("mean")).to_numpy()
    ratio = (
        np.exp(
            level[..., pd.Index(eras).get_indexer(rows.definition)]
            + slope[..., pd.Index(NATIONS).get_indexer(rows.nation)] * time
        )
        * rows.get("relative_recording", pd.Series(1.0, index=rows.index)).to_numpy()
    )
    draw = ("chain", "draw")
    return xr.Dataset(
        {
            "shared": (draw, shared),
            "spread": (draw, spread),
            "deviation_z": ((*draw, "nation"), deviation),
            "slope": ((*draw, "nation"), slope),
            "log_level": ((*draw, "era"), level),
            "log_extra_cv": (
                (*draw, "nation"),
                rng.normal(np.log(0.06), 0.4, (*shape, 3)),
            ),
            "ratio": ((*draw, "observation"), ratio),
        },
        coords={
            "nation": list(NATIONS),
            "era": eras,
            "observation": (rows.nation + " " + rows.year.astype(str)).tolist(),
        },
    )


def log_density(rows: pd.DataFrame, p: xr.Dataset, level_shift=0.0, shared_shift=0.0):
    """PyMC's own joint log density, with the levels and shared slope translated."""
    with ukb02.build_model(rows) as model:
        density = model.compile_logp()
        names = list(model.initial_point())
    deviations = pt.vector("deviations", shape=(len(NATIONS),))
    unconstrained = ZeroSumTransform([-1]).forward(deviations)
    zero_sum = next(name for name in names if name.startswith("deviation_z"))
    values = np.empty((p.sizes["chain"], p.sizes["draw"]))
    for index in np.ndindex(values.shape):
        q = p.isel(chain=index[0], draw=index[1])
        values[index] = density(
            {
                "shared": np.asarray(q.shared.item() + shared_shift),
                "spread_log__": np.asarray(np.log(q.spread.item())),
                zero_sum: unconstrained.eval({deviations: q.deviation_z.values}),
                "log_level": q.log_level.values - level_shift,
                "log_extra_cv": q.log_extra_cv.values,
            }
        )
    return values


def assert_same_ratio(log_weights, target, source):
    """Compare up to the constant that normalising the weights removes."""
    difference = log_weights - (target - source)
    np.testing.assert_allclose(difference, difference.mean(), rtol=0, atol=1e-8)
    assert np.ptp(target - source) > 0.1  # The change is large enough to test.


def level_shift(rows: pd.DataFrame, log_scale: np.ndarray, p: xr.Dataset):
    means = pd.Series(log_scale).groupby(rows.definition.to_numpy()).mean()
    return means.loc[p.era.values].to_numpy()


def test_count_and_exposure_weights_match_the_pymc_density(registers):
    latest, original, expected = registers
    p = scattered_draws(latest)
    source = log_density(latest, p)
    counts = count_log_weights(p, latest, original).sum(axis=-1)
    assert_same_ratio(counts, log_density(original, p), source)
    shift = level_shift(latest, np.log(expected / latest.expected_live_births), p)
    both = original.assign(expected_live_births=expected)
    assert_same_ratio(
        counts + exposure_log_weights(p, original, expected),
        log_density(both, p, shift),
        source,
    )


@pytest.mark.parametrize(
    ("target", "rate"),
    [
        ("Shared", 1.7),
        ("Scotland faster than England", 2.5),
        ("England faster than Wales", 3.0),
    ],
)
def test_nation_weights_match_the_pymc_density(registers, target, rate):
    """Change the counts, exposures, recording and shared slope at once."""
    latest, original, expected = registers
    time = (
        latest.year - latest.groupby("definition").year.transform("mean")
    ).to_numpy()
    signs = recording_sign(target, latest)
    fitted = latest.assign(relative_recording=at_rate(1.0, signs, time))
    p = scattered_draws(fitted)
    scottish_sign = signs[latest.nation.eq("Scotland")][0]
    shift, relative = translated_recording(rate, 1.0, signs, time, scottish_sign)
    shared = p.shared.values.ravel()
    slope_prior = -shift * (shared + shift / 2) / ukb02.SHARED_SLOPE_SD**2
    log_weights = slope_prior + sum(
        nation_log_weights(
            p,
            fitted,
            {"original": original},
            {n: expected[latest.nation.eq(n)]},
            relative,
            n,
        )(n, "original")
        for n in NATIONS
    )
    scale = np.log(
        expected / latest.expected_live_births * relative / fitted.relative_recording
    )
    destination = original.assign(
        expected_live_births=expected,
        relative_recording=at_rate(rate, signs, time),
    )
    assert_same_ratio(
        log_weights.reshape(p.shared.shape),
        log_density(destination, p, level_shift(latest, scale, p), shift),
        log_density(fitted, p),
    )
