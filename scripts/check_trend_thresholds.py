# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Find how far ages and recording must change to move a trend across zero."""

import argparse
import json
from datetime import UTC, datetime
from itertools import combinations, product
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr
from check_joint_register_age import likelihood_for_nation, scenario_rows
from check_joint_sensitivity import checked_observations
from dse_research_utils.environment.setup import init_script
from dse_research_utils.metadata.provenance import sha256_file
from fit_ratio_trends import save_table
from fit_shared_ratio_trend import fit

from dspopulations_uk_births import comparison, joint_register_age, revisions
from dspopulations_uk_births.file_io import write_text_atomically
from dspopulations_uk_births.joint_register_age import Scenario, exposure_key
from dspopulations_uk_births.models.ukb05 import NATIONS, annual_counts
from dspopulations_uk_births.paths import (
    DATA_DIR,
    RAW_DIR,
    REPO_ROOT,
    resolve_output_root,
)
from dspopulations_uk_births.register_age import PATHS, SHAPES

PAIRS = tuple(combinations(NATIONS, 2))
TARGETS = (
    "Shared median positive",
    "Shared interval positive",
    *(f"{a} faster than {b}" for pair in PAIRS for a, b in (pair, pair[::-1])),
)


def thresholds(shared_quantiles, pair_limits):
    """Annual relative percent per register at equality for each signed comparison."""
    values = [-np.expm1(q) for q in shared_quantiles]
    for low, high in pair_limits:
        values.extend([np.tanh(-low / 2), np.tanh(high / 2)])
    return 100 * np.maximum(0, values)


def draw_orders(p):
    shared = p.shared.values.ravel()
    slopes = {n: p.slope.sel(nation=n).values.ravel() for n in NATIONS}
    draws = [shared, *(slopes[a] - slopes[b] for a, b in PAIRS)]
    return [(order, x[order]) for x in draws for order in [x.argsort()]]


def centred(months):
    # Change in gap over the whole period, centred on national ages at mid-period.
    return (-months / 24, months / 24)


def candidates(table, versions):
    settings = list(product(table.curve.unique(), table.allocation.unique(), versions))
    for shape in SHAPES:
        paths = set(product(PATHS, repeat=2))
        monthly = [centred(m) for m in range(-12, 13)]
        paths.update(product(monthly, repeat=2))
        for w, s in sorted(paths):
            for setting in settings:
                yield Scenario(shape, *w, *s, *setting)
        # Extend the age-only check past the main grid along each axis and diagonal.
        for m in range(13, 31):
            for w, s in product((-m, 0, m), repeat=2):
                if w or s:
                    yield Scenario(
                        shape, *centred(w), *centred(s), "central", "standard", "latest"
                    )


def evaluate(folder, todo, lookup, versions, results):
    source = pd.read_csv(folder / "observations.csv")
    checked_observations(folder, source)
    latest = versions["latest"]
    pd.testing.assert_frame_equal(
        source[["nation", "year", "definition"]],
        latest[["nation", "year", "definition"]],
    )
    failed = []
    with xr.open_dataset(folder / "fit.nc", group="posterior", engine="h5netcdf") as p:
        weights = {
            n: likelihood_for_nation(
                p, source, versions, lookup, np.ones(len(source)), n
            )
            for n in NATIONS
        }
        ordered = draw_orders(p)
        probs = [np.array([0.5, 0.025]), *(np.array([0.025, 0.975]) for _ in PAIRS)]
        for sc in todo:
            logw = sum(weights[n](exposure_key(n, sc), sc.vintage) for n in NATIONS)
            w = np.exp(logw - logw.max())
            w /= w.sum()
            ess = 1 / (w @ w)
            if not np.isfinite(ess):
                raise ValueError(f"Invalid weights for {sc}")
            if ess < 0.1 * len(w):
                failed.append((ess, sc))
                continue
            quantiles = []
            for (order, draws), q in zip(ordered, probs, strict=True):
                cdf = w[order].cumsum()
                quantiles.append(draws[np.searchsorted(cdf, cdf[-1] * q)])
            results.append(
                (*sc, str(folder), ess, *thresholds(quantiles[0], quantiles[1:]))
            )
    return failed


def main():
    init_script()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("joint_run", type=Path)
    args = parser.parse_args()
    manifest = json.loads((args.joint_run / "manifest.json").read_text())
    inputs = dict(manifest["inputs_sha256"])
    # annual_exposures now accepts extra age paths. Check its numerical output
    # against every saved expectation on the original grid below.
    module_path = str(Path(joint_register_age.__file__).relative_to(REPO_ROOT))
    inputs[module_path] = sha256_file(REPO_ROOT / module_path)
    for name, expected in inputs.items():
        if sha256_file(REPO_ROOT / name) != expected:
            raise ValueError(f"Changed input: {name}")
    run = (
        resolve_output_root()
        / "trend-thresholds"
        / datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    )
    run.mkdir(parents=True)
    print(run, flush=True)
    latest = annual_counts(pd.read_csv(DATA_DIR / "recorded-to-expected.csv"))
    scaled = comparison.rescale_register_totals(latest)
    original, _ = revisions.original_counts(
        latest, pd.read_csv(DATA_DIR / "register-observations.csv")
    )
    versions = {"latest": latest, "original-where-matched": original}
    paths = tuple(sorted(set(PATHS) | {centred(m) for m in range(-30, 31)}))
    table = joint_register_age.annual_exposures(
        scaled,
        pd.read_csv(DATA_DIR / "births-by-mother-age.csv"),
        pd.read_csv(DATA_DIR / "extracted/morris-2005.csv"),
        RAW_DIR,
        gap_paths=paths,
    )
    keys = ["nation", "shape", "start", "end", "allocation", "curve"]
    old = (
        pd.read_csv(args.joint_run / "annual-expectations.csv")
        .set_index([*keys, "year"])
        .sort_index()
    )
    current = table.set_index([*keys, "year"]).loc[old.index]
    np.testing.assert_allclose(
        current.expected_live_births, old.expected_live_births, rtol=1e-12
    )
    lookup = {
        key: g.set_index("year")
        .loc[
            latest.loc[latest.nation.eq(g.nation.iat[0]), "year"],
            "expected_live_births",
        ]
        .to_numpy()
        for key, g in table.groupby(keys)
    }
    groups = {}
    age = Path(manifest["age_run"])
    for sc in candidates(table, versions):
        drift = sc.scotland_end - sc.scotland_start
        folder = age / (
            f"{sc.shape}-scotland-ends-{np.sign(drift) * 0.5:+.1f}"
            if abs(drift) > 0.5
            else "reference"
        )
        groups.setdefault(folder, []).append(sc)
    results = []
    fits = {}
    for anchor, todo in groups.items():
        folder = anchor
        if (
            sha256_file(folder / "fit.nc")
            != manifest["posterior_files_sha256"][str(anchor)]
        ):
            raise ValueError(f"Changed posterior: {folder}")
        while todo:
            fits[str(folder)] = sha256_file(folder / "fit.nc")
            failed = evaluate(folder, todo, lookup, versions, results)
            if not failed:
                break
            _, worst = min(failed)
            folder = run / f"refit-{len(fits)}"
            print(
                f"{len(failed)} require another fit, starting with {worst}", flush=True
            )
            fit(
                scenario_rows(scaled, lookup, worst, versions, np.ones(len(scaled))),
                folder,
                0.03,
                target=0.995,
            )
            todo = [s for _, s in failed]
    out = pd.DataFrame(
        results, columns=[*Scenario._fields, "fit", "weight_ess", *TARGETS]
    )
    if out.duplicated(list(Scenario._fields)).any():
        raise ValueError("Duplicate scenario")
    out["max_swing_months"] = 12 * np.maximum(
        abs(out.wales_end - out.wales_start), abs(out.scotland_end - out.scotland_start)
    )
    out["centred"] = (out.wales_start == -out.wales_end) & (
        out.scotland_start == -out.scotland_end
    )
    save_table(out, run / "thresholds.csv")
    rows = []
    central = (
        out.curve.eq("central")
        & out.allocation.eq("standard")
        & out.vintage.eq("latest")
    )
    for scope, selected in [
        ("all inputs", out.loc[out.max_swing_months <= 12]),
        ("reference inputs", out.loc[central]),
    ]:
        for months in range(int(selected.max_swing_months.max()) + 1):
            eligible = selected.loc[
                selected.centred & (selected.max_swing_months <= months + 1e-8)
            ]
            for target in TARGETS:
                best = eligible.loc[eligible[target].idxmin()]
                rows.append(
                    (
                        scope,
                        months,
                        target,
                        best[target],
                        *(best[k] for k in Scenario._fields),
                    )
                )
    save_table(
        pd.DataFrame(
            rows,
            columns=[
                "scope",
                "swing_limit_months",
                "target",
                "annual_recording_percent",
                *Scenario._fields,
            ],
        ),
        run / "frontier.csv",
    )
    inputs[str(Path(__file__).relative_to(REPO_ROOT))] = sha256_file(__file__)
    write_text_atomically(
        run / "manifest.json",
        json.dumps(
            {
                "joint_run": str(args.joint_run),
                "inputs_sha256": inputs,
                "fits_sha256": fits,
                "scenarios": len(out),
            },
            indent=2,
        )
        + "\n",
    )


if __name__ == "__main__":
    main()
