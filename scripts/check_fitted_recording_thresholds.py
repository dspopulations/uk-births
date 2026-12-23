# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Check the eight reference crossings with fits at the estimated boundary."""

import argparse
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from dse_research_utils.environment.setup import init_script
from fit_recording_thresholds import (
    ANCHORS,
    at_rate,
    recording_sign,
)
from fit_shared_ratio_trend import checked_observations, resume_fit
from scipy.optimize import brentq

from dspopulations_uk_births.file_io import save_json, save_table
from dspopulations_uk_births.posterior import (
    batch_mean_se,
    normalised_weights,
    open_posterior,
    require_support,
)
from dspopulations_uk_births.runs import file_hashes, project_code, read_json


def direct_threshold(
    probability: Callable[[float], tuple[float, np.ndarray, float]],
    positive: np.ndarray,
    rate: float,
    cut: float,
    label: str,
) -> tuple[float, float, float]:
    """Return the change in recording at which this fit's probability reaches ``cut``.

    ``probability`` gives the weighted probability of a positive slope at a change in
    recording, the weights and their effective sample size. ``positive`` marks the draws
    with a positive slope, for a fit at ``rate``. The results also give the effective
    sample size and the threshold's simulation error.
    """
    if rate == 0:
        # No change in recording is needed, so there is no crossing to locate.
        if positive.mean() <= cut:
            raise ValueError(
                f"The direct fit needs a change in recording for {label}, "
                "but the paired search found none"
            )
        return 0.0, float(positive.size), np.nan
    width = 0.2
    while True:
        low, high = max(0, rate - width), rate + width
        pl, _, ess_low = probability(low)
        ph, _, ess_high = probability(high)
        require_support(
            min(ess_low, ess_high), positive.size, f"the direct check of {label}"
        )
        if low == 0 and pl > cut:
            raise ValueError(
                f"The direct fit needs no change in recording for {label}, "
                "but the paired search found a threshold"
            )
        if pl <= cut < ph:
            break
        width *= 2
    root = brentq(lambda change: probability(change)[0] - cut, low, high)
    prob, w, ess = probability(root)
    # Keep consecutive draws together and split each chain separately.
    influence = w * w.size * (positive - prob)
    gradient = (probability(root + 0.025)[0] - probability(root - 0.025)[0]) / 0.05
    return root, ess, batch_mean_se(influence) / gradient


def check(run, row, reference):
    name = row.target
    pattern = "Shared" if name.startswith("Shared") else name
    source = (
        run
        / pattern.replace(" ", "-").lower()
        / f"fit-{ANCHORS[pattern]:.2f}-{reference}"
    )
    rows = checked_observations(source)
    folder = run / "reference-checks" / name.replace(" ", "-").lower()
    signs = recording_sign(pattern, rows)
    time = (rows.year - rows.groupby("definition").year.transform("mean")).to_numpy()
    rate = (row.inside_lower + row.inside_upper) / 2
    target = rows.assign(relative_recording=at_rate(rate, signs, time))
    resume_fit(target, folder, target=0.995)
    with open_posterior(folder) as p:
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
        # Exact negative binomial likelihood ratio, retaining the direct fit's
        # parameters. Terms constant across draws cancel in the weights.
        logscale = time * (
            np.log1p(signs * change / 100) - np.log1p(signs * rate / 100)
        )
        logw = -((alpha + count) * np.log1p(success * np.expm1(logscale))).sum(axis=2)
        w, ess = normalised_weights(logw)
        return float((w * positive).sum()), w, ess

    cut = 0.5 if "median" in name else 0.975
    root, ess, error = direct_threshold(probability, positive, rate, cut, name)
    return (
        name,
        row.after_fit,
        row.inside_lower,
        row.inside_upper,
        rate,
        positive.mean(),
        root,
        ess,
        error,
    )


def main():
    init_script()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    run = parser.parse_args().run.resolve()
    manifest = read_json(run / "manifest.json")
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
        *project_code(),
        run / "threshold-comparison.csv",
        run / "manifest.json",
        *sorted(run.glob("reference-checks/*/manifest.json")),
        *sorted(run.glob("reference-checks/*/fit.nc")),
    ]
    save_json(file_hashes(inputs), run / "direct-check-inputs.json")


if __name__ == "__main__":
    main()
