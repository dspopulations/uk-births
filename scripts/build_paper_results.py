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
    LINKED_YEARS,
    LONG_OVERLAP,
    PATHS,
    POOLED,
    SOURCES,
    with_prevalence,
)

from dspopulations_uk_births.file_io import write_atomically, write_text_atomically
from dspopulations_uk_births.paths import DATA_DIR, REPO_ROOT, resolve_output_root
from dspopulations_uk_births.plot_colours import ESTIMATED_COLOUR

PAPER = REPO_ROOT / "docs/paper"
YEARS = range(1989, 2024)
SUMMARIES = [(2015, 2020), (2021, 2023)]
SERIES = [*POOLED, *((y, y) for y in range(LINKED_YEARS.start, 2024))]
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
    for start, end in SERIES:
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


def results_rows(table):
    rows = []
    for r in table.itertuples():
        label = years_label(r.start_year, r.end_year)
        if (r.start_year, r.end_year) in SUMMARIES:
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
    early = table.loc[table.end_year.lt(LINKED_YEARS.start)]
    annual = table.loc[
        table.start_year.eq(table.end_year) & table.scenario.eq("reference")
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
                [line, band, main, alt],
                [
                    "Reference estimate",
                    "Range across 32 recording scenarios",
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
    ]
    populations, scenarios, comparisons, births, components = [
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
