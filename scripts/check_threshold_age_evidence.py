# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Check age scenarios against published counts of births to mothers aged 35 or over."""

import argparse
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd
from check_trend_thresholds import TARGETS, evaluate
from dse_research_utils.environment.setup import init_script
from fit_shared_ratio_trend import checked_observations
from scipy.optimize import linprog

from dspopulations_uk_births import revisions
from dspopulations_uk_births.age_evidence import (
    FRACTIONS,
    WORKBOOKS,
    compatible_gap,
    evidence_exposures,
    published_bounds,
)
from dspopulations_uk_births.annual_expected import (
    ALLOCATIONS,
    annual_age_profiles,
    workbooks,
)
from dspopulations_uk_births.comparison import NATIONS, annual_counts
from dspopulations_uk_births.file_io import save_json, save_table
from dspopulations_uk_births.joint_register_age import Scenario, exposure_key
from dspopulations_uk_births.paths import DATA_DIR, RAW_DIR
from dspopulations_uk_births.posterior import (
    normalised_weights,
    open_posterior,
    require_support,
)
from dspopulations_uk_births.register_age import SHAPES
from dspopulations_uk_births.reweighting import nation_log_weights
from dspopulations_uk_births.runs import (
    file_hashes,
    project_code,
    read_json,
    verify_hashes,
)


def adjusted_pair_check(run, manifest, latest, lookup):
    """Fit the recording assumption inside the likelihood for the closest national contrast."""
    anchor = Path(manifest["completeness_run"]) / "england-up-scotland-down"
    verify_hashes(
        {"fit.nc": manifest["posterior_files_sha256"][str(anchor)]}, base=anchor
    )
    source = checked_observations(anchor)
    pd.testing.assert_frame_equal(
        source[["nation", "year", "definition"]],
        latest[["nation", "year", "definition"]],
    )
    scenario = Scenario("all-ages", 0.5, 0.5, 0.5, 0.5, "central", "standard", "latest")
    time = latest.year - latest.groupby("definition").year.transform("mean")
    sign = latest.nation.map({"Scotland": -1, "England": 1, "Wales": 0})
    records = []
    with open_posterior(anchor) as p:
        difference = (
            p.slope.sel(nation="Scotland") - p.slope.sel(nation="England")
        ).values.ravel()
        for rate in np.arange(10, 41) / 20:
            relative = np.exp(time * np.log1p(sign * rate / 100)).to_numpy()
            logw = np.sum(
                [
                    nation_log_weights(
                        p, source, {"latest": latest}, lookup, relative, n
                    )(exposure_key(n, scenario), "latest")
                    for n in NATIONS
                ],
                axis=0,
            )
            weights, ess = normalised_weights(logw)
            require_support(ess, len(weights), f"a {rate}% recording change")
            prob = weights @ (difference > 0)
            records.append((rate, prob, ess))
            if prob > 0.975:
                break
    save_table(
        pd.DataFrame(
            records,
            columns=[
                "opposing_recording_percent",
                "prob_scotland_faster",
                "weight_ess",
            ],
        ),
        run / "adjusted-pair-check.csv",
    )


def evidence_profiles(run, evidence, births, latest):
    """Let observed annual shares anchor both shapes, including changes at the Scottish break."""
    joint = read_json(run / "manifest.json")["joint_run"]
    manifest = read_json(Path(joint) / "manifest.json")
    anchor = Path(manifest["age_run"]) / "reference"
    verify_hashes(
        {"fit.nc": manifest["posterior_files_sha256"][str(anchor)]}, base=anchor
    )
    original, _ = revisions.original_counts(
        latest, pd.read_csv(DATA_DIR / "register-observations.csv")
    )
    versions = {"latest": latest, "original-where-matched": original}
    results = []
    for allocation, welsh_2015, lookup in evidence_exposures(evidence, births, latest):
        scenarios = [
            Scenario(sh, *w, *s, c, allocation, v)
            for sh, w, s, c, v in product(
                SHAPES, FRACTIONS, FRACTIONS, sorted({k[-1] for k in lookup}), versions
            )
        ]
        if allocation == "standard" and welsh_2015 == "national":
            adjusted_pair_check(run, manifest, latest, lookup)
        temp = []
        failed = evaluate(anchor, scenarios, lookup, versions, temp)
        if failed:
            raise ValueError(
                f"Insufficient overlap for age evidence scenarios: {min(failed)}"
            )
        results.extend((welsh_2015, *r) for r in temp)
    columns = [
        "welsh_2015",
        "shape",
        "wales_start_fraction",
        "wales_end_fraction",
        "scotland_start_fraction",
        "scotland_end_fraction",
        "curve",
        "allocation",
        "vintage",
        "fit",
        "weight_ess",
        *TARGETS,
    ]
    save_table(
        pd.DataFrame(results, columns=columns), run / "age-informed-thresholds.csv"
    )


def main():
    init_script()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    args = parser.parse_args()
    verify_hashes(read_json(args.run / "manifest.json")["inputs_sha256"])
    source = published_bounds()
    records = []
    births_file = DATA_DIR / "births-by-mother-age.csv"
    comparison_file = DATA_DIR / "recorded-to-expected.csv"
    births = pd.read_csv(births_file)
    latest = annual_counts(pd.read_csv(comparison_file))
    counts = latest.set_index(["nation", "year"])
    for allocation in ALLOCATIONS:
        for info, profile in annual_age_profiles(births, RAW_DIR, allocation):
            key = info["nation"], info["year"]
            if key not in source.index:
                continue
            row = source.loc[key]
            register = counts.loc[key, "register_all_live_births"]
            if key[0] == "Scotland" and row.published_live != register:
                raise ValueError(f"Register totals disagree in {key}")
            lo, hi = (
                row.older_low / row.published_live,
                row.older_high / row.published_live,
            )
            ages, values = profile.index.to_numpy(float), profile.to_numpy(float)
            for shape in SHAPES:
                low, high = [compatible_gap(ages, values, s, shape) for s in (lo, hi)]
                records.append(
                    (
                        *key,
                        allocation,
                        shape,
                        int(register),
                        *row,
                        profile.loc[35:].sum() / profile.sum(),
                        lo,
                        hi,
                        low,
                        high,
                    )
                )
    evidence = pd.DataFrame(
        records,
        columns=[
            "nation",
            "year",
            "allocation",
            "shape",
            "register_live",
            *source.columns,
            "national_share",
            "published_low",
            "published_high",
            "gap_low_years",
            "gap_high_years",
        ],
    )
    save_table(evidence, args.run / "age-evidence.csv")
    # Endpoints constrain the net change even when the path between them bends.
    # Test separately whether a straight line fits all the annual bounds.
    spans = []
    matched = evidence.loc[evidence.register_live.eq(evidence.published_live)]
    for key, group in matched.groupby(["nation", "shape", "allocation"]):
        g = group.sort_values("year")
        first, last = g.iloc[0], g.iloc[-1]
        time = (g.year - first.year) / (last.year - first.year)
        design = np.column_stack((1 - time, time))
        check = linprog(
            [0, 0],
            A_ub=np.vstack((design, -design)),
            b_ub=np.r_[g.gap_high_years, -g.gap_low_years],
            bounds=(None, None),
        )
        if check.status not in (0, 2):
            raise ValueError(
                f"Failed to check the linear age path for {key}: {check.message}"
            )
        spans.append(
            (
                first.nation,
                first["shape"],
                first.allocation,
                first.year,
                last.year,
                12 * (last.gap_low_years - first.gap_high_years),
                12 * (last.gap_high_years - first.gap_low_years),
                check.success,
            )
        )
    save_table(
        pd.DataFrame(
            spans,
            columns=[
                "nation",
                "shape",
                "allocation",
                "first_year",
                "last_year",
                "min_swing_months",
                "max_swing_months",
                "linear_path_possible",
            ],
        ),
        args.run / "age-evidence-spans.csv",
    )
    evidence_profiles(args.run, evidence, births, latest)
    inputs = [
        *WORKBOOKS,
        births_file,
        comparison_file,
        DATA_DIR / "register-observations.csv",
        DATA_DIR / "extracted/morris-2005.csv",
        *workbooks(RAW_DIR),
        *project_code(),
        args.run / "manifest.json",
    ]
    save_json(file_hashes(inputs), args.run / "age-evidence-inputs.json")


if __name__ == "__main__":
    main()
