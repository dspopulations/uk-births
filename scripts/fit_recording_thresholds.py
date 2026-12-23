# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Compare completeness thresholds with recording in the UKB02 likelihood or after fitting."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from check_trend_thresholds import TARGETS, evaluate
from dse_research_utils.environment.setup import init_script
from fit_shared_ratio_trend import checked_observations, resume_fit

from dspopulations_uk_births import revisions
from dspopulations_uk_births.age_evidence import evidence_exposures
from dspopulations_uk_births.annual_expected import workbooks
from dspopulations_uk_births.comparison import NATIONS, annual_counts
from dspopulations_uk_births.file_io import save_json, save_table
from dspopulations_uk_births.joint_register_age import Scenario, exposure_key
from dspopulations_uk_births.models.ukb02 import SHARED_SLOPE_SD
from dspopulations_uk_births.paths import DATA_DIR, RAW_DIR, REPO_ROOT
from dspopulations_uk_births.posterior import (
    enough_support,
    normalised_weights,
    open_posterior,
)
from dspopulations_uk_births.reweighting import nation_log_weights, relative_recording
from dspopulations_uk_births.runs import (
    create_run,
    file_hashes,
    project_code,
    read_json,
    verify_hashes,
)

COLUMNS = [
    "welsh_2015",
    "shape",
    "wales_start_fraction",
    "wales_end_fraction",
    "scotland_start_fraction",
    "scotland_end_fraction",
    "curve",
    "allocation",
    "vintage",
]
# Starting points for independent fits, in percent per year. The search starts at zero.
ANCHORS = {
    "Shared": 2.0,
    "England faster than Wales": 4.0,
    "Wales faster than England": 6.0,
    "Scotland faster than England": 1.25,
    "England faster than Scotland": 2.0,
    "Scotland faster than Wales": 3.0,
    "Wales faster than Scotland": 5.0,
}


def inputs(previous, baseline):
    latest = annual_counts(pd.read_csv(DATA_DIR / "recorded-to-expected.csv"))
    original, _ = revisions.original_counts(
        latest, pd.read_csv(DATA_DIR / "register-observations.csv")
    )
    versions = {"latest": latest, "original-where-matched": original}
    old = pd.read_csv(previous / "age-informed-thresholds.csv")
    if old.duplicated(COLUMNS).any() or len(old) != 4200:
        raise ValueError("Expected all 4,200 matched scenarios")
    reference = old.index[
        (old[COLUMNS[2:6]] == 0.5).all(axis=1)
        & old["shape"].eq("all-ages")
        & old.welsh_2015.eq("national")
        & old.curve.eq("central")
        & old.allocation.eq("standard")
        & old.vintage.eq("latest")
    ].item()
    # A nation can share identical annual expectations across many joint scenarios.
    lookups = {n: {} for n in NATIONS}
    ids = {n: {} for n in NATIONS}
    keys = np.full((len(old), 3), -1)
    evidence = pd.read_csv(previous / "age-evidence.csv")
    births = pd.read_csv(DATA_DIR / "births-by-mother-age.csv")
    for alloc, welsh, lookup in evidence_exposures(evidence, births, latest):
        scenarios = []
        for i, row in old.loc[
            old.allocation.eq(alloc) & old.welsh_2015.eq(welsh)
        ].iterrows():
            s = Scenario(*row[COLUMNS[1:]])
            scenarios.append(s)
            for j, n in enumerate(NATIONS):
                exposure = lookup[exposure_key(n, s)]
                k = ids[n].setdefault(exposure.tobytes(), len(ids[n]))
                lookups[n][k] = exposure
                keys[i, j] = k
        matched = []
        failed = evaluate(baseline, scenarios, lookup, versions, matched)
        if failed:
            raise ValueError("Insufficient support for the after-fit comparison")
        prior = old.loc[
            old.allocation.eq(alloc) & old.welsh_2015.eq(welsh), list(TARGETS)
        ]
        np.testing.assert_allclose(
            [r[-len(TARGETS) :] for r in matched], prior, rtol=1e-10
        )
    if (keys < 0).any():
        raise ValueError("Missing age exposures")
    return old, reference, versions, lookups, keys


def recording_sign(target, rows):
    if target == "Shared":
        return np.full(len(rows), -1.0)
    first, second = target.split(" faster than ")
    return rows.nation.map({first: -1, second: 1}).fillna(0).to_numpy()


def at_rate(rate, signs, time):
    return np.exp(time * np.log1p(signs * rate / 100))


def translated_recording(rate, source_rate, signs, time, scottish_sign):
    """Change the shared log slope and retain the Scottish contribution to each mean."""
    shift = np.log1p(scottish_sign * source_rate / 100) - np.log1p(
        scottish_sign * rate / 100
    )
    return shift, at_rate(rate, signs, time) * np.exp(time * shift)


def probabilities(
    folder, source_rate, target, rate, indices, old, versions, lookups, keys
):
    latest = versions["latest"]
    time = (
        latest.year - latest.groupby("definition").year.transform("mean")
    ).to_numpy()
    signs = recording_sign(target, latest)
    source = checked_observations(folder)
    pd.testing.assert_frame_equal(
        source[["nation", "year", "definition"]],
        latest[["nation", "year", "definition"]],
    )
    np.testing.assert_allclose(
        relative_recording(source),
        at_rate(source_rate, signs, time),
        rtol=1e-12,
    )
    # Move all slopes together so the long Scottish series keeps its original
    # time factor. The national deviations and their scale have unchanged priors.
    sign = signs[latest.nation.eq("Scotland")][0]
    shift, relative = translated_recording(rate, source_rate, signs, time, sign)
    with open_posterior(folder) as p:
        shared = p.shared.values.ravel()
        prior = -shift * (shared + shift / 2) / SHARED_SLOPE_SD**2
        if target == "Shared":
            positive = shared + shift > 0
        else:
            a, b = target.split(" faster than ")
            positive = (p.slope.sel(nation=a) > p.slope.sel(nation=b)).values.ravel()
        functions = [
            nation_log_weights(p, source, versions, lookups[n], relative, n)
            for n in NATIONS
        ]
        vintage = old.vintage.to_numpy()
        probs, effective = np.empty(len(indices)), np.empty(len(indices))
        supported = np.empty(len(indices), dtype=bool)
        for k, i in enumerate(indices):
            wlog = prior + sum(
                fn(key, vintage[i]) for fn, key in zip(functions, keys[i], strict=True)
            )
            w, effective[k] = normalised_weights(wlog)
            supported[k] = enough_support(effective[k], positive.size)
            probs[k] = w @ positive
        return probs, effective, supported


def analyse(target, out, baseline, old, reference, versions, lookups, keys):
    out = out / target.replace(" ", "-").lower()
    out.mkdir(exist_ok=True)
    latest = versions["latest"]
    time = (
        latest.year - latest.groupby("definition").year.transform("mean")
    ).to_numpy()
    signs = recording_sign(target, latest)
    fits = [(0.0, baseline)]

    def anchor(rate, i):
        folder = out / f"fit-{rate:.2f}-{i}"
        y = versions[old.vintage.iat[i]].copy()
        e = y.expected_live_births.to_numpy().copy()
        for j, n in enumerate(NATIONS):
            e[y.nation.eq(n)] = lookups[n][keys[i, j]]
        rows = y.assign(
            expected_live_births=e,
            recorded_to_expected=y.recorded_live_births / e,
            relative_recording=at_rate(rate, signs, time),
        )
        resume_fit(rows, folder, target=0.995)
        fits.append((rate, folder))

    anchor(ANCHORS[target], reference)
    diagnostics = []

    def assess(rate, indices):
        result = np.empty(len(indices))
        todo = np.arange(len(indices))
        # Common recording changes translate only the shared slope. Use the
        # same draws as the after-fit comparison to avoid sampling noise in
        # their small difference. The independent common-rate fit checks this.
        sources = (
            [fits[0]]
            if target == "Shared"
            else sorted(fits, key=lambda pair: abs(rate - pair[0]))
        )
        while len(todo):
            source_rate, folder = sources.pop(0)
            p, ess, ok = probabilities(
                folder,
                source_rate,
                target,
                rate,
                indices[todo],
                old,
                versions,
                lookups,
                keys,
            )
            if np.any(ok):
                result[todo[ok]] = p[ok]
                diagnostics.append((rate, str(folder), ok.sum(), ess[ok].min()))
            todo = todo[~ok]
            if len(todo) and not sources:
                anchor(rate, indices[todo[np.argmin(ess[~ok])]])
                sources = [fits[-1]]
        return result

    names = TARGETS[:2] if target == "Shared" else (target,)
    cuts = {name: (0.5 if name == TARGETS[0] else 0.975) for name in names}
    # Search in order. Refine the first coarse bracket separately for every scenario.
    indices = np.arange(len(old))
    previous = assess(0, indices)
    lo = {name: np.full(len(old), np.nan) for name in names}
    hi = {name: np.full(len(old), np.nan) for name in names}
    p_lo = {name: np.full(len(old), np.nan) for name in names}
    p_hi = {name: np.full(len(old), np.nan) for name in names}
    for name in names:
        already = previous > cuts[name]
        for table in (lo, hi):
            table[name][already] = 0.0
        for table in (p_lo, p_hi):
            table[name][already] = previous[already]
    rate = 0.0
    while any(np.isnan(v).any() for v in hi.values()):
        rate += 0.5
        if rate >= 100:
            raise ValueError(f"Unbracketed recording threshold for {target}")
        active = np.flatnonzero(
            np.logical_or.reduce([np.isnan(v) for v in hi.values()])
        )
        current = assess(rate, active)
        for name in names:
            crossing = np.isnan(hi[name][active]) & (current > cuts[name])
            ix = active[crossing]
            hi[name][ix] = rate
            lo[name][ix] = rate - 0.5
            p_hi[name][ix] = current[crossing]
            p_lo[name][ix] = previous[ix]
        previous[active] = current
    for name in names:
        for upper in np.unique(hi[name]):
            if not upper:
                continue
            ix = np.flatnonzero(hi[name] == upper)
            for step in range(1, 10):
                if not len(ix):
                    break
                value = round(upper - 0.5 + 0.05 * step, 2)
                probability = assess(value, ix)
                crossed = probability > cuts[name]
                hi[name][ix[crossed]] = value
                p_hi[name][ix[crossed]] = probability[crossed]
                lo[name][ix[~crossed]] = value
                p_lo[name][ix[~crossed]] = probability[~crossed]
                ix = ix[~crossed]
        result = old[COLUMNS].assign(
            reference=old.index == reference,
            target=name,
            after_fit=old[name],
            inside_lower=lo[name],
            inside_upper=hi[name],
            prob_lower=p_lo[name],
            prob_upper=p_hi[name],
        )
        save_table(result, out / (name.replace(" ", "-").lower() + ".csv"))
    save_table(
        pd.DataFrame(
            diagnostics,
            columns=["annual_percent", "fit", "evaluations", "minimum_weight_ess"],
        ),
        out / "weight-checks.csv",
    )
    print("Completed", target, flush=True)


def write_results(run, previous, baseline, reference, old):
    folders = [run / target.replace(" ", "-").lower() for target in ANCHORS]
    tables = [
        pd.read_csv(p)
        for folder in folders
        for p in folder.glob("*.csv")
        if p.name != "weight-checks.csv"
    ]
    result = pd.concat(tables, ignore_index=True)
    if (
        len(result) != len(old) * len(TARGETS)
        or result.duplicated([*COLUMNS, "target"]).any()
    ):
        raise ValueError("Incomplete paired thresholds")
    cut = np.where(result.target.eq(TARGETS[0]), 0.5, 0.975)
    if not (
        (result.prob_upper > cut)
        & ((result.prob_lower <= cut) | result.inside_upper.eq(0))
        & (result.inside_upper - result.inside_lower).between(0, 0.05000001)
    ).all():
        raise ValueError("Unverified threshold bracket")
    save_table(result, run / "threshold-comparison.csv")
    files = [
        *project_code(),
        baseline / "fit.nc",
        previous / "age-informed-thresholds.csv",
        previous / "age-evidence.csv",
        DATA_DIR / "register-observations.csv",
        DATA_DIR / "recorded-to-expected.csv",
        DATA_DIR / "births-by-mother-age.csv",
        DATA_DIR / "extracted/morris-2005.csv",
        *workbooks(RAW_DIR),
        REPO_ROOT / "uv.lock",
        *[p for folder in folders for p in sorted(folder.glob("*/manifest.json"))],
        *[p for folder in folders for p in sorted(folder.glob("*/fit.nc"))],
    ]
    save_json(
        {
            "previous": str(previous),
            "reference_scenario": int(reference),
            "sha256": file_hashes(files),
        },
        run / "manifest.json",
    )


def main():
    init_script()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("previous", type=Path)
    parser.add_argument(
        "--run", type=Path, help="Resume an interrupted run of the same calculation"
    )
    args = parser.parse_args()
    previous = args.previous.resolve()
    previous_manifest = read_json(previous / "manifest.json")
    verify_hashes(previous_manifest["inputs_sha256"])
    joint = read_json(Path(previous_manifest["joint_run"]) / "manifest.json")
    baseline = Path(joint["age_run"]) / "reference"
    verify_hashes(
        {"fit.nc": joint["posterior_files_sha256"][str(baseline)]}, base=baseline
    )
    old, reference, versions, lookups, keys = inputs(previous, baseline)
    if args.run is None:
        run = create_run("fitted-recording-thresholds")
    else:
        run = args.run.resolve()
        run.mkdir(parents=True, exist_ok=True)
        print(run, flush=True)
    with ProcessPoolExecutor(max_workers=3) as pool:
        jobs = [
            pool.submit(
                analyse, target, run, baseline, old, reference, versions, lookups, keys
            )
            for target in ANCHORS
        ]
        for job in jobs:
            job.result()
    write_results(run, previous, baseline, reference, old)


if __name__ == "__main__":
    main()
