# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Exercise the archive checks with independent render and analysis roots."""

import hashlib
import json
import sys
from io import BytesIO
from zipfile import ZipFile

import package_reviewer_archive as archive
import pytest
from dse_research_utils.metadata.provenance import sha256_file
from package_reviewer_archive import archive_input_name
from record_reviewer_render import record

from dspopulations_uk_births.models.modern_runs import SCENARIOS

STAMP = "20261208T101010123456Z"
CHECKS = dict(
    unassessable=[], n_divergences=0, max_rhat=1.001, min_ess=1000, min_bfmi=0.9
)


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")


@pytest.fixture
def publication(tmp_path, monkeypatch):
    output = tmp_path / "analyses"
    render = tmp_path / "checkout/output"
    for subdir, names in archive.HISTORICAL.items():
        for name in names:
            save(output / "uk-reductions" / subdir / name, 1)
    historical = output / "uk-reductions"
    reg = historical / "register-completeness"

    def hashes(paths):
        return {str(path): sha256_file(path) for path in paths}

    for path in historical.rglob("manifest.json"):
        save(path, hashes([historical / "population-inputs.csv"]))
    save(
        historical / "paper-results-inputs.json",
        hashes(
            [
                reg / n
                for n in (
                    "population-inputs.csv",
                    "uk-births.csv",
                    "period-contributions.csv",
                    "english-linkage.csv",
                )
            ]
        ),
    )
    for name in ("paper-figure-2-inputs.json", "paper-figure-3-inputs.json"):
        save(historical / name, hashes([historical / "period-contrasts/contrasts.csv"]))
    fit_inputs = hashes(
        [
            reg / n
            for n in ("population-inputs.csv", "recording-paths.csv", "manifest.json")
        ]
    )
    projections = output / "projections" / STAMP
    inputs = {}
    for model, scenario, sd in SCENARIOS:
        fit = output / model / STAMP / scenario
        projection = projections / scenario
        identity = dict(model=model, scenario=scenario, run=STAMP)
        outputs = {}
        for name in ("annual.csv", "observations.csv", "posterior.nc"):
            save(fit / name, 1)
            outputs[name] = sha256_file(fit / name)
        save(
            fit / "manifest.json",
            identity
            | dict(
                sha256=fit_inputs,
                outputs=outputs,
                capture_logit_sd=sd,
                diagnostics=CHECKS,
            ),
        )
        save(projection / "births.csv", 1)
        save(
            projection / "manifest.json",
            identity
            | dict(
                sha256=hashes(
                    [
                        fit / n
                        for n in ("manifest.json", "observations.csv", "posterior.nc")
                    ]
                ),
                fit_manifest_sha256=sha256_file(fit / "manifest.json"),
                births_sha256=sha256_file(projection / "births.csv"),
            ),
        )
        for path in [
            fit / "annual.csv",
            fit / "posterior.nc",
            fit / "manifest.json",
            projection / "births.csv",
            projection / "manifest.json",
        ]:
            inputs[path.relative_to(output).as_posix()] = sha256_file(path)
    provenance = projections / "report-inputs.json"
    save(provenance, dict(run=STAMP, sha256=inputs))
    report = render / "report"
    for name in (
        "search.json",
        "projection.png",
        "site_libs/test.css",
        "site_libs/test.js",
    ):
        save(report / name, 1)
    for name in archive.REPORT_CHAPTERS:
        (report / f"{name}.html").write_text(
            f'<meta name="uk-births-analysis" content="{STAMP} {sha256_file(provenance)}">'
        )
    docs = render.parent / "docs"
    save(docs / "report/_run-meta.html", STAMP)
    save(docs / "paper/_analysis-run.qmd", STAMP)
    record(report, docs / "report", list(report.glob("*.html")))
    editions = [
        f"{name}.{ext}"
        for name in ("index", "supplement")
        for ext in ("pdf", "docx", "html")
    ]
    for name in editions:
        save(render / "paper" / name, STAMP)
    record(render / "paper", docs / "paper", [render / "paper" / n for n in editions])
    # This fixture exercises the analysis/report boundary. The real six-format paper
    # requires Quarto and TeX and is verified when building the release archive.
    monkeypatch.setattr(
        archive,
        "verify_paper",
        lambda out, project, stamp: archive.verify_render(out, project, editions),
    )
    return archive, output, render


@pytest.mark.parametrize(
    "prefix", ["../separate-analysis/", "/previous/location/", "D:\\archive\\"]
)
def test_relocated_manifest_inputs(prefix):
    suffix = "uk-reductions/register-completeness/recording-paths.csv"
    assert archive_input_name(prefix + suffix, "manifest.json") == "output/" + suffix


def test_package_paths_under_separate_output_roots(publication):
    archive, output, render = publication
    files = archive.collect_files(output, render, STAMP)
    assert files["output/report/index.html"] == render / "report/index.html"
    assert files["output/paper/index.html"] == render / "paper/index.html"
    assert files[
        f"output/UKB03/{STAMP}/omit-scottish-overlap/annual.csv"
    ].is_relative_to(output)


@pytest.mark.parametrize(
    ("fault", "message"),
    [
        ("missing posterior", "Missing or empty"),
        ("failed fit", "sampler diagnostics"),
        ("missing projection", "Missing or empty"),
        ("changed chapter", "Checksum mismatch"),
        ("wrong render", "does not match selected report inputs"),
        ("missing asset", "Missing or empty"),
    ],
)
def test_reject_incomplete_or_mismatched_archive(publication, fault, message):
    archive, output, render = publication
    fit = output / "UKB03" / STAMP / "omit-scottish-overlap"
    report = render / "report"
    if fault == "missing posterior":
        (fit / "posterior.nc").unlink()
    elif fault == "failed fit":
        manifest = json.loads((fit / "manifest.json").read_text())
        manifest["diagnostics"]["n_divergences"] = None
        save(fit / "manifest.json", manifest)
    elif fault == "missing projection":
        (output / "projections" / STAMP / "reference/births.csv").unlink()
    elif fault == "missing asset":
        (report / "site_libs/test.css").unlink()
    else:
        (report / "models.html").write_text("different run")
        if fault == "wrong render":
            from record_reviewer_render import record

            record(report, render.parent / "docs/report", [report / "models.html"])
    with pytest.raises(ValueError, match=message):
        archive.collect_files(output, render, STAMP)


def test_partial_render_cannot_certify_other_editions(publication):
    archive, output, render = publication

    project = render.parent / "docs/paper"
    paper = render / "paper"
    save(project / "index.qmd", "Editorial change under the same run identifier")
    with pytest.raises(ValueError, match="Render sources have changed"):
        archive.collect_files(output, render, STAMP)
    record(paper, project, list(paper.glob("*.html")))
    with pytest.raises(ValueError, match="Edition was not rendered"):
        archive.collect_files(output, render, STAMP)
    record(paper, project, [*paper.glob("*.pdf"), *paper.glob("*.docx")])
    assert "output/paper/index.pdf" in archive.collect_files(output, render, STAMP)


@pytest.mark.parametrize(
    "missing", ["bootstrap.css", "nav.js", "chart.png", "large.png", "icons.woff"]
)
def test_report_must_include_referenced_assets_even_with_new_receipt(
    publication, missing
):
    archive, output, render = publication

    report = render / "report"
    chapter = report / "models.html"
    chapter.write_text(
        chapter.read_text()
        + '<link rel="stylesheet" href="site_libs/bootstrap.css?version=3"><script src="site_libs/nav.js"></script><img src="site_libs/chart.png" srcset="data:image/png;base64,abc 1x, site_libs/large.png 2x">'
    )
    for name in ("bootstrap.css", "nav.js", "chart.png", "large.png", "icons.woff"):
        save(report / "site_libs" / name, 1)
    (report / "site_libs/bootstrap.css").write_text("@font-face{src:url('icons.woff')}")
    (report / "site_libs" / missing).unlink()
    record(report, render.parent / "docs/report", [chapter])
    with pytest.raises(ValueError, match="Missing referenced asset"):
        archive.collect_files(output, render, STAMP)


@pytest.fixture
def build_archive(publication, monkeypatch):
    archive, output, render = publication
    snapshot = BytesIO()
    with ZipFile(snapshot, "w") as z:
        for name in ("docs/paper/_analysis-run.qmd", "docs/report/_run-meta.html"):
            z.writestr(name, "previous run at HEAD")
        for name in [*archive.EXCLUDED, "data/sources/ndscr.md"]:
            z.writestr(name, "source")
    monkeypatch.setattr(
        archive.subprocess,
        "check_output",
        lambda args, **kwargs: "commit" if "rev-parse" in args else snapshot.getvalue(),
    )
    monkeypatch.setattr(archive, "REPO_ROOT", render.parent)
    monkeypatch.setenv("DSPOP_UK_BIRTHS_OUTPUT_ROOT", str(output))
    monkeypatch.setattr(sys, "argv", ["package_reviewer_archive.py", STAMP])
    return archive.main, output


def test_zip_contains_sources_used_for_render(build_archive):
    build, output = build_archive
    build()
    with ZipFile(output / f"uk-births-review-{STAMP}.zip") as z:
        for name in ("docs/paper/_analysis-run.qmd", "docs/report/_run-meta.html"):
            assert json.loads(z.read(name)) == STAMP
            assert z.namelist().count(name) == 1
        assert "data/sources/ndscr.md" in z.namelist()
        assert not archive.EXCLUDED & set(z.namelist())
        listed = set()
        for line in z.read("SHA256SUMS").decode().splitlines():
            digest, name = line.split("  ", 1)
            assert hashlib.sha256(z.read(name)).hexdigest() == digest
            listed.add(name)
        assert listed == set(z.namelist()) - {"SHA256SUMS"}


def test_excluded_files_exist():
    for name in archive.EXCLUDED:
        assert (archive.REPO_ROOT / name).is_file()


def test_every_historical_output_is_listed(publication):
    archive, output, render = publication
    stray = output / "uk-reductions/register-completeness/working-notes.txt"
    save(stray, "not for reviewers")
    with pytest.raises(ValueError, match="Unlisted files.*working-notes.txt"):
        archive.collect_files(output, render, STAMP)
    stray.unlink()
    (output / "uk-reductions/complete-capture-national-births.csv").unlink()
    with pytest.raises(ValueError, match="Missing or empty.*complete-capture"):
        archive.collect_files(output, render, STAMP)


@pytest.mark.parametrize(
    "name", ["UKB03/{}/reference/annual.csv", "projections/{}/reference/births.csv"]
)
def test_reject_a_file_changed_after_it_was_checked(build_archive, monkeypatch, name):
    build, output = build_archive
    collect = archive.collect_files

    def collect_then_change(*args):
        files = collect(*args)
        save(output / name.format(STAMP), "changed")
        return files

    monkeypatch.setattr(archive, "collect_files", collect_then_change)
    with pytest.raises(ValueError, match="differs from the report's input"):
        build()
    assert not list(output.glob("*.zip"))


def test_reject_a_file_changed_while_the_archive_is_written(build_archive, monkeypatch):
    build, output = build_archive
    verify = archive.verify_archive_inputs

    def verify_then_change(*args):
        verify(*args)
        save(output / "uk-reductions/annual-coverage.csv", "changed")

    monkeypatch.setattr(archive, "verify_archive_inputs", verify_then_change)
    with pytest.raises(ValueError, match="annual-coverage.csv changed while"):
        build()
    assert not list(output.glob("*.zip"))


def test_reject_a_link_to_a_file_on_this_computer(tmp_path):
    page = tmp_path / "index.html"
    archive.verify_local_asset(tmp_path, page, "https://example.org/a.css", {})
    with pytest.raises(ValueError, match="Link to a file on this computer"):
        archive.verify_local_asset(tmp_path, page, "file:///home/a.css", {})
    page.write_text('<p><a href="other.html">Next</a></p>')
    archive.verify_report_assets(tmp_path, ["index.html"], {})
    page.write_text('<p><a href="FILE:///home/draft.html">Draft</a></p>')
    with pytest.raises(ValueError, match="Link to a file on this computer"):
        archive.verify_report_assets(tmp_path, ["index.html"], {})


@pytest.mark.parametrize("folder", ["UKB03/{}/reference", "projections/{}/reference"])
def test_every_file_beside_a_selected_fit_is_listed(publication, folder):
    archive, output, render = publication
    save(output / folder.format(STAMP) / "private-notes.txt", "not for reviewers")
    with pytest.raises(ValueError, match="Unlisted files.*private-notes.txt"):
        archive.collect_files(output, render, STAMP)


@pytest.mark.parametrize("name", ["recording-paths.csv", "uk-births.csv"])
def test_zip_rejects_historical_input_that_differs_from_manifest(build_archive, name):
    build, output = build_archive
    build()
    release = output / f"uk-births-review-{STAMP}.zip"
    original = release.read_bytes()
    save(output / "uk-reductions/register-completeness" / name, "changed")
    with pytest.raises(ValueError, match=f"Input checksum mismatch.*{name}"):
        build()
    assert release.read_bytes() == original
