# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Estimate UK live births at each nation's 2015 maternal-age distribution."""

import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from dse_research_utils.environment.setup import init_script
from dse_research_utils.metadata.provenance import sha256_file
from estimate_register_adjusted_births import LINKED_YEARS, summaries
from fit_ratio_trends import save_table

from dspopulations_uk_births.annual_expected import annual_age_profiles
from dspopulations_uk_births.expected import morris_probability
from dspopulations_uk_births.file_io import write_atomically, write_text_atomically
from dspopulations_uk_births.paths import (
    DATA_DIR,
    RAW_DIR,
    REPO_ROOT,
    resolve_output_root,
)
from dspopulations_uk_births.plot_colours import ESTIMATED_COLOUR, REFERENCE_COLOUR

BASE_YEAR = 2015
EW = "England and Wales"


def national_expectations(births):
    """Keep actual birth totals, and replace only the shares at single ages."""
    rows = []
    for info, ages in annual_age_profiles(births, RAW_DIR):
        numbers = ages / ages.sum() * info["live_births"]
        expected = numbers * morris_probability(ages.index.to_numpy(float))
        rows.append(
            (
                info["nation"],
                info["year"],
                info["live_births"],
                expected.sum(),
                expected[ages.index >= 35].sum(),
            )
        )
    table = pd.DataFrame(
        rows, columns=["nation", "year", "live_births", "expected", "older_expected"]
    )
    reference = table.loc[table.year.eq(BASE_YEAR)].set_index("nation")
    for col in ["expected", "older_expected"]:
        rates = reference[col] / reference.live_births
        table["fixed_" + col] = table.live_births * table.nation.map(rates)
    if table.isna().any().any():
        raise ValueError("Missing 2015 reference")
    # Keep each nation's share of births free to change even where the register
    # only reports England and Wales together. Before 1993 use the combined series.
    return table.loc[~(table.nation.eq(EW) & table.year.ge(1993))].copy()


def fixed_components(national, populations, contributions, older_relative):
    groups = national.copy()
    groups.loc[
        groups.year.lt(LINKED_YEARS.start) & groups.nation.isin(["England", "Wales"]),
        "nation",
    ] = EW
    groups = groups.groupby(["year", "nation"], as_index=False).sum(numeric_only=True)
    groups = groups.merge(
        populations[["year", "nation", "source", "expected"]],
        on=["year", "nation"],
        how="outer",
        validate="one_to_one",
        suffixes=("", "_previous"),
    )
    np.testing.assert_allclose(groups.expected, groups.expected_previous, rtol=1e-10)
    results = []
    for (start, end), previous in contributions.groupby(["start_year", "end_year"]):
        sub = groups.loc[groups.year.between(start, end)]
        sums = sub.groupby("nation")[
            ["expected", "fixed_expected", "older_expected", "fixed_older_expected"]
        ].sum()
        # At each age multiply the Morris probability by a common factor,
        # with an optional relative difference at 35+. Calibrate to the original count.
        scale = (
            sums.fixed_expected + (older_relative - 1) * sums.fixed_older_expected
        ) / (sums.expected + (older_relative - 1) * sums.older_expected)
        sources = (
            sub.dropna(subset=["source"])[["source", "nation"]]
            .drop_duplicates()
            .set_index("source")
        )
        if not sources.index.is_unique:
            raise ValueError("A register spans multiple populations in one period")
        missing = ~sums.index.isin(sources.nation)
        missing_factor = (
            sums.expected[missing] * scale[missing]
        ).sum() / sums.expected[~missing].sum()
        old = previous.covered_actual
        np.testing.assert_allclose(
            previous.uk_contribution,
            old * sums.expected.sum() / sums.expected[~missing].sum(),
        )
        updated = old * previous.source.map(sources.nation).map(scale)
        if updated.isna().any():
            raise ValueError("Missing age adjustment")
        results.append(
            previous.assign(
                covered_actual=updated, uk_contribution=updated + old * missing_factor
            )
        )
    return pd.concat(results, ignore_index=True)


def plot(result, destination):
    reference = result.loc[
        result.scenario.eq("reference")
        & result.older_relative.eq(1)
        & ~(result.start_year.ge(2015) & result.start_year.ne(result.end_year))
    ]
    reference = reference.assign(
        annual=reference.start_year.eq(reference.end_year)
    ).sort_values(["annual", "start_year"])
    fig, axes = plt.subplots(2, 1, sharex=True, figsize=(10.4, 6.4), layout="none")
    fig.subplots_adjust(left=0.11, right=0.98, top=0.79, bottom=0.20, hspace=0.25)
    fig.text(
        0.11,
        0.94,
        "UK live births of babies with Down syndrome",
        fontsize=17,
        weight="bold",
    )
    fig.text(
        0.11,
        0.88,
        "Reference recording assumptions, with each year's total live births held fixed",
        fontsize=10,
    )
    x = np.arange(len(reference))
    for ax, norm, title in zip(
        axes,
        [
            reference.end_year - reference.start_year + 1,
            reference.uk_live_births / 10000,
        ],
        ["Births per year", "Per 10,000 live births"],
        strict=True,
    ):
        for offset, column, marker, colour, label in [
            (
                -0.13,
                "uk_estimated_actual",
                "o",
                REFERENCE_COLOUR,
                "Actual maternal ages",
            ),
            (0.13, "uk_fixed_estimate", "s", ESTIMATED_COLOUR, "2015 maternal ages"),
        ]:
            ax.scatter(
                x + offset,
                reference[column] / norm,
                marker=marker,
                color=colour,
                label=label,
                s=29,
                zorder=3,
            )
        ax.set_ylabel(title)
        ax.grid(axis="y", color=".88", linewidth=0.65)
        ax.axvline(
            reference.start_year.ne(reference.end_year).sum() - 0.5,
            color=".7",
            linewidth=0.8,
        )
        ax.spines[["top", "right"]].set_visible(False)
    fig.legend(
        *axes[0].get_legend_handles_labels(),
        loc="upper left",
        bbox_to_anchor=(0.10, 0.865),
        ncol=2,
        frameon=False,
    )
    axes[1].set_xticks(
        x,
        [
            str(s) if s == e else f"{s}–\n{e}"
            for s, e in zip(reference.start_year, reference.end_year, strict=True)
        ],
        fontsize=8,
        rotation=45,
    )
    fig.text(
        0.11,
        0.045,
        "1989–97 shows annual and pooled diagnosis years. The 2014 estimate uses English diagnosis-year data.",
        fontsize=10,
    )
    write_atomically(
        destination,
        lambda path: fig.savefig(path, format="png", dpi=160, facecolor="white"),
    )
    plt.close(fig)


def main():
    init_script()
    directory = resolve_output_root() / "uk-reductions"
    out = directory / "maternal-ages-2015"
    previous = directory / "register-completeness"
    births_file = DATA_DIR / "births-by-mother-age.csv"
    national = national_expectations(pd.read_csv(births_file))
    annual = national.groupby("year", as_index=False)[
        ["live_births", "expected", "fixed_expected"]
    ].sum()
    pop_file = previous / "population-inputs.csv"
    contributions_file = previous / "period-contributions.csv"
    original_file = previous / "uk-births.csv"
    populations = pd.read_csv(pop_file).query("curve == 'central'")
    contributions = pd.read_csv(contributions_file)
    original = pd.read_csv(original_file)
    tables = []
    for relative in (0.75, 1.0, 1.25):
        components = fixed_components(national, populations, contributions, relative)
        adjusted = summaries(components).rename(
            columns={"uk_estimated_actual": "uk_fixed_estimate"}
        )
        keys = ["start_year", "end_year", "scenario"]
        result = original.merge(
            adjusted[keys + ["uk_fixed_estimate"]],
            on=keys,
            validate="one_to_one",
            how="left",
        )
        if result.uk_fixed_estimate.isna().any():
            raise ValueError("Incomplete recording scenarios")
        result["uk_fixed_prevalence_per_10000"] = (
            result.uk_fixed_estimate / result.uk_live_births * 10000
        )
        result["fixed_minus_actual_ages"] = (
            result.uk_fixed_estimate - result.uk_estimated_actual
        )
        np.testing.assert_allclose(
            result.loc[
                result.start_year.eq(BASE_YEAR) & result.end_year.eq(BASE_YEAR),
                "fixed_minus_actual_ages",
            ],
            0,
            atol=1e-8,
        )
        tables.append(result.assign(older_relative=relative))
    result = pd.concat(tables, ignore_index=True)
    # Align every denominator with the earlier UK count and prevalence series.
    for _, rows in result.groupby(["start_year", "end_year"]):
        start, end = rows.start_year.iat[0], rows.end_year.iat[0]
        total = annual.loc[annual.year.between(start, end), "live_births"].sum()
        if not rows.uk_live_births.eq(total).all():
            raise ValueError(f"Population mismatch for {start} to {end}")
    out.mkdir(parents=True, exist_ok=True)
    save_table(national, out / "national-expectations.csv")
    save_table(annual, out / "uk-annual-expectations.csv")
    save_table(result, out / "uk-births.csv")
    plot(result, out / "births-at-2015-ages.png")
    inputs = [
        births_file,
        pop_file,
        contributions_file,
        original_file,
        RAW_DIR / "ons/ons-registrations-2025-v2.xlsx",
        RAW_DIR / "nrs/nrs-births-2025.xlsx",
        Path(__file__),
        REPO_ROOT / "scripts/estimate_register_adjusted_births.py",
        REPO_ROOT / "src/dspopulations_uk_births/annual_expected.py",
        REPO_ROOT / "src/dspopulations_uk_births/expected.py",
        REPO_ROOT / "uv.lock",
    ]
    write_text_atomically(
        out / "manifest.json",
        json.dumps({str(p): sha256_file(p) for p in inputs}, indent=2) + "\n",
    )


if __name__ == "__main__":
    main()
