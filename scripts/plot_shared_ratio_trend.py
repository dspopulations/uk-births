# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Plot annual changes and direct differences from a completed UKB02 fit."""

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from dse_research_utils.environment.setup import init_script

from dspopulations_uk_births.figures import save_figure
from dspopulations_uk_births.plot_colours import (
    ESTIMATED_COLOUR,
    NATION_COLOURS,
    REFERENCE_COLOUR,
)


def main() -> None:
    init_script()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "directory", type=Path, help="Scenario directory containing the UKB02 fit"
    )
    parser.add_argument("output", type=Path, help="Destination image file")
    args = parser.parse_args()
    rates = pd.read_csv(args.directory / "annual-change-percent.csv")
    pairs = pd.read_csv(args.directory / "rate-differences-pp.csv")
    fig, axes = plt.subplots(2, 1, figsize=(8.4, 6.7), layout="none")
    fig.subplots_adjust(left=0.26, right=0.96, top=0.79, bottom=0.11, hspace=0.69)
    fig.text(0.05, 0.946, "How quickly did the ratio change?", size=20, weight="bold")
    fig.text(
        0.05,
        0.89,
        "Dots show median estimates. Lines show 95% credible intervals.",
        size=11,
    )
    for ax, table, labels, colours, title, unit in [
        (
            axes[0],
            rates,
            rates.series,
            [NATION_COLOURS.get(n, ESTIMATED_COLOUR) for n in rates.series],
            "Annual change in the recorded-to-expected ratio",
            "Relative change per year (%)",
        ),
        (
            axes[1],
            pairs,
            pairs["first"] + " minus " + pairs["second"],
            [REFERENCE_COLOUR] * len(pairs),
            "Difference in annual change between nations",
            "Percentage points per year",
        ),
    ]:
        ax.axvline(0, ls="--", color="0.32", lw=1)
        for y, (row, colour) in enumerate(
            zip(table.to_dict("records"), colours, strict=True)
        ):
            ax.plot(
                [row["lower_95"], row["upper_95"]],
                [y, y],
                lw=2.4,
                color=colour,
                solid_capstyle="round",
            )
            ax.plot(row["median"], y, "o", color=colour, ms=6)
        ax.set_yticks(range(len(labels)), labels.tolist())
        ax.set_ylim(len(labels) - 0.5, -0.5)
        ax.set_title(title, loc="left", fontsize=12, weight="bold", pad=10)
        ax.set_xlabel(unit, fontsize=10)
        ax.set_axisbelow(True)
        ax.grid(axis="y", visible=False)
        ax.spines[["left", "right", "top"]].set_visible(False)
        ax.tick_params(axis="y", length=0, pad=8)
    save_figure(fig, args.output, dpi=155)


if __name__ == "__main__":
    main()
