# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Plot annual comparisons from the prepared data, with breaks at changes of method."""

import matplotlib.pyplot as plt
import pandas as pd
from dse_research_utils.environment.setup import init_script

from dspopulations_uk_births.comparison import NATIONS
from dspopulations_uk_births.figures import save_figure
from dspopulations_uk_births.paths import DATA_DIR, resolve_output_root
from dspopulations_uk_births.plot_colours import NATION_COLOURS


def main() -> None:
    init_script()
    comparisons = pd.read_csv(DATA_DIR / "recorded-to-expected.csv")
    annual = comparisons.loc[
        comparisons.period_type.eq("annual") & comparisons.recorded_to_expected.notna()
    ].copy()
    annual["year"] = annual.period_start.str[:4].astype(int)

    fig, axes = plt.subplots(
        3, 1, figsize=(8, 6.8), sharex=True, sharey=True, layout="none"
    )
    fig.subplots_adjust(left=0.10, right=0.97, top=0.81, bottom=0.16, hspace=0.40)
    fig.text(
        0.10,
        0.95,
        "Recorded live births as a share of expected births",
        fontsize=18,
        weight="bold",
    )
    fig.text(
        0.10,
        0.90,
        "Babies with Down syndrome  |  1.0 means the recorded and expected counts agree.",
        fontsize=10,
    )
    for ax, nation in zip(axes, NATIONS, strict=True):
        subset = annual.loc[annual.nation.eq(nation)]
        for _, series in subset.groupby("definition", sort=False):
            ax.plot(
                series.year,
                series.recorded_to_expected,
                color=NATION_COLOURS[nation],
                marker="o",
                markersize=4,
                linewidth=1.6,
            )
        title = (
            nation
            if nation != "Scotland"
            else "Scotland (expected births by year of registration)"
        )
        ax.set_title(title, loc="left", fontsize=11, weight="bold")
        ax.set_ylim(-0.02, 1.04)
        ax.set_yticks([0, 0.5, 1], labels=["0", "0.5", "1.0"])
        ax.grid(axis="y", color="0.87", linewidth=0.7)
        ax.set_axisbelow(True)
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.spines["bottom"].set_color("0.75")
        ax.tick_params(axis="both", length=0, pad=4)
    axes[-1].set_xticks([2000, 2005, 2010, 2015, 2020, 2024])
    axes[-1].set_xlabel("Birth year")
    fig.text(
        0.10,
        0.025,
        "Lines break where England changed its case definition (2018) and Scotland changed register (2021).",
        fontsize=9,
    )
    # The note keeps its committed figure as a dated record. Write new figures here.
    destination = resolve_output_root() / "recorded-to-expected.png"
    destination.parent.mkdir(parents=True, exist_ok=True)
    save_figure(fig, destination)
    print(destination)


if __name__ == "__main__":
    main()
