# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Record Quarto inputs and the editions actually produced by this render."""

import json
import os
import re
import sys
from pathlib import Path

from dse_research_utils.environment.setup import init_script
from dse_research_utils.metadata.provenance import sha256_file

from dspopulations_uk_births.file_io import write_text_atomically
from dspopulations_uk_births.paths import REPO_ROOT

RECEIPT = "rendered-files.json"


def source_hashes(project: Path) -> dict[str, str]:
    root = project.parents[1]
    sources = set()
    for pattern in ("*.qmd", "*.bib", "*.png", "_quarto.yml", "_run-meta.html"):
        sources.update(project.glob(pattern))
    # Two book chapters also include manuscript tables and results.
    for page in project.glob("*.qmd"):
        for name in re.findall(
            r"\{\{<\s*include\s+([^\s>]+)\s*>\}\}", page.read_text(encoding="utf-8")
        ):
            sources.add((project / name).resolve())
    return {p.relative_to(root).as_posix(): sha256_file(p) for p in sorted(sources)}


def record(directory: Path, project: Path, produced: list[Path]) -> None:
    sources = source_hashes(project)
    checksums = {
        p.relative_to(directory).as_posix(): sha256_file(p)
        for p in sorted(directory.rglob("*"))
        if p.is_file()
        and p.name != RECEIPT
        and not any(part.startswith(".") for part in p.relative_to(directory).parts)
    }
    receipt = directory / RECEIPT
    previous = (
        json.loads(receipt.read_text(encoding="utf-8")) if receipt.exists() else {}
    )
    # A partial render can extend a previous one only for the same source revision.
    editions = {
        name: digest
        for name, digest in previous.get("editions", {}).items()
        if previous.get("sources") == sources and checksums.get(name) == digest
    }
    for path in produced:
        name = path.resolve().relative_to(directory.resolve()).as_posix()
        editions[name] = checksums[name]
    write_text_atomically(
        receipt,
        json.dumps(
            {"sources": sources, "files": checksums, "editions": editions}, indent=2
        )
        + "\n",
    )


def main():
    init_script()
    project = Path.cwd()
    before = project / ".quarto/reviewer-render-inputs.json"
    if "--before-render" in sys.argv:
        before.parent.mkdir(parents=True, exist_ok=True)
        write_text_atomically(before, json.dumps(source_hashes(project)))
        return
    listing = os.environ.get("QUARTO_USE_FILE_FOR_PROJECT_OUTPUT_FILES")
    outputs = (
        Path(listing).read_text(encoding="utf-8")
        if listing
        else os.environ["QUARTO_PROJECT_OUTPUT_FILES"]
    )
    if source_hashes(project) != json.loads(before.read_text(encoding="utf-8")):
        raise ValueError(f"Publication inputs changed during the render of {project}")
    record(
        REPO_ROOT / "output" / project.name,
        project,
        [project / name for name in outputs.splitlines() if name],
    )


if __name__ == "__main__":
    main()
