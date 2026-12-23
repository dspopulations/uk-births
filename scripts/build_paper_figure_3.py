# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Draw the register comparisons, retaining each cohort's own denominator."""

import re

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from build_paper_results import PAPER, markdown_table
from dse_research_utils.environment.setup import init_script
from python_calamine import CalamineWorkbook

from dspopulations_uk_births.file_io import (
    save_json,
    write_atomically,
    write_text_atomically,
)
from dspopulations_uk_births.paths import DATA_DIR, RAW_DIR, resolve_output_root
from dspopulations_uk_births.plot_colours import (
    EXPECTED_COLOUR,
    RECORDED_COLOUR,
    REDUCTION_COLOUR,
    REFERENCE_COLOUR,
)
from dspopulations_uk_births.runs import file_hashes, project_code, read_json

NDSCR = DATA_DIR / "extracted/ndscr-2013.json"
ENGLISH_PRENATAL = DATA_DIR / "extracted/ncardrs-prenatal-outcomes.csv"
ENGLISH_ALL = DATA_DIR / "extracted/ncardrs-all-timing-outcomes.csv"
SCREENING = RAW_DIR / "phs-screening/2026-05-12/t7_babieswith_ds_es_ps.xlsx"

OUTCOMES = ["live_birth", "termination", "loss", "unknown"]
SCOTTISH_COHORTS = [
    "2019/20",
    "Apr–Sep 2020",
    "Sep 2020–Mar 2021",
    "2021/22",
    "2022/23",
]


def figure_data():
    extract = read_json(NDSCR)
    # Table 13 gives exact counts for diagnoses and whole percentages for known outcomes.
    history = []
    for row in extract["table_13"][:-1]:
        year, total, prenatal, _, _, _, _, termination_pct, _, _ = map(
            int, re.findall(r"\d+", row)
        )
        history.append((year, total, prenatal, termination_pct))
    early = pd.DataFrame(
        history, columns=["year", "total", "prenatal", "termination_pct"]
    )
    england = pd.read_csv(ENGLISH_PRENATAL)
    # The same English cohorts with diagnoses before and after birth, as in Scotland.
    england_all = pd.read_csv(ENGLISH_ALL)
    if (
        not england_all[["year", "release", "definition"]].equals(
            england[["year", "release", "definition"]]
        )
        or not england_all.total.ge(england.total).all()
    ):
        raise ValueError("English cohorts differ between the two extracts")
    with CalamineWorkbook.from_path(SCREENING) as book:
        # Sheet 7.5, rows 11–14, columns B–F. All confirmations, including after birth or loss.
        sheet = book.get_sheet_by_name("7.5").to_python(skip_empty_area=False)
    if sheet[5][1:6] != ["2019/20", "2020/21a[1]", "2020/21b[1]", "2021/22", "2022/23"]:
        raise ValueError("Unexpected Scottish booking cohorts")
    scotland = pd.DataFrame(
        [row[1:6] for row in sheet[10:14]],
        index=["total", "live_birth", "loss", "termination"],
    ).T.astype(int)
    scotland["unknown"] = 0
    for frame in (england, england_all, scotland):
        if not frame.total.eq(frame[OUTCOMES].sum(axis=1)).all():
            raise ValueError("Outcomes do not account for all cases in each cohort")
    return early, england, england_all, scotland


def outcome_bars(ax, frame, labels, positions):
    bottom = np.zeros(len(frame))
    for col, label, colour, hatch in zip(
        OUTCOMES,
        ["Live birth", "Termination", "Pregnancy loss", "Unknown"],
        [RECORDED_COLOUR, REDUCTION_COLOUR, EXPECTED_COLOUR, "0.83"],
        ["", "", "//", ".."],
        strict=True,
    ):
        share = 100 * frame[col] / frame.total
        ax.bar(
            positions,
            share,
            bottom=bottom,
            color=colour,
            edgecolor="white",
            lw=0.6,
            width=0.74,
            hatch=hatch,
            label=label,
        )
        bottom += share.to_numpy()
    ax.set_xticks(positions, labels)
    ax.set_ylabel("% of cases")


def main():
    init_script()
    early, england, england_all, scotland = figure_data()
    fig, (a, b, c) = plt.subplots(3, figsize=(8, 8.5), layout="constrained")
    a.set_title("A   England and Wales by year of diagnosis", loc="left")
    a.plot(
        early.year,
        100 * early.prenatal / early.total,
        color=RECORDED_COLOUR,
        marker="o",
        ms=3,
        label="Prenatal diagnoses / all diagnoses",
    )
    a.plot(
        early.year,
        early.termination_pct,
        color=REFERENCE_COLOUR,
        marker="s",
        ms=3,
        ls="--",
        label="Terminations / prenatal diagnoses with known outcome",
    )
    a.set(xticks=[1989, 1994, 1999, 2004, 2009, 2013], ylabel="Percentage")
    a.legend(loc="lower right", frameon=False, fontsize=9)
    b.set_title("B   England: outcomes after prenatal confirmation", loc="left")
    english_positions = [0, 1.7, 2.7, 3.7, 5, 6, 7.2, 8.2, 9.2]
    outcome_bars(b, england, england.year.astype(str), english_positions)
    b.plot(
        english_positions,
        100 * england_all.live_birth / england_all.total,
        ls="",
        marker="D",
        ms=5,
        color="black",
        mec="white",
        mew=0.8,
        zorder=3,
        label="Live births among all English cases",
    )
    b.set_xlabel("2014 by diagnosis year  |  2015–2022 by delivery year")
    c.set_title("C   Scotland: outcomes after confirmation at any time", loc="left")
    outcome_bars(c, scotland, SCOTTISH_COHORTS, range(len(scotland)))
    c.tick_params(axis="x", labelsize=9)
    c.set_xlabel(
        "Singleton pregnancies by date of booking; offer changed on 28 September 2020"
    )
    for ax in (a, b, c):
        ax.spines[["right", "top"]].set_visible(False)
        ax.set(ylim=(0, 102), yticks=[0, 25, 50, 75, 100])
    handles = dict(zip(*reversed(b.get_legend_handles_labels()), strict=True))
    # Legends fill by column. This order reads across two rows of three and two.
    order = [
        "Live birth",
        "Unknown",
        "Termination",
        "Live births among all English cases",
        "Pregnancy loss",
    ]
    fig.legend(
        [handles[label] for label in order],
        order,
        loc="outside lower center",
        ncol=3,
        frameon=False,
    )
    write_atomically(
        PAPER / "figure-3.png",
        lambda path: fig.savefig(path, format="png", dpi=200, facecolor="white"),
    )
    plt.close(fig)

    rows = []
    for name, labels, frame in [
        ("England, prenatal", england.year.astype(str), england),
        ("England, all", england_all.year.astype(str), england_all),
        ("Scotland, all", SCOTTISH_COHORTS, scotland),
    ]:
        for label, values in zip(
            labels,
            frame[["total", *OUTCOMES]].itertuples(index=False, name=None),
            strict=True,
        ):
            rows.append([name, label, *[f"{value:,}" for value in values]])
    table = markdown_table(
        ["Register", "Cohort", "Total", "Live birth", "Termination", "Loss", "Unknown"],
        rows,
        2,
    )
    write_text_atomically(PAPER / "_table-prenatal-outcomes.qmd", table + "\n")
    root = resolve_output_root() / "uk-reductions"
    root.mkdir(parents=True, exist_ok=True)
    save_json(
        file_hashes([NDSCR, ENGLISH_PRENATAL, ENGLISH_ALL, SCREENING, *project_code()]),
        root / "paper-figure-3-inputs.json",
    )


if __name__ == "__main__":
    main()
