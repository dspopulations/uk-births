# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Compare the recent change in UK estimates with US birth certificate counts.

US certificates record an unknown share of live births with Down syndrome. If
that share stays constant, it cancels from every percentage change written here.
The US levels remain in units of recorded births.
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd
from dse_research_utils.environment.setup import init_script
from dse_research_utils.metadata.provenance import sha256_file
from estimate_period_contrasts import COMPONENTS, CONTRASTS, UNITS, decompose
from fit_ratio_trends import save_table

from dspopulations_uk_births.expected import morris_probability
from dspopulations_uk_births.file_io import write_text_atomically
from dspopulations_uk_births.paths import RAW_DIR, REPO_ROOT, resolve_output_root

US_COUNTS = RAW_DIR / "us-birth-certificates/2026-12-10/year_group_age_counts.csv"
US_SHA256 = "d72b3ad32e4d639773bcebbe4be415a00befc904b5959b6b196ccd09ab63fc60"
US_YEARS = range(2000, 2026)
US_GROUPS = range(1, 8)
# The UK recent comparison, then two US checks: from 2016, and through 2025.
COMPARISONS = [
    ("matched", (2015, 2020), (2021, 2023)),
    ("from 2016", (2016, 2020), (2021, 2023)),
    ("from 2016 to 2025", (2016, 2020), (2021, 2025)),
]
TREND_SPANS = [(2015, 2023), (2016, 2023), (2016, 2025)]
MEASURES = ["earlier", "later", "change", *COMPONENTS, "age and total births"]
SHARES = ["change", *COMPONENTS]
SPLIT_COLUMNS = [
    "country",
    "population",
    "comparison",
    "earlier_start",
    "earlier_end",
    "later_start",
    "later_end",
    "measure",
    "unit",
    "value",
    "percent_of_earlier",
    "recording_min_percent",
    "recording_max_percent",
]
ANNUAL = [
    "live_births",
    "count",
    "prevalence_per_10000",
    "expected_per_10000",
    "ratio_to_expected",
]


def us_counts(path: Path = US_COUNTS) -> pd.DataFrame:
    """Read the US counts and check that they use the UK Morris curve."""
    if sha256_file(path) != US_SHA256:
        raise ValueError(f"Unexpected US counts file: {path}")
    counts = pd.read_csv(path)
    keys = counts[["year", "group_code", "age"]]
    if (
        keys.duplicated().any()
        or set(counts.year) != set(US_YEARS)
        or not set(counts.group_code) <= set(US_GROUPS)
    ):
        raise ValueError("Unexpected US count cells")
    if not (
        counts.births.eq(counts.known + counts.unknown).all()
        and counts.recorded.eq(counts.confirmed + counts.pending).all()
        and counts.recorded.le(counts.known).all()
    ):
        raise ValueError("US counts do not add up within each cell")
    # Single maternal ages must give the same expectation as the UK calculation.
    single = counts.loc[counts.age.between(20, 44)]
    np.testing.assert_allclose(
        single.expected,
        single.known * morris_probability(single.age.to_numpy(float)),
        rtol=1e-9,
    )
    return counts


def us_factors(
    counts: pd.DataFrame, period: tuple[int, int], by_group: bool
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Births per year, age-based rate and ratio to it, as in the UK calculation."""
    start, end = period
    rows = counts.loc[counts.year.between(start, end)]
    population = rows.group_code if by_group else pd.Series(0, index=rows.index)
    # Group 6 starts in 2014, so a group must appear in every year it is summed over.
    populations = list(US_GROUPS) if by_group else [0]
    if set(zip(population, rows.year, strict=True)) != {
        (group, year) for group in populations for year in range(start, end + 1)
    }:
        raise ValueError(f"US period {period} lacks a population in some years")
    totals = rows.groupby(population)[["births", "known", "recorded", "expected"]].sum()
    # Births with an unknown status are assumed to share the known-status rates.
    return (
        totals.births.to_numpy(float)[:, None] / (end - start + 1),
        (totals.expected / totals.known).to_numpy()[:, None],
        (totals.recorded / totals.expected).to_numpy()[:, None],
    )


def us_split(counts: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for population, by_group in [("one population", False), ("seven groups", True)]:
        for label, earlier, later in COMPARISONS:
            result = decompose(
                us_factors(counts, earlier, by_group),
                us_factors(counts, later, by_group),
            )[..., 0]
            for unit, values in zip(UNITS, result.T, strict=True):
                for measure, value in zip(MEASURES, values, strict=True):
                    rows.append(
                        ("US", population, label, *earlier, *later, measure, unit)
                        + (value, 100 * value / values[0], np.nan, np.nan)
                    )
    return pd.DataFrame(rows, columns=SPLIT_COLUMNS)


def uk_split(root: Path) -> pd.DataFrame:
    """The paper's recent UK contrast, with percentage ranges across recording paths."""
    name, earlier, later = CONTRASTS[1]
    if (name, earlier, later) != ("recent", *COMPARISONS[0][1:]):
        raise ValueError("The US comparison no longer matches the UK periods")
    contrasts = pd.read_csv(root / "period-contrasts/contrasts.csv")
    uk = contrasts.loc[
        contrasts.scope.eq("UK")
        & contrasts.contrast.eq(name)
        & contrasts.statistic.eq("estimate")
        & contrasts.family.isin(["reference", "recording paths"])
    ]
    table = uk.pivot(
        index=["family", "scenario", "unit"], columns="measure", values="value"
    )
    if len(table.loc["recording paths"]) != 2 * 32:
        raise ValueError("Expected 32 recording paths in each unit")
    np.testing.assert_allclose(table[list(COMPONENTS)].sum(axis=1), table.change)
    share = 100 * table[SHARES].div(table.earlier, axis=0)
    paths = share.loc["recording paths"].groupby("unit").agg(["min", "max"])
    rows = []
    for unit in UNITS:
        reference = table.loc[("reference", "reference", unit)]
        for measure in MEASURES:
            low = high = np.nan
            if measure in SHARES:
                low, high = paths.loc[unit, measure]
            rows.append(
                ("UK", "four nations", "matched", *earlier, *later, measure, unit)
                + (reference[measure], 100 * reference[measure] / reference.earlier)
                + (low, high)
            )
    return pd.DataFrame(rows, columns=SPLIT_COLUMNS)


def annual(root: Path, counts: pd.DataFrame) -> pd.DataFrame:
    """UK reference estimates and US recorded births by year, on the same measures."""
    births = pd.read_csv(root / "register-completeness/uk-births.csv")
    uk = (
        births.loc[
            births.scenario.eq("reference")
            & births.start_year.eq(births.end_year)
            & births.start_year.ge(2015)
        ]
        .set_index("start_year")
        .sort_index()
    )
    inputs = pd.read_csv(root / "register-completeness/population-inputs.csv")
    central = inputs.loc[inputs.curve.eq("central") & inputs.year.ge(2015)]
    if not central.groupby("year").nation.nunique().eq(4).all():
        raise ValueError("Expected four national expectations in each recent year")
    expected = central.groupby("year").expected.sum()
    if list(uk.index) != list(range(2015, 2024)) or not set(uk.index) <= set(
        expected.index
    ):
        raise ValueError("Expected UK estimates and expectations for 2015 to 2023")
    expected = expected.loc[uk.index]
    us = (
        counts.loc[counts.year.ge(2015)]
        .groupby("year")[["births", "known", "recorded", "expected"]]
        .sum()
    )
    frames = [
        pd.DataFrame(
            {
                "country": "UK",
                "year": uk.index,
                "live_births": uk.uk_live_births.to_numpy(),
                "count": uk.uk_estimated_actual.to_numpy(),
                "expected": expected.to_numpy(),
            }
        ),
        pd.DataFrame(
            {
                "country": "US",
                "year": us.index,
                "live_births": us.births.to_numpy(),
                # Scale recorded births among known-status births to all births.
                "count": (us.recorded * us.births / us.known).to_numpy(),
                "expected": (us.expected * us.births / us.known).to_numpy(),
            }
        ),
    ]
    result = pd.concat(frames, ignore_index=True)
    result["prevalence_per_10000"] = 1e4 * result["count"] / result.live_births
    result["expected_per_10000"] = 1e4 * result.expected / result.live_births
    result["ratio_to_expected"] = result["count"] / result.expected
    return result


def trends(table: pd.DataFrame) -> pd.DataFrame:
    """Least-squares change in the logarithm of each annual measure."""
    rows = []
    for country, frame in table.groupby("country"):
        series = frame.set_index("year")
        for start, end in TREND_SPANS:
            if not {start, end} <= set(series.index):
                continue
            years = series.loc[start:end]
            for measure in ANNUAL:
                slope = np.polyfit(years.index, np.log(years[measure]), 1)[0]
                rows.append((country, start, end, measure, 100 * np.expm1(slope)))
    return pd.DataFrame(
        rows, columns=["country", "start", "end", "measure", "percent_per_year"]
    )


def levels(table: pd.DataFrame) -> pd.DataFrame:
    """Pooled levels, and the US recording share that would match the UK ratio."""
    rows = []
    for _, earlier, later in COMPARISONS[:1]:
        for start, end in (earlier, later):
            pooled = (
                table.loc[table.year.between(start, end)]
                .groupby("country")[["live_births", "count", "expected"]]
                .sum()
            )
            ratio = pooled["count"] / pooled.expected
            for country in ("UK", "US"):
                rows.append(
                    (
                        country,
                        start,
                        end,
                        pooled.loc[country, "live_births"] / (end - start + 1),
                        pooled.loc[country, "count"] / (end - start + 1),
                        1e4
                        * pooled.loc[country, "count"]
                        / pooled.loc[country, "live_births"],
                        1e4
                        * pooled.loc[country, "expected"]
                        / pooled.loc[country, "live_births"],
                        ratio[country],
                        ratio["US"] / ratio["UK"],
                    )
                )
    return pd.DataFrame(
        rows,
        columns=[
            "country",
            "start",
            "end",
            "live_births_per_year",
            "count_per_year",
            "prevalence_per_10000",
            "expected_per_10000",
            "ratio_to_expected",
            "us_share_matching_uk_ratio",
        ],
    )


def check_uk_periods(split: pd.DataFrame, level: pd.DataFrame) -> None:
    """The contrast file has no years, so match it to the annual estimates."""
    contrast = split.loc[
        split.country.eq("UK")
        & split.unit.eq(UNITS[0])
        & split.measure.isin(["earlier", "later"])
    ].value.to_numpy(float)
    pooled = level.loc[level.country.eq("UK"), "count_per_year"].to_numpy(float)
    if not np.allclose(contrast, pooled, rtol=1e-9):
        raise ValueError("The UK contrasts and annual estimates cover different years")


def main():
    init_script()
    root = resolve_output_root() / "uk-reductions"
    counts = us_counts()
    split = pd.concat([uk_split(root), us_split(counts)], ignore_index=True)
    table = annual(root, counts)
    level = levels(table)
    check_uk_periods(split, level)
    out = resolve_output_root() / "us-comparison"
    out.mkdir(parents=True, exist_ok=True)
    save_table(split, out / "period-split.csv")
    save_table(table, out / "annual.csv")
    save_table(trends(table), out / "trends.csv")
    save_table(level, out / "levels.csv")
    files = [
        US_COUNTS,
        root / "period-contrasts/contrasts.csv",
        root / "period-contrasts/manifest.json",
        root / "register-completeness/uk-births.csv",
        root / "register-completeness/population-inputs.csv",
        root / "register-completeness/manifest.json",
        Path(__file__),
        REPO_ROOT / "scripts/estimate_period_contrasts.py",
        REPO_ROOT / "src/dspopulations_uk_births/expected.py",
        REPO_ROOT / "uv.lock",
    ]
    write_text_atomically(
        out / "manifest.json",
        json.dumps({"sha256": {str(p): sha256_file(p) for p in files}}, indent=2)
        + "\n",
    )
    print(f"Wrote the comparison to {out}")


if __name__ == "__main__":
    main()
