# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Cross register maternal ages with recording, age risks, allocations and revisions."""

import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from datetime import UTC, datetime
from functools import cache
from itertools import combinations, product
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr
from check_joint_sensitivity import CHECKS, checked_observations
from check_register_completeness import adjusted_changes, register_periods
from dse_research_utils.environment.setup import init_script
from dse_research_utils.metadata.provenance import sha256_file
from fit_ratio_trends import save_table
from fit_shared_ratio_trend import fit
from summarise_ratio_revisions import changes, log_count_weights

from dspopulations_uk_births import (
    comparison,
    joint_register_age,
    revisions,
)
from dspopulations_uk_births.file_io import write_text_atomically
from dspopulations_uk_births.joint_register_age import (
    Scenario,
    exposure_key,
    translated_log_weights,
)
from dspopulations_uk_births.models.ukb05 import NATIONS, annual_counts
from dspopulations_uk_births.paths import (
    DATA_DIR,
    RAW_DIR,
    REPO_ROOT,
    resolve_output_root,
)
from dspopulations_uk_births.register_age import PATHS, SHAPES

QUANTITIES = ("Shared", *(f"{a} minus {b}" for a, b in combinations(NATIONS, 2)))
DIRECT = Scenario(
    "share-35-plus",
    -0.5,
    0.5,
    0.5,
    -0.5,
    "flatter",
    "scotland-pooled",
    "original-where-matched",
)


def ordered_draws(p, recording, periods):
    base = changes(p)
    values = {
        ("stable" if recording == "stable" else "offset", q): base[q]
        for q in QUANTITIES
    }
    if recording == "stable":
        slopes = (
            p.slope.sel(nation=list(NATIONS))
            .transpose("chain", "draw", "nation")
            .values
        )
        for sign, label in [(-1, "minimum"), (1, "maximum")]:
            for q in QUANTITIES:
                if q == "Shared":
                    rates = np.full(len(periods), -sign)
                else:
                    a, b = q.split(" minus ")
                    rates = np.select(
                        [periods.nation.eq(a), periods.nation.eq(b)],
                        [-sign, sign],
                        default=0,
                    )
                values["one-percent-" + label, q] = adjusted_changes(
                    slopes, periods, rates
                )[q]
            common = adjusted_changes(slopes, periods, np.full(len(periods), 2 * sign))
            for q in QUANTITIES:
                values[f"common-{2 * sign:+d}", q] = common[q]
    ordered = {}
    for key, draws in values.items():
        v = draws.ravel()
        order = v.argsort()
        ordered[key] = (order, v[order], v)
    return ordered


def expected_array(rows, lookup, scenario):
    expected = rows.expected_live_births.to_numpy().copy()
    for nation in NATIONS:
        expected[rows.nation.eq(nation)] = lookup[exposure_key(nation, scenario)]
    return expected


def scenario_rows(rows, lookup, scenario, versions, relative):
    expected = expected_array(rows, lookup, scenario)
    target = versions[scenario.vintage].copy()
    # The total is fixed to the selected register release while the numerator changes.
    target["expectation_register_total"] = rows.register_all_live_births
    return target.assign(
        expected_live_births=expected,
        recorded_to_expected=target.recorded_live_births / expected,
        relative_recording=relative,
    )


def likelihood_for_nation(p, source, versions, lookup, relative, nation):
    mask = source.nation.eq(nation).to_numpy()
    rows = source.loc[mask]
    era, names = pd.factorize(rows.definition)
    alpha = np.exp(-2 * p.log_extra_cv.sel(nation=nation).values.reshape(-1, 1))
    exposure = rows.expected_live_births.to_numpy()
    mean = p.ratio.values.reshape(-1, len(source))[:, mask] * exposure
    prob = mean / (mean + alpha)
    levels = p.log_level.sel(era=names.tolist()).values.reshape(-1, len(names))
    adjustment = (
        relative[mask]
        / rows.get("relative_recording", pd.Series(1.0, index=rows.index)).to_numpy()
    )
    count_weights = {}
    for vintage, target in versions.items():
        changed = source.assign(
            recorded_live_births=target.recorded_live_births.to_numpy()
        )
        count_weights[vintage] = (
            log_count_weights(p, source, changed)[:, :, mask].sum(axis=-1).ravel()
        )

    @cache
    def weights(key, vintage):
        log_scale = np.log(lookup[key] / exposure * adjustment)
        observed = versions[vintage].recorded_live_births.to_numpy()[mask]
        return count_weights[vintage] + translated_log_weights(
            log_scale, era, observed, alpha, prob, levels
        )

    return weights


def evaluate(
    folder,
    scenarios,
    source,
    lookup,
    versions,
    relative,
    recording,
    periods,
    results,
    diagnostics,
):
    failed = []
    with xr.open_dataset(folder / "fit.nc", group="posterior", engine="h5netcdf") as p:
        weights = [
            likelihood_for_nation(p, source, versions, lookup, relative, n)
            for n in NATIONS
        ]
        ordered = ordered_draws(p, recording, periods)
        for scenario in scenarios:
            logw = sum(
                fn(exposure_key(n, scenario), scenario.vintage)
                for n, fn in zip(NATIONS, weights, strict=True)
            )
            w = np.exp(logw - logw.max())
            w /= w.sum()
            ess = float(1 / (w @ w))
            if not np.isfinite(ess):
                raise ValueError(f"Invalid weights for {scenario}")
            if ess < 0.1 * len(w):
                failed.append((ess, scenario))
                continue
            key = tuple(scenario)
            diagnostics.append((*key, folder.name, ess, len(w), w.max()))
            for (policy, q), (order, sorted_draws, draws) in ordered.items():
                cdf = np.cumsum(w[order])
                low, median, high = sorted_draws[
                    np.searchsorted(cdf, cdf[-1] * np.array([0.025, 0.5, 0.975]))
                ]
                results.append((*key, policy, q, w @ draws, low, median, high))
    return failed


def process_recording(
    recording, run, age_run, completeness, latest, scaled, versions, table, periods
):
    out = run / recording
    out.mkdir()
    rows = checked_observations(completeness / recording, latest)
    relative = rows.get(
        "relative_recording", pd.Series(1.0, index=rows.index)
    ).to_numpy()
    keys = ["nation", "shape", "start", "end", "allocation", "curve"]
    lookup = {
        key: g.set_index("year")
        .loc[latest.loc[latest.nation.eq(key[0]), "year"], "expected_live_births"]
        .to_numpy()
        for key, g in table.groupby(keys)
    }
    curves = table.curve.unique()
    allocations = table.allocation.unique()
    results = []
    diagnostics = []
    files = {}
    for shape in SHAPES:
        for drift in (0, 1, -1):
            scots = [
                (a, b) for a, b in PATHS if (b - a if abs(b - a) == 1 else 0) == drift
            ]
            todo = [
                Scenario(shape, *welsh, *scottish, curve, allocation, vintage)
                for welsh, scottish, curve, allocation, vintage in product(
                    PATHS, scots, curves, allocations, versions
                )
            ]
            if drift:
                folder = age_run / f"{shape}-scotland-ends-{0.5 * drift:+.1f}"
                which = Scenario(
                    shape,
                    0,
                    0,
                    -0.5 * drift,
                    0.5 * drift,
                    "central",
                    "standard",
                    "latest",
                )
                expected = expected_array(scaled, lookup, which)
                # The earlier age-only fits read the rounded English expectations from the CSV.
                english = scaled.nation.eq("England")
                expected[english] = scaled.loc[english, "expected_live_births"]
                expected_rows = scaled.assign(
                    expected_live_births=expected,
                    recorded_to_expected=scaled.recorded_live_births / expected,
                )
                # Full precision expectations are reconstructed from national age profiles.
                source = checked_observations(folder, expected_rows)
            elif recording == "stable":
                folder = age_run / "reference"
                source = checked_observations(folder, scaled)
            else:
                folder = completeness / recording
                source = rows
            files[str(folder)] = sha256_file(folder / "fit.nc")
            attempt = 0
            while todo:
                failed = evaluate(
                    folder,
                    todo,
                    source,
                    lookup,
                    versions,
                    relative,
                    recording,
                    periods,
                    results,
                    diagnostics,
                )
                if not failed:
                    break
                _, worst = min(failed)
                attempt += 1
                folder = out / f"refit-{shape}-{drift:+d}-{attempt}"
                source = scenario_rows(scaled, lookup, worst, versions, relative)
                print(
                    f"{recording}: refitting {worst} for {len(failed)} scenarios",
                    flush=True,
                )
                fit(source, folder, 0.03, target=0.995)
                save_table(pd.DataFrame([worst._asdict()]), folder / "scenario.csv")
                files[str(folder)] = sha256_file(folder / "fit.nc")
                todo = [s for _, s in failed]
    result = pd.DataFrame(
        results,
        columns=[
            *Scenario._fields,
            "policy",
            "quantity",
            "mean",
            "lower_95",
            "median",
            "upper_95",
        ],
    )
    save_table(result, out / "results.csv")
    save_table(
        pd.DataFrame(
            diagnostics,
            columns=[
                *Scenario._fields,
                "fit",
                "weight_ess",
                "draws",
                "max_weight_share",
            ],
        ),
        out / "weight-checks.csv",
    )
    if recording == "england-up-scotland-down":
        folder = out / "direct-check"
        fit(
            scenario_rows(scaled, lookup, DIRECT, versions, relative),
            folder,
            0.03,
            target=0.995,
        )
        with xr.open_dataset(
            folder / "fit.nc", group="posterior", engine="h5netcdf"
        ) as p:
            direct = changes(p)
            data = result.loc[
                result[list(Scenario._fields)].eq(DIRECT._asdict()).all(axis=1)
            ].copy()
            for label, q in [
                ("direct_lower_95", 0.025),
                ("direct_median", 0.5),
                ("direct_upper_95", 0.975),
            ]:
                data[label] = [np.quantile(direct[k], q) for k in data.quantity]
            save_table(data, out / "direct-check.csv")
    print(f"Completed {recording}", flush=True)
    return files


def main():
    init_script()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("age_run", type=Path)
    parser.add_argument("completeness_run", type=Path)
    args = parser.parse_args()
    age_run = args.age_run.resolve()
    completeness = args.completeness_run.resolve()
    age_manifest = json.loads((age_run / "manifest.json").read_text())
    inputs = age_manifest["sha256"] | json.loads(
        (completeness / "analysis-inputs.json").read_text()
    )
    for filename, checksum in inputs.items():
        if sha256_file(REPO_ROOT / filename) != checksum:
            raise ValueError(f"Source fit uses different inputs: {filename}")
    for filename, checksum in age_manifest["fit_manifests_sha256"].items():
        if sha256_file(age_run / filename) != checksum:
            raise ValueError(f"Changed age-fit manifest: {filename}")
    run = (
        resolve_output_root()
        / "joint-register-age"
        / datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    )
    run.mkdir(parents=True)
    print(run, flush=True)
    latest = annual_counts(pd.read_csv(DATA_DIR / "recorded-to-expected.csv"))
    scaled = comparison.rescale_register_totals(latest)
    original, audit = revisions.original_counts(
        latest, pd.read_csv(DATA_DIR / "register-observations.csv")
    )
    save_table(audit, run / "count-audit.csv")
    versions = {"latest": latest, "original-where-matched": original}
    table = joint_register_age.annual_exposures(
        scaled,
        pd.read_csv(DATA_DIR / "births-by-mother-age.csv"),
        pd.read_csv(DATA_DIR / "extracted/morris-2005.csv"),
        RAW_DIR,
    )
    save_table(table, run / "annual-expectations.csv")
    periods = register_periods(latest, completeness / "stable")
    save_table(periods, run / "register-periods.csv")
    files = {}
    with ProcessPoolExecutor(max_workers=3) as pool:
        tasks = [
            pool.submit(
                process_recording,
                rec,
                run,
                age_run,
                completeness,
                latest,
                scaled,
                versions,
                table,
                periods,
            )
            for rec in CHECKS
        ]
        for task in tasks:
            files.update(task.result())
    for path in [
        Path(__file__),
        Path(joint_register_age.__file__),
        Path(revisions.__file__),
        REPO_ROOT / "scripts/check_joint_sensitivity.py",
        DATA_DIR / "extracted/morris-2005.csv",
        DATA_DIR / "register-observations.csv",
    ]:
        inputs[str(path.relative_to(REPO_ROOT))] = sha256_file(path)
    write_text_atomically(
        run / "manifest.json",
        json.dumps(
            {
                "inputs_sha256": inputs,
                "posterior_files_sha256": files,
                "age_run": str(age_run),
                "completeness_run": str(completeness),
                "direct_check": DIRECT._asdict(),
            },
            indent=2,
        )
        + "\n",
    )


if __name__ == "__main__":
    main()
