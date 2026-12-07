# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Draw Figure 2 from the paired age estimates and the two UK period contrasts."""

import json

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from build_paper_results import KEY, PAPER, PERIODS, SERIES
from dse_research_utils.environment.setup import init_script
from dse_research_utils.metadata.provenance import sha256_file
from estimate_period_contrasts import COMPONENTS, CONTRASTS, UNITS
from estimate_register_adjusted_births import LINKED_YEARS, LONG_OVERLAP, PATHS, SOURCES
from matplotlib.ticker import MaxNLocator

from dspopulations_uk_births.file_io import write_atomically, write_text_atomically
from dspopulations_uk_births.paths import resolve_output_root
from dspopulations_uk_births.plot_colours import ESTIMATED_COLOUR, REFERENCE_COLOUR

MEASURES = ["maternal age", "total births", "remaining ratio", "change"]
LABELS = ["Maternal age", "Total births", "Remaining change", "Net change"]


def figure_data(ages, contrasts):
    ages = ages.loc[ages.older_relative.eq(1)].copy()
    ages["fixed_per_year"] = ages.uk_fixed_estimate / (
        ages.end_year - ages.start_year + 1
    )
    ref = ages.loc[ages.scenario.eq("reference")].set_index(KEY)
    if not ref.index.is_unique or set(ref.index) != set(PERIODS):
        raise ValueError("Unexpected periods for the fixed-age UK estimates")
    np.testing.assert_allclose(
        ref.loc[(2015, 2015), "fixed_per_year"], ref.loc[(2015, 2015), "uk_per_year"]
    )
    np.testing.assert_allclose(
        ref.uk_fixed_prevalence_per_10000,
        10000 * ref.uk_fixed_estimate / ref.uk_live_births,
    )

    # Pair the same recording path at both ends. Exclude intervals and other sensitivities.
    paired = contrasts.loc[
        contrasts.scope.eq("UK")
        & contrasts.statistic.eq("estimate")
        & contrasts.family.isin(["reference", "recording paths"])
    ].pivot(index=["contrast", "unit", "scenario"], columns="measure", values="value")
    np.testing.assert_allclose(
        paired[list(COMPONENTS)].sum(axis=1, skipna=False), paired["change"]
    )
    np.testing.assert_allclose(paired.later - paired.earlier, paired["change"])
    eligible = ages.scenario.eq("reference") | ages[list(SOURCES)].isin(PATHS).all(
        axis=1
    )
    endpoints = ages.loc[eligible].set_index([*KEY, "scenario"]).sort_index()
    for name, earlier, later in CONTRASTS:
        for unit, column in zip(
            UNITS, ["uk_per_year", "uk_prevalence_per_10000"], strict=True
        ):
            group = paired.loc[(name, unit), :].sort_index()
            if len(group) != 33:
                raise ValueError(
                    f"Expected a reference and 32 recording paths for {name}, {unit}"
                )
            for measure, period in [("earlier", earlier), ("later", later)]:
                target = endpoints.loc[period, column].sort_index()
                pd.testing.assert_index_equal(group.index, target.index)
                np.testing.assert_allclose(group[measure], target)
    sensitivity = ages.loc[ages.scenario.eq(LONG_OVERLAP)]
    if list(zip(sensitivity.start_year, sensitivity.end_year, strict=True)) != [
        (2014, 2014)
    ]:
        raise ValueError("Missing fixed-age 2014 sensitivity")
    timeline = pd.concat(
        [ref.loc[SERIES].reset_index(), sensitivity], ignore_index=True
    )
    return timeline, paired


def plot_age_series(ax, periods, actual, fixed):
    early = periods.loc[periods.start_year.ne(periods.end_year)]
    adjusted = periods.loc[periods.start_year.eq(2014)].set_index("scenario")
    diagnosis = periods.loc[
        periods.start_year.eq(periods.end_year)
        & periods.end_year.lt(LINKED_YEARS.start)
    ]
    recent = periods.loc[
        periods.start_year.eq(periods.end_year)
        & periods.start_year.ge(LINKED_YEARS.start)
        & periods.start_year.ne(2014)
    ].set_index("start_year")
    recent = recent.reindex(range(recent.index.min(), recent.index.max() + 1))
    for column, label, colour, style, marker in [
        (actual, "Actual maternal ages", ESTIMATED_COLOUR, "-", "o"),
        (fixed, "Maternal ages fixed at 2015", REFERENCE_COLOUR, "--", "s"),
    ]:
        ax.hlines(
            early[column],
            early.start_year - 0.4,
            early.end_year + 0.4,
            colors=colour,
            linestyles=style,
            linewidth=2,
        )
        ax.scatter(
            diagnosis.start_year,
            diagnosis[column],
            marker="^",
            facecolors="white",
            edgecolors=colour,
            s=24,
            zorder=4,
            label="1989–97: diagnosis year" if column == actual else "_nolegend_",
        )
        ax.plot(
            recent.index,
            recent[column],
            color=colour,
            linestyle=style,
            marker=marker,
            markerfacecolor="white" if column == fixed else colour,
            markersize=4,
            linewidth=1.8,
            label=label,
        )
        ax.scatter(
            2014,
            adjusted.at["reference", column],
            edgecolors=colour,
            facecolors="white",
            marker="D",
            s=32,
            zorder=4,
            label="2014: 2011–13 adjustment" if column == actual else "_nolegend_",
        )
        ax.scatter(
            2014,
            adjusted.at[LONG_OVERLAP, column],
            color=colour,
            marker="x",
            s=30,
            zorder=4,
            label="2014: 2005–13 sensitivity" if column == actual else "_nolegend_",
        )
    ax.set(xticks=[1989, 1999, 2009, 2014, 2023], xlabel="Year")
    ax.yaxis.set_major_locator(MaxNLocator(nbins=5))


def plot_contributions(ax, group, unit):
    reference = group.loc["reference", MEASURES]
    scenarios = group.drop(index="reference")[MEASURES]
    y = np.arange(len(MEASURES))
    ax.axvline(0, color="0.55", lw=0.9)
    ax.hlines(
        y,
        scenarios.min(),
        scenarios.max(),
        color=REFERENCE_COLOUR,
        linewidth=3,
        label="Range across 32 recording scenarios",
    )
    ax.scatter(
        reference,
        y,
        color=ESTIMATED_COLOUR,
        marker="D",
        s=32,
        label="Reference estimate",
        zorder=3,
    )
    for row, value in enumerate(reference):
        precision = 1 if unit == UNITS[0] else (4 if abs(value) < 0.01 else 3)
        text = f"{value:+.{precision}f}".replace("-", "−")
        ax.text(
            1.02, row, text, transform=ax.get_yaxis_transform(), va="center", fontsize=9
        )
    ax.set(yticks=y, yticklabels=LABELS, ylim=(3.6, -0.6))
    ax.xaxis.set_major_locator(MaxNLocator(nbins=5))
    ax.margins(x=0.08)


def draw_figure(periods, paired, destination):
    fig, axes = plt.subplots(
        3,
        2,
        figsize=(11, 8.6),
        layout="constrained",
        gridspec_kw={"height_ratios": [1.35, 1, 1]},
    )
    plot_age_series(axes[0, 0], periods, "uk_per_year", "fixed_per_year")
    plot_age_series(
        axes[0, 1], periods, "uk_prevalence_per_10000", "uk_fixed_prevalence_per_10000"
    )
    axes[0, 0].set_title("A   Estimated live births per year", loc="left")
    axes[0, 1].set_title("B   Estimated prevalence per 10,000 live births", loc="left")
    for row, (unit, xlabel) in enumerate(
        zip(
            UNITS,
            ["Change in births per year", "Change per 10,000 live births"],
            strict=True,
        ),
        1,
    ):
        for col, (name, first, last) in enumerate(CONTRASTS):
            ax = axes[row, col]
            plot_contributions(ax, paired.loc[(name, unit), :], unit)
            letter = "CDEF"[(row - 1) * 2 + col]
            ax.set_title(
                f"{letter}   {first[0]}–{first[1]} to {last[0]}–{last[1]}", loc="left"
            )
            ax.set_xlabel(xlabel)
    for ax in axes.flat:
        ax.spines[["right", "top"]].set_visible(False)
        ax.set_axisbelow(True)
    fig.legend(
        *axes[0, 0].get_legend_handles_labels(),
        loc="outside upper center",
        title="UK live births of babies with Down syndrome, 1989–2023",
        title_fontproperties={"size": 15, "weight": "bold"},
        ncol=2,
        frameon=False,
    )
    fig.legend(
        *axes[1, 0].get_legend_handles_labels(),
        loc="outside lower center",
        ncol=2,
        frameon=False,
    )
    write_atomically(
        destination,
        lambda path: fig.savefig(path, format="png", dpi=200, facecolor="white"),
    )
    plt.close(fig)


def main():
    init_script()
    root = resolve_output_root() / "uk-reductions"
    files = ["maternal-ages-2015/uk-births.csv", "period-contrasts/contrasts.csv"]
    ages, contrasts = [pd.read_csv(root / name) for name in files]
    periods, paired = figure_data(ages, contrasts)
    draw_figure(periods, paired, PAPER / "figure-2.png")
    hashes = {name: sha256_file(root / name) for name in files}
    write_text_atomically(
        root / "paper-figure-2-inputs.json", json.dumps(hashes, indent=2) + "\n"
    )


if __name__ == "__main__":
    main()
