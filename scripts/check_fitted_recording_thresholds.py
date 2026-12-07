# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Check the eight reference crossings with fits at the estimated boundary."""

import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr
from check_joint_sensitivity import checked_observations
from dse_research_utils.environment.setup import init_script
from dse_research_utils.metadata.provenance import sha256_file
from fit_ratio_trends import save_table
from fit_recording_thresholds import (
    ANCHORS,
    at_rate,
    recording_sign,
    resume_threshold_fit,
)
from scipy.optimize import brentq
from scipy.special import softmax
from summarise_ratio_revisions import batch_mean_se

from dspopulations_uk_births.file_io import write_text_atomically


def check(run, row, reference):
    name = row.target
    pattern = "Shared" if name.startswith("Shared") else name
    source = (
        run
        / pattern.replace(" ", "-").lower()
        / f"fit-{ANCHORS[pattern]:.2f}-{reference}"
    )
    rows = pd.read_csv(source / "observations.csv")
    checked_observations(source, rows)
    folder = run / "reference-checks" / name.replace(" ", "-").lower()
    signs = recording_sign(pattern, rows)
    time = (rows.year - rows.groupby("definition").year.transform("mean")).to_numpy()
    rate = (row.inside_lower + row.inside_upper) / 2
    target = rows.assign(relative_recording=at_rate(rate, signs, time))
    resume_threshold_fit(target, folder)
    with xr.open_dataset(folder / "fit.nc", group="posterior", engine="h5netcdf") as p:
        mean = p.ratio.values * rows.expected_live_births.to_numpy()
        alpha = np.exp(-2 * p.log_extra_cv.sel(nation=rows.nation.to_numpy()).values)
        success = mean / (mean + alpha)
        count = rows.recorded_live_births.to_numpy()
        if pattern == "Shared":
            positive = p.shared.values > 0
        else:
            first, second = pattern.split(" faster than ")
            positive = (p.slope.sel(nation=first) > p.slope.sel(nation=second)).values

        def probability(change):
            # Exact negative binomial likelihood ratio, retaining the direct
            # fit's parameters. Terms constant across draws cancel in softmax.
            logscale = time * (
                np.log1p(signs * change / 100) - np.log1p(signs * rate / 100)
            )
            logw = -((alpha + count) * np.log1p(success * np.expm1(logscale))).sum(
                axis=2
            )
            w = softmax(logw)
            return (w * positive).sum(), w

        cut = 0.5 if "median" in name else 0.975
        width = 0.2
        while True:
            low, high = max(0, rate - width), rate + width
            pl, wl = probability(low)
            ph, wh = probability(high)
            if min(1 / (wl**2).sum(), 1 / (wh**2).sum()) < 1000:
                raise ValueError(f"Insufficient overlap for the direct check: {name}")
            if pl <= cut < ph:
                break
            width *= 2
        root = brentq(lambda c: probability(c)[0] - cut, low, high)
        prob, w = probability(root)
        # Keep consecutive draws together and split each chain separately.
        influence = w * w.size * (positive - prob)
        se_prob = batch_mean_se(influence)
        gradient = (probability(root + 0.025)[0] - probability(root - 0.025)[0]) / 0.05
        return (
            name,
            row.after_fit,
            row.inside_lower,
            row.inside_upper,
            rate,
            positive.mean(),
            root,
            1 / (w**2).sum(),
            se_prob / gradient,
        )


def main():
    init_script()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    args = parser.parse_args()
    run = args.run
    manifest = json.loads((run / "manifest.json").read_text())
    data = pd.read_csv(run / "threshold-comparison.csv")
    selected = data.loc[data.reference]
    if len(selected) != 8 or selected.target.duplicated().any():
        raise ValueError("Expected eight reference results")
    (run / "reference-checks").mkdir(exist_ok=True)
    with ProcessPoolExecutor(max_workers=3) as pool:
        tasks = [
            pool.submit(check, run, row, manifest["reference_scenario"])
            for _, row in selected.iterrows()
        ]
        results = [job.result() for job in tasks]
    save_table(
        pd.DataFrame(
            results,
            columns=[
                "target",
                "after_fit",
                "inside_lower",
                "inside_upper",
                "direct_rate",
                "direct_probability",
                "direct_threshold",
                "weight_ess",
                "mcse_threshold",
            ],
        ),
        run / "direct-checks.csv",
    )
    inputs = [
        Path(__file__),
        Path(__file__).with_name("summarise_ratio_revisions.py"),
        run / "threshold-comparison.csv",
        run / "manifest.json",
        *run.glob("reference-checks/*/manifest.json"),
        *run.glob("reference-checks/*/fit.nc"),
    ]
    write_text_atomically(
        run / "direct-check-inputs.json",
        json.dumps({str(f): sha256_file(f) for f in inputs}, indent=2) + "\n",
    )


if __name__ == "__main__":
    main()
