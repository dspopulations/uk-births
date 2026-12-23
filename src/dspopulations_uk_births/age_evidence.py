# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Register expectations that match the published counts of births to older mothers.

The Welsh and Scottish registers cover slightly different births from the national
tables. Published counts of births to mothers aged 35 or over set bounds on the
register's own age distribution. Missing ages and stillbirths make them bounds.
"""

from collections.abc import Iterable, Iterator
from itertools import product

import numpy as np
import pandas as pd
from scipy.optimize import brentq

from dspopulations_uk_births.annual_expected import Allocation, annual_age_profiles
from dspopulations_uk_births.maternal_age_sensitivity import risk_profiles
from dspopulations_uk_births.paths import DATA_DIR, RAW_DIR
from dspopulations_uk_births.register_age import SHAPES, age_shares
from dspopulations_uk_births.sources import check_raw_file

WELSH = RAW_DIR / "ncchd/maternity-and-birth-statistics-2020.ods"
EARLY_AGES = RAW_DIR / "sliccd/2025-02-25-maternal-age.xlsx"
EARLY_TOTALS = RAW_DIR / "sliccd/2025-02-25.xlsx"
SCOTTISH = RAW_DIR / "cardriss/2026-10-27.xlsx"
WORKBOOKS = (WELSH, EARLY_AGES, EARLY_TOTALS, SCOTTISH)

FRACTIONS = ((0.0, 0.0), (0.5, 0.5), (1.0, 1.0), (0.0, 1.0), (1.0, 0.0))
"""Positions between the lower (0) and upper (1) bound in the first and last year."""

WELSH_2015 = ("proxy", "national")
"""Source of the 2015 Welsh ages. The Welsh maternity table and the register give
different birth totals in 2015. ``proxy`` still applies the table's bounds to the
register. ``national`` keeps the ages of all Welsh births."""


def _welsh_bounds() -> list[tuple]:
    check_raw_file(WELSH, "ncchd")
    table = pd.read_excel(WELSH, "Annex_Table_27", header=None, engine="calamine")
    if table.iloc[10:14, 0].tolist() != [
        "35-39",
        "40-44",
        "45 or over",
        "All ages (a)",
    ]:
        raise ValueError(f"{WELSH}: unexpected age labels in Annex_Table_27!A11:A14")
    records = []
    for col in range(5, 11):
        year = int(table.iloc[2, col])
        live = int(table.iloc[13, col])
        older = int(table.iloc[10:13, col].sum())
        unknown = live - int(table.iloc[5:13, col].sum())
        records.append(("Wales", year, live, older, older + unknown, unknown, 0))
    return records


def _sliccd_bounds() -> list[tuple]:
    check_raw_file(EARLY_AGES, "sliccd")
    check_raw_file(EARLY_TOTALS, "sliccd")
    ages = pd.read_excel(EARLY_AGES, "Total No of births", engine="calamine").set_index(
        "year"
    )
    totals = pd.read_excel(EARLY_TOTALS, "Live and Stillbirths", engine="calamine")
    totals.columns = totals.columns.str.strip()
    records = []
    for _, row in totals.iterrows():
        year = int(row["Year"])
        if year > 2020:
            continue
        total = int(ages.loc[year, "All"])
        live = int(row["Number of live births"])
        still = int(row["Number of stillbirths"])
        if total != live + still:
            raise ValueError(
                f"{EARLY_AGES.name}: births in {year} disagree with {EARLY_TOTALS.name}"
            )
        known = ages.loc[year, "<20":"40+"]
        older = int(known["35-39"] + known["40+"])
        unknown = int(total - known.sum())
        records.append(
            ("Scotland", year, live, older - still, older + unknown, unknown, still)
        )
    return records


def _cardriss_bounds() -> list[tuple]:
    check_raw_file(SCOTTISH, "cardriss")
    ages = pd.read_excel(SCOTTISH, "Table 4a Maternal Age", header=6, engine="calamine")
    totals = pd.read_excel(SCOTTISH, "Table 1c Prevalence", header=6, engine="calamine")
    by_year = totals.loc[totals.iloc[:, 3].eq("Down's syndrome")].groupby(
        "Year pregnancy ended"
    )
    records = []
    for year, group in ages.loc[ages.iloc[:, 2].eq("All conditions")].groupby(
        "Year pregnancy ended"
    ):
        births = by_year.get_group(year)[
            ["Total births", "Live births"]
        ].drop_duplicates()
        if len(births) != 1:
            raise ValueError(
                f"{SCOTTISH.name}: expected one pair of birth totals in {year}"
            )
        total, live = births.iloc[0].astype(int)
        known = group.set_index(group.columns[1])["Total births"].astype(int)
        older = known[["35-39 years", "40 years plus"]].sum()
        unknown, still = total - known.sum(), total - live
        records.append(
            ("Scotland", year, live, older - still, older + unknown, unknown, still)
        )
    return records


def published_bounds() -> pd.DataFrame:
    """Return lower and upper counts of live births to mothers aged 35 or over.

    The upper count adds every birth with no stated age. The Scottish tables include
    stillbirths, so the lower count takes all of them from the older mothers.
    """
    return pd.DataFrame(
        _welsh_bounds() + _sliccd_bounds() + _cardriss_bounds(),
        columns=[
            "nation",
            "year",
            "published_live",
            "older_low",
            "older_high",
            "unknown_age",
            "stillbirths",
        ],
    ).set_index(["nation", "year"])


def evidence_scenarios(allocations: Iterable[Allocation]) -> pd.DataFrame:
    """Return the published bounds as shares of births, for each allocation and shape."""
    bounds = published_bounds().reset_index()
    bounds["published_low"] = bounds.older_low / bounds.published_live
    bounds["published_high"] = bounds.older_high / bounds.published_live
    return pd.concat(
        [
            bounds.assign(allocation=allocation, shape=shape)
            for allocation, shape in product(allocations, SHAPES)
        ]
    )


def compatible_gap(
    ages: np.ndarray, counts: np.ndarray, share: float, shape: str
) -> float:
    """Return the gap in mean age that gives this share of births at 35 or over."""

    # The two-group mixture can attain the share exactly. For the smooth tilt the
    # same target share determines a unique age weighting.
    def error(gap: float) -> float:
        return age_shares(ages, counts, gap, shape)[ages >= 35].sum() - share

    return brentq(error, -1.4, 1.4)


def evidence_exposures(
    evidence: pd.DataFrame,
    births: pd.DataFrame,
    latest: pd.DataFrame,
    *,
    welsh_2015: Iterable[str] = WELSH_2015,
) -> Iterator[tuple[Allocation, str, dict[tuple, np.ndarray]]]:
    """Yield annual expectations for each allocation and Welsh 2015 population."""
    limits = pd.read_csv(DATA_DIR / "extracted/morris-2005.csv")
    rows = latest.set_index(["nation", "year"])
    reference = evidence.set_index(["nation", "year", "allocation", "shape"])
    for allocation, welsh in product(evidence.allocation.unique(), welsh_2015):
        lookup = {}
        for info, profile in annual_age_profiles(births, RAW_DIR, allocation):
            nation, year = info["nation"], info["year"]
            if (nation, year) not in rows.index:
                continue
            row = rows.loc[(nation, year)]
            ages, values = profile.index.to_numpy(float), profile.to_numpy(float)
            risks = risk_profiles(ages, limits)
            position = list(latest.loc[latest.nation.eq(nation), "year"]).index(year)
            national_ages = nation == "England" or (
                nation == "Wales" and year == 2015 and welsh == "national"
            )
            total = (
                row.population_live_births
                if nation == "England"
                else row.register_all_live_births
            )
            shapes = ("all-ages",) if nation == "England" else SHAPES
            paths = ((0.0, 0.0),) if nation == "England" else FRACTIONS
            for shape, (start, end) in product(shapes, paths):
                shares = values / values.sum()
                if not national_ages:
                    e = reference.loc[(nation, year, allocation, shape)]
                    first, last = (2015, 2020) if nation == "Wales" else (2000, 2024)
                    fraction = start + (end - start) * (year - first) / (last - first)
                    share = e.published_low + fraction * (
                        e.published_high - e.published_low
                    )
                    gap = compatible_gap(ages, values, share, shape)
                    shares = age_shares(ages, values, gap, shape)
                for curve, risk in risks.items():
                    key = (nation, shape, start, end, allocation, curve)
                    if key not in lookup:
                        lookup[key] = np.full(latest.nation.eq(nation).sum(), np.nan)
                    lookup[key][position] = total * (shares @ risk)
        yield allocation, welsh, lookup
