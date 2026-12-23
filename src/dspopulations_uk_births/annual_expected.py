# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Annual Morris estimates from the UK maternal-age tables."""

from collections.abc import Iterator
from pathlib import Path
from typing import Literal, get_args

import numpy as np
import pandas as pd
from python_calamine import CalamineWorkbook

from dspopulations_uk_births.expected import expected_births, morris_probability
from dspopulations_uk_births.schema import check_publication_order
from dspopulations_uk_births.sources import check_raw_file, read_sheet, whole_number
from dspopulations_uk_births.sources.ons import COMBINED
from dspopulations_uk_births.study import STUDY_START_YEAR

ONS = "ons-registrations-2025-v2"
NRS = "nrs-births-2025"
NISRA = "nisra-births-2025"
AGE = "mother_age_low"
END = "mother_age_high"


def _whole_number(value: object) -> int:
    if isinstance(value, str):
        return int(value.replace(",", ""))
    return whole_number(value, "a published birth table")


def workbooks(raw: Path) -> tuple[Path, Path]:
    """Return the ONS and NRS workbooks that ``annual_age_profiles`` reads."""
    return raw / "ons" / f"{ONS}.xlsx", raw / "nrs" / f"{NRS}.xlsx"


def _ons_summary(raw: Path) -> pd.DataFrame:
    """Table 6, column G. Select all registration types and all ages of father."""
    path = check_raw_file(workbooks(raw)[0], "ons")
    with CalamineWorkbook.from_path(path) as book:
        table = read_sheet(book, "Table_6")
    if table[5][6] != "Number of Live births":
        raise ValueError("Unexpected live birth column in ONS table 6")
    records = []
    for year, country, registration, age, father, _, count, _ in table[6:]:
        if (
            registration not in ("All registration types", "All registrations")
            or father != "All ages"
        ):
            continue
        if (
            age not in ("All ages", "40 to 44", "45 and over")
            or _whole_number(year) < STUDY_START_YEAR
        ):
            continue
        nation = COMBINED if country == "England, Wales and Elsewhere" else country
        records.append(
            (
                nation,
                _whole_number(year),
                age,
                _whole_number(count),
            )
        )
    return pd.DataFrame(records, columns=["nation", "year", "band", "count"]).pivot(
        index=["nation", "year"], columns="band", values="count"
    )


def _scottish_totals(raw: Path) -> dict[int, int]:
    path = check_raw_file(workbooks(raw)[1], "nrs")
    with CalamineWorkbook.from_path(path) as book:
        table = read_sheet(book, "Table_BT.02")
    total = next(row for row in table if row[0] == "All")
    return {
        _whole_number(year): _whole_number(value)
        for year, value in zip(table[4], total, strict=True)
        if str(year).isdecimal()
    }


def _country_counts(
    summary: pd.DataFrame, rows: pd.DataFrame, year: int, nation: str
) -> pd.DataFrame:
    """Split the district 40+ band where ONS publishes finer resident counts."""
    if not 2018 <= year <= 2023:
        return rows
    counts = summary.loc[(nation, year), ["40 to 44", "45 and over"]].to_numpy(
        dtype=int
    )
    if counts.sum() != rows.loc[rows[AGE] == 40, "births"].item():
        raise ValueError(
            f"{nation} {year}: the two older bands disagree with the district total"
        )
    extra = pd.DataFrame(
        {AGE: [40, 45], END: [44, np.nan], "births": counts, "release": ONS}
    )
    return pd.concat([rows[rows[AGE] != 40], extra], ignore_index=True)


def _distribute(
    rows: pd.DataFrame, weights: pd.Series, fallback: pd.Series
) -> pd.Series:
    """Keep single ages and distribute each grouped count in proportion to births."""
    single = rows[AGE].eq(rows[END])
    counts = rows[single].set_index(AGE)["births"].astype(float).copy()
    bands = rows.loc[~single]
    if "age_component" not in bands:
        bands = bands.assign(age_component="")
    for low, high, births, component in (
        bands[[AGE, END, "births", "age_component"]]
        .fillna({"age_component": ""})
        .itertuples(index=False, name=None)
    ):
        if not births:
            continue
        start = -np.inf if pd.isna(low) else low
        stop = np.inf if pd.isna(high) else high
        band = weights.loc[start:stop]
        if band.sum() == 0:
            band = fallback.loc[start:stop]
        if band.sum() <= 0:
            raise ValueError(f"No reference births for ages {low} to {high}")
        allocated = births * band / band.sum()
        if component == "band_remainder":
            counts = counts.add(allocated, fill_value=0)
        else:
            counts = pd.concat([counts, allocated])
    if counts.index.has_duplicates or not np.isclose(
        counts.sum(), rows.births.sum(), rtol=0, atol=1e-7
    ):
        raise ValueError("Maternal-age bands overlap or births were lost in allocation")
    return counts.sort_index()


def _ons_combined(rows: pd.DataFrame, year: int) -> pd.DataFrame:
    # The 2013 publications overlap but give finer detail at opposite ends.
    if year == 2013:
        early = rows[rows.release == "ons-ages-2000-2016"]
        later = rows[rows.release == "ons-mother-2013"]
        young = early[early[END] < 20]
        if young.births.sum() != later.loc[later[END] == 19, "births"].item():
            raise ValueError("ONS releases disagree on births under age 20 in 2013")
        return pd.concat([young, later[later[AGE] >= 20]])
    if year <= 2012:
        return rows[rows.release.str.startswith("ons-ages-")]
    series = "ons-parents-" if year <= 2022 else "ons-registrations-"
    editions = rows[rows.release.str.startswith(series)]
    check_publication_order(editions.published.unique())
    return editions[editions.published == editions.published.max()]


Allocation = Literal["standard", "scotland-nearby", "scotland-pooled"]
ALLOCATIONS: tuple[Allocation, ...] = get_args(Allocation)
"""Ways to split a published age band into single years. ``standard`` is the reference."""


def annual_age_profiles(
    births: pd.DataFrame, raw: Path, allocation: Allocation = "standard"
) -> Iterator[tuple[dict, pd.Series]]:
    """Yield each selected population and its allocated births of known age."""
    if allocation not in ALLOCATIONS:
        raise ValueError(f"Unknown age allocation: {allocation}")
    data = births.copy()
    for column in [AGE, END]:
        data[column] = pd.to_numeric(data[column].replace("", pd.NA)).astype(float)
    data[["year", "births"]] = data[["year", "births"]].astype(int)
    data = data[data.year >= STUDY_START_YEAR]
    summary = _ons_summary(raw)
    scotland_total = _scottish_totals(raw)
    scotland = data[data.release == NRS]
    # Exclude years with incomplete single-age detail from the reference pool.
    grouped_years = scotland.loc[scotland[AGE] != scotland[END], "year"]
    reference = scotland[~scotland.year.isin(grouped_years)]
    pooled = reference.groupby(AGE).births.sum()
    for year, yearly in data.groupby("year"):
        nearby = (
            reference[reference.year.between(year - 2, year + 2)]
            .groupby(AGE)
            .births.sum()
        )
        if allocation == "scotland-pooled":
            nearby = pooled
        combined = _ons_combined(yearly[yearly.nation == COMBINED], year)
        combined_weights = _distribute(combined, nearby, pooled)
        for nation, rows in yearly.groupby("nation"):
            weights = nearby
            if nation == COMBINED:
                selected = combined
                total = int(summary.at[(nation, year), "All ages"])
            elif nation in ("England", "Wales"):
                if year <= 2021:
                    release = "ons-districts-1993-2021-revised"
                elif year <= 2023:
                    release = "ons-districts-2022-2023"
                else:
                    check_publication_order(rows.published.unique())
                    release = rows.sort_values("published").release.iloc[-1]
                selected = _country_counts(
                    summary, rows[rows.release == release], year, nation
                )
                weights = combined_weights if allocation == "standard" else nearby
                total = (
                    int(summary.at[(nation, year), "All ages"])
                    if year >= 2018
                    else int(selected.births.sum())
                )
            elif nation == "Scotland":
                selected = rows[rows.release == NRS]
                total = scotland_total[year]
            elif nation == "Northern Ireland":
                release = "nisra-vs1048" if year in (2021, 2022) else NISRA
                selected = rows[rows.release == release]
                total = int(selected.births.sum())
            else:
                raise ValueError(f"No source selection for {nation}")
            ages = (
                combined_weights
                if nation == COMBINED
                else _distribute(selected, weights, pooled)
            )
            known = int(selected.births.sum())
            if known <= 0 or known > total:
                raise ValueError(f"{nation} {year}: invalid total with a stated age")
            yield (
                {
                    "nation": nation,
                    "year": year,
                    "release": " + ".join(selected.release.unique()),
                    "live_births": total,
                    "births_age_unstated": total - known,
                    "births_in_age_bands": int(
                        selected.loc[selected[AGE] != selected[END], "births"].sum()
                    ),
                },
                ages,
            )


def annual_estimates(births: pd.DataFrame, raw: Path) -> pd.DataFrame:
    """Return one estimate per available geography and year, including unknown ages."""
    estimates = []
    for metadata, ages in annual_age_profiles(births, raw):
        total = metadata["live_births"]
        known = total - metadata["births_age_unstated"]
        exact = pd.DataFrame(
            {
                AGE: ages.index,
                END: ages.index,
                "births": ages.values,
                "year": metadata["year"],
            }
        )
        known_expected = expected_births(
            exact, morris_probability, by=["year"]
        ).expected.item()
        estimates.append(
            {
                **metadata,
                "expected_known_age": known_expected,
                "expected_live_births": known_expected * total / known,
            }
        )
    return pd.DataFrame(estimates).sort_values(["year", "nation"], ignore_index=True)
