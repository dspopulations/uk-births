# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Check the tidy tables in data/ against the schema.

Exits with status 1 if a table is missing or has a problem.
"""

from __future__ import annotations

import argparse
from collections.abc import Sequence
from pathlib import Path

from dse_research_utils.environment.setup import init_script

from dspopulations_uk_births.paths import DATA_DIR
from dspopulations_uk_births.schema import (
    BIRTHS_FILE,
    REGISTER_FILE,
    validate_data_dir,
)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=DATA_DIR,
        help="Directory holding the tidy tables (default: data/).",
    )
    args = parser.parse_args(argv)
    init_script()

    results = validate_data_dir(args.data_dir)
    missing = [name for name in (REGISTER_FILE, BIRTHS_FILE) if name not in results]
    for name in missing:
        print(f"{name}: missing from {args.data_dir}")

    failed = bool(missing)
    for name, problems in results.items():
        if problems:
            failed = True
            print(f"{name}: {len(problems)} problem(s)")
            for problem in problems:
                print(f"  - {problem}")
        else:
            print(f"{name}: no problems")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
