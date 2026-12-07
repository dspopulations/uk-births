# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""UKB05: changes in the recorded-to-expected ratio within register periods."""

import numpy as np
import pandas as pd
import pymc as pm

NATIONS = ("England", "Wales", "Scotland")
LOG_LEVEL_MEAN = np.log(0.5)
LOG_LEVEL_SD = 0.4
PARAMETERS = ["log_level", "log_trend", "log_extra_cv"]


def annual_counts(comparisons: pd.DataFrame) -> pd.DataFrame:
    """Select one eligible observation per nation and birth year."""
    rows = comparisons.loc[
        comparisons.nation.isin(NATIONS)
        & comparisons.period_type.eq("annual")
        & comparisons.dated_by.eq("pregnancy_end")
        & comparisons.recorded_to_expected.notna()
    ].copy()
    rows["year"] = rows.period_start.str[:4].astype(int)
    if rows.duplicated(["nation", "year"]).any():
        raise ValueError("More than one observation for a nation and year")
    return rows.sort_values(["nation", "year"], ignore_index=True)


def denominator_selections(rows: pd.DataFrame) -> pd.DataFrame:
    """Document which cohorts survive each denominator sensitivity check."""
    proxy = rows.comparison_basis.eq("registration_year_proxy")
    delayed = proxy & rows.year.eq(2020)
    return rows[
        [
            "nation",
            "year",
            "definition",
            "comparison_basis",
            "register_all_live_births",
            "population_live_births",
            "denominator_check",
        ]
    ].assign(
        no_known_mismatch=rows.denominator_check.ne("different") & ~delayed,
        confirmed_match=rows.denominator_check.eq("matched") & ~delayed,
        retain_registration_proxy=(rows.denominator_check.ne("different") | proxy)
        & ~delayed,
    )


def build_model(
    rows: pd.DataFrame, *, separate_slopes: bool = False, slope_sd: float = 0.10
) -> pm.Model:
    """Allow a new level for each definition and annual variation beyond Poisson."""
    eras = rows["definition"]
    nations = rows["nation"]
    # At each era's midpoint its fitted level is independent of the calendar origin.
    year = (rows.year - rows.year.groupby(eras).transform("mean")).to_numpy()
    slopes = eras if separate_slopes else nations
    coords = {
        "nation": nations.unique().tolist(),
        "era": eras.unique().tolist(),
        "trend_group": slopes.unique().tolist(),
        "observation": (nations + " " + rows.year.astype(str)).tolist(),
    }
    with pm.Model(coords=coords) as model:
        log_level = pm.Normal("log_level", LOG_LEVEL_MEAN, LOG_LEVEL_SD, dims="era")
        log_trend = pm.Normal("log_trend", 0, slope_sd, dims="trend_group")
        log_extra_cv = pm.Normal("log_extra_cv", np.log(0.06), 0.8, dims="nation")
        ratio = pm.Deterministic(
            "ratio",
            pm.math.exp(
                log_level[pd.factorize(eras)[0]]
                + log_trend[pd.factorize(slopes)[0]] * year
            ),
            dims="observation",
        )
        pm.NegativeBinomial(
            "count",
            mu=rows.expected_live_births.to_numpy() * ratio,
            alpha=pm.math.exp(-2 * log_extra_cv[pd.factorize(nations)[0]]),
            observed=rows.recorded_live_births.to_numpy(dtype=int),
            dims="observation",
        )
    return model
