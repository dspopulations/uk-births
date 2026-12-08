# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Fit the modern trend and recording models and save checked runs."""

import json
import platform
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import pymc as pm
from dse_research_utils.environment.setup import init_script
from dse_research_utils.metadata.provenance import (
    git_snapshot,
    package_versions,
    sha256_file,
)
from dse_research_utils.statistics.sampling_quality import sampling_quality
from fit_ratio_trends import save_table

from dspopulations_uk_births import PACKAGE_LIST
from dspopulations_uk_births.file_io import write_atomically, write_text_atomically
from dspopulations_uk_births.models import modern, modern_runs
from dspopulations_uk_births.paths import REPO_ROOT, resolve_output_root


def fit(rows, directory, model_id, capture_sd, inputs):
    directory.mkdir(parents=True)
    save_table(rows, directory / "observations.csv")
    seed = 241208
    with modern.build_model(rows, model_id, capture_sd=capture_sd):
        prior = pm.sample_prior_predictive(draws=1000, random_seed=seed, backend="c")
        trace = pm.sample(
            1500,
            tune=1200,
            chains=4,
            cores=1,
            random_seed=seed + 1,
            target_accept=0.995,
            nuts_sampler="pymc",
            backend="c",
            progressbar=False,
        )
        predictive = pm.sample_posterior_predictive(
            trace,
            var_names=["count"],
            random_seed=seed + 2,
            backend="c",
            progressbar=False,
        )
    variables = ["level", "slope", "bend", "extra_cv"]
    if model_id == "UKB03":
        variables += ["capture_shift", "capture_drift", "validation_share"]
    checks = sampling_quality(trace, var_names=variables)
    manifest = {
        "model": model_id,
        "scenario": directory.name,
        "run": directory.parent.name,
        "capture_logit_sd": capture_sd,
        "chains": 4,
        "tune": 1200,
        "draws": 1500,
        "target_accept": 0.995,
        "sampler": "PyMC NUTS C",
        "seeds": [seed, seed + 1, seed + 2],
        "prior_draws": 1000,
        "diagnostics": asdict(checks),
        "git": asdict(git_snapshot(REPO_ROOT)),
        "packages": package_versions(
            [*PACKAGE_LIST, "dse-research-utils", "arviz-stats"]
        ),
        "python": platform.python_version(),
        "sha256": {str(p): sha256_file(p) for p in inputs},
        "observations_sha256": sha256_file(directory / "observations.csv"),
    }
    write_text_atomically(
        directory / "manifest.json",
        json.dumps(manifest, indent=2, allow_nan=False) + "\n",
    )
    if not modern_runs.diagnostics_pass(manifest["diagnostics"]):
        raise RuntimeError(f"Failed sampler checks: {checks.summary_line()}")
    posterior = trace.children["posterior"].dataset
    summary = rows[["nation", "year", "recorded", "source"]].copy()
    for name, values in [
        ("ratio", posterior.ratio.values),
        ("capture", posterior.capture.values),
        ("prior_count", prior.children["prior_predictive"].dataset["count"].values),
        (
            "predictive_count",
            predictive.children["posterior_predictive"].dataset["count"].values,
        ),
    ]:
        for label, vector in zip(
            ["low", "median", "high"],
            np.quantile(values.reshape(-1, len(rows)), [0.025, 0.5, 0.975], axis=0),
            strict=True,
        ):
            summary[f"{name}_{label}"] = vector
    save_table(summary, directory / "annual.csv")
    write_atomically(
        directory / "posterior.nc",
        lambda dst: posterior.to_netcdf(dst, engine="h5netcdf"),
    )
    manifest["outputs"] = {
        name: sha256_file(directory / name)
        for name in ("observations.csv", "annual.csv", "posterior.nc")
    }
    write_text_atomically(
        directory / "manifest.json",
        json.dumps(manifest, indent=2, allow_nan=False) + "\n",
    )
    print(directory, checks.summary_line(), flush=True)


def main():
    init_script()
    root = resolve_output_root()
    inputs_dir = root / "uk-reductions/register-completeness"
    files = [inputs_dir / "population-inputs.csv", inputs_dir / "recording-paths.csv"]
    rows = modern.observations(*(pd.read_csv(p) for p in files))
    inputs = files + [
        inputs_dir / "manifest.json",
        Path(__file__),
        Path(modern.__file__),
        Path(modern_runs.__file__),
        REPO_ROOT / "uv.lock",
    ]
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    for model_id, scenario, sd in modern_runs.SCENARIOS:
        selected = modern.scenario_rows(rows, scenario)
        fit(selected, root / model_id / stamp / scenario, model_id, sd, inputs)


if __name__ == "__main__":
    main()
