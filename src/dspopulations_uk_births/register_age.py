# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Age profiles with a specified gap from the national mean maternal age."""

from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import brentq
from scipy.special import softmax

from dspopulations_uk_births.annual_expected import annual_age_profiles
from dspopulations_uk_births.expected import morris_probability

ENDPOINTS = (-0.5, 0.0, 0.5)
PATHS = tuple((start, end) for start in ENDPOINTS for end in ENDPOINTS)
SHAPES = ("all-ages", "share-35-plus")


def age_shares(
    ages: np.ndarray, births: np.ndarray, gap: float, shape: str
) -> np.ndarray:
    """Redistribute the birth shares to reach a target mean on observed single ages."""
    if shape not in SHAPES:
        raise ValueError(f"Unknown register age scenario {shape}")
    if not np.all(np.isfinite(births) & (births >= 0)) or births.sum() <= 0:
        raise ValueError(
            "Age profiles need finite, non-negative counts and a positive total"
        )
    shares = births / births.sum()
    if gap == 0:
        return shares
    target = ages @ shares + gap
    older = ages >= 35
    if shape == "share-35-plus":
        # Keep the age distribution within each group and solve for the older share.
        old_share = shares[older].sum()
        young_share = shares[~older].sum()
        if min(old_share, young_share) <= 0:
            raise ValueError(
                "Changing the share aged 35 or over needs births in both groups"
            )
        young_mean = ages[~older] @ shares[~older] / young_share
        old_mean = ages[older] @ shares[older] / old_share
        adjusted = (target - young_mean) / (old_mean - young_mean)
        if not 0 <= adjusted <= 1:
            raise ValueError("Target mean is outside the range of the two group means")
        return shares * np.where(
            older, adjusted / old_share, (1 - adjusted) / young_share
        )

    observed = shares > 0
    support = ages[observed]
    log_share = np.log(shares[observed])
    if not support.min() < target < support.max():
        raise ValueError("Target mean is outside the observed ages")

    # Each additional year of age multiplies the relative weight by the same factor.
    def mean_error(slope: float) -> float:
        return float(support @ softmax(log_share + slope * support) - target)

    bound = 1.0
    while mean_error(-bound) > 0 or mean_error(bound) < 0:
        bound *= 2
    slope = brentq(mean_error, -bound, bound)
    result = np.zeros_like(shares)
    result[observed] = softmax(log_share + slope * support)
    return result


def annual_scenarios(
    rows: pd.DataFrame, births: pd.DataFrame, raw: Path
) -> pd.DataFrame:
    """Hold register totals fixed, changing only the age shares in Wales and Scotland."""
    selected = rows.loc[rows.nation.isin(["Wales", "Scotland"])].set_index(
        ["nation", "year"]
    )
    periods = selected.reset_index().groupby("nation").year.agg(["min", "max"])
    records = []
    for info, profile in annual_age_profiles(births, raw):
        nation, year = info["nation"], info["year"]
        if (nation, year) not in selected.index:
            continue
        row = selected.loc[(nation, year)]
        first, last = periods.loc[nation]
        ages = profile.index.to_numpy(dtype=float)
        counts = profile.to_numpy(dtype=float)
        risks = morris_probability(ages)
        national_mean = np.average(ages, weights=counts)
        total = int(row.register_all_live_births)
        if info["live_births"] != row.population_live_births:
            raise ValueError(f"Maternal-age population differs for {nation} {year}")
        np.testing.assert_allclose(
            total * np.average(risks, weights=counts),
            row.expected_live_births,
            atol=1e-8,
            rtol=0,
        )
        for start, end in PATHS:
            gap = start + (end - start) * (year - first) / (last - first)
            for shape in SHAPES:
                shares = age_shares(ages, counts, gap, shape)
                np.testing.assert_allclose(
                    [shares.sum(), ages @ shares],
                    [1, national_mean + gap],
                    rtol=0,
                    atol=1e-9,
                )
                records.append(
                    {
                        "nation": nation,
                        "year": year,
                        "definition": row.definition,
                        "release": row.release,
                        "shape": shape,
                        "start_gap": start,
                        "end_gap": end,
                        "age_gap_years": gap,
                        "national_mean_age": national_mean,
                        "register_mean_age": ages @ shares,
                        "register_share_35_plus": shares[ages >= 35].sum(),
                        "register_all_live_births": total,
                        "recorded_live_births": row.recorded_live_births,
                        "expected_live_births": total * (risks @ shares),
                    }
                )
    return pd.DataFrame(records)
