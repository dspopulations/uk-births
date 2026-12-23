# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Select published register observations within the study period."""

from pathlib import Path

import pandas as pd

from dspopulations_uk_births.paths import DATA_DIR
from dspopulations_uk_births.schema import REGISTER_FILE, read_table

STUDY_START_YEAR = 1989  # First calendar year of diagnosis in NDSCR table 13.
RECENT_PERIODS = ((2015, 2020), (2021, 2023))
"""The paper's recent comparison.

Annual Welsh counts end in 2020. The newer Scottish register supplies counts from 2021.
"""


def read_study_observations(path: Path = DATA_DIR / REGISTER_FILE) -> pd.DataFrame:
    """Read all releases for periods starting in or after the baseline year."""
    rows = read_table(path)
    start_year = rows["period_start"].str[:4].astype("Int64")
    return rows.loc[start_year >= STUDY_START_YEAR]
