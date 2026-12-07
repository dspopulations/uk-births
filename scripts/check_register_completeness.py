# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Quantify how changing live birth ascertainment affects the interpretation of UKB02."""

import json
from datetime import UTC, datetime
from itertools import combinations, product
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr
from dse_research_utils.environment.setup import init_script
from dse_research_utils.metadata.provenance import sha256_file
from fit_ratio_trends import save_table, summaries
from fit_shared_ratio_trend import fit

from dspopulations_uk_births.file_io import write_text_atomically
from dspopulations_uk_births.models.ukb05 import NATIONS, annual_counts
from dspopulations_uk_births.paths import DATA_DIR, REPO_ROOT, resolve_output_root


def register_periods(rows: pd.DataFrame) -> pd.DataFrame:
    periods = (
        rows.groupby(["nation", "source", "definition"])
        .year.agg(["min", "max", "count"])
        .reset_index()
    )
    periods["within_period_years"] = periods["max"] - periods["min"]
    return periods


def adjusted_changes(
    slopes: np.ndarray, periods: pd.DataFrame, rates: np.ndarray
) -> dict[str, np.ndarray]:
    """Divide each recorded growth factor by the change in the share recorded.

    Within a nation, average adjusted log changes over elapsed years within each
    definition. Years that cross a definition break contribute no comparison.
    Slopes have dimensions (chain, draw, nation), ordered as in NATIONS.
    """
    national = []
    for nation in NATIONS:
        mask = periods.nation.eq(nation).to_numpy()
        national.append(
            np.average(
                np.log1p(rates[mask] / 100),
                weights=periods.loc[mask, "within_period_years"],
            )
        )
    adjusted = slopes - np.asarray(national)
    changes = {
        nation: 100 * np.expm1(adjusted[..., k]) for k, nation in enumerate(NATIONS)
    }
    return {
        "Shared": 100 * np.expm1(adjusted.mean(axis=-1)),
        **changes,
        **{
            f"{a} minus {b}": changes[a] - changes[b]
            for a, b in combinations(NATIONS, 2)
        },
    }


def summarise_scenarios(rows: pd.DataFrame, run: Path) -> None:
    periods = register_periods(rows)
    save_table(periods, run / "register-periods.csv")
    with xr.open_dataset(
        run / "stable/fit.nc", group="posterior", engine="h5netcdf"
    ) as p:
        slopes = (
            p.slope.sel(nation=list(NATIONS))
            .transpose("chain", "draw", "nation")
            .values
        )
        np.testing.assert_allclose(slopes.mean(axis=-1), p.shared.values, atol=1e-12)
    records = []
    rates_grid = list(product((-1, 0, 1), repeat=len(periods)))
    rates_grid.extend([(rate,) * len(periods) for rate in (-2, 2)])
    for rates in rates_grid:
        assumptions = dict(zip(periods.definition, rates, strict=True))
        changes = adjusted_changes(slopes, periods, np.array(rates))
        for name, draws in changes.items():
            records.append(
                {
                    **assumptions,
                    "quantity": name,
                    **summaries(draws),
                    "probability_negative": float((draws < 0).mean()),
                }
            )
    save_table(pd.DataFrame(records), run / "sensitivity.csv")
    # A flat adjusted trend requires that completeness grow at the observed rate.
    # Equal adjusted national trends require the same ratio of annual growth factors.
    thresholds = {"Shared": slopes.mean(axis=-1)}
    for i, j in combinations(range(len(NATIONS)), 2):
        thresholds[f"{NATIONS[i]} relative to {NATIONS[j]}"] = (
            slopes[..., i] - slopes[..., j]
        )
    save_table(
        pd.DataFrame(
            [
                {"quantity": name, **summaries(100 * np.expm1(values))}
                for name, values in thresholds.items()
            ]
        ),
        run / "thresholds.csv",
    )


def direct_checks(rows: pd.DataFrame, run: Path) -> None:
    # Centre the relative recording factors within each definition. The intercept
    # then measures the recorded ratio at typical completeness in that period.
    t = rows.year - rows.groupby("definition").year.transform("mean")
    opposed = rows.nation.map({"England": 1, "Wales": 0, "Scotland": -1})
    linked_only = np.where(rows.source.eq("sliccd"), -1, 0)
    latest = rows.nation.isin(["England", "Scotland"]) & rows.year.eq(
        rows.groupby("nation").year.transform("max")
    )
    factors = {
        "england-up-scotland-down": np.log1p(opposed / 100) * t,
        "scottish-linked-records-down": np.log1p(linked_only / 100) * t,
        "recent-cohort-shortfall": np.log(np.where(latest, 0.95, 1.0)),
    }
    # Sebire et al. (2026), table S11: 70 of 93 singleton live births in
    # enhanced records also appeared in SLiCCD (April 2019 to December 2020).
    # The late-period 75% is rounded. Earlier completeness and the date of a
    # step are assumptions. Preserve the separate CARDRISS level from 2021.
    late_linked = rows.source.eq("sliccd") & rows.year.ge(2017)
    for earlier in (85, 95):
        factors[f"scottish-recording-{earlier}-to-75"] = np.log(
            np.where(late_linked, 75 / earlier, 1.0)
        )
    for name, log_factor in factors.items():
        series = pd.Series(log_factor, index=rows.index)
        centred = series - series.groupby(rows.definition).transform("mean")
        fit(
            rows.assign(relative_recording=np.exp(centred)),
            run / name,
            0.03,
            target=0.995,
        )


def main() -> None:
    init_script()
    rows = annual_counts(pd.read_csv(DATA_DIR / "recorded-to-expected.csv"))
    run = (
        resolve_output_root()
        / "UKB02-completeness"
        / datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    )
    run.mkdir(parents=True)
    print(run, flush=True)
    fit(rows, run / "stable", 0.03)
    summarise_scenarios(rows, run)
    direct_checks(rows, run)
    files = [
        Path(__file__),
        REPO_ROOT / "scripts/fit_shared_ratio_trend.py",
        REPO_ROOT / "scripts/fit_ratio_trends.py",
        DATA_DIR / "recorded-to-expected.csv",
    ]
    write_text_atomically(
        run / "analysis-inputs.json",
        json.dumps(
            {str(path.relative_to(REPO_ROOT)): sha256_file(path) for path in files},
            indent=2,
        )
        + "\n",
    )


if __name__ == "__main__":
    main()
