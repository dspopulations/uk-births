# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Build the source tables, annual expectations and recorded-to-expected comparisons."""

import json

import pandas as pd
from dse_research_utils.environment.setup import init_script

from dspopulations_uk_births.annual_expected import annual_estimates
from dspopulations_uk_births.comparison import compare_births
from dspopulations_uk_births.file_io import write_atomically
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
    ni_studies,
    nisra,
    nrs,
    ons,
)
from dspopulations_uk_births.sources.ndscr import parse_bmj_2009
from dspopulations_uk_births.sources.ndscr_2013 import register_observations


def main() -> None:
    init_script()
    figures = json.loads(
        (DATA_DIR / "extracted" / "ndscr-2013.json").read_text(encoding="utf-8")
    )
    register = pd.concat(
        [
            parse_bmj_2009(RAW_DIR / "ndscr" / "PMC2767483.xml").astype("string"),
            register_observations(figures).astype("string"),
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
    path = write_atomically(
        DATA_DIR / REGISTER_FILE,
        lambda dest: register.to_csv(dest, index=False, lineterminator="\n"),
    )
    print(f"Wrote {len(register)} observations to {path}")
    path = write_atomically(
        DATA_DIR / BIRTHS_FILE,
        lambda dest: births.to_csv(dest, index=False, lineterminator="\n"),
    )
    print(f"Wrote {len(births)} maternal-age counts to {path}")
    path = write_atomically(
        DATA_DIR / "expected-live-births.csv",
        lambda dest: estimates.to_csv(
            dest, index=False, float_format="%.8f", lineterminator="\n"
        ),
    )
    print(f"Wrote {len(estimates)} annual estimates to {path}")
    path = write_atomically(
        DATA_DIR / "recorded-to-expected.csv",
        lambda dest: comparison.to_csv(
            dest, index=False, float_format="%.8f", lineterminator="\n"
        ),
    )
    print(f"Wrote {len(comparison)} period comparisons to {path}")


if __name__ == "__main__":
    main()
