# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Check the Morris scenarios and the change of register level used in weighting."""

import numpy as np
import pandas as pd
import pytest
import xarray as xr
from scipy.stats import norm

from dspopulations_uk_births.annual_expected import Allocation, annual_age_profiles
from dspopulations_uk_births.expected import morris_probability
from dspopulations_uk_births.maternal_age_sensitivity import (
    exposure_weights,
    risk_profiles,
)
from dspopulations_uk_births.models.ukb02 import LOG_LEVEL_MEAN, LOG_LEVEL_SD
from dspopulations_uk_births.paths import DATA_DIR, RAW_DIR


def test_risk_profiles_follow_corrected_table_and_vary_shape():
    limits = pd.read_csv(DATA_DIR / "extracted/morris-2005.csv")
    age = limits.age.to_numpy()
    curves = risk_profiles(age, limits)
    base = curves["central"]
    np.testing.assert_allclose(base, morris_probability(age))
    np.testing.assert_array_equal(
        np.rint((1 - base) / base), limits.predicted_denominator
    )
    lower = 1 / (1 + limits.larger_denominator.to_numpy())
    upper = 1 / (1 + limits.smaller_denominator.to_numpy())
    np.testing.assert_allclose(curves["lower-risk"], lower)
    np.testing.assert_allclose(curves["higher-risk"], upper)
    for curve in curves.values():
        assert ((lower - 1e-12 <= curve) & (curve <= upper + 1e-12)).all()
    for name, side in [("steeper", 1), ("flatter", -1)]:
        assert ((curves[name] - base) * np.sign(age - 37.23) * side > 0).all()
    assert (curves["earlier-rise"] > base).all()
    assert (curves["later-rise"] < base).all()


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
    np.testing.assert_allclose(exposure_weights(posterior, rows, expected), 1)
    weights = exposure_weights(posterior, rows, expected * [0.9, 0.9, 1.15])
    prior = norm(loc=LOG_LEVEL_MEAN, scale=LOG_LEVEL_SD)
    changed = levels - np.log([1.15, 0.9])
    ratio = (prior.pdf(changed) / prior.pdf(levels)).prod(axis=-1)
    np.testing.assert_allclose(weights, ratio / ratio.mean())
    with pytest.raises(ValueError, match="out of order"):
        exposure_weights(posterior, rows.iloc[::-1], expected)


def test_welsh_age_allocations_preserve_the_published_bands_and_single_ages():
    births = pd.read_csv(DATA_DIR / "births-by-mother-age.csv")
    births = births.loc[births.year.between(2013, 2020)]
    published = births.loc[
        births.nation.eq("Wales")
        & births.year.eq(2017)
        & births.release.eq("ons-districts-1993-2021-revised")
    ].set_index("mother_age_low")
    allocations: tuple[Allocation, ...] = (
        "standard",
        "scotland-nearby",
        "scotland-pooled",
    )
    shares = []
    for allocation in allocations:
        ages = next(
            ages
            for meta, ages in annual_age_profiles(births, RAW_DIR, allocation)
            if meta["nation"] == "Wales" and meta["year"] == 2017
        )
        np.testing.assert_array_equal(
            ages.loc[20:39], published.sort_index().loc[20:39, "births"]
        )
        assert ages.loc[:19].sum() == pytest.approx(
            published.loc[published.mother_age_high.eq(19), "births"].item()
        )
        assert ages.loc[40:].sum() == pytest.approx(published.at[40, "births"])
        shares.append(ages.loc[40] / ages.loc[40:].sum())
    assert len(set(shares)) == len(allocations)
