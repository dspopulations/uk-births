# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Decompose changes in UK annual births and pooled live birth prevalence."""

import itertools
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
from estimate_register_adjusted_births import PATHS, SOURCES
from estimate_uk_reductions import EW
from fit_ratio_trends import save_table

from dspopulations_uk_births.annual_expected import annual_age_profiles
from dspopulations_uk_births.expected import morris_probability
from dspopulations_uk_births.file_io import write_atomically, write_text_atomically
from dspopulations_uk_births.models.ukb05 import annual_counts
from dspopulations_uk_births.paths import (
    DATA_DIR,
    RAW_DIR,
    REPO_ROOT,
    resolve_output_root,
)
from dspopulations_uk_births.plot_colours import ESTIMATED_COLOUR, REFERENCE_COLOUR
from dspopulations_uk_births.register_age import SHAPES
from dspopulations_uk_births.revisions import original_counts

PERIODS = ((1989, 1994), (2015, 2020), (2021, 2023))
CONTRASTS = (("long", PERIODS[0], PERIODS[1]), ("recent", PERIODS[1], PERIODS[2]))
COMPONENTS = ("total births", "maternal age", "remaining ratio")
UNITS = ("births per year", "per 10000 live births")
DRAWS = 20000
SEED = 19892023


def decompose(first, last):
    """Factors have shape (geographies, replicates). Change one vector at a time."""

    def evaluate(factors):
        births, risk, ratio = factors
        count = (births * risk * ratio).sum(axis=0)
        return np.stack([count, 10000 * count / births.sum(axis=0)])

    earlier, later = evaluate(first), evaluate(last)
    if not (np.isfinite(earlier).all() and np.isfinite(later).all()):
        raise ValueError("Non-finite period estimate")
    change = np.zeros((3, *earlier.shape))
    for order in itertools.permutations(range(3)):
        factors = list(first)
        previous = earlier
        for index in order:
            factors[index] = last[index]
            current = evaluate(factors)
            change[index] += (current - previous) / 6
            previous = current
    np.testing.assert_allclose(change.sum(axis=0), later - earlier, atol=1e-9)
    return np.stack([earlier, later, later - earlier, *change, change[0] + change[1]])


def age_tables(births, allocation):
    """Keep the combined ONS denominator for NDSCR and the resident target from 1993."""
    rows = []
    for info, profile in annual_age_profiles(births, RAW_DIR, allocation):
        year = info["year"]
        if not any(start <= year <= end for start, end in PERIODS):
            continue
        risk = morris_probability(profile.index.to_numpy(float))
        values = risk * profile.to_numpy() * info["live_births"] / profile.sum()
        rows.append(
            (
                year,
                info["nation"],
                info["live_births"],
                values.sum(),
                values[profile.index >= 35].sum(),
            )
        )
    national = pd.DataFrame(
        rows, columns=["year", "nation", "births", "age_expected", "older_expected"]
    )
    combined = national.loc[national.nation.eq(EW)].set_index("year").age_expected
    target = national.loc[~(national.nation.eq(EW) & national.year.ge(1993))].copy()
    target.loc[
        target.year.le(1994) & target.nation.isin(["England", "Wales"]), "nation"
    ] = EW
    return target.groupby(["year", "nation"], as_index=False).sum(), combined


def period_factors(
    cells, corrected, period, combine_ew, missing_ratio=None, older_relative=1.0
):
    """Pool historical cases before transfer. For modern periods transfer first in each year."""
    start, end = period
    group = cells.loc[cells.year.between(start, end)].copy()
    if set(group.year) != set(range(start, end + 1)):
        raise ValueError(f"Incomplete period {period}")
    group["block"] = start if end <= 1994 else group.year
    group["geography"] = (
        group.nation.replace({"England": EW, "Wales": EW})
        if combine_ew
        else group.nation
    )
    group["age_exposure"] = group.expected + (older_relative - 1) * group.older_expected
    totals = group.groupby("geography")[["births", "age_exposure"]].sum()
    actual = np.zeros((len(totals), corrected.shape[1]))
    for _, block in group.groupby("block"):
        known = block.dropna(subset=["source"])
        if known.empty:
            raise ValueError(f"No covered population in {period}")
        if not known.register_expected.gt(0).all():
            raise ValueError(f"Missing or invalid register expectation in {period}")
        covered_actual = np.zeros(corrected.shape[1])
        for _, rows in known.groupby("nation"):
            target = (
                corrected[rows.index].sum(axis=0)
                * rows.expected.sum()
                / rows.register_expected.sum()
            )
            actual[totals.index.get_loc(rows.geography.iloc[0])] += target
            covered_actual += target
        ratio = (
            covered_actual / known.expected.sum()
            if missing_ratio is None
            else missing_ratio
        )
        for name, missing in block.loc[block.source.isna()].groupby("geography"):
            actual[totals.index.get_loc(name)] += missing.expected.sum() * ratio
    births = totals.births.to_numpy()[:, None]
    age = totals.age_exposure.to_numpy()[:, None]
    return totals.index, (births / (end - start + 1), age / births, actual / age)


def calculate(cells, corrected, *, scope="UK", missing_ratio=None, older_relative=1.0):
    pairs = CONTRASTS
    if scope == "England and Scotland":
        cells = cells.loc[cells.nation.isin(["England", "Scotland"])]
        pairs = CONTRASTS[1:]
    if scope == "matched English years":
        cells = cells.loc[
            cells.nation.eq("England") & cells.denominator_check.eq("matched")
        ]
        pairs = (("matched recent subset", (2018, 2020), (2021, 2022)),)
    out = {}
    for label, early, late in pairs:
        names, first = period_factors(
            cells, corrected, early, label == "long", missing_ratio, older_relative
        )
        later_names, last = period_factors(
            cells, corrected, late, label == "long", missing_ratio, older_relative
        )
        pd.testing.assert_index_equal(names, later_names)
        out[label] = decompose(first, last)
    return out


def result_rows(results, scenario, family, scope, statistic, summarise):
    rows = []
    for contrast, values in results.items():
        for measure, pair in zip(
            ("earlier", "later", "change", *COMPONENTS, "age and total births"),
            values,
            strict=True,
        ):
            for unit, draws in zip(UNITS, pair, strict=True):
                rows.append(
                    (
                        scope,
                        contrast,
                        family,
                        scenario,
                        statistic,
                        measure,
                        unit,
                        summarise(draws),
                    )
                )
    return rows


def draw_corrections(cells, outcomes, rng, validation):
    """Keep the same validation draw in every year to which it applies."""
    recorded = cells.recorded.fillna(0).to_numpy()[:, None]
    extra = np.broadcast_to(
        cells.imputed_outcomes_live.fillna(0).to_numpy()[:, None], (len(cells), DRAWS)
    ).copy()
    scale = np.broadcast_to(
        (cells.assumed_confirmed_share / cells.assumed_capture)
        .fillna(1)
        .to_numpy()[:, None],
        extra.shape,
    ).copy()
    if not validation:
        return (rng.poisson(recorded, size=extra.shape) + extra) * scale
    # Resample matched, enhanced-only and routine-only diagnoses jointly (table S11).
    matched, missed, unconfirmed = rng.multinomial(
        97, np.array([70, 23, 4]) / 97, DRAWS
    ).T
    sensitivity = matched / (matched + missed)
    confirmed = matched / (matched + unconfirmed)
    for idx, row in cells.loc[cells.source.eq("sliccd")].iterrows():
        weight = np.clip((row.year - 2016) / 3, 0, 1)
        scale[idx] = (1 + weight * (confirmed - 1)) / (
            0.90 + weight * (sensitivity - 0.90)
        )
    # Resample known regional outcomes within each diagnosis stage and year.
    # Estimate the expected number live among the unknowns, as in the reference.
    for year, rows in outcomes.groupby("year"):
        (idx,) = cells.index[cells.source.eq("ncardrs") & cells.year.eq(year)]
        extra[idx] = 0
        for r in rows.itertuples():
            share = (
                rng.binomial(
                    r.regional_known, r.regional_live / r.regional_known, DRAWS
                )
                / r.regional_known
            )
            extra[idx] += r.national_unknown * share
    return (recorded + extra) * scale


def alternative_ages(births, annual, cells):
    """Change age-band weights or the register's age distribution under published bounds."""
    bounds = published_bounds().reset_index()
    bounds["published_low"] = bounds.older_low / bounds.published_live
    bounds["published_high"] = bounds.older_high / bounds.published_live
    allocations = ("standard", "scotland-nearby", "scotland-pooled")
    evidence = pd.concat(
        [
            bounds.assign(allocation=a, shape=s)
            for a, s in itertools.product(allocations, SHAPES)
        ]
    )
    for allocation, welsh, lookup in evidence_exposures(evidence, births, annual):
        if welsh != "national":
            continue
        national, combined = age_tables(births, allocation)
        base = cells.drop(columns=["births", "age_expected", "older_expected"]).merge(
            national, on=["year", "nation"], validate="one_to_one"
        )
        pd.testing.assert_frame_equal(
            base[["year", "nation"]], cells[["year", "nation"]]
        )
        base["expected"] = base.age_expected
        old = base.nation.eq(EW)
        base.loc[old, "register_expected"] = base.loc[old, "year"].map(combined)
        settings = [("all-ages", 0.5, 0.5)]
        if allocation == "standard":
            settings += [
                (shape, lo, hi)
                for shape in SHAPES
                for lo, hi in ((0, 0), (1, 1), (0, 1), (1, 0))
            ]
        for shape, start, end in settings:
            updated = base.copy()
            for nation, group in annual.groupby("nation"):
                key = (
                    nation,
                    "all-ages" if nation == "England" else shape,
                    0 if nation == "England" else start,
                    0 if nation == "England" else end,
                    allocation,
                    "central",
                )
                rates = pd.Series(lookup[key], index=group.year)
                use = updated.nation.eq(nation) & updated.source.notna()
                updated.loc[use, "register_expected"] = updated.loc[use, "year"].map(
                    rates
                )
            name = f"{allocation}/{shape}/{start:g}-{end:g}"
            if allocation == "standard" and start == end == 0.5:
                np.testing.assert_allclose(
                    updated.register_expected, cells.register_expected
                )
                continue
            yield name, updated


def plot(results, path):
    fig, axes = plt.subplots(
        2, 2, figsize=(10.4, 5.8), sharey=True, layout="constrained"
    )
    fig.suptitle("Changes in UK live births of babies with Down syndrome")
    measures = ["change", *COMPONENTS]
    for col, (contrast, title) in enumerate(
        [("long", "1989–94 to 2015–20"), ("recent", "2015–20 to 2021–23")]
    ):
        for row, unit in enumerate(UNITS):
            ax = axes[row, col]
            group = results.loc[
                results.contrast.eq(contrast)
                & results.scope.eq("UK")
                & results.unit.eq(unit)
            ]
            main = (
                group.loc[group.scenario.eq("reference")]
                .set_index("measure")
                .loc[measures]
            )
            span = (
                group.loc[group.family.eq("recording paths")]
                .groupby("measure")
                .value.agg(["min", "max"])
                .loc[measures]
            )
            y = np.arange(4)
            ax.axvline(0, color="0.65", linewidth=0.9)
            ax.hlines(
                y,
                span["min"],
                span["max"],
                color=REFERENCE_COLOUR,
                linewidth=3.5,
                label="Range across recording paths",
            )
            ax.scatter(
                main.value,
                y,
                color=ESTIMATED_COLOUR,
                marker="D",
                s=32,
                label="Reference estimate",
                zorder=3,
            )
            ax.set_yticks(
                y, ["Net change", "Total births", "Maternal age", "Remaining ratio"]
            )
            ax.set_ylim(3.5, -0.5)
            ax.set_xlabel(
                "Births per year" if row == 0 else "Births per 10,000 live births"
            )
            ax.grid(axis="x", alpha=0.2)
            if row == 0:
                ax.set_title(title)
    for left, right in axes:
        lo = min(left.get_xlim()[0], right.get_xlim()[0])
        hi = max(left.get_xlim()[1], right.get_xlim()[1])
        left.set_xlim(lo, hi)
        right.set_xlim(lo, hi)
    fig.legend(
        *axes[0, 0].get_legend_handles_labels(),
        loc="outside lower center",
        ncol=2,
        frameon=False,
    )
    write_atomically(
        path, lambda p: fig.savefig(p, format="png", dpi=170, facecolor="white")
    )
    plt.close(fig)


def main():
    init_script()
    root = resolve_output_root() / "uk-reductions"
    directory = root / "register-completeness"
    pop_file, path_file = (
        root / "population-inputs.csv",
        directory / "recording-paths.csv",
    )
    comparison_file = DATA_DIR / "recorded-to-expected.csv"
    age_file, register_file = (
        DATA_DIR / "births-by-mother-age.csv",
        DATA_DIR / "register-observations.csv",
    )
    national_file, unknown_file = (
        directory / "uk-births.csv",
        directory / "english-unknown-outcomes.csv",
    )
    pops = pd.read_csv(pop_file)
    pops = pops.loc[pops.year.between(1989, 1994) | pops.year.between(2015, 2023)]
    births = pd.read_csv(age_file)
    national, _ = age_tables(births, "standard")
    annual = annual_counts(pd.read_csv(comparison_file))
    paths = pd.read_csv(path_file)
    reference = paths.loc[paths.path.eq("reference")]
    cells = pops.loc[pops.curve.eq("central")].merge(
        national, on=["year", "nation"], validate="one_to_one"
    )
    np.testing.assert_allclose(cells.expected, cells.age_expected)
    cells = cells.merge(
        reference,
        on=["year", "source", "definition"],
        how="left",
        validate="many_to_one",
    ).merge(
        annual[["year", "nation", "denominator_check"]],
        on=["year", "nation"],
        how="left",
        validate="one_to_one",
    )
    if not cells.recorded.notna().equals(cells.source.notna()):
        raise ValueError("Missing register recording paths")
    corrected = cells.register_estimated_actual.fillna(0).to_numpy()[:, None]
    rows = []
    endpoints = pd.read_csv(national_file)
    endpoints = endpoints.loc[
        endpoints.set_index(["start_year", "end_year"]).index.isin(PERIODS)
    ]

    def add(c, counts, label, family, scope="UK", **kwargs):
        result = calculate(c, counts, scope=scope, **kwargs)
        rows.extend(
            result_rows(result, label, family, scope, "estimate", lambda a: a.item())
        )
        return result

    def check_endpoints(result, label):
        source = endpoints.loc[endpoints.scenario.eq(label)].set_index(
            ["start_year", "end_year"]
        )
        for name, first, last in CONTRASTS:
            for i, key in enumerate((first, last)):
                np.testing.assert_allclose(
                    result[name][i, :, 0],
                    source.loc[
                        key, ["uk_per_year", "uk_prevalence_per_10000"]
                    ].to_numpy(float),
                    rtol=1e-10,
                )

    check_endpoints(add(cells, corrected, "reference", "reference"), "reference")
    # Doidge gives an overall plausibility range for 1998–2013, not limits for
    # 1989–94. Test transferring its relative width to the historical correction.
    for name, prevalence in (("lower", 11.6), ("upper", 12.7)):
        scaled = corrected.copy()
        scaled[cells.source.eq("ndscr")] *= prevalence / 12.3
        add(
            cells,
            scaled,
            f"historical linkage {name}",
            "historical validation transfer",
        )
    for scope in ("England and Scotland", "matched English years"):
        add(cells, corrected, scope, "coverage", scope)
    for multiple in (0.75, 1.25):
        add(
            cells,
            corrected,
            f"age 35+ ratio x{multiple}",
            "age-specific ratios",
            older_relative=multiple,
        )
    for ratio in (0, 1):
        add(
            cells,
            corrected,
            f"missing ratio {ratio}",
            "missing nations",
            missing_ratio=ratio,
        )

    for label, g in endpoints.groupby("scenario"):
        if label == "reference":
            continue
        choices = g.iloc[0][list(SOURCES)].to_dict()
        selected = paths.loc[paths.path.eq(paths.source.map(choices))]
        joined = cells[["year", "source"]].merge(
            selected[["year", "source", "register_estimated_actual"]],
            on=["year", "source"],
            how="left",
            validate="many_to_one",
        )
        if not joined.register_estimated_actual.notna().equals(cells.source.notna()):
            raise ValueError(f"Missing recording assumption in {label}")
        family = (
            "recording paths"
            if set(choices.values()) <= set(PATHS)
            else "recording checks"
        )
        values = joined.register_estimated_actual.fillna(0).to_numpy()[:, None]
        check_endpoints(add(cells, values, label, family), label)
        if family == "recording paths":
            add(cells, values, label, family, scope="England and Scotland")

    for curve, age in pops.loc[pops.curve.ne("central")].groupby("curve"):
        changed = cells.drop(columns=["expected", "register_expected"]).merge(
            age[["year", "nation", "expected", "register_expected"]],
            on=["year", "nation"],
            validate="one_to_one",
        )
        pd.testing.assert_frame_equal(
            changed[["year", "nation"]], cells[["year", "nation"]]
        )
        add(changed, corrected, curve, "Morris curve")
    for label, changed in alternative_ages(births, annual, cells):
        add(changed, corrected, label, "age allocation and register ages")

    original, _ = original_counts(annual, pd.read_csv(register_file))
    # Isolate the count revision. Some original releases omit the all-birth denominator.
    vintage = cells.merge(
        original[["year", "nation", "recorded_live_births"]],
        on=["year", "nation"],
        how="left",
        suffixes=("", "_first"),
        validate="one_to_one",
    )
    replace = vintage.source.notna() & vintage.recorded_live_births_first.notna()
    first_counts = corrected.copy()
    delta = (
        vintage.loc[replace, "recorded_live_births_first"]
        - vintage.loc[replace, "recorded"]
    )
    first_counts[replace, 0] += (
        delta
        * vintage.loc[replace, "assumed_confirmed_share"]
        / vintage.loc[replace, "assumed_capture"]
    )
    add(vintage, first_counts, "original where comparable", "revisions")

    rng = np.random.default_rng(SEED)
    for validation, label in [
        (True, "validation resampling"),
        (False, "count variation"),
    ]:
        draws = draw_corrections(cells, pd.read_csv(unknown_file), rng, validation)
        result = calculate(cells, draws)
        for q in (0.025, 0.975):
            rows.extend(
                result_rows(
                    result,
                    label,
                    "conditional intervals",
                    "UK",
                    f"q{q:g}",
                    lambda a, q=q: np.quantile(a, q),
                )
            )

    results = pd.DataFrame(
        rows,
        columns=[
            "scope",
            "contrast",
            "family",
            "scenario",
            "statistic",
            "measure",
            "unit",
            "value",
        ],
    )
    out = root / "period-contrasts"
    out.mkdir(parents=True, exist_ok=True)
    save_table(results, out / "contrasts.csv")
    span = (
        results.loc[results.family.eq("recording paths")]
        .groupby(["scope", "contrast", "measure", "unit"])
        .value.agg(["min", "max"])
        .reset_index()
    )
    save_table(span, out / "recording-ranges.csv")
    # The note keeps its committed figure as a dated record. Write new figures here.
    plot(results, out / "period-contrasts.png")
    files = [
        pop_file,
        path_file,
        national_file,
        unknown_file,
        age_file,
        comparison_file,
        register_file,
        Path(__file__),
        DATA_DIR / "extracted/morris-2005.csv",
        WELSH,
        EARLY_TOTALS,
        EARLY_AGES,
        SCOTTISH,
        RAW_DIR / "ons/ons-registrations-2025-v2.xlsx",
        RAW_DIR / "nrs/nrs-births-2025.xlsx",
        REPO_ROOT / "scripts/check_threshold_age_evidence.py",
        REPO_ROOT / "src/dspopulations_uk_births/annual_expected.py",
        REPO_ROOT / "src/dspopulations_uk_births/expected.py",
        REPO_ROOT / "src/dspopulations_uk_births/register_age.py",
        REPO_ROOT / "src/dspopulations_uk_births/revisions.py",
        REPO_ROOT / "uv.lock",
        root / "manifest.json",
        directory / "manifest.json",
    ]
    write_text_atomically(
        out / "manifest.json",
        json.dumps(
            {
                "seed": SEED,
                "replicates": DRAWS,
                "sha256": {str(p): sha256_file(p) for p in files},
            },
            indent=2,
        )
        + "\n",
    )


if __name__ == "__main__":
    main()
