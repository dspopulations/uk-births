# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Refit UKB02 after changing only matched register vintages."""

import json
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
from dse_research_utils.environment.setup import init_script
from dse_research_utils.metadata.provenance import sha256_file
from fit_ratio_trends import save_table
from fit_shared_ratio_trend import fit
from summarise_ratio_revisions import summarise_run

from dspopulations_uk_births import revisions
from dspopulations_uk_births.file_io import write_text_atomically
from dspopulations_uk_births.models.ukb05 import annual_counts
from dspopulations_uk_births.paths import DATA_DIR, REPO_ROOT, resolve_output_root


def main() -> None:
    init_script()
    register_file = DATA_DIR / "register-observations.csv"
    latest = annual_counts(pd.read_csv(DATA_DIR / "recorded-to-expected.csv"))
    original, audit = revisions.original_counts(latest, pd.read_csv(register_file))
    run = (
        resolve_output_root()
        / "UKB02-revisions"
        / datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    )
    run.mkdir(parents=True)
    print(run, flush=True)
    save_table(audit, run / "count-audit.csv")
    keep = audit.status.ne("different_population").to_numpy()
    for scenario, rows in [
        ("latest", latest),
        ("original-where-matched", original),
        ("restricted-latest", latest.loc[keep]),
        ("restricted-original", original.loc[keep]),
    ]:
        fit(rows, run / scenario, 0.03)
    paths = [
        register_file,
        DATA_DIR / "recorded-to-expected.csv",
        Path(__file__),
        Path(revisions.__file__),
    ]
    write_text_atomically(
        run / "revision-inputs.json",
        json.dumps(
            {str(p.relative_to(REPO_ROOT)): sha256_file(p) for p in paths}, indent=2
        )
        + "\n",
    )

    summarise_run(run)


if __name__ == "__main__":
    main()
