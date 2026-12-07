# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Build the manuscript tables and Figure 1 from the UK analysis outputs."""

import json
from itertools import groupby

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from dse_research_utils.environment.setup import init_script
from dse_research_utils.metadata.provenance import sha256_file
from estimate_register_adjusted_births import (
    BIRTH_PERIODS,
    LINKED_YEARS,
    LONG_OVERLAP,
    PATHS,
    POOLED,
    SOURCES,
    with_prevalence,
)
from fit_ratio_trends import save_table

from dspopulations_uk_births.file_io import write_atomically, write_text_atomically
from dspopulations_uk_births.paths import DATA_DIR, REPO_ROOT, resolve_output_root
from dspopulations_uk_births.plot_colours import ESTIMATED_COLOUR

PAPER = REPO_ROOT / "docs/paper"
YEARS = range(1989, 2024)
SUMMARIES = [(2015, 2020), (2021, 2023)]
SERIES = BIRTH_PERIODS
PERIODS = [*SERIES, *SUMMARIES]
KEY = ["start_year", "end_year"]
# The text under Table 1 describes the definition and date rule for each label.
RELEASES = {
    (
        "ncardrs-2015",
        "ncardrs-cytogenetic-diagnosis",
        "diagnosis",
    ): "PHE diagnosis year",
    ("ndscr-2013", "ndscr-2013", "diagnosis"): "NDSCR 2013",
    ("ncardrs-2017", "ncardrs-full-2015-17", "pregnancy_end"): "NCARDRS 2017",
    ("ncardrs-2023", "ncardrs-including-partial", "pregnancy_end"): "NCARDRS 2023",
    ("caris-2022-screening", "caris-screening-table", "pregnancy_end"): "CARIS 2022",
    ("sliccd-2025-02-25", "sliccd-q90", "pregnancy_end"): "SLiCCD Feb 2025",
    ("cardriss-2026-10-27", "cardriss-q90", "pregnancy_end"): "CARDRISS Oct 2026",
}
VINTAGES = {
    "first_published": "first",
    "restated": "restated",
    "unconfirmed": "unverified",
}


def years_label(start, end):
    if start == end and start < LINKED_YEARS.start:
        return f"{start} (diagnosis year)"
    if start == end == 2014:
        return "2014 (adjusted)"
    return str(start) if start == end else f"{start}–{end}"


def coverage_rows(populations, comparisons):
    # Recover the vintage of the precise count used, including both original and restated years.
    keys = [
        "year",
        "nation",
        "source",
        "release",
        "definition",
        "dated_by",
        "recorded_live_births",
    ]
    annual = comparisons.loc[comparisons.period_type.eq("annual")].copy()
    annual["year"] = annual.period_start.str[:4].astype(int)
    covered = populations.dropna(subset=["recorded_live_births"]).merge(
        annual[[*keys, "vintage"]], on=keys, how="left", validate="one_to_one"
    )
    covered["label"] = [
        "Doidge 2020 (S3)"
        if r.release == "doidge-2020"
        else f"{RELEASES[r.release, r.definition, r.dated_by]} ({VINTAGES[r.vintage]})"
        for r in covered.itertuples()
    ]
    by_year = covered.pivot(index="year", columns="nation", values="label").loc[
        list(YEARS)
    ]
    both = by_year["England and Wales"].notna()
    by_year.loc[both, "England"] = by_year.loc[both, "England and Wales"]
    by_year.loc[both, "Wales"] = "With England"
    labels = by_year[["England", "Wales", "Scotland"]].fillna("None")
    expected = populations.groupby("year").expected.sum()
    covered_expected = covered.groupby("year").expected.sum()
    rows = []
    for start, end in [*POOLED, *((y, y) for y in YEARS if y >= LINKED_YEARS.start)]:
        # Split a period if a register or count version changed within it.
        for registers, group in groupby(
            labels.loc[start:end].itertuples(), key=lambda row: tuple(row[1:])
        ):
            years = [row.Index for row in group]
            share = 100 * covered_expected.loc[years].sum() / expected.loc[years].sum()
            rows.append([years_label(years[0], years[-1]), *registers, f"{share:.1f}%"])
    return rows


def linked_nation_rows(populations, components, table):
    """Show each national contribution for the linkage years and both 2014 adjustments."""
    annual = table.loc[table.start_year.between(LINKED_YEARS.start, 2014)]
    rows = []
    for r in annual.itertuples():
        year = r.start_year
        part = components.loc[components.start_year.eq(year)]
        path = np.where(part.source.eq("ncardrs"), r.scenario, "reference")
        covered = part.loc[part.path.eq(path), ["source", "covered_actual"]]
        g = (
            populations.loc[populations.year.eq(year)]
            .merge(covered, on="source", how="left", validate="many_to_one")
            .set_index("nation")
        )
        known = g.covered_actual.notna()
        required = {"England", "Scotland"} if year >= 2000 else {"England"}
        if set(g.index[known]) != required:
            raise ValueError(f"Unexpected nations with birth-year evidence in {year}")
        ratio = g.covered_actual.sum() / g.loc[known, "expected"].sum()
        estimates = g.covered_actual.fillna(g.expected * ratio)
        np.testing.assert_allclose(estimates.sum(), r.uk_estimated_actual)
        np.testing.assert_allclose(estimates[~known].sum(), r.missing)
        recorded = g.at["Scotland", "recorded_live_births"]
        rows.append(
            [
                "2014 (sensitivity)"
                if r.scenario == LONG_OVERLAP
                else years_label(year, year),
                f"{estimates['England']:,.0f}",
                "·" if pd.isna(recorded) else f"{recorded:,.0f}",
                f"{estimates['Scotland']:,.0f}",
                f"{estimates['Wales']:,.0f}",
                f"{estimates['Northern Ireland']:,.0f}",
                f"{estimates.sum():,.0f}",
            ]
        )
    return rows


def results_by_period(populations, scenarios, births):
    reference = scenarios.loc[scenarios.scenario.eq("reference")].set_index(KEY)
    index = pd.MultiIndex.from_tuples(PERIODS, names=KEY)
    if not reference.index.is_unique or set(reference.index) != set(PERIODS):
        raise ValueError("Unexpected UK reference periods")
    table = reference.reindex(index).copy()
    # Check the birth denominators against the national population series.
    totals = with_prevalence(
        table[["uk_estimated_actual"]].reset_index(), births
    ).set_index(KEY)
    np.testing.assert_array_equal(
        totals.loc[reference.index, "uk_live_births"], reference.uk_live_births
    )
    np.testing.assert_allclose(
        totals.uk_prevalence_per_10000, table.uk_prevalence_per_10000
    )
    table["uk_live_births"] = totals.uk_live_births
    table["missing"] = table.uk_estimated_actual - table.covered_actual
    # Keep England's 2014 diagnosis-year count apart from the Scottish birth-year count.
    english_2014 = populations.year.eq(2014) & populations.nation.eq("England")
    annual = (
        populations.assign(
            recorded_live_births=populations.recorded_live_births.mask(english_2014)
        )
        .groupby("year")[["expected", "recorded_live_births"]]
        .sum(min_count=1)
    )
    for start, end in PERIODS:
        sums = annual.loc[start:end].sum(min_count=1)
        table.loc[(start, end), ["expected", "recorded"]] = sums.to_numpy()

    choices = scenarios.loc[scenarios[list(SOURCES)].isin(PATHS).all(axis=1)]
    values = ["uk_per_year", "uk_prevalence_per_10000"]
    distribution = choices.groupby(KEY)[values]
    path_counts = choices.groupby(KEY).scenario.nunique()
    if (
        set(path_counts.index) != set(reference.index)
        or not path_counts.eq(32).all()
        or choices.duplicated(KEY + ["scenario"]).any()
        or choices[values].isna().any().any()
    ):
        raise ValueError("Expected all 32 recording scenarios in each estimated period")
    table[["low", "low_rate"]] = distribution.min()
    table[["high", "high_rate"]] = distribution.max()
    table = table.reset_index()
    alt = scenarios.loc[scenarios.scenario.eq(LONG_OVERLAP)].copy()
    if list(zip(alt.start_year, alt.end_year, strict=True)) != [(2014, 2014)]:
        raise ValueError("Expected one long-overlap sensitivity estimate for 2014")
    ref = table.loc[table.start_year.eq(2014)].iloc[0]
    alt["missing"] = alt.uk_estimated_actual - alt.covered_actual
    alt["expected"], alt["recorded"] = ref.expected, ref.recorded
    after_main = table.index[table.start_year.eq(2014)].item() + 1
    table = pd.concat(
        [table.iloc[:after_main], alt, table.iloc[after_main:]], ignore_index=True
    )
    table["recorded_label"] = table.recorded.map(lambda x: f"{x:,.0f}")
    diagnosis_count = populations.loc[english_2014, "recorded_live_births"].item()
    table.loc[table.start_year.eq(2014), "recorded_label"] = (
        f"{diagnosis_count:.0f} E / {ref.recorded:.0f} S"
    )
    return table


def diagnosis_year_checks(populations, comparisons, linkage, table, components):
    """Apply the same pre-1998 rule through 2013, withholding later birth-year inputs."""
    diagnosed = comparisons.loc[
        comparisons.release.eq("ndscr-2013")
        & comparisons.nation.eq("England and Wales")
        & comparisons.period_type.eq("annual")
        & comparisons.dated_by.eq("diagnosis")
    ].copy()
    diagnosed["year"] = diagnosed.period_start.str[:4].astype(int)
    years = range(YEARS.start, LINKED_YEARS.stop)
    diagnosed = diagnosed.set_index("year").sort_index()
    if diagnosed.index.tolist() != list(years):
        raise ValueError("Incomplete combined England and Wales diagnosis series")
    expected = populations.pivot(index="year", columns="nation", values="expected").loc[
        years
    ]
    linkage = linkage.set_index("year")
    capture = linkage.at[1998, "completeness"]
    # The register covers both countries. Use its published comparison population
    # before transferring the ratio to the resident national populations.
    ratio = diagnosed.recorded_live_births / (capture * diagnosed.expected_live_births)
    estimates = expected.mul(ratio, axis=0)
    annual = table.loc[
        table.start_year.eq(table.end_year) & table.scenario.eq("reference")
    ].set_index("start_year")
    early = estimates.loc[
        :1997, ["England and Wales", "Scotland", "Northern Ireland"]
    ].copy()
    early["UK"] = early.sum(axis=1, skipna=False)
    np.testing.assert_allclose(early.UK, annual.loc[early.index, "uk_per_year"])
    for nation in ["Scotland", "Northern Ireland"]:
        early[f"{nation} change"] = 0.25 * early[nation]

    later = estimates.loc[
        LINKED_YEARS, ["England", "Wales", "Scotland", "Northern Ireland"]
    ]
    overlap = pd.DataFrame(
        {
            "UK diagnosis": later.sum(axis=1, skipna=False),
            "UK birth": annual.loc[later.index, "uk_per_year"],
            "England diagnosis": later.England,
            "England birth": linkage.loc[later.index, "estimated_total"],
            "Scotland diagnosis": later.Scotland,
        }
    )
    scottish = components.loc[
        components.start_year.eq(components.end_year)
        & components.source.eq("sliccd")
        & components.path.eq("reference")
    ].set_index("start_year")
    overlap["Scotland birth"] = scottish.covered_actual
    scottish_years = overlap.index.to_series().ge(2000)
    if overlap.drop(columns="Scotland birth").isna().any().any() or not overlap[
        "Scotland birth"
    ].notna().equals(scottish_years):
        raise ValueError("Incomplete birth-year check")
    return early, overlap


def scottish_scenarios(populations, table, overlap):
    """Apply each later Scottish comparison to the years without Scottish counts."""
    scotland = populations.loc[populations.nation.eq("Scotland")].set_index("year")
    england = populations.loc[populations.nation.eq("England")].set_index("year")
    years = range(1989, 2000)
    annual = table.loc[
        table.start_year.eq(table.end_year) & table.scenario.eq("reference")
    ].set_index("start_year")
    uk = (
        annual.loc[years, ["uk_per_year"]]
        .rename(columns={"uk_per_year": "UK reference"})
        .rename_axis("year")
    )
    uk_expected = populations.groupby("year").expected.sum()
    scottish_reference = (
        uk["UK reference"] * scotland.loc[years, "expected"] / uk_expected.loc[years]
    )
    other_nations = uk["UK reference"] - scottish_reference
    checks = []
    for end in (2013, 2004):
        period = range(2000, end + 1)
        later = overlap.loc[period]
        expected = scotland.loc[period, "expected"]
        english_prediction = (
            later["England birth"] * expected / england.loc[period, "expected"]
        )
        adjusted = later["Scotland birth"].sum(skipna=False)
        diagnosis_factor = adjusted / later["Scotland diagnosis"].sum(skipna=False)
        birth_factor = adjusted / english_prediction.sum(skipna=False)
        fixed_ratio = adjusted / expected.sum(skipna=False)
        if not np.isfinite([diagnosis_factor, birth_factor, fixed_ratio]).all():
            raise ValueError(f"Incomplete Scottish comparison for 2000 to {end}")
        # The reference changes from England and Wales diagnosis years to
        # Doidge's English birth years in 1998. Match that change of source.
        relative = scottish_reference * np.where(
            uk.index < LINKED_YEARS.start, diagnosis_factor, birth_factor
        )
        uk[f"Relative 2000–{end}"] = other_nations + relative
        uk[f"Fixed 2000–{end}"] = (
            other_nations + scotland.loc[years, "expected"] * fixed_ratio
        )
        checks.append(
            {
                "start_year": 2000,
                "end_year": end,
                "recorded": scotland.loc[period, "recorded_live_births"].sum(
                    skipna=False
                ),
                "adjusted": adjusted,
                "age_expected": expected.sum(),
                "diagnosis_prediction": later["Scotland diagnosis"].sum(),
                "english_birth_prediction": english_prediction.sum(),
                "diagnosis_factor": diagnosis_factor,
                "birth_factor": birth_factor,
                "fixed_ratio": fixed_ratio,
            }
        )
    return uk, pd.DataFrame(checks)


def northern_ireland_scenarios(populations, table, observations):
    """Replace only the Northern Irish contribution, using the pooled neonatal count."""
    cases = observations.loc[
        observations.release.eq("devlin-2004-05")
        & observations.definition.eq("devlin-neonatal")
        & observations.outcome.eq("live_birth")
        & observations.figure_type.eq("reported")
        & observations.period_start.eq("1997-01-01")
        & observations.period_end.eq("2001-12-31"),
        "count",
    ].item()
    years = range(1989, 2002)
    expected = populations.pivot(index="year", columns="nation", values="expected").loc[
        years
    ]
    annual = table.loc[
        table.scenario.eq("reference") & table.start_year.eq(table.end_year)
    ].set_index("start_year")
    result = pd.DataFrame(
        {
            "UK reference": annual.loc[years, "uk_per_year"],
            "NI age-expected": expected["Northern Ireland"],
        }
    )
    # NI takes the covered nations' ratio in each reference year, including
    # the change in English data in 1998 and the addition of Scotland in 2000.
    result["NI reference"] = (
        result["UK reference"] * result["NI age-expected"] / expected.sum(axis=1)
    )
    if result.isna().any().any() or not result.gt(0).all().all() or not cases > 0:
        raise ValueError("Incomplete inputs for Northern Ireland sensitivity checks")
    period = result.loc[1997:2001]
    relative_multiplier = cases / period["NI reference"].sum()
    fixed_ratio = cases / period["NI age-expected"].sum()
    result["NI relative"] = result["NI reference"] * relative_multiplier
    result["NI fixed ratio"] = result["NI age-expected"] * fixed_ratio
    other_nations = result["UK reference"] - result["NI reference"]
    result["UK relative"] = other_nations + result["NI relative"]
    result["UK fixed ratio"] = other_nations + result["NI fixed ratio"]
    np.testing.assert_allclose(
        result.loc[1997:2001, ["NI relative", "NI fixed ratio"]].sum(), cases
    )
    return result.rename_axis("year"), relative_multiplier, fixed_ratio


def joint_nation_scenarios(scottish_uk, ni):
    """Replace the NI contribution in each unrounded Scottish UK scenario."""
    years = range(1989, 1998)
    scottish_uk = scottish_uk.loc[years]
    ni = ni.loc[years]
    np.testing.assert_allclose(scottish_uk["UK reference"], ni["UK reference"])
    ni_relative_change = ni["NI relative"] - ni["NI reference"]
    ni_fixed_change = ni["NI fixed ratio"] - ni["NI reference"]
    periods = []
    for end in (2013, 2004):
        relative = scottish_uk[f"Relative 2000–{end}"]
        fixed = scottish_uk[f"Fixed 2000–{end}"]
        periods.append(
            pd.DataFrame(
                {
                    "UK reference": scottish_uk["UK reference"],
                    "Both relative": relative + ni_relative_change,
                    "Scotland relative, NI fixed": relative + ni_fixed_change,
                    "Scotland fixed, NI relative": fixed + ni_relative_change,
                    "Both fixed": fixed + ni_fixed_change,
                }
            )
        )
    return pd.concat(
        periods, keys=["2000–2013", "2000–2004"], names=["Scottish period", "year"]
    )


def joint_nation_table(joint):
    long_period = joint.loc["2000–2013"]
    short_period = joint.loc["2000–2004"]
    scenarios = long_period.columns.drop("UK reference")
    rows = []
    for year, estimates in long_period.iterrows():
        row = [str(year), f"{estimates['UK reference']:,.0f}"]
        for scenario in scenarios:
            row.append(
                f"{estimates[scenario]:,.0f} / {short_period.at[year, scenario]:,.0f}"
            )
        rows.append(row)
    return markdown_table(["Diagnosis year", "UK reference", *scenarios], rows, 1)


def pooled_joint_comparison(
    populations, table, scottish_checks, ni_multiplier, ni_ratio
):
    """Apply the missing-nation assumptions to whole diagnosis periods before comparison."""
    baseline = table.loc[table.scenario.eq("reference")].set_index(KEY)
    rows = []
    for start, end in POOLED:
        ref = baseline.loc[(start, end)]
        expected = (
            populations.loc[populations.year.between(start, end)]
            .groupby("nation")
            .expected.sum()
        )
        covered = ref.covered_actual
        pooled_ratio = covered / expected["England and Wales"]
        sc_ref = pooled_ratio * expected["Scotland"]
        ni_ref = pooled_ratio * expected["Northern Ireland"]
        np.testing.assert_allclose(covered + sc_ref + ni_ref, ref.uk_estimated_actual)
        totals = {("Reference", "Reference", "n/a"): ref.uk_estimated_actual}
        for check in scottish_checks.itertuples():
            period = f"{check.start_year}–{check.end_year}"
            scotland = {
                "Relative": sc_ref * check.diagnosis_factor,
                "Fixed": expected["Scotland"] * check.fixed_ratio,
            }
            northern_ireland = {
                "Relative": ni_ref * ni_multiplier,
                "Fixed": expected["Northern Ireland"] * ni_ratio,
            }
            for sc_method, scottish in scotland.items():
                for ni_method, northern_irish in northern_ireland.items():
                    totals[sc_method, ni_method, period] = (
                        covered + scottish + northern_irish
                    )
        for (sc_method, ni_method, period), total in totals.items():
            rows.append(
                {
                    "Scotland": sc_method,
                    "NI": ni_method,
                    "Scottish period": period,
                    "start_year": start,
                    "end_year": end,
                    "estimated_births": total,
                    "all_live_births": ref.uk_live_births,
                    "births_per_year": total / (end - start + 1),
                    "per_10000": 10000 * total / ref.uk_live_births,
                }
            )
    return pd.DataFrame(rows)


def pooled_joint_table(pooled):
    keys = ["Scotland", "NI", "Scottish period"]
    first = pooled.loc[pooled.start_year.eq(1989)].set_index(keys)
    last = pooled.loc[pooled.start_year.eq(1995)].set_index(keys).loc[first.index]
    change = (
        last[["births_per_year", "per_10000"]] - first[["births_per_year", "per_10000"]]
    )
    rows = []
    for key in first.index:
        row = list(key)
        for measure, digits in [("births_per_year", 1), ("per_10000", 2)]:
            row.extend(
                f"{frame.at[key, measure]:.{digits}f}"
                for frame in (first, last, change)
            )
        rows.append(row)
    return markdown_table(
        [
            *keys,
            "Births/year 1989–94",
            "Births/year 1995–97",
            "Change/year",
            "Per 10,000 1989–94",
            "Per 10,000 1995–97",
            "Change/10,000",
        ],
        rows,
        3,
    )


def diagnosis_year_tables(early, overlap):
    def limits(total, change):
        return f"{total - change:,.0f}–{total + change:,.0f}"

    rows = []
    for year, r in early.iterrows():
        scotland, ni = r["Scotland change"], r["Northern Ireland change"]
        rows.append(
            [
                str(year),
                f"{r['Scotland']:.0f}",
                f"{r['Northern Ireland']:.0f}",
                f"{r.UK:,.0f}",
                limits(r.UK, scotland),
                limits(r.UK, ni),
                limits(r.UK, scotland + ni),
            ]
        )
    sensitivity = markdown_table(
        [
            "Diagnosis year",
            "Scotland estimate",
            "NI estimate",
            "UK reference",
            "Vary Scotland",
            "Vary NI",
            "Vary both",
        ],
        rows,
        1,
    )
    rows = []
    for year, r in overlap.iterrows():
        row = [str(year), f"{r['UK diagnosis']:,.0f}", f"{r['UK birth']:,.0f}"]
        for nation in ["UK", "England", "Scotland"]:
            difference = r[f"{nation} diagnosis"] - r[f"{nation} birth"]
            if pd.isna(difference):
                row.append("·")
            else:
                rounded = round(difference)
                row.append(f"{rounded:+d}" if rounded else "0")
        rows.append(row)
    comparison = markdown_table(
        [
            "Year",
            "UK diagnosis year",
            "UK birth-year series",
            "UK difference",
            "England difference",
            "Scotland difference",
        ],
        rows,
        1,
    )
    return sensitivity, comparison


def results_rows(table):
    rows = []
    for r in table.itertuples():
        label = years_label(r.start_year, r.end_year)
        if r.start_year != r.end_year:
            label += " (pooled)"
        if r.scenario == LONG_OVERLAP:
            label = "2014 (sensitivity)"
        counts = (
            r.expected,
            r.uk_estimated_actual,
            r.missing,
            r.uk_live_births,
            r.uk_per_year,
        )
        cells = ["·" if pd.isna(n) else f"{n:,.0f}" for n in counts]
        rate = (
            "·"
            if pd.isna(r.uk_prevalence_per_10000)
            else f"{r.uk_prevalence_per_10000:.2f}"
        )
        rows.append([label, r.recorded_label, *cells, rate])
    return rows


def markdown_table(header, rows, numeric_from):
    widths = [
        max(3, *(len(cell) for cell in col)) for col in zip(header, *rows, strict=True)
    ]

    def line(cells):
        return "| " + " | ".join(cells) + " |"

    separator = [
        "-" * (w - 1) + ":" if i >= numeric_from else "-" * w
        for i, w in enumerate(widths)
    ]
    lines = []
    for row in [header, *rows]:
        cells = [
            value.rjust(width) if i >= numeric_from else value.ljust(width)
            for i, (value, width) in enumerate(zip(row, widths, strict=True))
        ]
        lines.append(line(cells))
    lines.insert(1, line(separator))
    return "\n".join(lines)


def figure(table, destination):
    early = table.loc[
        table.end_year.lt(LINKED_YEARS.start) & table.start_year.ne(table.end_year)
    ]
    diagnosis = table.loc[
        table.start_year.eq(table.end_year) & table.end_year.lt(LINKED_YEARS.start)
    ]
    annual = table.loc[
        table.start_year.eq(table.end_year)
        & table.start_year.ge(LINKED_YEARS.start)
        & table.scenario.eq("reference")
    ].copy()
    adjusted = table.loc[table.start_year.eq(2014)].set_index("scenario")
    fig, axes = plt.subplots(2, 1, figsize=(9, 7.2), sharex=True, layout="constrained")
    for ax, (value, lo, hi, title) in zip(
        axes,
        [
            ("uk_per_year", "low", "high", "A   Estimated live births per year"),
            (
                "uk_prevalence_per_10000",
                "low_rate",
                "high_rate",
                "B   Estimated prevalence per 10,000 live births",
            ),
        ],
        strict=True,
    ):
        for _, r in early.iterrows():
            span = [r.start_year - 0.4, r.end_year + 0.4]
            ax.fill_between(
                span, r[lo], r[hi], color=ESTIMATED_COLOUR, alpha=0.19, linewidth=0
            )
            ax.hlines(r[value], *span, color=ESTIMATED_COLOUR, linewidth=2.3)
        historical = ax.scatter(
            diagnosis.start_year,
            diagnosis[value],
            marker="^",
            facecolors="white",
            edgecolors=ESTIMATED_COLOUR,
            zorder=4,
        )
        band = ax.fill_between(
            annual.start_year,
            annual[lo].where(annual.start_year.ne(2014)),
            annual[hi].where(annual.start_year.ne(2014)),
            color=ESTIMATED_COLOUR,
            alpha=0.19,
            linewidth=0,
        )
        (line,) = ax.plot(
            annual.start_year,
            annual[value].where(annual.start_year.ne(2014)),
            "o-",
            lw=2,
            ms=4,
            color=ESTIMATED_COLOUR,
        )
        main = ax.scatter(
            2014,
            adjusted.at["reference", value],
            facecolors="white",
            edgecolors=ESTIMATED_COLOUR,
            marker="D",
            zorder=4,
        )
        alt = ax.scatter(
            2014,
            adjusted.at[LONG_OVERLAP, value],
            color=ESTIMATED_COLOUR,
            marker="x",
            zorder=4,
        )
        ax.set_title(title, loc="left", fontsize=13, fontweight="bold", pad=9)
        ax.grid(axis="y", alpha=0.22)
        ax.set_axisbelow(True)
        ax.spines[["top", "right"]].set_visible(False)
        if ax is axes[0]:
            ax.legend(
                [line, band, historical, main, alt],
                [
                    "Reference estimate",
                    "Range across 32 recording scenarios",
                    "1989–97: diagnosis year",
                    "2014: 2011–13 adjustment",
                    "2014: 2005–13 sensitivity",
                ],
                loc="lower left",
                bbox_to_anchor=(0, 1.13),
                frameon=False,
                ncol=2,
                borderaxespad=0,
            )
    axes[-1].set(
        xticks=[1989, 1994, 1999, 2004, 2009, 2014, 2019, 2023],
        xlim=(1988.35, 2023.7),
        xlabel="Year",
    )
    write_atomically(
        destination, lambda p: fig.savefig(p, format="png", dpi=200, facecolor="white")
    )
    plt.close(fig)


def input_checksums(files):
    """Use repository-relative paths for local inputs and absolute paths elsewhere."""
    hashes = {}
    for path in files:
        resolved = path.resolve()
        name = (
            resolved.relative_to(REPO_ROOT)
            if resolved.is_relative_to(REPO_ROOT)
            else resolved
        )
        hashes[name.as_posix()] = sha256_file(path)
    return hashes


def main():
    init_script()
    root = resolve_output_root() / "uk-reductions"
    files = [
        root / "register-completeness/population-inputs.csv",
        root / "register-completeness/uk-births.csv",
        DATA_DIR / "recorded-to-expected.csv",
        DATA_DIR / "expected-live-births.csv",
        root / "register-completeness/period-contributions.csv",
        root / "register-completeness/english-linkage.csv",
        DATA_DIR / "register-observations.csv",
    ]
    populations, scenarios, comparisons, births, components, linkage, observations = [
        pd.read_csv(path) for path in files
    ]
    populations = populations.loc[populations.year.isin(YEARS)]
    if (
        populations.duplicated(["nation", "year"]).any()
        or populations.expected.isna().any()
    ):
        raise ValueError("Duplicate populations or missing expected births")
    nations_by_year = populations.groupby("year").nation.agg(set).to_dict()
    for year in YEARS:
        england_wales = (
            {"England and Wales"} if year < LINKED_YEARS.start else {"England", "Wales"}
        )
        if nations_by_year.get(year) != england_wales | {
            "Scotland",
            "Northern Ireland",
        }:
            raise ValueError(f"Incomplete UK population coverage in {year}")
    table = results_by_period(populations, scenarios, births)
    early, overlap = diagnosis_year_checks(
        populations, comparisons, linkage, table, components
    )
    scottish_uk, scottish_checks = scottish_scenarios(populations, table, overlap)
    scottish_table = markdown_table(
        ["Year", *scottish_uk.columns],
        [
            [str(year), *(f"{value:,.0f}" for value in row)]
            for year, row in scottish_uk.iterrows()
        ],
        1,
    )
    write_text_atomically(PAPER / "_table-scotland.qmd", scottish_table + "\n")
    save_table(scottish_uk.reset_index(), root / "scottish-scenarios.csv")
    save_table(scottish_checks, root / "scottish-comparisons.csv")
    ni, ni_multiplier, ni_ratio = northern_ireland_scenarios(
        populations, table, observations
    )
    np.testing.assert_allclose(
        ni.loc[early.index, "NI reference"], early["Northern Ireland"]
    )
    uk = ni.loc[early.index, ["UK reference", "UK relative", "UK fixed ratio"]]
    ni_table = markdown_table(
        [
            "Diagnosis year",
            "UK reference",
            "UK with relative increase",
            "UK with fixed NI ratio",
        ],
        [
            [str(year), *(f"{value:,.0f}" for value in row)]
            for year, row in uk.iterrows()
        ],
        1,
    )
    write_text_atomically(PAPER / "_table-northern-ireland.qmd", ni_table + "\n")
    save_table(ni.reset_index(), root / "northern-ireland-scenarios.csv")
    joint = joint_nation_scenarios(scottish_uk, ni)
    write_text_atomically(
        PAPER / "_table-joint-nations.qmd", joint_nation_table(joint) + "\n"
    )
    save_table(joint.reset_index(), root / "joint-nation-scenarios.csv")
    pooled_joint = pooled_joint_comparison(
        populations, table, scottish_checks, ni_multiplier, ni_ratio
    )
    write_text_atomically(
        PAPER / "_table-pooled-joint.qmd", pooled_joint_table(pooled_joint) + "\n"
    )
    save_table(pooled_joint, root / "pooled-joint-comparison.csv")
    sensitivity, comparison = diagnosis_year_tables(early, overlap)
    write_text_atomically(
        PAPER / "_table-historical-sensitivity.qmd", sensitivity + "\n"
    )
    write_text_atomically(PAPER / "_table-birth-year-check.qmd", comparison + "\n")
    save_table(early.reset_index(), root / "historical-nation-sensitivity.csv")
    save_table(overlap.reset_index(), root / "historical-birth-year-check.csv")
    main_periods = (
        table.loc[table.scenario.eq("reference")]
        .set_index(KEY)
        .loc[[*POOLED, *SUMMARIES]]
    )
    main_summary = markdown_table(
        [
            "Period",
            "Estimated UK births",
            "All UK live births",
            "Births per year",
            "Per 10,000",
        ],
        [
            [
                f"{start}–{end}",
                f"{r.uk_estimated_actual:,.0f}",
                f"{r.uk_live_births:,.0f}",
                f"{r.uk_per_year:.1f}",
                f"{r.uk_prevalence_per_10000:.2f}",
            ]
            for (start, end), r in main_periods.iterrows()
        ],
        1,
    )
    write_text_atomically(PAPER / "_table-main-periods.qmd", main_summary + "\n")
    coverage = markdown_table(
        ["Years", "England", "Wales", "Scotland", "UK expectation covered"],
        coverage_rows(populations, comparisons),
        4,
    )
    results = markdown_table(
        [
            "Period",
            "Recorded",
            "Expected UK",
            "Estimated UK",
            "Of which, missing nations",
            "All UK live births",
            "Estimated UK per year",
            "Per 10,000",
        ],
        results_rows(table),
        1,
    )
    nations = markdown_table(
        [
            "Year",
            "England estimate",
            "Scotland recorded",
            "Scotland estimate",
            "Wales estimate",
            "Northern Ireland estimate",
            "UK estimate",
        ],
        linked_nation_rows(populations, components, table),
        1,
    )
    write_text_atomically(PAPER / "_table-nations.qmd", nations + "\n")
    write_text_atomically(PAPER / "_table-coverage.qmd", coverage + "\n")
    write_text_atomically(PAPER / "_table-births.qmd", results + "\n")
    figure(table, PAPER / "figure-1.png")
    write_text_atomically(
        root / "paper-results-inputs.json",
        json.dumps(input_checksums(files), indent=2) + "\n",
    )


if __name__ == "__main__":
    main()
