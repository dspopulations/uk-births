# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Refresh extracts of NCARDRS figures from publications kept locally."""

import re

from dse_research_utils.environment.setup import init_script

from dspopulations_uk_births.file_io import write_atomically, write_text_atomically
from dspopulations_uk_births.paths import DATA_DIR, RAW_DIR
from dspopulations_uk_births.sources.ncardrs import (
    FILES,
    LOCAL_ONLY,
    check_file,
    parse_release,
)


def main() -> None:
    init_script()
    for name in ["2020.html", *(FILES[year][0] for year in LOCAL_ONLY)]:
        check_file(RAW_DIR / "ncardrs" / name)
    # NHS Digital's 2020 release page, Key facts, infant mortality paragraph.
    page = (RAW_DIR / "ncardrs" / "2020.html").read_text(encoding="utf-8")
    (births,) = re.findall(r"in the ([0-9,]+) live births in 2020", page)
    write_text_atomically(
        DATA_DIR / "extracted" / "ncardrs-2020-live-births.txt",
        births.replace(",", "") + "\n",
    )
    for year in LOCAL_ONLY:
        frame = parse_release(year, RAW_DIR / "ncardrs")
        write_atomically(
            DATA_DIR / "extracted" / f"ncardrs-{year}.csv",
            lambda path, frame=frame: frame.to_csv(
                path, index=False, lineterminator="\n"
            ),
        )


if __name__ == "__main__":
    main()
