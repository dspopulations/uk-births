# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""UK live birth scenarios using register-specific recording paths."""

import itertools
import json
import re
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from dse_research_utils.environment.setup import init_script
from dse_research_utils.metadata.provenance import sha256_file
from estimate_uk_reductions import TRANSFER
from fit_ratio_trends import save_table
from pypdf import PdfReader
from python_calamine import CalamineWorkbook

from dspopulations_uk_births.file_io import write_atomically, write_text_atomically
from dspopulations_uk_births.paths import (
    DATA_DIR,
    RAW_DIR,
    REPO_ROOT,
    resolve_output_root,
)
from dspopulations_uk_births.plot_colours import ESTIMATED_COLOUR, REFERENCE_COLOUR

SOURCES = ("ndscr", "ncardrs", "sliccd", "caris", "cardriss")
PATHS = ("improving", "declining")
SUPPLEMENT = RAW_DIR / "doidge/2020-supplement.pdf"
NCARDRS = RAW_DIR / "ncardrs/2017-tables.ods"
POOLED = [(1989, 1994), (1995, 1997)]
LINKED_YEARS = range(1998, 2014)
ANNUAL_YEARS = range(1989, 2024)
LONG_OVERLAP = "diagnosis-2005-2013"
BIRTH_PERIODS = [*POOLED, *((year, year) for year in ANNUAL_YEARS)]


def english_evidence():
    """Read the register count and the last two estimates in table S3 on PDF page 12."""
    if (
        sha256_file(SUPPLEMENT)
        != "faf14d690e5863d48bf75342c1993210126798a1a3fdda4d092e695ae66ef03c"
    ):
        raise ValueError("Unexpected Doidge supplement")
    page = PdfReader(SUPPLEMENT).pages[11].extract_text(extraction_mode="layout")
    if "Table S3" not in page or "undetected" not in page:
        raise ValueError("Expected English linkage table S3")
    records = []
    for line in page.splitlines():
        if re.fullmatch(r"\s*\d{4}(?:\s+\d+){7}\s*", line):
            year, recorded, *_, linked, total = map(int, line.split())
            records.append((year, recorded, total, recorded / total, linked))
    result = pd.DataFrame(
        records,
        columns=[
            "year",
            "ndscr_recorded",
            "estimated_total",
            "completeness",
            "linked_before_undetected",
        ],
    )
    if result.year.tolist() != list(LINKED_YEARS):
        raise ValueError("Incomplete English validation series")
    return result.set_index("year")


def linked_population_inputs(base, births, evidence):
    """Replace the overlapping England and Wales series with separate resident populations."""
    linked = (
        births.loc[
            births.year.isin(LINKED_YEARS) & births.nation.isin(["England", "Wales"]),
            ["year", "nation", "expected_live_births"],
        ]
        .rename(columns={"expected_live_births": "expected"})
        .assign(curve="central")
    )
    england = linked.loc[linked.nation.eq("England")].merge(
        evidence[["ndscr_recorded", "estimated_total"]],
        on="year",
        validate="one_to_one",
    )
    england = england.rename(
        columns={
            "ndscr_recorded": "recorded_live_births",
            "estimated_total": "published_estimate",
        }
    )
    england = england.assign(
        source="ndscr",
        release="doidge-2020",
        definition="doidge-ndscr",
        dated_by="birth",
        register_expected=england.expected,
    )
    old = base.year.isin(LINKED_YEARS) & base.nation.eq("England and Wales")
    result = pd.concat(
        [base.loc[~old], england, linked.loc[linked.nation.eq("Wales")]],
        ignore_index=True,
    ).sort_values(["year", "nation"])
    # Every year needs four national expectations. Scottish live birth counts
    # enter from 2000, so dropping one must not silently impute that nation.
    years = result.loc[result.year.isin(LINKED_YEARS)]
    expected = years.pivot(index="year", columns="nation", values="expected")
    if (
        set(expected.columns) != {"England", "Wales", "Scotland", "Northern Ireland"}
        or not expected.reindex(LINKED_YEARS).gt(0).all().all()
    ):
        raise ValueError("Incomplete national expectations in the linkage period")
    covered = years.nation.eq("England") | (
        years.nation.eq("Scotland") & years.year.ge(2000)
    )
    if (
        not years.recorded_live_births.notna().equals(covered)
        or not years.loc[covered, "register_expected"].gt(0).all()
    ):
        raise ValueError("Missing or unexpected register input in the linkage period")
    return result


def english_diagnosis_adjustments(comparisons, evidence):
    """Calibrate the PHE table 5.2 diagnosis-year series against Doidge birth years."""
    series = comparisons.loc[
        comparisons.nation.eq("England")
        & comparisons.release.eq("ncardrs-2015")
        & comparisons.definition.eq("ncardrs-cytogenetic-diagnosis")
        & comparisons.period_type.eq("annual")
        & comparisons.dated_by.eq("diagnosis")
    ].copy()
    series["year"] = series.period_start.str[:4].astype(int)
    series = series.set_index("year").sort_index()
    if (
        series.index.tolist() != list(range(2005, 2015))
        or not series.recorded_live_births.gt(0).all()
    ):
        raise ValueError(
            "Expected one positive English diagnosis-year count per year, 2005 to 2014"
        )
    rows = []
    for start, path in [(2011, "reference"), (2005, LONG_OVERLAP)]:
        years = range(start, 2014)
        diagnosed = series.loc[years, "recorded_live_births"].sum()
        birth_estimate = evidence.loc[years, "estimated_total"]
        if not birth_estimate.gt(0).all():
            raise ValueError(
                "Missing English birth-year estimate in calibration period"
            )
        factor = birth_estimate.sum() / diagnosed
        rows.append(
            (
                path,
                start,
                2013,
                diagnosed,
                birth_estimate.sum(),
                factor,
                factor * series.at[2014, "recorded_live_births"],
            )
        )
    adjustments = pd.DataFrame(
        rows,
        columns=[
            "path",
            "start_year",
            "end_year",
            "diagnosis_year_count",
            "birth_year_estimate",
            "factor",
            "england_2014",
        ],
    )
    return series.loc[2014], adjustments


def unknown_live_births():
    """Allocate national unknowns by timing using known outcomes in seven established regions."""
    with CalamineWorkbook.from_path(NCARDRS) as book:
        national, regions = [
            book.get_sheet_by_name(name).to_python(skip_empty_area=False)
            for name in ("Table_11", "Table_14")
        ]

    def count(value):
        if not isinstance(value, (int, float)) or value < 0 or int(value) != value:
            raise ValueError(f"Expected a count in the 2017 workbook, got {value!r}")
        return int(value)

    records = []
    for col in (2, 4, 6):
        year = count(national[3][col])
        for stage, row in (("antenatal", 6), ("postnatal", 12)):
            if (
                str(national[row][0]).lower() != stage
                or regions[row + 5][1] != "Unknown"
            ):
                raise ValueError("Unexpected diagnosis-stage rows")
            unknown = count(national[row + 5][col])
            live = count(regions[row + 4][col])
            known = count(regions[row][col]) - count(regions[row + 5][col])
            records.append((year, stage, unknown, live, known, unknown * live / known))
    return pd.DataFrame(
        records,
        columns=[
            "year",
            "stage",
            "national_unknown",
            "regional_live",
            "regional_known",
            "imputed_live",
        ],
    )


def recording(source, year, path, historical, late_sensitivity):
    """Return assumed sensitivity and share of routine positives confirmed, respectively."""
    direction = {"reference": 0, "improving": 1, "declining": -1}[path]
    if source == "ndscr":
        if year >= 1998:
            return historical.at[year, "completeness"], 1.0
        anchor = historical.at[1998, "completeness"]
        first = {"improving": 0.75, "reference": anchor, "declining": 0.95}[path]
        return np.interp(year, [1989, 1998], [first, anchor]), 1.0
    if source == "sliccd":
        # Extend the singleton validation to the two calendar years and all births.
        first = {"improving": 0.80, "reference": 0.90, "declining": 0.98}[path]
        sensitivity = np.interp(
            year, [2000, 2016, 2019], [first, 0.90, late_sensitivity]
        )
        confirmed = np.interp(year, [2016, 2019], [1.0, 70 / 74])
        return sensitivity, confirmed
    start, end = {
        "ncardrs": (2015, 2023),
        "caris": (2015, 2020),
        "cardriss": (2021, 2024),
    }[source]
    return 0.90 + direction * np.interp(year, [start, end], [-0.05, 0.05]), 1.0


def make_paths(covered, historical, outcomes, adjustments=None):
    extras = outcomes.groupby("year").imputed_live.sum()
    rows = []
    for r in covered.itertuples():
        paths = (
            "reference",
            *PATHS,
            "no-outcome-imputation",
            "scottish-65",
            "scottish-84",
        )
        # A fixed recording share alone cannot convert English diagnosis years to birth years.
        # Omit the whole UK comparison so Scotland cannot appear as a partial UK total.
        if r.year != 2014:
            paths += ("fixed90",)
        calibrated = r.definition == "ncardrs-cytogenetic-diagnosis" and r.year == 2014
        if calibrated:
            if adjustments is None:
                raise ValueError("Missing English 2014 diagnosis-year adjustments")
            estimates = adjustments.set_index("path").england_2014
            for path in (*paths, LONG_OVERLAP):
                # This is one empirical adjustment, not a measured capture fraction.
                corrected = estimates.at[
                    LONG_OVERLAP if path == LONG_OVERLAP else "reference"
                ]
                rows.append(
                    (
                        r.source,
                        r.definition,
                        r.year,
                        path,
                        r.recorded_live_births,
                        0.0,
                        np.nan,
                        np.nan,
                        corrected,
                    )
                )
            continue
        for path in paths:
            main = path if path in PATHS else "reference"
            late = {"scottish-65": 0.65, "scottish-84": 0.84}.get(path, 70 / 93)
            sensitivity, confirmed = recording(r.source, r.year, main, historical, late)
            extra = extras.get(r.year, 0.0) if r.source == "ncardrs" else 0.0
            if path == "fixed90":
                sensitivity, confirmed = 0.90, 1.0
            if path in ("fixed90", "no-outcome-imputation"):
                extra = 0.0
            if pd.notna(r.published_estimate) and path != "fixed90":
                corrected = r.published_estimate
            else:
                corrected = (r.recorded_live_births + extra) * confirmed / sensitivity
            rows.append(
                (
                    r.source,
                    r.definition,
                    r.year,
                    path,
                    r.recorded_live_births,
                    extra,
                    sensitivity,
                    confirmed,
                    corrected,
                )
            )
    return pd.DataFrame(
        rows,
        columns=[
            "source",
            "definition",
            "year",
            "path",
            "recorded",
            "imputed_outcomes_live",
            "assumed_capture",
            "assumed_confirmed_share",
            "register_estimated_actual",
        ],
    )


def period_contributions(populations, periods, paths):
    """Preserve the two population transfers and diagnosis-year pooling used in the UK series."""
    results = []
    for p in periods.itertuples():
        sub = populations.loc[populations.year.between(p.start_year, p.end_year)]
        covered = sub.dropna(subset=["recorded_live_births"]).copy()
        totals = covered.groupby("nation")[["expected", "register_expected"]].transform(
            "sum"
        )
        covered["scale"] = totals.expected / totals.register_expected
        covered["missing_scale"] = sub.expected.sum() / covered.expected.sum()
        joined = covered.merge(
            paths, on=["year", "source", "definition"], validate="one_to_many"
        )
        joined["covered_actual"] = joined.register_estimated_actual * joined.scale
        joined["uk_contribution"] = joined.covered_actual * joined.missing_scale
        grouped = (
            joined.groupby(["source", "path"])[["covered_actual", "uk_contribution"]]
            .sum()
            .reset_index()
        )
        results.append(grouped.assign(start_year=p.start_year, end_year=p.end_year))
    return pd.concat(results, ignore_index=True)


def summaries(contributions):
    scenarios = {
        path: dict.fromkeys(SOURCES, path)
        for path in (
            "reference",
            "fixed90",
            "no-outcome-imputation",
            "scottish-65",
            "scottish-84",
        )
    }
    for combo in itertools.product(PATHS, repeat=len(SOURCES)):
        label = "/".join(combo) if len(set(combo)) > 1 else combo[0]
        scenarios[label] = dict(zip(SOURCES, combo, strict=True))
    scenarios[LONG_OVERLAP] = {**scenarios["reference"], "ncardrs": LONG_OVERLAP}
    tables = []
    for label, choices in scenarios.items():
        selected = contributions.loc[
            contributions.path.eq(contributions.source.map(choices))
        ]
        recent_periods = ((2015, 2020), (2021, 2023))
        if label == LONG_OVERLAP:
            selected = selected.loc[
                selected.start_year.eq(2014) & selected.end_year.eq(2014)
            ]
            recent_periods = ()
        counts = (
            selected.groupby(["start_year", "end_year"])[
                ["covered_actual", "uk_contribution"]
            ]
            .sum()
            .reset_index()
        )
        recent = []
        for start, end in recent_periods:
            annual = counts.loc[
                counts.start_year.eq(counts.end_year)
                & counts.start_year.between(start, end)
            ]
            if len(annual) != end - start + 1:
                raise ValueError("Incomplete period")
            recent.append(
                dict(
                    start_year=start,
                    end_year=end,
                    covered_actual=annual.covered_actual.sum(),
                    uk_contribution=annual.uk_contribution.sum(),
                )
            )
        counts = pd.concat([counts, pd.DataFrame(recent)], ignore_index=True).rename(
            columns={"uk_contribution": "uk_estimated_actual"}
        )
        counts["uk_per_year"] = counts.uk_estimated_actual / (
            counts.end_year - counts.start_year + 1
        )
        tables.append(counts.assign(scenario=label, **choices))
    return pd.concat(tables, ignore_index=True)


def with_prevalence(result, births):
    """Divide each estimated count by all live births in the same UK population and period."""
    by_nation = births.pivot(index="year", columns="nation", values="live_births")
    years = pd.RangeIndex(result.start_year.min(), result.end_year.max() + 1)
    by_nation = by_nation.reindex(years)
    england_wales = by_nation["England and Wales"].where(
        years < 1993, by_nation[["England", "Wales"]].sum(axis=1, min_count=2)
    )
    components = by_nation[["Scotland", "Northern Ireland"]].assign(
        england_wales=england_wales
    )
    totals = []
    for start, end in (
        result[["start_year", "end_year"]].drop_duplicates().itertuples(index=False)
    ):
        period = components.loc[start:end]
        if period.isna().any().any() or (period <= 0).any().any():
            raise ValueError(f"Missing UK live birth denominator for {start} to {end}")
        totals.append((start, end, int(period.sum().sum())))
    denominators = pd.DataFrame(
        totals, columns=["start_year", "end_year", "uk_live_births"]
    )
    result = result.merge(
        denominators, on=["start_year", "end_year"], validate="many_to_one"
    )
    result["uk_prevalence_per_10000"] = (
        10000 * result.uk_estimated_actual / result.uk_live_births
    )
    return result


def plot_results(result, destination, *, prevalence=False):
    value = "uk_prevalence_per_10000" if prevalence else "uk_per_year"
    series = result.loc[
        ~(result.start_year.ge(2015) & result.start_year.ne(result.end_year))
    ].pivot(index=["start_year", "end_year"], columns="scenario", values=value)
    fig, axes = plt.subplots(
        1,
        2,
        figsize=(14, 4.9),
        layout="none",
        sharey=True,
        gridspec_kw={"width_ratios": [1, 6]},
    )
    fig.subplots_adjust(top=0.72, bottom=0.21, left=0.10, right=0.98, wspace=0.12)
    fig.text(
        0.10,
        0.94,
        "UK live birth prevalence of Down syndrome"
        if prevalence
        else "UK live births of babies with Down syndrome",
        fontsize=17,
        weight="bold",
    )
    fig.text(
        0.10,
        0.87,
        "Estimated live births of babies with Down syndrome per 10,000 live births"
        if prevalence
        else "How the count changes when recording varies by register and year",
        fontsize=11,
    )
    for ax, annual, title in zip(
        axes,
        (False, True),
        ("Pooled periods" if prevalence else "Period averages", "Annual estimates"),
        strict=True,
    ):
        subset = series[
            (series.index.get_level_values(0) == series.index.get_level_values(1))
            == annual
        ]
        x = np.arange(len(subset))
        for i, (path, marker, colour, label) in enumerate(
            [
                ("reference", "o", ESTIMATED_COLOUR, "Reference assumptions"),
                ("improving", "^", ESTIMATED_COLOUR, "Improving where unmeasured"),
                ("declining", "v", ESTIMATED_COLOUR, "Declining where unmeasured"),
                ("fixed90", "x", REFERENCE_COLOUR, "Fixed 90% (2014 omitted)"),
            ]
        ):
            ax.scatter(
                x + (i - 1.5) * 0.12,
                subset[path],
                marker=marker,
                color=colour,
                s=26,
                label=label,
            )
        ax.set_xticks(
            x,
            [str(s) if annual else f"{s}–\n{e}" for s, e in subset.index],
            fontsize=8,
            rotation=45 if annual else 0,
        )
        ax.set_xlim(-0.5, len(x) - 0.5)
        ax.set_title(title, loc="left", fontsize=11)
        ax.grid(axis="y", color=".89", linewidth=0.6)
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].set_ylabel(
        "Per 10,000 live births" if prevalence else "Estimated births per year"
    )
    fig.legend(
        *axes[0].get_legend_handles_labels(),
        loc="upper left",
        bbox_to_anchor=(0.088, 0.85),
        ncol=4,
        frameon=False,
        fontsize=8,
    )
    fig.text(
        0.10,
        0.05,
        "1989–97 uses diagnosis years, shown annually and pooled. Missing nations take the covered populations' actual-to-expected ratio.",
        fontsize=9,
    )
    write_atomically(
        destination,
        lambda path: fig.savefig(path, format="png", dpi=160, facecolor="white"),
    )
    plt.close(fig)


def main():
    init_script()
    directory = resolve_output_root() / "uk-reductions"
    out = directory / "register-completeness"
    base_file = directory / "population-inputs.csv"
    previous_file = directory / "uk-reduction-scenarios.csv"
    base = pd.read_csv(base_file).query("curve == 'central'")
    previous = pd.read_csv(previous_file)
    reference = previous.loc[
        previous.curve.eq("central")
        & previous.assumed_completeness.eq(0.9)
        & previous.missing_population_assumption.eq(TRANSFER)
    ]
    historical = english_evidence()
    births_file = DATA_DIR / "expected-live-births.csv"
    births = pd.read_csv(births_file)
    base = linked_population_inputs(base, births, historical)
    comparison_file = DATA_DIR / "recorded-to-expected.csv"
    english, adjustments = english_diagnosis_adjustments(
        pd.read_csv(comparison_file), historical
    )
    target = base.nation.eq("England") & base.year.eq(2014)
    scottish = base.loc[base.nation.eq("Scotland") & base.year.eq(2014)]
    if (
        target.sum() != 1
        or base.loc[target, "source"].notna().any()
        or len(scottish) != 1
        or not scottish.recorded_live_births.gt(0).all()
    ):
        raise ValueError("Unexpected register coverage for the 2014 adjustment")
    for column in [
        "source",
        "release",
        "definition",
        "dated_by",
        "recorded_live_births",
    ]:
        base.loc[target, column] = english[column]
    base.loc[target, "register_expected"] = base.loc[target, "expected"]
    outcomes = unknown_live_births()
    paths = make_paths(
        base.dropna(subset=["recorded_live_births"]), historical, outcomes, adjustments
    )
    periods = pd.DataFrame(BIRTH_PERIODS, columns=["start_year", "end_year"])
    components = period_contributions(base, periods, paths)
    result = with_prevalence(summaries(components), births)
    check = reference.merge(
        result.loc[result.scenario.eq("fixed90")],
        on=["start_year", "end_year"],
        validate="one_to_one",
        suffixes=("_old", "_new"),
    )
    if set(zip(check.start_year, check.end_year, strict=True)) != {
        POOLED[0],
        *((y, y) for y in range(2015, 2024)),
    }:
        raise ValueError("Missing comparison periods")
    np.testing.assert_allclose(
        check.uk_estimated_actual_old, check.uk_estimated_actual_new, rtol=1e-12
    )
    out.mkdir(parents=True, exist_ok=True)
    for name, frame in [
        ("population-inputs", base),
        ("english-2014-adjustments", adjustments),
        ("english-linkage", historical.reset_index()),
        ("english-unknown-outcomes", outcomes),
        ("recording-paths", paths),
        ("period-contributions", components),
        ("uk-births", result),
    ]:
        save_table(frame, out / f"{name}.csv")
    inputs = [
        SUPPLEMENT,
        NCARDRS,
        comparison_file,
        base_file,
        births_file,
        previous_file,
        Path(__file__),
        REPO_ROOT / "uv.lock",
    ]
    write_text_atomically(
        out / "manifest.json",
        json.dumps({str(p): sha256_file(p) for p in inputs}, indent=2) + "\n",
    )
    plot_results(result, out / "uk-births.png")
    plot_results(result, out / "uk-prevalence.png", prevalence=True)


if __name__ == "__main__":
    main()
