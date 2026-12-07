# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Match both versions of an annual count within the same national register series."""

import numpy as np
import pandas as pd

from dspopulations_uk_births.comparison import denominator_check
from dspopulations_uk_births.schema import check_publication_order


def original_counts(
    latest: pd.DataFrame, register: pd.DataFrame
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Replace only known first publications with the same population and definition."""
    candidates = register.loc[
        (register.area.isna() | register.area.eq(""))
        & (register.mother_age_low.isna() | register.mother_age_low.eq(""))
        & (register.mother_age_high.isna() | register.mother_age_high.eq(""))
        & register.outcome.eq("live_birth")
        & register.figure_type.eq("reported")
        & register["count"].notna()
    ]
    original = latest.copy()
    audit = []
    for i, row in latest.iterrows():
        cohort = candidates.loc[
            candidates.source.eq(row.source)
            & candidates.definition.eq(row.definition)
            & candidates.period_start.eq(row.period_start)
            & candidates.period_end.eq(row.period_end)
            & candidates.dated_by.eq(row.dated_by)
        ]
        versions = cohort.loc[cohort.nation.eq(row.nation)]
        selected = versions.loc[versions.release.eq(row.release)]
        if (
            len(selected) != 1
            or int(selected["count"].iloc[0]) != row.recorded_live_births
        ):
            raise ValueError(
                f"Cannot identify selected register count for {row.nation} {row.year}"
            )
        first = versions.loc[versions.vintage.eq("first_published")]
        if len(first) > 1:
            raise ValueError(f"Ambiguous first publication for {row.nation} {row.year}")
        status = "single_version"
        change = None
        if not first.empty and first.iloc[0].release != row.release:
            entry = first.iloc[0]
            check_publication_order([entry.published, selected.iloc[0].published])
            if (
                row.vintage != "restated"
                or entry.published > selected.iloc[0].published
            ):
                raise ValueError(f"Invalid release order for {row.nation} {row.year}")
            status = "matched"
            count = int(entry["count"])
            change = row.recorded_live_births - count
            for field in ["release", "vintage", "location"]:
                original.at[i, field] = entry[field]
            original.at[i, "recorded_live_births"] = count
            original.at[i, "recorded_to_expected"] = count / row.expected_live_births
            original.at[i, "register_all_live_births"] = (
                pd.to_numeric(entry.denominator)
                if entry.denominator_type == "live_births"
                else np.nan
            )
            total = original.at[i, "register_all_live_births"]
            status_check = denominator_check(
                None if pd.isna(total) else int(total), row.population_live_births
            )
            original.at[i, "denominator_check"] = status_check
            if row.comparison_basis in ("birth_year", "birth_year_totals_differ"):
                original.at[i, "comparison_basis"] = (
                    "birth_year_totals_differ"
                    if status_check == "different"
                    else "birth_year"
                )
        elif first.empty:
            if row.vintage == "unconfirmed":
                status = "publication_history_unconfirmed"
            elif not cohort.loc[
                cohort.vintage.eq("first_published") & cohort.nation.ne(row.nation)
            ].empty:
                status = "different_population"
            else:
                raise ValueError(
                    f"No documented first publication for {row.nation} {row.year}"
                )
        audit.append(
            {
                "nation": row.nation,
                "year": row.year,
                "source": row.source,
                "definition": row.definition,
                "status": status,
                "first_release": None if first.empty else first.iloc[0].release,
                "first_location": None if first.empty else first.iloc[0].location,
                "first_count": None if first.empty else int(first.iloc[0]["count"]),
                "latest_release": row.release,
                "latest_location": row.location,
                "latest_count": row.recorded_live_births,
                "revision": change,
                "count_used_in_original_scenario": original.at[
                    i, "recorded_live_births"
                ],
            }
        )
    return original, pd.DataFrame(audit).astype(
        {"first_count": "Int64", "revision": "Int64"}
    )
