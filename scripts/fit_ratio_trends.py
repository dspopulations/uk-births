# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Fit UKB05 and its sensitivity analyses to the annual national counts."""

import json
import platform
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

import matplotlib.pyplot as plt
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

from dspopulations_uk_births import PACKAGE_LIST
from dspopulations_uk_births.file_io import write_atomically, write_text_atomically
from dspopulations_uk_births.models import ukb05
from dspopulations_uk_births.paths import DATA_DIR, REPO_ROOT, resolve_output_root
from dspopulations_uk_births.plot_colours import NATION_COLOURS


def save_table(frame: pd.DataFrame, path: Path) -> None:
    write_atomically(
        path, lambda dest: frame.to_csv(dest, index=False, lineterminator="\n")
    )


def summaries(draws: np.ndarray) -> dict[str, float]:
    low, median, high = np.quantile(draws, [0.025, 0.5, 0.975])
    return {"median": float(median), "lower_95": float(low), "upper_95": float(high)}


def fit(
    rows: pd.DataFrame, directory: Path, *, separate_slopes: bool, slope_sd: float
) -> None:
    directory.mkdir()
    save_table(rows, directory / "observations.csv")
    draws, tune, chains, seed = 2000, 1200, 4, 20261206
    with ukb05.build_model(rows, separate_slopes=separate_slopes, slope_sd=slope_sd):
        prior = pm.sample_prior_predictive(draws=2000, random_seed=seed, backend="c")
        trace = pm.sample(
            draws,
            tune=tune,
            chains=chains,
            cores=1,
            random_seed=seed + 1,
            progressbar=False,
            target_accept=0.93,
            backend="c",
            nuts_sampler="pymc",
        )
        predictive = pm.sample_posterior_predictive(
            trace, random_seed=seed + 2, progressbar=False, backend="c"
        )
    quality = sampling_quality(trace, var_names=ukb05.PARAMETERS)
    print(directory.name, quality.summary_line(), flush=True)
    manifest = {
        "model": "UKB05",
        "scenario": directory.name,
        "separate_slopes": separate_slopes,
        "slope_sd": slope_sd,
        "sampler": "PyMC NUTS, C backend",
        "target_accept": 0.93,
        "chains": chains,
        "tune": tune,
        "draws_per_chain": draws,
        "prior_draws": 2000,
        "seeds_prior_fit_predictive": [seed, seed + 1, seed + 2],
        "python": platform.python_version(),
        "packages": package_versions(
            [*PACKAGE_LIST, "dse-research-utils", "arviz-stats", "xarray"]
        ),
        "git": asdict(git_snapshot(REPO_ROOT)),
        "sha256": {
            str(p.relative_to(REPO_ROOT)): sha256_file(p)
            for p in [
                DATA_DIR / "recorded-to-expected.csv",
                Path(ukb05.__file__),
                Path(__file__),
                REPO_ROOT / "uv.lock",
            ]
        },
        "input_observations_sha256": sha256_file(directory / "observations.csv"),
        "diagnostics": asdict(quality),
    }
    write_text_atomically(
        directory / "manifest.json",
        json.dumps(manifest, indent=2, allow_nan=False) + "\n",
    )
    if (
        quality.unassessable
        or quality.max_rhat > 1.01
        or quality.min_ess < 400
        or quality.n_divergences != 0
        or quality.min_bfmi is None
        or quality.min_bfmi < 0.3
    ):
        raise RuntimeError(f"Sampler checks failed in {directory}")
    posterior = trace.children["posterior"].dataset
    write_atomically(
        directory / "fit.nc", lambda dest: trace.to_netcdf(dest, engine="h5netcdf")
    )
    trend_rows = []
    for group in posterior["trend_group"].values:
        slope = posterior["log_trend"].sel(trend_group=group).values
        subset = rows.loc[
            (rows.definition if separate_slopes else rows.nation) == group
        ]
        trend_rows.append(
            {
                "nation": subset.nation.iloc[0],
                "trend_group": group,
                "first_year": subset.year.min(),
                "last_year": subset.year.max(),
                "n_years": len(subset),
                **summaries(100 * np.expm1(slope)),
                "probability_decrease": float((slope < 0).mean()),
            }
        )
    save_table(pd.DataFrame(trend_rows), directory / "annual-change-percent.csv")
    # Summarise a new-era level against continuation of the old-era trend by one year.
    ratios = posterior["ratio"].values.reshape(-1, len(rows))
    breaks = []
    for nation in rows.nation.unique():
        positions = np.flatnonzero(rows.nation.eq(nation))
        for prev, curr in zip(positions[:-1], positions[1:], strict=True):
            if rows.definition.iloc[prev] == rows.definition.iloc[curr]:
                continue
            group = rows.definition.iloc[prev] if separate_slopes else nation
            slope = posterior["log_trend"].sel(trend_group=group).values.ravel()
            years = rows.year.iloc[curr] - rows.year.iloc[prev]
            change = ratios[:, curr] / (ratios[:, prev] * np.exp(slope * years)) - 1
            breaks.append(
                {
                    "nation": nation,
                    "year": rows.year.iloc[curr],
                    **summaries(100 * change),
                }
            )
    save_table(pd.DataFrame(breaks), directory / "change-at-break-percent.csv")
    annual = rows[
        [
            "nation",
            "year",
            "definition",
            "recorded_live_births",
            "expected_live_births",
            "recorded_to_expected",
        ]
    ].copy()
    prior_counts = (
        prior.children["prior_predictive"]
        .dataset["count"]
        .values.reshape(-1, len(rows))
    )
    posterior_counts = (
        predictive.children["posterior_predictive"]
        .dataset["count"]
        .values.reshape(-1, len(rows))
    )
    for name, values in [
        ("ratio", ratios),
        ("prior_count", prior_counts),
        ("predictive_count", posterior_counts),
    ]:
        for label, value in zip(
            ("lower_95", "median", "upper_95"),
            np.quantile(values, [0.025, 0.5, 0.975], axis=0),
            strict=True,
        ):
            annual[f"{name}_{label}"] = value
    save_table(annual, directory / "annual-fit.csv")

    checks = []
    for nation in rows.nation.unique():
        mask = rows.nation.eq(nation).to_numpy()
        sample = rows.loc[mask]
        mean = ratios[:, mask] * sample.expected_live_births.to_numpy()
        extra_cv = np.exp(
            posterior.log_extra_cv.sel(nation=nation).values.reshape(-1, 1)
        )
        sd = np.sqrt(mean + (mean * extra_cv) ** 2)
        obs = (sample.recorded_live_births.to_numpy() - mean) / sd
        rep = (posterior_counts[:, mask] - mean) / sd
        adjacent = (
            sample.year.diff().eq(1) & sample.definition.eq(sample.definition.shift())
        ).to_numpy()[1:]
        checks.append(
            {
                "nation": nation,
                "p_spread": float(
                    (np.square(rep).mean(axis=1) >= np.square(obs).mean(axis=1)).mean()
                ),
                "p_lag_one": float(
                    (
                        (rep[:, 1:] * rep[:, :-1])[:, adjacent].mean(axis=1)
                        >= (obs[:, 1:] * obs[:, :-1])[:, adjacent].mean(axis=1)
                    ).mean()
                ),
            }
        )
    save_table(pd.DataFrame(checks), directory / "predictive-checks.csv")
    if directory.name == "main":
        plot_trends(annual, directory / "ratio-trends.png")


def plot_trends(annual: pd.DataFrame, path: Path) -> None:
    fig, axes = plt.subplots(3, 1, figsize=(8.0, 7.8), sharey=True, layout="none")
    fig.subplots_adjust(left=0.10, right=0.96, top=0.83, bottom=0.08, hspace=0.57)
    fig.text(
        0.10,
        0.95,
        "Recorded-to-expected ratios by birth year",
        fontsize=17,
        weight="bold",
    )
    fig.text(
        0.10,
        0.90,
        "Dots show annual observations. Lines show the fitted trend within each method.",
        fontsize=10,
    )
    fig.text(
        0.10,
        0.87,
        "Shading gives the 95% credible interval for the underlying ratio.",
        fontsize=10,
    )
    for ax, nation in zip(axes, ukb05.NATIONS, strict=True):
        sample = annual.loc[annual.nation.eq(nation)]
        colour = NATION_COLOURS[nation]
        for _, group in sample.groupby("definition", sort=False):
            year = group.year.to_numpy()
            ax.fill_between(
                year,
                group.ratio_lower_95,
                group.ratio_upper_95,
                color=colour,
                alpha=0.15,
                linewidth=0,
            )
            ax.plot(year, group.ratio_median, color=colour, lw=2)
            ax.scatter(year, group.recorded_to_expected, color=colour, s=19, zorder=3)
        title = {
            "England": "England (case definition changed in 2018)",
            "Wales": "Wales",
            "Scotland": "Scotland (register changed in 2021)",
        }[nation]
        ax.set_title(title, loc="left", fontsize=11, weight="bold")
        ax.set_ylim(0.2, 0.82)
        ax.set_yticks([0.2, 0.4, 0.6, 0.8])
        ticks = sample.year.to_numpy()
        if len(ticks) > 12:
            ticks = sorted(set(ticks[::5]) | {ticks[-1]})
        ax.set_xticks(ticks)
        ax.tick_params(axis="both", labelsize=9)
        ax.spines[["right", "top"]].set_visible(False)
    axes[-1].set_xlabel("Birth year")
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main() -> None:
    init_script()
    rows = ukb05.annual_counts(pd.read_csv(DATA_DIR / "recorded-to-expected.csv"))
    run = (
        resolve_output_root() / "UKB05" / datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    )
    run.mkdir(parents=True)
    print(run, flush=True)
    fit(rows, run / "main", separate_slopes=False, slope_sd=0.10)
    fit(rows, run / "separate-slopes", separate_slopes=True, slope_sd=0.10)
    fit(rows, run / "wider-prior", separate_slopes=False, slope_sd=0.20)
    selections = ukb05.denominator_selections(rows)
    save_table(selections, run / "denominator-selections.csv")
    for name in ("no_known_mismatch", "confirmed_match"):
        fit(
            rows.loc[selections[name]], run / name, separate_slopes=False, slope_sd=0.10
        )


if __name__ == "__main__":
    main()
