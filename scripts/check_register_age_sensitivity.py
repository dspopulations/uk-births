# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Fit the shared trend under changing register-to-national maternal-age gaps."""

import json
from datetime import UTC, datetime
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr
from dse_research_utils.environment.setup import init_script
from dse_research_utils.metadata.provenance import sha256_file
from fit_ratio_trends import save_table
from fit_shared_ratio_trend import fit
from summarise_ratio_revisions import changes

from dspopulations_uk_births import annual_expected, comparison, register_age
from dspopulations_uk_births.file_io import write_text_atomically
from dspopulations_uk_births.maternal_age_sensitivity import exposure_weights
from dspopulations_uk_births.models.ukb05 import annual_counts
from dspopulations_uk_births.paths import (
    DATA_DIR,
    RAW_DIR,
    REPO_ROOT,
    resolve_output_root,
)


def scenario_rows(rows: pd.DataFrame, expected: np.ndarray) -> pd.DataFrame:
    return rows.assign(
        expected_live_births=expected,
        recorded_to_expected=rows.recorded_live_births / expected,
    )


def analyse_shape(
    rows: pd.DataFrame,
    annual: pd.DataFrame,
    run: Path,
    shape: str,
    reference_means: dict[str, float],
) -> tuple[list[dict], list[dict]]:
    results = []
    diagnostics = []
    exposures = {}
    for (nation, start, end), group in annual[annual["shape"].eq(shape)].groupby(
        ["nation", "start_gap", "end_gap"]
    ):
        years = rows.loc[rows.nation.eq(nation), "year"]
        exposures[nation, start, end] = (
            group.set_index("year").loc[years, "expected_live_births"].to_numpy()
        )

    def expected_for(
        welsh: tuple[float, float], scottish: tuple[float, float]
    ) -> np.ndarray:
        expected = rows.expected_live_births.to_numpy().copy()
        for nation, path in [("Wales", welsh), ("Scotland", scottish)]:
            expected[rows.nation.eq(nation)] = exposures[nation, path[0], path[1]]
        return expected

    # Use dedicated fits for the largest changes in Scotland's long series.
    zero = (0.0, 0.0)
    extremes = ((-0.5, 0.5), (0.5, -0.5))
    min_ess = np.inf
    hardest = None
    for anchor in (zero, *extremes):
        sample = rows
        anchor_dir = run / "reference"
        if anchor != zero:
            anchor_dir = run / f"{shape}-scotland-ends-{anchor[1]:+.1f}"
            sample = scenario_rows(rows, expected_for(zero, anchor))
            fit(sample, anchor_dir, 0.03, target=0.995)
        paths = [
            path
            for path in register_age.PATHS
            if (path if path in extremes else zero) == anchor
        ]
        with xr.open_dataset(
            anchor_dir / "fit.nc", group="posterior", engine="h5netcdf"
        ) as p:
            draws = changes(p)
            for welsh, scottish in product(register_age.PATHS, paths):
                key = dict(
                    shape=shape,
                    wales_start=welsh[0],
                    wales_end=welsh[1],
                    scotland_start=scottish[0],
                    scotland_end=scottish[1],
                )
                w = exposure_weights(p, sample, expected_for(welsh, scottish))
                ess = float(w.sum() ** 2 / np.square(w).sum())
                if not np.isfinite(ess) or ess < 0.1 * w.size:
                    raise ValueError(
                        f"Too little posterior overlap for {key}: ESS {ess}"
                    )
                diagnostics.append(
                    {
                        **key,
                        "source_fit": anchor_dir.name,
                        "weight_ess": ess,
                        "draws": w.size,
                        "max_weight_share": w.max() / w.sum(),
                    }
                )
                if ess < min_ess:
                    min_ess, hardest = ess, (welsh, scottish, key)
                for quantity, values in draws.items():
                    mean = float(np.average(values, weights=w))
                    lower, median, upper = np.quantile(
                        values.ravel(),
                        [0.025, 0.5, 0.975],
                        weights=w.ravel(),
                        method="inverted_cdf",
                    )
                    results.append(
                        {
                            **key,
                            "quantity": quantity,
                            "mean": mean,
                            "shift_from_reference": mean - reference_means[quantity],
                            "lower_95": lower,
                            "median": median,
                            "upper_95": upper,
                        }
                    )
    assert hardest is not None
    welsh, scottish, key = hardest
    directory = run / f"direct-{shape}"
    fit(
        scenario_rows(rows, expected_for(welsh, scottish)),
        directory,
        0.03,
        target=0.995,
    )
    save_table(pd.DataFrame([key]), directory / "scenario.csv")
    return results, diagnostics


def run_scenarios(rows: pd.DataFrame, annual: pd.DataFrame, run: Path) -> None:
    results = []
    diagnostics = []
    with xr.open_dataset(
        run / "reference/fit.nc", group="posterior", engine="h5netcdf"
    ) as p:
        reference_means = {
            name: float(values.mean()) for name, values in changes(p).items()
        }
    for shape in register_age.SHAPES:
        estimates, checks = analyse_shape(rows, annual, run, shape, reference_means)
        results.extend(estimates)
        diagnostics.extend(checks)
    save_table(pd.DataFrame(results), run / "sensitivity.csv")
    save_table(pd.DataFrame(diagnostics), run / "weight-checks.csv")


def main() -> None:
    init_script()
    run = (
        resolve_output_root()
        / "register-maternal-age"
        / datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    )
    run.mkdir(parents=True)
    print(run, flush=True)
    rows = comparison.rescale_register_totals(
        annual_counts(pd.read_csv(DATA_DIR / "recorded-to-expected.csv"))
    )
    annual = register_age.annual_scenarios(
        rows, pd.read_csv(DATA_DIR / "births-by-mother-age.csv"), RAW_DIR
    )
    save_table(annual, run / "annual-expectations.csv")
    fit(rows, run / "reference", 0.03)
    run_scenarios(rows, annual, run)
    inputs = [
        Path(__file__),
        Path(register_age.__file__),
        Path(comparison.__file__),
        Path(annual_expected.__file__),
        REPO_ROOT / "src/dspopulations_uk_births/expected.py",
        REPO_ROOT / "src/dspopulations_uk_births/maternal_age_sensitivity.py",
        REPO_ROOT / "scripts/summarise_ratio_revisions.py",
        DATA_DIR / "recorded-to-expected.csv",
        DATA_DIR / "births-by-mother-age.csv",
        RAW_DIR / "ons" / f"{annual_expected.ONS}.xlsx",
        RAW_DIR / "nrs" / f"{annual_expected.NRS}.xlsx",
    ]
    write_text_atomically(
        run / "manifest.json",
        json.dumps(
            {
                "sha256": {
                    str(path.relative_to(REPO_ROOT)): sha256_file(path)
                    for path in inputs
                },
                "fit_manifests_sha256": {
                    str(path.relative_to(run)): sha256_file(path)
                    for path in sorted(run.glob("*/manifest.json"))
                },
            },
            indent=2,
        )
        + "\n",
    )


if __name__ == "__main__":
    main()
