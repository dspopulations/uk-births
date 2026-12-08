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
from dspopulations_uk_births.models.modern_runs import (
    OMIT_OVERLAP,
    SCENARIOS,
    diagnostics_pass,
)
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
    projections_by_scenario = {}
    scotland = {}
    checks = []
    missed = []
    for model, scenario, _ in SCENARIOS:
        directory = root / model / stamp / scenario
        model_file = directory / "posterior.nc"
        annual_file = directory / "annual.csv"
        manifest_file = directory / "manifest.json"
        diagnostics = json.loads(manifest_file.read_text())["diagnostics"]
        if not diagnostics_pass(diagnostics):
            raise ValueError(f"Failed sampler checks in {directory}")
        checks.append(diagnostics)
        annual = pd.read_csv(annual_file)
        for interval in ["prior_count", "predictive_count"]:
            covered = annual.recorded.between(
                annual[f"{interval}_low"], annual[f"{interval}_high"]
            )
            if not covered.all():
                missed.append(f"{scenario} {interval}: {(~covered).sum()} outside")
        proj_dir = root / "projections" / stamp / scenario
        projection_file = proj_dir / "births.csv"
        projections_by_scenario[scenario] = pd.read_csv(projection_file)
        inputs.extend(
            [
                model_file,
                annual_file,
                manifest_file,
                projection_file,
                proj_dir / "manifest.json",
            ]
        )
        with xr.open_dataset(model_file, engine="h5netcdf") as posterior:
            percent = 100 * np.expm1(posterior.slope + posterior.bend)
            if scenario in ("reference", OMIT_OVERLAP):
                scotland[scenario] = (
                    np.quantile(percent.sel(nation="Scotland"), [0.025, 0.5, 0.975]),
                    np.quantile(
                        posterior.ratio.sel(observation="Scotland-2023"),
                        [0.025, 0.5, 0.975],
                    ),
                )
            for nation in percent.nation.values:
                lo, med, hi = np.quantile(
                    percent.sel(nation=nation), [0.025, 0.5, 0.975]
                )
                rows.append(
                    [
                        model,
                        "Scottish overlap omitted"
                        if scenario == OMIT_OVERLAP
                        else scenario,
                        nation,
                        f"{med:+.1f}",
                        f"{lo:+.1f} to {hi:+.1f}",
                    ]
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
    projection_rows = []
    summary_means = {}
    for scenario, description, trend_years in [
        ("fixed", "Fixed recording", 0),
        ("reference", "Reference recording", 0),
        ("wide", "Wider recording prior", 0),
        (OMIT_OVERLAP, "Reference, Scottish overlap omitted", 0),
        ("reference", "Reference, trends continued for three years", 3),
    ]:
        frame = projections_by_scenario[scenario]
        [r] = frame.loc[
            frame.nation.eq("United Kingdom")
            & frame.variant.eq("principal")
            & frame.year.eq(2036)
            & frame.trend_years.eq(trend_years)
        ].itertuples()
        projection_rows.append(
            [
                description,
                f"{r.mean_median:,.0f}",
                f"{r.mean_low:,.0f} to {r.mean_high:,.0f}",
            ]
        )
        if not trend_years:
            summary_means[scenario] = (
                f"{r.mean_median:,.0f} ({r.mean_low:,.0f} to {r.mean_high:,.0f})"
            )
    sensitivity = pd.DataFrame(
        projection_rows,
        columns=["Assumption", "Median annual mean", "95% interval for the mean"],
    )
    write_text_atomically(
        report / "_sensitivity.qmd",
        sensitivity.to_markdown(index=False, disable_numparse=True) + "\n",
    )

    comparisons = []
    for scenario, phrase in [
        ("reference", "With all 24 annual counts"),
        (OMIT_OVERLAP, "With the two counts omitted"),
    ]:
        slope, ratio = scotland[scenario]
        comparisons.append(
            f"{phrase}, the median annual change in the Scottish ratio after 2019 was {slope[1]:+.1f}% "
            f"({slope[0]:+.1f}% to {slope[2]:+.1f}%). The estimated ratio in 2023 was "
            f"{ratio[1]:.2f} ({ratio[0]:.2f} to {ratio[2]:.2f})."
        )
    comparison = " ".join(comparisons) + (
        " Under principal fertility we held each nation's last fitted ratio fixed. The posterior median of the projected annual mean was "
        f"{summary_means['reference']} UK births in the year ending June 2036 with all counts "
        f"and {summary_means[OMIT_OVERLAP]} with the two counts omitted. Brackets give central 95% "
        "intervals for the model quantities. Both Scottish trend intervals allow for a fall or a rise.\n"
    )
    paper = REPO_ROOT / "docs/paper"
    write_text_atomically(paper / "_overlap-results.qmd", comparison)
    write_text_atomically(
        paper / "_analysis-run.qmd", f"The model run identifier is `{stamp}`.\n"
    )
    write_text_atomically(
        report / "_checks.qmd",
        "Four chains each supplied 1,500 draws after 1,200 tuning iterations. Across the four fits, "
        f"the largest R-hat was {max(c['max_rhat'] for c in checks):.4f}, the smallest effective sample "
        f"size was {min(c['min_ess'] for c in checks):,.0f} and the lowest energy diagnostic (BFMI) was "
        f"{min(c['min_bfmi'] for c in checks):.2f}. Each fit had zero divergences. "
        + (
            "Counts outside their central 95% predictive intervals: "
            + ", ".join(missed)
            + "."
            if missed
            else "In each fit, every annual count fell inside its central 95% prior and posterior predictive intervals."
        )
        + "\n",
    )
    projections = projections_by_scenario["reference"]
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
            "Median annual mean",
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
    provenance = root / "projections" / stamp / "report-inputs.json"
    write_text_atomically(
        provenance,
        json.dumps(
            {
                "run": stamp,
                "sha256": {
                    p.relative_to(root).as_posix(): sha256_file(p) for p in inputs
                },
            },
            indent=2,
        )
        + "\n",
    )
    write_text_atomically(
        report / "_run-meta.html",
        f'<meta name="uk-births-analysis" content="{stamp} {sha256_file(provenance)}">\n',
    )


if __name__ == "__main__":
    main()
