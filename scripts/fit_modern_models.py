# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Fit the modern trend and recording models and save checked runs."""

from pathlib import Path

import pandas as pd
from dse_research_utils.environment.setup import init_script

from dspopulations_uk_births.file_io import save_json, save_table, write_atomically
from dspopulations_uk_births.models import fitting, modern, modern_runs
from dspopulations_uk_births.paths import REPO_ROOT, resolve_output_root
from dspopulations_uk_births.runs import (
    diagnostics_pass,
    environment_record,
    file_hashes,
    run_stamp,
)

SETTINGS = fitting.SamplerSettings(
    prior_draws=1000, tune=1200, draws=1500, target_accept=0.995, seed=241208
)


def fit(rows, directory, model_id, capture_sd, inputs):
    directory.mkdir(parents=True)
    save_table(rows, directory / "observations.csv")
    variables = ["level", "slope", "bend", "extra_cv"]
    if model_id == "UKB03":
        variables += ["capture_shift", "capture_drift", "validation_share"]
    model = modern.build_model(rows, model_id, capture_sd=capture_sd)
    drawn = fitting.sample(model, SETTINGS, variables)
    manifest = {
        "model": model_id,
        "scenario": directory.name,
        "run": directory.parent.name,
        "capture_logit_sd": capture_sd,
        "chains": SETTINGS.chains,
        "tune": SETTINGS.tune,
        "draws": SETTINGS.draws,
        "target_accept": SETTINGS.target_accept,
        "sampler": fitting.SAMPLER,
        "seeds": SETTINGS.seeds,
        "prior_draws": SETTINGS.prior_draws,
        "diagnostics": fitting.diagnostics_record(drawn.quality),
        **environment_record(),
        "sha256": file_hashes(inputs),
    }
    save_json(manifest, directory / "manifest.json")
    if not diagnostics_pass(manifest["diagnostics"]):
        raise RuntimeError(
            f"Sampler checks failed in {directory}: {drawn.quality.summary_line()}"
        )
    annual = rows[["nation", "year", "recorded", "source"]].reset_index(drop=True)
    save_table(
        annual.join(
            fitting.annual_quantiles(
                {
                    "ratio": drawn.posterior.ratio,
                    "capture": drawn.posterior.capture,
                    "prior_count": drawn.prior_count,
                    "predictive_count": drawn.predictive_count,
                },
                ("low", "median", "high"),
            )
        ),
        directory / "annual.csv",
    )
    write_atomically(
        directory / "posterior.nc",
        lambda temporary: drawn.posterior.to_netcdf(temporary, engine="h5netcdf"),
    )
    outputs = ("observations.csv", "annual.csv", "posterior.nc")
    manifest["outputs"] = file_hashes(
        [directory / name for name in outputs], base=directory
    )
    save_json(manifest, directory / "manifest.json")
    print(directory, drawn.quality.summary_line(), flush=True)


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
        Path(fitting.__file__),
        REPO_ROOT / "uv.lock",
    ]
    stamp = run_stamp()
    for model_id, scenario, sd in modern_runs.SCENARIOS:
        selected = modern.scenario_rows(rows, scenario)
        fit(selected, root / model_id / stamp / scenario, model_id, sd, inputs)


if __name__ == "__main__":
    main()
