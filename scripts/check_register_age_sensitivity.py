# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Fit the shared trend under changing register-to-national maternal-age gaps."""

from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd
from dse_research_utils.environment.setup import init_script
from fit_shared_ratio_trend import fit

from dspopulations_uk_births import annual_expected, comparison, register_age
from dspopulations_uk_births.comparison import annual_counts
from dspopulations_uk_births.file_io import save_json, save_table
from dspopulations_uk_births.paths import DATA_DIR, RAW_DIR
from dspopulations_uk_births.posterior import (
    SortedDraws,
    annual_changes,
    normalised_weights,
    open_posterior,
    require_support,
)
from dspopulations_uk_births.reweighting import exposure_log_weights
from dspopulations_uk_births.runs import create_run, file_hashes, project_code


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
            fit(sample, anchor_dir, target=0.995)
        paths = [
            path
            for path in register_age.PATHS
            if (path if path in extremes else zero) == anchor
        ]
        with open_posterior(anchor_dir) as p:
            draws = {
                name: SortedDraws(values) for name, values in annual_changes(p).items()
            }
            for welsh, scottish in product(register_age.PATHS, paths):
                key = dict(
                    shape=shape,
                    wales_start=welsh[0],
                    wales_end=welsh[1],
                    scotland_start=scottish[0],
                    scotland_end=scottish[1],
                )
                w, ess = normalised_weights(
                    exposure_log_weights(p, sample, expected_for(welsh, scottish))
                )
                require_support(ess, w.size, str(key))
                diagnostics.append(
                    {
                        **key,
                        "source_fit": anchor_dir.name,
                        "weight_ess": ess,
                        "draws": w.size,
                        "max_weight_share": w.max(),
                    }
                )
                if ess < min_ess:
                    min_ess, hardest = ess, (welsh, scottish, key)
                for quantity, values in draws.items():
                    mean = values.mean(w)
                    lower, median, upper = values.quantiles(w)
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
    if hardest is None:
        raise ValueError(f"No register age scenario to check for {shape}")
    welsh, scottish, key = hardest
    directory = run / f"direct-{shape}"
    fit(
        scenario_rows(rows, expected_for(welsh, scottish)),
        directory,
        target=0.995,
    )
    save_table(pd.DataFrame([key]), directory / "scenario.csv")
    return results, diagnostics


def run_scenarios(rows: pd.DataFrame, annual: pd.DataFrame, run: Path) -> None:
    results = []
    diagnostics = []
    with open_posterior(run / "reference") as p:
        reference_means = {
            name: float(values.mean()) for name, values in annual_changes(p).items()
        }
    for shape in register_age.SHAPES:
        estimates, checks = analyse_shape(rows, annual, run, shape, reference_means)
        results.extend(estimates)
        diagnostics.extend(checks)
    save_table(pd.DataFrame(results), run / "sensitivity.csv")
    save_table(pd.DataFrame(diagnostics), run / "weight-checks.csv")


def main() -> None:
    init_script()
    run = create_run("register-maternal-age")
    rows = comparison.rescale_register_totals(
        annual_counts(pd.read_csv(DATA_DIR / "recorded-to-expected.csv"))
    )
    annual = register_age.annual_scenarios(
        rows, pd.read_csv(DATA_DIR / "births-by-mother-age.csv"), RAW_DIR
    )
    save_table(annual, run / "annual-expectations.csv")
    fit(rows, run / "reference")
    run_scenarios(rows, annual, run)
    inputs = [
        *project_code(),
        DATA_DIR / "recorded-to-expected.csv",
        DATA_DIR / "births-by-mother-age.csv",
        *annual_expected.workbooks(RAW_DIR),
    ]
    save_json(
        {
            "sha256": file_hashes(inputs),
            "fit_manifests_sha256": file_hashes(
                sorted(run.glob("*/manifest.json")), base=run
            ),
        },
        run / "manifest.json",
    )


if __name__ == "__main__":
    main()
