# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

import hashlib

from dspopulations_uk_births.paths import DATA_DIR, RAW_DIR
from dspopulations_uk_births.schema import REGISTER_FILE, read_table
from dspopulations_uk_births.sources.ndscr import parse_bmj_2009

RAW_FILE = RAW_DIR / "ndscr" / "PMC2767483.xml"


def test_bmj_table_1():
    assert hashlib.sha256(RAW_FILE.read_bytes()).hexdigest() == (
        "7e351370b99eea0874474779e0146619c2343a36c7c29d03b34310833841a06f"
    )
    frame = parse_bmj_2009(RAW_FILE)
    counts = frame.pivot(
        index=["period_start", "period_end"],
        columns=["outcome", "figure_type"],
        values="count",
    )
    assert list(counts.index) == [
        (f"{year}-04-01", f"{year + 1}-03-31") for year in range(1989, 2008)
    ]
    assert counts["total", "reported"].sum() == 26488
    assert counts["live_birth", "reported"].sum() == 12563
    # The published total of 12,640 uses a different rounding from the annual rows.
    assert counts["live_birth", "estimated"].sum() == 12641
    last = counts.loc[("2007-04-01", "2008-03-31")]
    assert last["total", "reported"] == 1843
    assert last["live_birth", "reported"] == 730
    assert last["live_birth", "estimated"] == 743


def test_tracked_bmj_rows_match_raw_table():
    frame = read_table(DATA_DIR / REGISTER_FILE)
    stored = frame.loc[frame["release"] == "ndscr-bmj-2009"].reset_index(drop=True)
    assert stored.equals(parse_bmj_2009(RAW_FILE).astype("string"))
