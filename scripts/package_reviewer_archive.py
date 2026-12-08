# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Package the committed research files and a named set of checked runs for local review."""

import argparse
import hashlib
import json
import posixpath
import re
import subprocess
from html.parser import HTMLParser
from io import BytesIO
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree
from zipfile import ZIP_DEFLATED, ZipFile

from dse_research_utils.environment.setup import init_script
from dse_research_utils.metadata.provenance import sha256_file
from pypdf import PdfReader
from record_reviewer_render import RECEIPT, source_hashes

from dspopulations_uk_births.file_io import write_atomically
from dspopulations_uk_births.models.modern_runs import SCENARIOS, diagnostics_pass
from dspopulations_uk_births.paths import REPO_ROOT, resolve_output_root

REPORT_CHAPTERS = ("index", "sources", "historical", "models", "projections")
HISTORICAL = {
    "": (
        "manifest.json",
        "paper-results-inputs.json",
        "paper-figure-2-inputs.json",
        "annual-coverage.csv",
        "eurocat-running-averages.csv",
        "historical-birth-year-check.csv",
        "historical-nation-sensitivity.csv",
        "joint-nation-scenarios.csv",
        "northern-ireland-scenarios.csv",
        "pooled-joint-comparison.csv",
        "population-inputs.csv",
        "scottish-comparisons.csv",
        "scottish-scenarios.csv",
        "uk-reduction-periods.csv",
        "uk-reduction-scenarios.csv",
    ),
    "register-completeness": (
        "manifest.json",
        "english-2014-adjustments.csv",
        "english-linkage.csv",
        "english-unknown-outcomes.csv",
        "period-contributions.csv",
        "population-inputs.csv",
        "recording-paths.csv",
        "uk-births.csv",
        "uk-births.png",
        "uk-prevalence.png",
    ),
    "maternal-ages-2015": (
        "manifest.json",
        "national-expectations.csv",
        "uk-annual-expectations.csv",
        "uk-births.csv",
        "births-at-2015-ages.png",
    ),
    "period-contrasts": ("manifest.json", "contrasts.csv", "recording-ranges.csv"),
}


def require(path):
    if not path.is_file() or path.stat().st_size == 0:
        raise ValueError(f"Missing or empty reviewer file: {path}")
    return path


def read_manifest(path):
    return json.loads(require(path).read_text(encoding="utf-8"))


def verify_digest(path, expected):
    if sha256_file(require(path)) != expected:
        raise ValueError(f"Checksum mismatch: {path}")


def verify_render(directory, project, editions, assets=()):
    receipt = read_manifest(directory / RECEIPT)
    sources = source_hashes(project)
    if not sources or receipt.get("sources") != sources:
        raise ValueError(
            f"Render sources have changed for {project}. Render the project again."
        )
    files = receipt["files"]
    for name in editions:
        if name not in files or receipt["editions"].get(name) != files[name]:
            raise ValueError(
                f"Edition was not rendered from the current sources: {directory / name}"
            )
    for name in assets:
        if name not in files:
            raise ValueError(f"Missing rendered file: {directory / name}")
    for p in directory.rglob("*"):
        if (
            p.is_file()
            and p.name != RECEIPT
            and not any(part.startswith(".") for part in p.relative_to(directory).parts)
        ):
            verify_digest(p, files.get(p.relative_to(directory).as_posix()))
    for name in files:
        require(directory / name)
    return files


class ReportAssets(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = []

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        keys = ["src", "poster"]
        if tag in {"link", "image", "use"}:
            keys.extend(["href", "xlink:href"])
        if tag == "object":
            keys.append("data")
        self.urls.extend(attributes[key] for key in keys if attributes.get(key))
        # In a srcset a data URL can contain commas. A descriptor ends at the
        # next comma; a candidate without a descriptor ends in a trailing comma.
        candidates = attributes.get("srcset") or attributes.get("imagesrcset") or ""
        while candidates := candidates.lstrip(" ,\t\n\r\f"):
            parts = candidates.split(maxsplit=1)
            url = parts[0]
            self.urls.append(url.rstrip(","))
            candidates = parts[1] if len(parts) == 2 else ""
            if not url.endswith(","):
                candidates = candidates.partition(",")[2]


def verify_local_asset(directory, page, url, files):
    parsed = urlsplit(url)
    if parsed.scheme or parsed.netloc or not parsed.path:
        return
    asset = (page.parent / unquote(parsed.path)).resolve()
    if (
        not asset.is_relative_to(directory.resolve())
        or asset.relative_to(directory.resolve()).as_posix() not in files
    ):
        raise ValueError(f"Missing referenced asset {url} in {page}")


def verify_report_assets(directory, chapters, files):
    for name in chapters:
        page = directory / name
        parser = ReportAssets()
        parser.feed(page.read_text(encoding="utf-8"))
        for url in parser.urls:
            verify_local_asset(directory, page, url, files)
    for name in files:
        if name.endswith(".css"):
            css = directory / name
            for url in re.findall(
                r"""url\(\s*['"]?([^)'"]+?)['"]?\s*\)""",
                css.read_text(encoding="utf-8"),
                flags=re.IGNORECASE,
            ):
                verify_local_asset(directory, css, url, files)


def verify_paper(directory, project, stamp):
    names = [
        f"{doc}.{ext}"
        for doc in ("index", "supplement")
        for ext in ("html", "docx", "pdf")
    ]
    verify_render(directory, project, names)
    for name in names:
        p = directory / name
        if p.suffix == ".html":
            content = p.read_text(encoding="utf-8")
        elif p.suffix == ".pdf":
            content = "\n".join(page.extract_text() for page in PdfReader(p).pages)
        else:
            with ZipFile(p) as word:
                xml = ElementTree.fromstring(word.read("word/document.xml"))
                content = "".join(xml.itertext())
        if stamp not in content:
            raise ValueError(f"{p} does not contain selected run {stamp}")


def collect_files(output: Path, render_root: Path, stamp: str):
    if not re.fullmatch(r"\d{8}T\d{12}Z", stamp):
        raise ValueError("Expected a model run timestamp")
    historical = output / "uk-reductions"
    for subdir, names in HISTORICAL.items():
        for name in names:
            require(historical / subdir / name)
    directories = [(historical, "uk-reductions")]
    projections = output / "projections" / stamp
    report_inputs = {}
    for model, scenario, sd in SCENARIOS:
        fit = output / model / stamp / scenario
        projection = projections / scenario
        fit_manifest = read_manifest(fit / "manifest.json")
        proj_manifest = read_manifest(projection / "manifest.json")
        for data, directory in [(fit_manifest, fit), (proj_manifest, projection)]:
            if (data.get("model"), data.get("scenario"), data.get("run")) != (
                model,
                scenario,
                stamp,
            ):
                raise ValueError(f"Wrong model, scenario or run in {directory}")
        if fit_manifest.get("capture_logit_sd") != sd or not diagnostics_pass(
            fit_manifest.get("diagnostics", {})
        ):
            raise ValueError(f"Invalid fit settings or sampler diagnostics: {fit}")
        for name in ("observations.csv", "annual.csv", "posterior.nc"):
            verify_digest(fit / name, fit_manifest.get("outputs", {}).get(name))
        verify_digest(fit / "manifest.json", proj_manifest.get("fit_manifest_sha256"))
        verify_digest(projection / "births.csv", proj_manifest.get("births_sha256"))
        for path in [
            fit / "annual.csv",
            fit / "posterior.nc",
            fit / "manifest.json",
            projection / "births.csv",
            projection / "manifest.json",
        ]:
            report_inputs[path.relative_to(output).as_posix()] = sha256_file(path)
        directories.extend(
            (p, p.relative_to(output).as_posix()) for p in (fit, projection)
        )
    provenance = projections / "report-inputs.json"
    if read_manifest(provenance) != {"run": stamp, "sha256": report_inputs}:
        raise ValueError(
            f"Report inputs do not match selected fits and projections: {provenance}"
        )
    report = render_root / "report"
    chapters = [f"{name}.html" for name in REPORT_CHAPTERS]
    docs = render_root.parent / "docs"
    report_files = verify_render(
        report, docs / "report", chapters, ["search.json", "projection.png"]
    )
    verify_report_assets(report, chapters, report_files)
    marker = (
        f'<meta name="uk-births-analysis" content="{stamp} {sha256_file(provenance)}"'
    )
    for name in chapters:
        if marker not in (report / name).read_text(encoding="utf-8"):
            raise ValueError(f"{report / name} does not match selected report inputs")
    paper = render_root / "paper"
    verify_paper(paper, docs / "paper", stamp)
    directories.extend([(paper, "paper"), (report, "report")])
    files = {f"output/projections/{stamp}/report-inputs.json": provenance}
    for directory, prefix in directories:
        for path in directory.rglob("*"):
            rel = path.relative_to(directory)
            if path.is_file() and not any(part.startswith(".") for part in rel.parts):
                files[f"output/{prefix}/{rel.as_posix()}"] = path
    # Package the exact document inputs even if a fresh fit regenerated them after HEAD.
    for directory in (report, paper):
        for name in read_manifest(directory / RECEIPT)["sources"]:
            files[name] = render_root.parent / name
    return files


def archive_input_name(label, manifest):
    """Map a recorded checkout or output path to its portable archive member."""
    path = PurePosixPath(posixpath.normpath(label.replace("\\", "/")))
    if manifest.endswith("/paper-figure-2-inputs.json"):
        if path.is_absolute() or ".." in path.parts:
            raise ValueError(f"Expected an input relative to {manifest}: {label}")
        return (PurePosixPath(manifest).parent / path).as_posix()
    for i in range(len(path.parts) - 1, -1, -1):
        part = path.parts[i]
        suffix = "/".join(path.parts[i:])
        if part in {"uk-reductions", "UKB01", "UKB03", "projections"}:
            return "output/" + suffix
        if part in {"data", "src", "scripts", "uv.lock"}:
            return suffix
    raise ValueError(f"Unrecognised input in {manifest}: {label}")


def verify_archive_inputs(archive, digests, stamp):
    historical = "output/uk-reductions"
    model_inputs = {
        f"{historical}/register-completeness/{name}"
        for name in ("population-inputs.csv", "recording-paths.csv", "manifest.json")
    }
    paper_inputs = {
        f"{historical}/register-completeness/{name}"
        for name in (
            "population-inputs.csv",
            "uk-births.csv",
            "period-contributions.csv",
            "english-linkage.csv",
        )
    }
    manifests = {
        f"{historical}/{name}": set()
        for name in (
            "manifest.json",
            "register-completeness/manifest.json",
            "maternal-ages-2015/manifest.json",
            "period-contrasts/manifest.json",
            "paper-figure-2-inputs.json",
        )
    }
    manifests[f"{historical}/paper-results-inputs.json"] = paper_inputs
    for model, scenario, _ in SCENARIOS:
        fit = f"output/{model}/{stamp}/{scenario}"
        manifests[f"{fit}/manifest.json"] = model_inputs
        manifests[f"output/projections/{stamp}/{scenario}/manifest.json"] = {
            f"{fit}/{name}"
            for name in ("manifest.json", "observations.csv", "posterior.nc")
        }
    for manifest, required in manifests.items():
        data = json.loads(archive.read(manifest))
        inputs = data.get("sha256", data)
        seen = set()
        for label, expected in inputs.items():
            name = archive_input_name(label, manifest)
            # This source is retrieved separately under the instructions in START-HERE.
            if (
                name == "data/raw/ncchd/maternity-and-birth-statistics-2020.ods"
                and name not in digests
            ):
                continue
            if name not in digests or digests[name] != expected:
                raise ValueError(f"Input checksum mismatch for {name} in {manifest}")
            seen.add(name)
        if not seen or not required.issubset(seen):
            raise ValueError(f"Incomplete input hashes in {manifest}")
    for project in ("paper", "report"):
        base = f"output/{project}/"
        receipt = json.loads(archive.read(base + RECEIPT))
        for name, expected in receipt["sources"].items():
            if digests.get(name) != expected:
                raise ValueError(
                    f"Archived publication source differs from render: {name}"
                )
        for name, expected in receipt["files"].items():
            if digests.get(base + name) != expected:
                raise ValueError(f"Archived file differs from render: {base + name}")


def main():
    init_script()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stamp", help="Identifier shared by the selected model runs")
    stamp = parser.parse_args().stamp
    output = resolve_output_root()
    files = collect_files(output, REPO_ROOT / "output", stamp)
    commit = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=REPO_ROOT, text=True
    ).strip()
    # The BMJ XML has a non-commercial licence. Give the original link for separate retrieval.
    excluded = "data/raw/ndscr/PMC2767483.xml"
    intro = f"""> [!NOTE]
> AI-assisted reviewer instructions by Codex (GPT-6).

# UK live births reviewer materials

Open `output/paper/index.pdf` for the manuscript, `output/paper/supplement.pdf` for the supplement and `output/report/index.html` for the technical report. Unpack the archive before opening local links. The source snapshot is {commit}, with the publication sources used for these renders. The selected model and projection run is {stamp}.

Read `docs/paper/README.md` for reproduction and `docs/paper/reporting.md` for the reporting checklist. The rendered exhibits and saved model draws are included. Use `SHA256SUMS` to check the contents. Source records describe dates, definitions, licences and downloads. Code and documentation have separate licences.

To regenerate the register input tables, download the BMJ XML separately from the Europe PMC link in `data/sources/ndscr.md` and check its checksum. The Welsh workbook for the historical analysis must also be fetched separately as explained in the paper instructions. The ONS age extract is included. The instructions in `data/sources/ons-npp.md` explain how to verify it against the large original CSV. Any original absolute paths in analytical manifests identify files at analysis time. Locate the matching repository-relative suffix and verify its checksum.

The archive is prepared for review. Journal choice, authorship, external review and a public archive identifier remain with the research team.
"""

    def build(dest):
        digests = {}
        with ZipFile(dest, "w", compression=ZIP_DEFLATED, compresslevel=6) as archive:
            source_zip = subprocess.check_output(
                ["git", "archive", "--format=zip", commit], cwd=REPO_ROOT
            )
            with ZipFile(BytesIO(source_zip)) as snapshot:
                for entry in snapshot.infolist():
                    if (
                        entry.is_dir()
                        or entry.filename == excluded
                        or entry.filename in files
                    ):
                        continue
                    payload = snapshot.read(entry)
                    archive.writestr(entry.filename, payload)
                    digests[entry.filename] = hashlib.sha256(payload).hexdigest()
            for name, path in sorted(files.items()):
                payload = path.read_bytes()
                archive.writestr(name, payload)
                digests[name] = hashlib.sha256(payload).hexdigest()
            archive.writestr("START-HERE.md", intro)
            digests["START-HERE.md"] = hashlib.sha256(intro.encode()).hexdigest()
            verify_archive_inputs(archive, digests, stamp)
            sums = [f"{digest}  {name}" for name, digest in digests.items()]
            archive.writestr("SHA256SUMS", "\n".join(sums) + "\n")

    archive = output / f"uk-births-review-{stamp}.zip"
    write_atomically(archive, build)
    print(archive)


if __name__ == "__main__":
    main()
