# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Project births conditional on ONS fertility variants and recent fitted ratios."""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr
from dse_research_utils.environment.setup import init_script
from dse_research_utils.metadata.provenance import sha256_file
from extract_projection_births import COUNTRIES, VARIANTS, YEARS
from fit_ratio_trends import save_table

from dspopulations_uk_births.expected import morris_probability
from dspopulations_uk_births.file_io import write_text_atomically
from dspopulations_uk_births.models.modern import NATIONS
from dspopulations_uk_births.models.modern_runs import diagnostics_pass
from dspopulations_uk_births.paths import DATA_DIR, REPO_ROOT, resolve_output_root


def demographics(births, weights):
    keys = ["variant", "nation", "year", "age"]
    grid = pd.MultiIndex.from_product(
        [VARIANTS.values(), COUNTRIES.values(), YEARS, range(15, 47)], names=keys
    )
    if (
        not births.set_index(keys).sort_index().index.equals(grid.sort_values())
        or not births.births.ge(0).all()
    ):
        raise ValueError("Incomplete or invalid ONS age profiles")
    ages = births.age.to_numpy()
    rates = morris_probability(ages)
    # Sensitivity if endpoint ages represent the tails. Weight by detailed Scottish births.
    weighted = rates.copy()
    for endpoint, mask in [(15, weights.index <= 15), (46, weights.index >= 46)]:
        tail = weights.loc[mask]
        weighted[ages == endpoint] = np.average(
            morris_probability(tail.index.to_numpy()), weights=tail
        )
    return (
        births.assign(
            expected=births.births * rates, expected_tail=births.births * weighted
        )
        .groupby(["variant", "year", "nation"])[["births", "expected", "expected_tail"]]
        .sum()
    )


def project(demo, posterior, observations, *, trend_years=0):
    latest = (
        observations.sort_values("year")
        .groupby("nation")
        .tail(1)
        .set_index("nation")
        .loc[NATIONS]
    )
    labels = [f"{n}-{row.year}" for n, row in latest.iterrows()]
    ratios = posterior.ratio.sel(observation=labels).values.reshape(-1, len(labels))
    slopes = (
        (posterior.slope + posterior.bend)
        .sel(nation=NATIONS)
        .values.reshape(-1, len(labels))
    )
    rng = np.random.default_rng(20261208)
    results = []
    for (variant, year), group in demo.groupby(level=["variant", "year"]):
        profile = group.droplevel(["variant", "year"])
        covered = profile.loc[NATIONS]
        elapsed = np.minimum(year - latest.year.to_numpy(), trend_years)
        means = ratios * np.exp(slopes * elapsed) * covered.expected.to_numpy()
        ni = profile.loc["Northern Ireland"]
        ni_ratio = means.sum(axis=1) / covered.expected.sum()
        national_means = np.column_stack([means, ni_ratio * ni.expected])
        uk = national_means.sum(axis=1)
        counts = rng.poisson(national_means)
        uk_counts = counts.sum(axis=1)
        for i, name in enumerate([*NATIONS, "Northern Ireland", "United Kingdom"]):
            population = (
                profile.sum() if name == "United Kingdom" else profile.loc[name]
            )
            mu = uk if name == "United Kingdom" else national_means[:, i]
            # Conditional count variation around a fixed future mean.
            # Separate marginal intervals need not add across countries.
            low, median, high = np.quantile(mu, [0.025, 0.5, 0.975])
            count_low, count_high = np.quantile(
                uk_counts if name == "United Kingdom" else counts[:, i], [0.025, 0.975]
            )
            results.append(
                dict(
                    variant=variant,
                    trend_years=trend_years,
                    year=year,
                    nation=name,
                    live_births=int(population.births),
                    age_expected=population.expected,
                    age_expected_tail=population.expected_tail,
                    mean_low=low,
                    mean_median=median,
                    mean_high=high,
                    count_low=count_low,
                    count_high=count_high,
                    prevalence_median=median * 10000 / population.births,
                )
            )
    return pd.DataFrame(results)


def main():
    init_script()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "run", type=Path, help="Checked UKB01 or UKB03 scenario directory"
    )
    directory = parser.parse_args().run
    manifest = json.loads((directory / "manifest.json").read_text())
    if manifest["model"] not in {"UKB01", "UKB03"}:
        raise ValueError("Expected a modern trend model run")
    if not diagnostics_pass(manifest["diagnostics"]):
        raise ValueError("Fit did not pass sampler checks")
    proj_file = DATA_DIR / "extracted/ons-projected-births.csv"
    ages_file = DATA_DIR / "births-by-mother-age.csv"
    ages = pd.read_csv(ages_file)
    selected = ages.loc[
        ages.release.eq("nrs-births-2025")
        & ages.year.between(2022, 2025)
        & ages.mother_age_low.eq(ages.mother_age_high)
    ]
    weights = selected.groupby("mother_age_low").births.sum()
    demo = demographics(pd.read_csv(proj_file), weights)
    obs_file = directory / "observations.csv"
    model_file = directory / "posterior.nc"
    with xr.open_dataset(model_file, engine="h5netcdf") as posterior:
        observations = pd.read_csv(obs_file)
        results = pd.concat(
            [
                project(demo, posterior, observations, trend_years=years)
                for years in (0, 3)
            ],
            ignore_index=True,
        )
    out = resolve_output_root() / "projections" / directory.parent.name / directory.name
    out.mkdir(parents=True, exist_ok=True)
    save_table(results, out / "births.csv")
    files = [
        proj_file,
        ages_file,
        obs_file,
        model_file,
        directory / "manifest.json",
        Path(__file__),
        REPO_ROOT / "src/dspopulations_uk_births/expected.py",
        REPO_ROOT / "uv.lock",
    ]
    write_text_atomically(
        out / "manifest.json",
        json.dumps(
            {
                "model": manifest["model"],
                "scenario": directory.name,
                "run": directory.parent.name,
                "births_sha256": sha256_file(out / "births.csv"),
                "fit_manifest_sha256": sha256_file(directory / "manifest.json"),
                "model_run": str(directory),
                "count_seed": 20261208,
                "sha256": {str(f): sha256_file(f) for f in files},
            },
            indent=2,
        )
        + "\n",
    )
    print(out)


if __name__ == "__main__":
    main()
