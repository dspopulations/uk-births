# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Build the technical report exhibits from one named set of checked fits."""

import argparse
import json

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import xarray as xr
from dse_research_utils.environment.setup import init_script
from dse_research_utils.metadata.provenance import sha256_file

from dspopulations_uk_births.file_io import write_atomically, write_text_atomically
from dspopulations_uk_births.paths import REPO_ROOT, resolve_output_root
from dspopulations_uk_births.plot_colours import (
    ESTIMATED_COLOUR,
    EXPECTED_COLOUR,
    REFERENCE_COLOUR,
)


def main():
    init_script()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stamp", help="Run identifier shared by UKB01 and UKB03")
    stamp = parser.parse_args().stamp
    root = resolve_output_root()
    report = REPO_ROOT / "docs/report"
    inputs = []
    rows = []
    for model, scenario in [
        ("UKB01", "fixed"),
        ("UKB03", "reference"),
        ("UKB03", "wide"),
    ]:
        directory = root / model / stamp / scenario
        model_file = directory / "posterior.nc"
        inputs.extend([model_file, directory / "manifest.json"])
        with xr.open_dataset(model_file, engine="h5netcdf") as posterior:
            percent = 100 * np.expm1(posterior.slope + posterior.bend)
            for nation in percent.nation.values:
                lo, med, hi = np.quantile(
                    percent.sel(nation=nation), [0.025, 0.5, 0.975]
                )
                rows.append(
                    [model, scenario, nation, f"{med:+.1f}", f"{lo:+.1f} to {hi:+.1f}"]
                )
    table = pd.DataFrame(
        rows,
        columns=[
            "Model",
            "Recording",
            "Nation",
            "Annual change (%)",
            "95% interval (%)",
        ],
    )
    write_text_atomically(
        report / "_trends.qmd",
        table.to_markdown(index=False, disable_numparse=True) + "\n",
    )
    projection_file = root / "projections" / stamp / "reference" / "births.csv"
    inputs.append(projection_file)
    projections = pd.read_csv(projection_file)
    uk = projections.loc[
        projections.nation.eq("United Kingdom") & projections.trend_years.eq(0)
    ]
    principal = uk.loc[uk.variant.eq("principal")]
    rows = []
    for r in (
        uk.loc[uk.year.isin([2027, 2036])]
        .sort_values(["year", "live_births"])
        .itertuples()
    ):
        rows.append(
            [
                r.year,
                r.variant,
                f"{r.live_births:,}",
                f"{r.age_expected:,.0f}",
                f"{r.mean_median:,.0f}",
                f"{r.mean_low:,.0f} to {r.mean_high:,.0f}",
                f"{r.count_low:,.0f} to {r.count_high:,.0f}",
            ]
        )
    table = pd.DataFrame(
        rows,
        columns=[
            "Year to June",
            "Fertility",
            "All births",
            "Age-expected",
            "Estimated births",
            "95% interval for mean",
            "95% interval for count",
        ],
    )
    write_text_atomically(
        report / "_projections.qmd",
        table.to_markdown(index=False, disable_numparse=True) + "\n",
    )
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.8), layout="constrained")
    ax, bx = axes
    ax.fill_between(
        principal.year,
        principal.mean_low,
        principal.mean_high,
        color=ESTIMATED_COLOUR,
        alpha=0.19,
    )
    ax.plot(
        principal.year,
        principal.mean_median,
        color=ESTIMATED_COLOUR,
        marker="o",
        markersize=3,
    )
    ax.set_title("Principal fertility projection", loc="left")
    for variant, style, colour in [
        ("high fertility", "--", REFERENCE_COLOUR),
        ("principal", "-", ESTIMATED_COLOUR),
        ("low fertility", ":", EXPECTED_COLOUR),
    ]:
        selected = uk.loc[uk.variant.eq(variant)]
        bx.plot(selected.year, selected.mean_median, style, color=colour, label=variant)
    bx.set_title("Fertility assumptions", loc="left")
    bx.legend(frameon=False)
    for axis in axes:
        axis.set(
            ylim=(650, 1220),
            xticks=[2027, 2030, 2033, 2036],
            xlabel="Year ending in June",
        )
        axis.grid(axis="y", alpha=0.18)
    ax.set_ylabel("UK live births with Down syndrome")
    write_atomically(
        report / "projection.png", lambda dest: fig.savefig(dest, format="png", dpi=180)
    )
    plt.close(fig)
    write_text_atomically(
        root / "projections" / stamp / "report-inputs.json",
        json.dumps(
            {"run": stamp, "sha256": {str(p): sha256_file(p) for p in inputs}}, indent=2
        )
        + "\n",
    )


if __name__ == "__main__":
    main()
