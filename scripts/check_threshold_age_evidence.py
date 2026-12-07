# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Check age scenarios against published counts of births to mothers aged 35 or over."""

import argparse
import json
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr
from check_joint_register_age import likelihood_for_nation
from check_joint_sensitivity import checked_observations
from check_trend_thresholds import TARGETS, evaluate
from dse_research_utils.environment.setup import init_script
from dse_research_utils.metadata.provenance import sha256_file
from fit_ratio_trends import save_table
from scipy.optimize import brentq, linprog

from dspopulations_uk_births import revisions
from dspopulations_uk_births.annual_expected import annual_age_profiles
from dspopulations_uk_births.file_io import write_text_atomically
from dspopulations_uk_births.joint_register_age import Scenario, exposure_key
from dspopulations_uk_births.maternal_age_sensitivity import risk_profiles
from dspopulations_uk_births.models.ukb05 import NATIONS, annual_counts
from dspopulations_uk_births.paths import DATA_DIR, RAW_DIR
from dspopulations_uk_births.register_age import SHAPES, age_shares

WELSH = RAW_DIR / "ncchd/maternity-and-birth-statistics-2020.ods"
EARLY_AGES = RAW_DIR / "sliccd/2025-02-25-maternal-age.xlsx"
EARLY_TOTALS = RAW_DIR / "sliccd/2025-02-25.xlsx"
SCOTTISH = RAW_DIR / "cardriss/2026-10-27.xlsx"


def published_bounds():
    """Lower and upper counts older, allowing every possible age for unstated births."""
    records = []
    if (
        sha256_file(WELSH)
        != "b8eaf12ec6fc48c78d2f33cced65b34c2111d92a92fc140b87b19cfd7087c036"
    ):
        raise ValueError(f"Welsh maternity workbook checksum mismatch: {WELSH}")
    w = pd.read_excel(WELSH, "Annex_Table_27", header=None, engine="calamine")
    if w.iloc[10:14, 0].tolist() != ["35-39", "40-44", "45 or over", "All ages (a)"]:
        raise ValueError(f"{WELSH}: unexpected age labels in Annex_Table_27!A11:A14")
    for col in range(5, 11):
        year = int(w.iloc[2, col])
        live = int(w.iloc[13, col])
        older = int(w.iloc[10:13, col].sum())
        unknown = live - int(w.iloc[5:13, col].sum())
        records.append(("Wales", year, live, older, older + unknown, unknown, 0))
    early = pd.read_excel(
        EARLY_AGES, "Total No of births", engine="calamine"
    ).set_index("year")
    totals = pd.read_excel(EARLY_TOTALS, "Live and Stillbirths", engine="calamine")
    totals.columns = totals.columns.str.strip()
    for _, r in totals.iterrows():
        year = int(r["Year"])
        if year > 2020:
            continue
        total = int(early.loc[year, "All"])
        live = int(r["Number of live births"])
        still = int(r["Number of stillbirths"])
        if total != live + still:
            raise ValueError(
                f"{EARLY_AGES.name}: births in {year} disagree with {EARLY_TOTALS.name}"
            )
        known = early.loc[year, "<20":"40+"]
        older = int(known["35-39"] + known["40+"])
        unknown = int(total - known.sum())
        records.append(
            ("Scotland", year, live, older - still, older + unknown, unknown, still)
        )
    age = pd.read_excel(SCOTTISH, "Table 4a Maternal Age", header=6, engine="calamine")
    totals = pd.read_excel(SCOTTISH, "Table 1c Prevalence", header=6, engine="calamine")
    by_year = totals.loc[totals.iloc[:, 3].eq("Down's syndrome")].groupby(
        "Year pregnancy ended"
    )
    for year, g in age.loc[age.iloc[:, 2].eq("All conditions")].groupby(
        "Year pregnancy ended"
    ):
        totals_year = by_year.get_group(year)[
            ["Total births", "Live births"]
        ].drop_duplicates()
        if len(totals_year) != 1:
            raise ValueError(
                f"{SCOTTISH.name}: expected one pair of birth totals in {year}"
            )
        total, live = totals_year.iloc[0].astype(int)
        known = g.set_index(g.columns[1])["Total births"].astype(int)
        older = known[["35-39 years", "40 years plus"]].sum()
        unknown, still = total - known.sum(), total - live
        records.append(
            ("Scotland", year, live, older - still, older + unknown, unknown, still)
        )
    return pd.DataFrame(
        records,
        columns=[
            "nation",
            "year",
            "published_live",
            "older_low",
            "older_high",
            "unknown_age",
            "stillbirths",
        ],
    ).set_index(["nation", "year"])


def compatible_gap(ages, counts, share, shape):
    # The two-group mixture can attain the observed share exactly. For the
    # smooth tilt the same target share determines a unique age weighting.
    def error(gap):
        return age_shares(ages, counts, gap, shape)[ages >= 35].sum() - share

    return brentq(error, -1.4, 1.4)


FRACTIONS = ((0.0, 0.0), (0.5, 0.5), (1.0, 1.0), (0.0, 1.0), (1.0, 0.0))


def adjusted_pair_check(run, manifest, latest, lookup):
    """Fit the recording assumption inside the likelihood for the closest national contrast."""
    anchor = Path(manifest["completeness_run"]) / "england-up-scotland-down"
    if (
        sha256_file(anchor / "fit.nc")
        != manifest["posterior_files_sha256"][str(anchor)]
    ):
        raise ValueError("Changed recording fit")
    source = pd.read_csv(anchor / "observations.csv")
    checked_observations(anchor, source)
    pd.testing.assert_frame_equal(
        source[["nation", "year", "definition"]],
        latest[["nation", "year", "definition"]],
    )
    scenario = Scenario("all-ages", 0.5, 0.5, 0.5, 0.5, "central", "standard", "latest")
    time = latest.year - latest.groupby("definition").year.transform("mean")
    sign = latest.nation.map({"Scotland": -1, "England": 1, "Wales": 0})
    records = []
    with xr.open_dataset(anchor / "fit.nc", group="posterior", engine="h5netcdf") as p:
        difference = (
            p.slope.sel(nation="Scotland") - p.slope.sel(nation="England")
        ).values.ravel()
        for rate in np.arange(10, 41) / 20:
            relative = np.exp(time * np.log1p(sign * rate / 100)).to_numpy()
            logw = sum(
                likelihood_for_nation(
                    p, source, {"latest": latest}, lookup, relative, n
                )(exposure_key(n, scenario), "latest")
                for n in NATIONS
            )
            weights = np.exp(logw - logw.max())
            weights /= weights.sum()
            ess = 1 / (weights @ weights)
            if ess < len(weights) * 0.1:
                raise ValueError(f"Insufficient overlap at {rate}% recording change")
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


def evidence_exposures(evidence, births, latest):
    """Yield annual expectations for each allocation and Welsh 2015 population."""
    limits = pd.read_csv(DATA_DIR / "extracted/morris-2005.csv")
    rows = latest.set_index(["nation", "year"])
    reference = evidence.set_index(["nation", "year", "allocation", "shape"])
    settings = list(product(evidence.allocation.unique(), ("proxy", "national")))
    for allocation, welsh_2015 in settings:
        lookup = {}
        for info, profile in annual_age_profiles(births, RAW_DIR, allocation):
            n, y = info["nation"], info["year"]
            if (n, y) not in rows.index:
                continue
            row = rows.loc[(n, y)]
            ages, values = profile.index.to_numpy(float), profile.to_numpy(float)
            risks = risk_profiles(ages, limits)
            pos = list(latest.loc[latest.nation.eq(n), "year"]).index(y)
            shapes = ("all-ages",) if n == "England" else SHAPES
            for shape in shapes:
                paths = ((0.0, 0.0),) if n == "England" else FRACTIONS
                for start, end in paths:
                    shares = values / values.sum()
                    total = (
                        row.population_live_births
                        if n == "England"
                        else row.register_all_live_births
                    )
                    if n != "England" and not (
                        n == "Wales" and y == 2015 and welsh_2015 == "national"
                    ):
                        e = reference.loc[(n, y, allocation, shape)]
                        first, last = (2015, 2020) if n == "Wales" else (2000, 2024)
                        fraction = start + (end - start) * (y - first) / (last - first)
                        share = e.published_low + fraction * (
                            e.published_high - e.published_low
                        )
                        gap = compatible_gap(ages, values, share, shape)
                        shares = age_shares(ages, values, gap, shape)
                    for curve, risk in risks.items():
                        key = (n, shape, start, end, allocation, curve)
                        if key not in lookup:
                            lookup[key] = np.full(latest.nation.eq(n).sum(), np.nan)
                        lookup[key][pos] = total * (shares @ risk)
        yield allocation, welsh_2015, lookup


def evidence_profiles(run, evidence, births, latest):
    """Let observed annual shares anchor both shapes, including changes at the Scottish break."""
    joint = json.loads((run / "manifest.json").read_text())["joint_run"]
    manifest = json.loads((Path(joint) / "manifest.json").read_text())
    anchor = Path(manifest["age_run"]) / "reference"
    if (
        sha256_file(anchor / "fit.nc")
        != manifest["posterior_files_sha256"][str(anchor)]
    ):
        raise ValueError("Reference draws differ from the joint analysis")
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
    source = published_bounds()
    records = []
    births_file = DATA_DIR / "births-by-mother-age.csv"
    comparison_file = DATA_DIR / "recorded-to-expected.csv"
    births = pd.read_csv(births_file)
    latest = annual_counts(pd.read_csv(comparison_file))
    counts = latest.set_index(["nation", "year"])
    for allocation in ("standard", "scotland-nearby", "scotland-pooled"):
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
        WELSH,
        SCOTTISH,
        EARLY_AGES,
        EARLY_TOTALS,
        births_file,
        comparison_file,
        Path(__file__),
        args.run / "manifest.json",
    ]
    write_text_atomically(
        args.run / "age-evidence-inputs.json",
        json.dumps({str(p): sha256_file(p) for p in inputs}, indent=2) + "\n",
    )


if __name__ == "__main__":
    main()
