# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Refit UKB02 after changing only matched register vintages."""

from pathlib import Path

import pandas as pd
from dse_research_utils.environment.setup import init_script
from fit_shared_ratio_trend import fit
from summarise_ratio_revisions import summarise_run

from dspopulations_uk_births import revisions
from dspopulations_uk_births.file_io import save_json, save_table
from dspopulations_uk_births.models.ukb05 import annual_counts
from dspopulations_uk_births.paths import DATA_DIR
from dspopulations_uk_births.runs import create_run, file_hashes


def main() -> None:
    init_script()
    register_file = DATA_DIR / "register-observations.csv"
    latest = annual_counts(pd.read_csv(DATA_DIR / "recorded-to-expected.csv"))
    original, audit = revisions.original_counts(latest, pd.read_csv(register_file))
    run = create_run("UKB02-revisions")
    save_table(audit, run / "count-audit.csv")
    keep = audit.status.ne("different_population").to_numpy()
    for scenario, rows in [
        ("latest", latest),
        ("original-where-matched", original),
        ("restricted-latest", latest.loc[keep]),
        ("restricted-original", original.loc[keep]),
    ]:
        fit(rows, run / scenario)
    paths = [
        register_file,
        DATA_DIR / "recorded-to-expected.csv",
        Path(__file__),
        Path(revisions.__file__),
    ]
    save_json(file_hashes(paths), run / "revision-inputs.json")

    summarise_run(run)


if __name__ == "__main__":
    main()
