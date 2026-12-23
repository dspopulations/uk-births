# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Refresh extracts of NCARDRS figures from publications kept locally."""

import re

from dse_research_utils.environment.setup import init_script

from dspopulations_uk_births.file_io import save_table, write_text_atomically
from dspopulations_uk_births.paths import DATA_DIR, RAW_DIR
from dspopulations_uk_births.sources import check_raw_file
from dspopulations_uk_births.sources.ncardrs import LOCAL_ONLY, parse_release


def main() -> None:
    init_script()
    # Read every file before writing, so a missing or replaced one changes nothing.
    frames = {year: parse_release(year, RAW_DIR / "ncardrs") for year in LOCAL_ONLY}
    # NHS Digital's 2020 release page, Key facts, infant mortality paragraph.
    path = check_raw_file(RAW_DIR / "ncardrs" / "2020.html", "ncardrs")
    page = path.read_text(encoding="utf-8")
    (births,) = re.findall(r"in the ([0-9,]+) live births in 2020", page)
    write_text_atomically(
        DATA_DIR / "extracted" / "ncardrs-2020-live-births.txt",
        births.replace(",", "") + "\n",
    )
    for year, frame in frames.items():
        save_table(frame, DATA_DIR / "extracted" / f"ncardrs-{year}.csv")


if __name__ == "__main__":
    main()
