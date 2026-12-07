# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Age-based expectations and posterior likelihood changes for joint UKB02 scenarios."""

from pathlib import Path
from typing import NamedTuple

import numpy as np
import pandas as pd

from dspopulations_uk_births.annual_expected import Allocation, annual_age_profiles
from dspopulations_uk_births.maternal_age_sensitivity import risk_profiles
from dspopulations_uk_births.models.ukb05 import LOG_LEVEL_MEAN, LOG_LEVEL_SD
from dspopulations_uk_births.register_age import PATHS, SHAPES, age_shares


class Scenario(NamedTuple):
    shape: str
    wales_start: float
    wales_end: float
    scotland_start: float
    scotland_end: float
    curve: str
    allocation: str
    vintage: str


def annual_exposures(
    rows: pd.DataFrame,
    births: pd.DataFrame,
    limits: pd.DataFrame,
    raw: Path,
    *,
    gap_paths: tuple[tuple[float, float], ...] = PATHS,
) -> pd.DataFrame:
    selected = rows.set_index(["nation", "year"])
    periods = rows.groupby("nation").year.agg(["min", "max"])
    records = []
    allocations: tuple[Allocation, ...] = (
        "standard",
        "scotland-nearby",
        "scotland-pooled",
    )
    for allocation in allocations:
        for info, counts in annual_age_profiles(births, raw, allocation):
            nation, year = info["nation"], info["year"]
            if (nation, year) not in selected.index:
                continue
            row = selected.loc[(nation, year)]
            if row.population_live_births != info["live_births"]:
                raise ValueError(
                    f"Maternal-age source population differs in {nation} {year}"
                )
            ages = counts.index.to_numpy(dtype=float)
            values = counts.to_numpy(dtype=float)
            curves = risk_profiles(ages, limits)
            national_mean = np.average(ages, weights=values)
            total = int(
                row.population_live_births
                if nation == "England"
                else row.register_all_live_births
            )
            shapes = ("all-ages",) if nation == "England" else SHAPES
            paths = ((0.0, 0.0),) if nation == "England" else gap_paths
            first, last = periods.loc[nation]
            for start, end in paths:
                gap = start + (end - start) * (year - first) / (last - first)
                for shape in shapes:
                    shares = age_shares(ages, values, gap, shape)
                    np.testing.assert_allclose(
                        [shares.sum(), ages @ shares],
                        [1, national_mean + gap],
                        rtol=0,
                        atol=1e-9,
                    )
                    for curve, risk in curves.items():
                        records.append(
                            (
                                nation,
                                year,
                                shape,
                                start,
                                end,
                                allocation,
                                curve,
                                total,
                                national_mean,
                                ages @ shares,
                                total * (shares @ risk),
                            )
                        )
    return pd.DataFrame(
        records,
        columns=[
            "nation",
            "year",
            "shape",
            "start",
            "end",
            "allocation",
            "curve",
            "total_live_births",
            "national_mean_age",
            "scenario_mean_age",
            "expected_live_births",
        ],
    )


def exposure_key(nation: str, s: Scenario) -> tuple:
    if nation == "England":
        return nation, "all-ages", 0.0, 0.0, s.allocation, s.curve
    start, end = (
        (s.wales_start, s.wales_end)
        if nation == "Wales"
        else (s.scotland_start, s.scotland_end)
    )
    return nation, s.shape, start, end, s.allocation, s.curve


def translated_log_weights(
    log_scale: np.ndarray,
    era: np.ndarray,
    counts: np.ndarray,
    alpha: np.ndarray,
    prob_event: np.ndarray,
    levels: np.ndarray,
) -> np.ndarray:
    """Log change in likelihood at the target counts plus the translated level prior.

    prob_event is mu/(alpha+mu). Parameters have one row per posterior draw.
    The count-vintage change at the source exposure is applied separately.
    """
    shift = np.bincount(era, weights=log_scale) / np.bincount(era)
    within = log_scale - shift[era]
    # Negative-binomial log likelihood ratio for mu -> mu*exp(within).
    log_likelihood = counts @ within - (
        (alpha + counts) * np.log1p(prob_event * np.expm1(within))
    ).sum(axis=1)
    log_prior = ((levels - LOG_LEVEL_MEAN) * shift - 0.5 * shift**2).sum(
        axis=1
    ) / LOG_LEVEL_SD**2
    return log_likelihood + log_prior
