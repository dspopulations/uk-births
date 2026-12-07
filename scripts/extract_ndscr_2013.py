# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Refresh the numerical extract from the local NDSCR 2013 PDF."""

import json

from dse_research_utils.environment.setup import init_script

from dspopulations_uk_births.file_io import write_text_atomically
from dspopulations_uk_births.paths import DATA_DIR, RAW_DIR
from dspopulations_uk_births.sources.ndscr_2013 import extract_figures


def main() -> None:
    init_script()
    figures = extract_figures(RAW_DIR / "ndscr" / "annrep2013_FINAL.pdf")
    path = DATA_DIR / "extracted" / "ndscr-2013.json"
    write_text_atomically(
        path, json.dumps(figures, ensure_ascii=False, indent=2) + "\n"
    )
    print(f"Wrote {path}")


if __name__ == "__main__":
    main()
