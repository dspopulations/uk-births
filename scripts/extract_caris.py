# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Refresh the CARIS extract from the locally held Welsh publications."""

from dse_research_utils.environment.setup import init_script

from dspopulations_uk_births.file_io import save_json
from dspopulations_uk_births.paths import DATA_DIR, RAW_DIR
from dspopulations_uk_births.sources.caris import extract_local_files


def main() -> None:
    init_script()
    figures = extract_local_files(RAW_DIR / "caris")
    save_json(figures, DATA_DIR / "extracted" / "caris.json", sort_keys=True)


if __name__ == "__main__":
    main()
