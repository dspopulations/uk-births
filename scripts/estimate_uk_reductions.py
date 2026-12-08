# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Estimate conditional UK live birth reductions and keep an audit of missing populations."""

import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from check_threshold_age_evidence import (
    EARLY_AGES,
    EARLY_TOTALS,
    SCOTTISH,
    WELSH,
    evidence_exposures,
    published_bounds,
)
from dse_research_utils.environment.setup import init_script
from dse_research_utils.metadata.provenance import sha256_file
from fit_ratio_trends import save_table

from dspopulations_uk_births.annual_expected import annual_age_profiles
from dspopulations_uk_births.file_io import write_atomically, write_text_atomically
from dspopulations_uk_births.maternal_age_sensitivity import risk_profiles
from dspopulations_uk_births.models.ukb05 import annual_counts
from dspopulations_uk_births.paths import (
    DATA_DIR,
    RAW_DIR,
    REPO_ROOT,
    resolve_output_root,
)
from dspopulations_uk_births.plot_colours import REDUCTION_COLOUR
from dspopulations_uk_births.register_age import SHAPES
from dspopulations_uk_births.study import STUDY_START_YEAR

EW = "England and Wales"
TRANSFER = "same ratio as covered populations"
# Pool diagnosis years. Break the series when Scottish birth counts become available.
HISTORICAL = ((1989, 1994), (1995, 1999), (2000, 2004), (2005, 2009), (2010, 2013))


def national_expectations(births, limits):
    records = []
    for info, counts in annual_age_profiles(births, RAW_DIR):
        for curve, risk in risk_profiles(counts.index.to_numpy(float), limits).items():
            expected = info["live_births"] * np.average(risk, weights=counts)
            records.append((info["year"], info["nation"], curve, expected))
    national = pd.DataFrame(records, columns=["year", "nation", "curve", "expected"])
    stored = pd.read_csv(DATA_DIR / "expected-live-births.csv").set_index(
        ["year", "nation"]
    )
    central = national.loc[national.curve.eq("central")].set_index(["year", "nation"])
    pd.testing.assert_index_equal(stored.sort_index().index, central.sort_index().index)
    np.testing.assert_allclose(
        central.expected,
        stored.loc[central.index, "expected_live_births"],
        atol=1e-7,
        rtol=0,
    )
    return national


def register_expectations(births, annual):
    # Reconstruct the earlier reference scenario from the annual published bounds.
    bounds = published_bounds().reset_index()
    bounds["published_low"] = bounds.older_low / bounds.published_live
    bounds["published_high"] = bounds.older_high / bounds.published_live
    evidence = pd.concat(
        [bounds.assign(allocation="standard", shape=sh) for sh in SHAPES]
    )
    results = []
    for _, welsh, lookup in evidence_exposures(evidence, births, annual):
        if welsh != "national":
            continue
        for key, values in lookup.items():
            nation, shape, start, end, _, curve = key
            midpoint = 0 if nation == "England" else 0.5
            if shape == "all-ages" and start == end == midpoint:
                years = annual.loc[annual.nation.eq(nation), "year"]
                results.extend(
                    (y, nation, curve, v) for y, v in zip(years, values, strict=True)
                )
    return pd.DataFrame(
        results, columns=["year", "nation", "curve", "register_expected"]
    )


def contributions(national, annual, historical, register):
    rows = national.pivot(index=["year", "curve"], columns="nation", values="expected")
    # NDSCR gives one count across England and Wales. The older ONS combined
    # table includes births to non-residents. Use resident expectations when available.
    both = rows[["England", "Wales"]].sum(axis=1, min_count=2)
    early = rows.index.get_level_values("year") <= 2013
    years = rows.index.get_level_values("year")
    if (
        both[years >= 1993].isna().any()
        or rows[["Scotland", "Northern Ireland"]].isna().any().any()
        or rows.loc[years < 1993, EW].isna().any()
    ):
        raise ValueError("Incomplete UK maternal-age coverage")
    rows.loc[early & (years >= 1993), EW] = both[early & (years >= 1993)]
    rows.loc[early, ["England", "Wales"]] = np.nan
    rows.loc[~early, EW] = np.nan
    tidy = rows.stack().dropna().rename("expected").reset_index()
    case_cols = [
        "year",
        "nation",
        "recorded_live_births",
        "source",
        "release",
        "definition",
        "dated_by",
    ]
    cases = pd.concat([annual[case_cols], historical[case_cols]], ignore_index=True)
    tidy = tidy.merge(
        cases, on=["year", "nation"], how="left", validate="many_to_one"
    ).merge(register, on=["year", "nation", "curve"], how="left", validate="one_to_one")
    old = tidy.nation.eq(EW)
    # Use the combined ONS source population for the historical register rate.
    denom = national.loc[national.nation.eq(EW)].set_index(["year", "curve"]).expected
    tidy.loc[old, "register_expected"] = denom.loc[
        pd.MultiIndex.from_frame(tidy.loc[old, ["year", "curve"]])
    ].to_numpy()
    if not tidy.recorded_live_births.notna().equals(tidy.register_expected.notna()):
        raise ValueError(
            "A register count and its age-based expectation must be paired"
        )
    return tidy


def estimates(period):
    """Compute counts in each covered population before combining with missing areas."""
    rows = []
    for curve, g in period.groupby("curve"):
        covered = g.dropna(subset=["recorded_live_births"])
        expected = g.expected.sum()
        expected_covered = covered.expected.sum()
        if expected_covered <= 0:
            raise ValueError("A UK scenario needs a covered population")
        reported = covered.recorded_live_births.sum()
        scaled = 0.0
        for _, unit in covered.groupby("nation"):
            scaled += (
                unit.recorded_live_births.sum()
                * unit.expected.sum()
                / unit.register_expected.sum()
            )
        missing = expected - expected_covered
        for completeness in (1.0, 0.9, 0.8):
            actual_covered = scaled / completeness
            for policy, missing_ratio in [
                (
                    TRANSFER,
                    actual_covered / expected_covered,
                ),
                ("no reduction in missing populations", 1.0),
                ("no live births with Down syndrome in missing populations", 0.0),
            ]:
                actual_missing = missing * missing_ratio
                actual = actual_covered + actual_missing
                rows.append(
                    (
                        curve,
                        completeness,
                        policy,
                        expected,
                        expected_covered,
                        reported,
                        actual_covered,
                        actual_missing,
                        actual,
                        expected - actual,
                        100 * (1 - actual / expected),
                    )
                )
    return pd.DataFrame(
        rows,
        columns=[
            "curve",
            "assumed_completeness",
            "missing_population_assumption",
            "uk_expected",
            "covered_expected",
            "covered_recorded",
            "covered_estimated_actual",
            "missing_estimated_actual",
            "uk_estimated_actual",
            "uk_expected_minus_actual",
            "uk_reduction_percent",
        ],
    )


def recent_periods(result):
    """Add annual counts before calculating a period percentage."""
    tables = []
    for start, end in ((2015, 2020), (2021, 2023)):
        annual = result.loc[
            result.start_year.eq(result.end_year)
            & result.start_year.between(start, end)
        ]
        keys = [
            "curve",
            "assumed_completeness",
            "missing_population_assumption",
            "covered",
            "missing",
        ]
        totals = annual.groupby(keys)
        if annual.empty or not totals.size().eq(end - start + 1).all():
            raise ValueError(f"Missing or inconsistent coverage for {start} to {end}")
        counts = (
            totals[
                [
                    "uk_expected",
                    "covered_expected",
                    "covered_recorded",
                    "covered_estimated_actual",
                    "missing_estimated_actual",
                    "uk_estimated_actual",
                    "uk_expected_minus_actual",
                ]
            ]
            .sum()
            .reset_index()
        )
        counts["uk_reduction_percent"] = (
            100 * counts.uk_expected_minus_actual / counts.uk_expected
        )
        tables.append(counts.assign(start_year=start, end_year=end))
    return pd.concat(tables, ignore_index=True)


def plot_reductions(result, destination):
    selected = result.loc[
        result.curve.eq("central") & result.missing_population_assumption.eq(TRANSFER)
    ]
    points = selected.pivot(
        index=["start_year", "end_year"],
        columns="assumed_completeness",
        values="uk_reduction_percent",
    )
    fig, ax = plt.subplots(figsize=(10, 4.6), layout="none")
    fig.subplots_adjust(left=0.08, right=0.98, bottom=0.21, top=0.81)
    fig.text(
        0.08,
        0.94,
        "Estimated UK reduction in live births of babies with Down syndrome",
        fontsize=15,
        weight="bold",
    )
    fig.text(
        0.08,
        0.86,
        "Dots and horizontal lines assume 90% recording. Vertical bars span 80% to 100% recording.",
        fontsize=10,
    )
    for (start, end), values in points.iterrows():
        x = (start + end) / 2
        if start != end:
            ax.hlines(
                values[0.9],
                start - 0.4,
                end + 0.4,
                color=REDUCTION_COLOUR,
                linewidth=2.4,
            )
        ax.errorbar(
            x,
            values[0.9],
            yerr=[[values[0.9] - values[0.8]], [values[1.0] - values[0.9]]],
            fmt="o",
            color=REDUCTION_COLOUR,
            capsize=3,
            markersize=4,
        )
    ax.set_ylabel("Reduction (%)")
    ax.set_ylim(0, 65)
    ax.set_xticks([1989, 1995, 2000, 2005, 2010, 2015, 2020, 2023])
    ax.set_xlim(1988, 2024)
    ax.grid(axis="y", color="0.89")
    ax.spines[["top", "right"]].set_visible(False)
    fig.text(
        0.08,
        0.075,
        "1989–2013 uses pooled diagnosis years. From 2015 each dot represents one year.",
        fontsize=9,
    )
    fig.text(
        0.08,
        0.025,
        "Each estimate assumes the same actual-to-expected ratio in covered and missing populations.",
        fontsize=9,
    )
    write_atomically(
        destination,
        lambda path: fig.savefig(path, format="png", dpi=160, facecolor="white"),
    )
    plt.close(fig)


def main():
    init_script()
    out = resolve_output_root() / "uk-reductions"
    out.mkdir(parents=True, exist_ok=True)
    births_file = DATA_DIR / "births-by-mother-age.csv"
    limits_file = DATA_DIR / "extracted/morris-2005.csv"
    comparison_file = DATA_DIR / "recorded-to-expected.csv"
    births = pd.read_csv(births_file)
    comparisons = pd.read_csv(comparison_file)
    annual = annual_counts(comparisons)
    historical = comparisons.loc[
        comparisons.nation.eq(EW)
        & comparisons.period_type.eq("annual")
        & comparisons.dated_by.eq("diagnosis")
        & comparisons.release.eq("ndscr-2013")
    ].copy()
    historical["year"] = historical.period_start.str[:4].astype(int)
    if (
        set(historical.year) != set(range(STUDY_START_YEAR, 2014))
        or historical.year.duplicated().any()
    ):
        raise ValueError("Unexpected historical NDSCR coverage")
    national = national_expectations(births, pd.read_csv(limits_file))
    bases = contributions(
        national, annual, historical, register_expectations(births, annual)
    )
    save_table(bases, out / "population-inputs.csv")
    audit = []
    periods = []
    for year, rows in bases.loc[bases.curve.eq("central")].groupby("year"):
        recorded = rows.recorded_live_births.notna()
        present = sorted(rows.loc[recorded, "nation"])
        absent = sorted(rows.loc[~recorded, "nation"])
        if year <= 2013:
            status = "pooled diagnosis-year proxy"
        elif "England" in present and "Scotland" in present:
            status = "annual conditional estimate"
            periods.append((year, year))
        else:
            status = "insufficient coverage"
        audit.append(
            (
                year,
                status,
                ", ".join(present),
                ", ".join(absent),
                rows.expected.sum(),
                rows.loc[recorded, "expected"].sum() / rows.expected.sum(),
            )
        )
    coverage = pd.DataFrame(
        audit,
        columns=[
            "year",
            "basis",
            "covered",
            "missing",
            "uk_expected",
            "fraction_expected_in_covered_populations",
        ],
    )
    england_diagnoses = comparisons.loc[
        comparisons.nation.eq("England")
        & comparisons.release.eq("ncardrs-2015")
        & comparisons.period_type.eq("annual")
        & comparisons.dated_by.eq("diagnosis")
    ]
    coverage = coverage.merge(
        england_diagnoses.assign(
            year=england_diagnoses.period_start.str[:4].astype(int)
        )
        .set_index("year")
        .recorded_live_births.astype("Int64")
        .rename("england_diagnosis_year_live_births"),
        on="year",
        how="left",
        validate="one_to_one",
    )
    save_table(coverage, out / "annual-coverage.csv")
    tables = []
    for start, end in [*HISTORICAL, *periods]:
        sub = bases.loc[bases.year.between(start, end)]
        coverage_period = coverage.loc[coverage.year.between(start, end)]
        if (
            len(coverage_period) != end - start + 1
            or coverage_period.covered.nunique() != 1
        ):
            raise ValueError(f"Population coverage changed within {start} to {end}")
        tables.append(
            estimates(sub).assign(
                start_year=start,
                end_year=end,
                basis=coverage_period.basis.iat[0],
                covered=coverage_period.covered.iat[0],
                missing=coverage_period.missing.iat[0],
            )
        )
    result = pd.concat(tables, ignore_index=True)
    save_table(result, out / "uk-reduction-scenarios.csv")
    save_table(recent_periods(result), out / "uk-reduction-periods.csv")
    # The note keeps its committed figure as a dated record. Write new figures here.
    plot_reductions(result, out / "uk-reductions.png")
    inputs = [
        births_file,
        limits_file,
        comparison_file,
        DATA_DIR / "expected-live-births.csv",
        Path(__file__),
        REPO_ROOT / "scripts/check_threshold_age_evidence.py",
        REPO_ROOT / "src/dspopulations_uk_births/annual_expected.py",
        REPO_ROOT / "src/dspopulations_uk_births/expected.py",
        REPO_ROOT / "src/dspopulations_uk_births/maternal_age_sensitivity.py",
        REPO_ROOT / "src/dspopulations_uk_births/register_age.py",
        REPO_ROOT / "src/dspopulations_uk_births/models/ukb05.py",
        REPO_ROOT / "uv.lock",
    ]

    inputs.extend(
        [
            EARLY_AGES,
            EARLY_TOTALS,
            SCOTTISH,
            WELSH,
            RAW_DIR / "ons/ons-registrations-2025-v2.xlsx",
            RAW_DIR / "nrs/nrs-births-2025.xlsx",
        ]
    )
    write_text_atomically(
        out / "manifest.json",
        json.dumps(
            {str(p.relative_to(REPO_ROOT)): sha256_file(p) for p in inputs}, indent=2
        )
        + "\n",
    )
    print(out)


if __name__ == "__main__":
    main()
