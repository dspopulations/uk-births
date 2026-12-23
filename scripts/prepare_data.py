# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Build the source tables, annual expectations and recorded-to-expected comparisons."""

import pandas as pd
from dse_research_utils.environment.setup import init_script

from dspopulations_uk_births.annual_expected import annual_estimates
from dspopulations_uk_births.comparison import compare_births
from dspopulations_uk_births.file_io import save_table
from dspopulations_uk_births.paths import DATA_DIR, RAW_DIR, SOURCES_DIR
from dspopulations_uk_births.schema import (
    BIRTHS_FILE,
    REGISTER_FILE,
    check_births_by_mother_age,
    check_register_observations,
    check_source_records,
)
from dspopulations_uk_births.sources import (
    cardriss,
    caris,
    ncardrs,
    ndscr,
    ni_studies,
    nisra,
    nrs,
    ons,
)


def main() -> None:
    init_script()
    register = pd.concat(
        [
            ndscr.register_observations(DATA_DIR),
            ncardrs.register_observations(DATA_DIR),
            caris.register_observations(DATA_DIR),
            cardriss.register_observations(DATA_DIR),
            ni_studies.register_observations(DATA_DIR),
        ],
        ignore_index=True,
    )
    problems = check_register_observations(register) + check_source_records(
        register, SOURCES_DIR
    )
    births = pd.concat(
        [
            ons.births_by_mother_age(DATA_DIR),
            nrs.births_by_mother_age(DATA_DIR),
            nisra.births_by_mother_age(DATA_DIR),
        ],
        ignore_index=True,
    )
    problems += check_births_by_mother_age(births) + check_source_records(
        births, SOURCES_DIR
    )
    if problems:
        raise ValueError("\n".join(problems))
    estimates = annual_estimates(births, RAW_DIR)
    comparison = compare_births(register, estimates)
    for frame, name, contents, float_format in (
        (register, REGISTER_FILE, "observations", None),
        (births, BIRTHS_FILE, "maternal-age counts", None),
        (estimates, "expected-live-births.csv", "annual estimates", "%.8f"),
        (comparison, "recorded-to-expected.csv", "period comparisons", "%.8f"),
    ):
        path = save_table(frame, DATA_DIR / name, float_format=float_format)
        print(f"Wrote {len(frame)} {contents} to {path}")


if __name__ == "__main__":
    main()
