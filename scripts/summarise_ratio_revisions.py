# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Estimate small changes between the two UKB02 fits using common posterior draws."""

import argparse
import json
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr
from dse_research_utils.environment.setup import init_script
from dse_research_utils.metadata.provenance import sha256_file
from fit_ratio_trends import save_table
from scipy.special import logsumexp
from scipy.stats import nbinom

from dspopulations_uk_births.file_io import write_text_atomically
from dspopulations_uk_births.models.ukb05 import NATIONS


def log_count_weights(
    p: xr.Dataset, source: pd.DataFrame, target: pd.DataFrame
) -> np.ndarray:
    """Log target/source count likelihood for each draw and observed year."""
    keys = ["nation", "year", "definition", "expected_live_births"]
    pd.testing.assert_frame_equal(source[keys], target[keys])
    if (
        source.nation + " " + source.year.astype(str)
    ).tolist() != p.observation.values.tolist():
        raise ValueError("Posterior and observed years are out of order")
    mu = p.ratio.values * source.expected_live_births.to_numpy()
    alpha = np.exp(-2 * p.log_extra_cv.sel(nation=source.nation.to_numpy()).values)
    prob = alpha / (alpha + mu)
    return nbinom.logpmf(
        target.recorded_live_births.to_numpy(), alpha, prob
    ) - nbinom.logpmf(source.recorded_live_births.to_numpy(), alpha, prob)


def changes(p: xr.Dataset) -> dict[str, np.ndarray]:
    rates = {n: 100 * np.expm1(p.slope.sel(nation=n).values) for n in NATIONS}
    differences = {
        f"{a} minus {b}": rates[a] - rates[b] for a, b in combinations(NATIONS, 2)
    }
    return {"Shared": 100 * np.expm1(p.shared.values), **rates, **differences}


def batch_mean_se(influence: np.ndarray) -> float:
    """Estimate simulation error from consecutive batches within each chain."""
    blocks = [
        part.mean()
        for chain in influence
        for part in np.array_split(chain, min(10, len(chain)))
    ]
    return float(np.std(blocks, ddof=1) / np.sqrt(len(blocks)))


def revision_weights(log_weights: np.ndarray, label: str) -> tuple[np.ndarray, float]:
    """Normalise the weights to mean one and require support from at least 10% of draws."""
    weights = np.exp(log_weights - logsumexp(log_weights)) * log_weights.size
    ess = float(weights.sum() ** 2 / np.square(weights).sum())
    if not np.isfinite(ess) or ess < 0.10 * log_weights.size:
        raise ValueError(
            f"Insufficient weight overlap for {label}: ESS {ess} of {log_weights.size}"
        )
    return weights, ess


def paired_mean(draws: np.ndarray, weights: np.ndarray) -> tuple[float, float, float]:
    """Target mean and source-minus-target shift, with simulation error from consecutive batches."""
    source = draws.mean()
    target = (weights * draws).mean()  # weights have mean one
    influence = draws - source - weights * (draws - target)
    return float(target), float(source - target), batch_mean_se(influence)


def summarise(run: Path, prefix: str) -> None:
    latest_dir = run / (prefix + "latest")
    original_dir = run / ("restricted-original" if prefix else "original-where-matched")
    latest = pd.read_csv(latest_dir / "observations.csv")
    original = pd.read_csv(original_dir / "observations.csv")
    rows = []
    diagnostics = []
    with (
        xr.open_dataset(
            latest_dir / "fit.nc", engine="h5netcdf", group="posterior"
        ) as new,
        xr.open_dataset(
            original_dir / "fit.nc", engine="h5netcdf", group="posterior"
        ) as old,
    ):
        latest_draws = changes(new)
        original_draws = changes(old)
        log_weights = log_count_weights(new, latest, original)
        for source in ("all matched counts", "England only", "Scotland only"):
            mask = (
                np.ones(len(latest), dtype=bool)
                if source == "all matched counts"
                else latest.nation.eq(source.split()[0]).to_numpy()
            )
            lw = log_weights[:, :, mask].sum(axis=2)
            weights, ess = revision_weights(lw, prefix + source)
            diagnostics.append(
                {
                    "comparison": source,
                    "draws": lw.size,
                    "weight_ess": ess,
                    "max_weight_share": float(weights.max() / weights.sum()),
                }
            )
            for name, values in latest_draws.items():
                target, shift, se = paired_mean(values, weights)
                record = {
                    "comparison": source,
                    "quantity": name,
                    "original_where_switched_mean": target,
                    "latest_mean": float(values.mean()),
                    "latest_minus_original_mean": shift,
                    "simulation_se_shift": se,
                }
                if source == "all matched counts":
                    direct = original_draws[name]
                    record["direct_original_mean"] = float(direct.mean())
                    for label, draws in [("original", direct), ("latest", values)]:
                        for q, num in zip(
                            ("lower_95", "median", "upper_95"),
                            np.quantile(draws, [0.025, 0.5, 0.975]),
                            strict=True,
                        ):
                            record[f"{label}_{q}"] = float(num)
                rows.append(record)
    save_table(pd.DataFrame(rows), run / (prefix + "revision-shifts.csv"))
    save_table(pd.DataFrame(diagnostics), run / (prefix + "weight-checks.csv"))


def main() -> None:
    init_script()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    run = parser.parse_args().run
    summarise_run(run)


def summarise_run(run: Path) -> None:
    for prefix in ("", "restricted-"):
        summarise(run, prefix)
    manifest = {
        str(p.relative_to(run)): sha256_file(p) for p in sorted(run.glob("*/fit.nc"))
    }
    manifest["summary_script_sha256"] = sha256_file(Path(__file__))
    write_text_atomically(
        run / "summary-inputs.json", json.dumps(manifest, indent=2) + "\n"
    )


if __name__ == "__main__":
    main()
