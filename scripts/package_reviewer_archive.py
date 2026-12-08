# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Package the committed research files and a named set of checked runs for local review."""

import argparse
import hashlib
import subprocess
from io import BytesIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from dse_research_utils.environment.setup import init_script

from dspopulations_uk_births.file_io import write_atomically
from dspopulations_uk_births.paths import REPO_ROOT, resolve_output_root


def main():
    init_script()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stamp", help="Identifier shared by the selected model runs")
    stamp = parser.parse_args().stamp
    if len(Path(stamp).parts) != 1 or not stamp[:8].isdigit():
        raise ValueError("Expected a model run timestamp")
    output = resolve_output_root()
    directories = [
        output / "paper",
        output / "report",
        output / "uk-reductions",
        output / "projections" / stamp,
        output / "UKB01" / stamp / "fixed",
        output / "UKB03" / stamp / "reference",
        output / "UKB03" / stamp / "wide",
    ]
    for directory in directories:
        if not directory.is_dir():
            raise FileNotFoundError(directory)
    commit = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=REPO_ROOT, text=True
    ).strip()
    # The BMJ XML has a non-commercial licence. Give the original link for separate retrieval.
    excluded = "data/raw/ndscr/PMC2767483.xml"
    files = {}
    for directory in directories:
        for p in directory.rglob("*"):
            if p.is_file() and not any(
                part.startswith(".") for part in p.relative_to(directory).parts
            ):
                files["output/" + p.relative_to(output).as_posix()] = p
    intro = f"""> [!NOTE]
> AI-assisted reviewer instructions by Codex (GPT-6).

# UK live births reviewer materials

Open `output/paper/index.pdf` for the manuscript, `output/paper/supplement.pdf` for the supplement and `output/report/index.html` for the technical report. Unpack the archive before opening local links. The source snapshot is {commit}. The selected model and projection run is {stamp}.

Read `docs/paper/README.md` for reproduction and `docs/paper/reporting.md` for the reporting checklist. The rendered exhibits and saved model draws are included. Use `SHA256SUMS` to check the contents. Source records describe dates, definitions, licences and downloads. Code and documentation have separate licences.

To regenerate the register input tables, download the BMJ XML separately from the Europe PMC link in `data/sources/ndscr.md` and check its checksum. The Welsh workbook for the historical analysis must also be fetched separately as explained in the paper instructions. The ONS age extract is included. The instructions in `data/sources/ons-npp.md` explain how to verify it against the large original CSV. Any original absolute paths in analytical manifests identify files at analysis time. Locate the matching repository-relative suffix and verify its checksum.

The archive is prepared for review. Journal choice, authorship, external review and a public archive identifier remain with the research team.
"""

    def build(dest):
        sums = []
        with ZipFile(dest, "w", compression=ZIP_DEFLATED, compresslevel=6) as archive:
            source_zip = subprocess.check_output(
                ["git", "archive", "--format=zip", commit], cwd=REPO_ROOT
            )
            with ZipFile(BytesIO(source_zip)) as snapshot:
                for entry in snapshot.infolist():
                    if entry.is_dir() or entry.filename == excluded:
                        continue
                    payload = snapshot.read(entry)
                    archive.writestr(entry.filename, payload)
                    sums.append(
                        f"{hashlib.sha256(payload).hexdigest()}  {entry.filename}"
                    )
            for name, path in sorted(files.items()):
                payload = path.read_bytes()
                archive.writestr(name, payload)
                sums.append(f"{hashlib.sha256(payload).hexdigest()}  {name}")
            archive.writestr("START-HERE.md", intro)
            sums.append(f"{hashlib.sha256(intro.encode()).hexdigest()}  START-HERE.md")
            archive.writestr("SHA256SUMS", "\n".join(sums) + "\n")

    archive = output / f"uk-births-review-{stamp[:8]}.zip"
    write_atomically(archive, build)
    print(archive)


if __name__ == "__main__":
    main()
