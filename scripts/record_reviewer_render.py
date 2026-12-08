# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Quarto post-render hook: record the files produced by each publication project."""

import json
from pathlib import Path

from dse_research_utils.environment.setup import init_script
from dse_research_utils.metadata.provenance import sha256_file

from dspopulations_uk_births.file_io import write_text_atomically
from dspopulations_uk_births.paths import REPO_ROOT

RECEIPT = "rendered-files.json"


def record(directory: Path) -> None:
    checksums = {
        p.relative_to(directory).as_posix(): sha256_file(p)
        for p in sorted(directory.rglob("*"))
        if p.is_file()
        and p.name != RECEIPT
        and not any(part.startswith(".") for part in p.relative_to(directory).parts)
    }
    if not checksums:
        raise ValueError(f"No rendered files in {directory}")
    write_text_atomically(directory / RECEIPT, json.dumps(checksums, indent=2) + "\n")


if __name__ == "__main__":
    init_script()
    record(REPO_ROOT / "output" / Path.cwd().name)
