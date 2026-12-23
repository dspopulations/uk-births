# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Compare national recorded live births with the expected count for their period."""

import numpy as np
import pandas as pd

from dspopulations_uk_births.schema import check_publication_order
from dspopulations_uk_births.study import STUDY_START_YEAR

NATIONS = ("England", "Wales", "Scotland")
"""Nations with annual register counts by date of delivery."""

COMPARISON_COLUMNS = (
    "nation",
    "period_start",
    "period_end",
    "period_type",
    "source",
    "release",
    "vintage",
    "definition",
    "dated_by",
    "location",
    "recorded_live_births",
    "expected_live_births",
    "recorded_to_expected",
    "comparison_basis",
    "register_all_live_births",
    "population_live_births",
    "denominator_check",
)


def denominator_check(register_births: int | None, population_births: int) -> str:
    if pd.isna(register_births):
        return "unavailable"
    return "matched" if register_births == population_births else "different"


def _selected_counts(register: pd.DataFrame) -> pd.DataFrame:
    national = register.loc[
        register["count"].notna()
        & register["count"].ne("")
        & register.area.fillna("").eq("")
        & register.mother_age_low.fillna("").eq("")
        & register.mother_age_high.fillna("").eq("")
        & register.outcome.eq("live_birth")
        & register.figure_type.eq("reported")
        & register.period_start.str.endswith("-01-01")
        & register.period_end.str.endswith("-12-31")
        & register.period_start.ge(f"{STUDY_START_YEAR}-01-01")
    ].copy()
    deliveries = national.dated_by.eq("pregnancy_end")
    england = (
        national.nation.eq("England")
        & national.source.eq("ncardrs")
        & (
            (
                national.release.eq("ncardrs-2017")
                & national.definition.eq("ncardrs-full-2015-17")
            )
            | (
                national.release.eq("ncardrs-2023")
                & national.definition.eq("ncardrs-including-partial")
            )
        )
    )
    wales = national.nation.eq("Wales") & national.source.eq("caris")
    scotland = national.nation.eq("Scotland") & (
        (national.source.eq("sliccd") & national.period_end.lt("2021-01-01"))
        | (national.source.eq("cardriss") & national.period_start.ge("2021-01-01"))
    )
    diagnosis = national.dated_by.eq("diagnosis") & (
        (national.nation.eq("England and Wales") & national.release.eq("ndscr-2013"))
        | (national.nation.eq("England") & national.release.eq("ncardrs-2015"))
        | (
            national.nation.eq("Northern Ireland")
            & national.definition.eq("devlin-neonatal")
        )
    )
    selected = national.loc[(deliveries & (england | wales | scotland)) | diagnosis]
    keys = ["nation", "period_start", "period_end", "definition"]
    for _, cohort in selected.groupby(keys):
        check_publication_order(cohort.published)
    # CARIS distributed updated workbooks on the same release date.
    return (
        selected.assign(restated=selected.vintage.eq("restated"))
        .sort_values(["published", "restated", "release"])
        .drop_duplicates(keys, keep="last")
    )


def compare_births(register: pd.DataFrame, expected: pd.DataFrame) -> pd.DataFrame:
    """Use each published period in full. Leave diagnosis-based ratios missing."""
    estimates = expected.set_index(["nation", "year"])
    if not estimates.index.is_unique:
        raise ValueError("Expected births must have one row per nation and year")
    records = []
    for row in _selected_counts(register).to_dict("records"):
        start, end = int(row["period_start"][:4]), int(row["period_end"][:4])
        # Selecting explicit keys also rejects a missing year in the middle of a period.
        keys = [(row["nation"], year) for year in range(start, end + 1)]
        matched = estimates.loc[keys]
        values = matched.expected_live_births.to_numpy(dtype=float)
        if not np.all(np.isfinite(values) & (values > 0)):
            raise ValueError(
                f"Expected births missing or non-positive for {row['nation']}, {start} to {end}"
            )
        expected_count = values.sum()
        population_births = int(matched.live_births.sum())
        register_births = (
            int(row["denominator"])
            if pd.notna(row["denominator"])
            and row["denominator"] != ""
            and row["denominator_type"] == "live_births"
            else None
        )
        recorded = int(row["count"])
        if row["dated_by"] == "diagnosis":
            basis = "diagnosis_period_only"
        elif row["nation"] == "Scotland":
            basis = "registration_year_proxy"
        elif register_births is not None and register_births != population_births:
            basis = "birth_year_totals_differ"
        else:
            basis = "birth_year"
        records.append(
            {
                "nation": row["nation"],
                "period_start": row["period_start"],
                "period_end": row["period_end"],
                "period_type": "annual" if start == end else "pooled",
                "source": row["source"],
                "release": row["release"],
                "vintage": row["vintage"],
                "definition": row["definition"],
                "dated_by": row["dated_by"],
                "location": row["location"],
                "recorded_live_births": recorded,
                "expected_live_births": expected_count,
                "recorded_to_expected": None
                if basis == "diagnosis_period_only"
                else recorded / expected_count,
                "comparison_basis": basis,
                "register_all_live_births": register_births,
                "population_live_births": population_births,
                "denominator_check": denominator_check(
                    register_births, population_births
                ),
            }
        )
    return (
        pd.DataFrame(records, columns=COMPARISON_COLUMNS)
        .astype({"register_all_live_births": "Int64"})
        .sort_values(["nation", "period_start", "period_end"], ignore_index=True)
    )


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


def rescale_register_totals(rows: pd.DataFrame) -> pd.DataFrame:
    """Retain the national expected risk per birth for each target nation and year."""
    selected = rows.nation.isin(["Wales", "Scotland"])
    totals = rows.loc[selected, ["population_live_births", "register_all_live_births"]]
    values = totals.to_numpy(dtype=float, na_value=np.nan)
    if not np.all(np.isfinite(values) & (values > 0)):
        raise ValueError(
            "Rescaling needs both positive birth totals for each selected year"
        )
    factor = pd.Series(1.0, index=rows.index)
    factor.loc[selected] = (
        totals.register_all_live_births / totals.population_live_births
    )
    expected = rows.expected_live_births * factor
    return rows.assign(
        population_expected_live_births=rows.expected_live_births,
        population_recorded_to_expected=rows.recorded_to_expected,
        expected_scale=factor,
        expected_live_births=expected,
        recorded_to_expected=rows.recorded_to_expected.where(
            ~selected, rows.recorded_live_births / expected
        ),
    )
