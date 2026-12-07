# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Refresh the Northern Ireland extract from the locally held journal articles."""

import json

from dse_research_utils.environment.setup import init_script

from dspopulations_uk_births.file_io import write_text_atomically
from dspopulations_uk_births.paths import DATA_DIR, RAW_DIR
from dspopulations_uk_births.sources.ni_studies import extract_local_files


def main() -> None:
    init_script()
    figures = extract_local_files(RAW_DIR / "ni-studies")
    write_text_atomically(
        DATA_DIR / "extracted" / "ni-studies.json",
        json.dumps(figures, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
    )


if __name__ == "__main__":
    main()
