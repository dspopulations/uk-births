# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Build the technical report exhibits from one named set of checked fits."""

import argparse
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import xarray as xr
from dse_research_utils.environment.setup import init_script
from dse_research_utils.metadata.provenance import sha256_file

from dspopulations_uk_births.figures import save_figure
from dspopulations_uk_births.file_io import save_json, write_text_atomically
from dspopulations_uk_births.models.modern_runs import OMIT_OVERLAP, SCENARIOS
from dspopulations_uk_births.paths import REPO_ROOT, resolve_output_root
from dspopulations_uk_births.plot_colours import (
    ESTIMATED_COLOUR,
    EXPECTED_COLOUR,
    REFERENCE_COLOUR,
)
from dspopulations_uk_births.posterior import QUANTILES
from dspopulations_uk_births.runs import (
    diagnostics_pass,
    file_hashes,
    read_json,
    require_run_stamp,
)

REPORT = REPO_ROOT / "docs/report"
PAPER = REPO_ROOT / "docs/paper"
NUMBER_WORDS = "zero one two three four five six seven eight nine ten".split()


@dataclass(frozen=True)
class Fit:
    """One checked fit and its projection. Each interval is low, median and high."""

    model: str
    manifest: Mapping[str, Any]
    annual: pd.DataFrame
    projection: pd.DataFrame
    changes: Mapping[str, np.ndarray]  # Annual change after 2019 in percent, by nation.
    scottish_ratio: np.ndarray  # Recorded-to-expected ratio in 2023.
    files: tuple[Path, ...]


def read_fit(root: Path, stamp: str, model: str, scenario: str) -> Fit:
    directory = root / model / stamp / scenario
    projection = root / "projections" / stamp / scenario
    manifest = read_json(directory / "manifest.json")
    if not diagnostics_pass(manifest["diagnostics"]):
        raise ValueError(f"Failed sampler checks in {directory}")
    with xr.open_dataset(directory / "posterior.nc", engine="h5netcdf") as posterior:
        percent = 100 * np.expm1(posterior.slope + posterior.bend)
        changes = {
            nation: np.quantile(percent.sel(nation=nation), QUANTILES)
            for nation in percent.nation.values
        }
        ratio = np.quantile(posterior.ratio.sel(observation="Scotland-2023"), QUANTILES)
    return Fit(
        model=model,
        manifest=manifest,
        annual=pd.read_csv(directory / "annual.csv"),
        projection=pd.read_csv(projection / "births.csv"),
        changes=changes,
        scottish_ratio=ratio,
        files=(
            directory / "posterior.nc",
            directory / "annual.csv",
            directory / "manifest.json",
            projection / "births.csv",
            projection / "manifest.json",
        ),
    )


def number_word(number: int) -> str:
    return NUMBER_WORDS[number] if number < len(NUMBER_WORDS) else f"{number:,}"


def markdown(columns: list[str], rows: list[list]) -> str:
    table = pd.DataFrame(rows, columns=columns)
    return table.to_markdown(index=False, disable_numparse=True) + "\n"


def trend_table(fits: Mapping[str, Fit]) -> str:
    rows = [
        [
            fit.model,
            "Scottish overlap omitted" if scenario == OMIT_OVERLAP else scenario,
            nation,
            f"{median:+.1f}",
            f"{low:+.1f} to {high:+.1f}",
        ]
        for scenario, fit in fits.items()
        for nation, (low, median, high) in fit.changes.items()
    ]
    columns = [
        "Model",
        "Recording",
        "Nation",
        "Annual change (%)",
        "95% interval (%)",
    ]
    return markdown(columns, rows)


def final_year(projection: pd.DataFrame, trend_years: int = 0):
    """Return the UK's principal projection for the year ending June 2036."""
    [row] = projection.loc[
        projection.nation.eq("United Kingdom")
        & projection.variant.eq("principal")
        & projection.year.eq(2036)
        & projection.trend_years.eq(trend_years)
    ].itertuples()
    return row


def sensitivity_table(fits: Mapping[str, Fit]) -> str:
    rows = []
    for scenario, description, trend_years in [
        ("fixed", "Fixed recording", 0),
        ("reference", "Reference recording", 0),
        ("wide", "Wider recording prior", 0),
        (OMIT_OVERLAP, "Reference, Scottish overlap omitted", 0),
        ("reference", "Reference, trends continued for three years", 3),
    ]:
        r = final_year(fits[scenario].projection, trend_years)
        rows.append(
            [
                description,
                f"{r.mean_median:,.0f}",
                f"{r.mean_low:,.0f} to {r.mean_high:,.0f}",
            ]
        )
    return markdown(
        ["Assumption", "Median annual mean", "95% interval for the mean"], rows
    )


def overlap_text(reference: Fit, omitted: Fit) -> str:
    """Compare the fits with and without the Scottish counts in the validation years."""
    n_omitted = number_word(len(reference.annual) - len(omitted.annual))
    sentences = []
    for fit, phrase in [
        (reference, f"With all {len(reference.annual)} annual counts"),
        (omitted, f"With the {n_omitted} counts omitted"),
    ]:
        slope, ratio = fit.changes["Scotland"], fit.scottish_ratio
        sentences.append(
            f"{phrase}, the median annual change in the Scottish ratio after 2019 was "
            f"{slope[1]:+.1f}% ({slope[0]:+.1f}% to {slope[2]:+.1f}%). The estimated ratio "
            f"in 2023 was {ratio[1]:.2f} ({ratio[0]:.2f} to {ratio[2]:.2f})."
        )
    means = [
        f"{r.mean_median:,.0f} ({r.mean_low:,.0f} to {r.mean_high:,.0f})"
        for r in (final_year(reference.projection), final_year(omitted.projection))
    ]
    sentences.append(
        "Under principal fertility we held each nation's last fitted ratio fixed. "
        f"The posterior median of the projected annual mean was {means[0]} UK births "
        f"in the year ending June 2036 with all counts and {means[1]} with the "
        f"{n_omitted} counts omitted. Brackets give central 95% intervals for the "
        "model quantities."
    )
    if all(
        fit.changes["Scotland"][0] < 0 < fit.changes["Scotland"][2]
        for fit in (reference, omitted)
    ):
        sentences.append("Both Scottish trend intervals allow for a fall or a rise.")
    return " ".join(sentences) + "\n"


def outside_intervals(fits: Mapping[str, Fit]) -> list[str]:
    missed = []
    for scenario, fit in fits.items():
        for interval in ("prior_count", "predictive_count"):
            covered = fit.annual.recorded.between(
                fit.annual[f"{interval}_low"], fit.annual[f"{interval}_high"]
            )
            if not covered.all():
                missed.append(f"{scenario} {interval}: {(~covered).sum()} outside")
    return missed


def checks_text(fits: Mapping[str, Fit]) -> str:
    settings = {
        tuple(fit.manifest[key] for key in ("chains", "draws", "tune"))
        for fit in fits.values()
    }
    if len(settings) != 1:
        raise ValueError(f"The fits used different sampler settings: {settings}")
    [(chains, draws, tune)] = settings
    checks = [fit.manifest["diagnostics"] for fit in fits.values()]
    missed = outside_intervals(fits)
    coverage = (
        f"Counts outside their central 95% predictive intervals: {', '.join(missed)}."
        if missed
        else "In each fit, every annual count fell inside its central 95% prior and "
        "posterior predictive intervals."
    )
    return (
        f"{number_word(chains).capitalize()} chains each supplied {draws:,} draws after "
        f"{tune:,} tuning iterations. Across the {number_word(len(fits))} fits, "
        f"the largest R-hat was {max(c['max_rhat'] for c in checks):.4f}, the smallest "
        f"effective sample size was {min(c['min_ess'] for c in checks):,.0f} and the "
        f"lowest energy diagnostic (BFMI) was {min(c['min_bfmi'] for c in checks):.2f}. "
        f"Each fit had zero divergences. {coverage}\n"
    )


def projection_table(uk: pd.DataFrame) -> str:
    rows = [
        [
            r.year,
            r.variant,
            f"{r.live_births:,}",
            f"{r.age_expected:,.0f}",
            f"{r.mean_median:,.0f}",
            f"{r.mean_low:,.0f} to {r.mean_high:,.0f}",
            f"{r.count_low:,.0f} to {r.count_high:,.0f}",
        ]
        for r in uk.loc[uk.year.isin([2027, 2036])]
        .sort_values(["year", "live_births"])
        .itertuples()
    ]
    columns = [
        "Year to June",
        "Fertility",
        "All births",
        "Age-expected",
        "Median annual mean",
        "95% interval for mean",
        "95% interval for count",
    ]
    return markdown(columns, rows)


def plot_projection(uk: pd.DataFrame, path: Path) -> None:
    principal = uk.loc[uk.variant.eq("principal")]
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
    save_figure(fig, path, dpi=180)


def main() -> None:
    init_script()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stamp", help="Run identifier shared by UKB01 and UKB03")
    stamp = require_run_stamp(parser.parse_args().stamp)
    root = resolve_output_root()
    fits = {
        scenario: read_fit(root, stamp, model, scenario)
        for model, scenario, _ in SCENARIOS
    }
    reference = fits["reference"]
    uk = reference.projection.loc[
        reference.projection.nation.eq("United Kingdom")
        & reference.projection.trend_years.eq(0)
    ]
    # Build all the text and draw the figure before replacing any text.
    texts = {
        REPORT / "_trends.qmd": trend_table(fits),
        REPORT / "_sensitivity.qmd": sensitivity_table(fits),
        REPORT / "_checks.qmd": checks_text(fits),
        REPORT / "_projections.qmd": projection_table(uk),
        PAPER / "_overlap-results.qmd": overlap_text(reference, fits[OMIT_OVERLAP]),
        PAPER / "_analysis-run.qmd": f"The model run identifier is `{stamp}`.\n",
    }
    plot_projection(uk, REPORT / "projection.png")
    for path, text in texts.items():
        write_text_atomically(path, text)
    provenance = root / "projections" / stamp / "report-inputs.json"
    files = [path for fit in fits.values() for path in fit.files]
    save_json({"run": stamp, "sha256": file_hashes(files, base=root)}, provenance)
    write_text_atomically(
        REPORT / "_run-meta.html",
        f'<meta name="uk-births-analysis" content="{stamp} {sha256_file(provenance)}">\n',
    )


if __name__ == "__main__":
    main()
