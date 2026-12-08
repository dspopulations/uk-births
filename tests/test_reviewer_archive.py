# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Exercise the archive checks with independent render and analysis roots."""

import json

import pytest
from dse_research_utils.metadata.provenance import sha256_file

from dspopulations_uk_births.models.modern_runs import SCENARIOS, diagnostics_pass
from dspopulations_uk_births.paths import REPO_ROOT

STAMP = "20261208T101010123456Z"
CHECKS = dict(
    unassessable=[], n_divergences=0, max_rhat=1.001, min_ess=1000, min_bfmi=0.9
)


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("n_divergences", None),
        ("n_divergences", 1),
        ("max_rhat", float("nan")),
        ("min_ess", None),
        ("min_bfmi", 0.1),
        ("unassessable", ["slope"]),
    ],
)
def test_reject_incomplete_or_failed_sampler_checks(field, value):
    assert diagnostics_pass(CHECKS)
    assert diagnostics_pass(dict(CHECKS, unassessable=()))
    assert not diagnostics_pass(CHECKS | {field: value})


@pytest.fixture
def publication(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(REPO_ROOT / "scripts"))
    import package_reviewer_archive as archive
    from record_reviewer_render import record

    output = tmp_path / "analyses"
    render = tmp_path / "checkout/output"
    for subdir, names in archive.HISTORICAL.items():
        for name in names:
            save(output / "uk-reductions" / subdir / name, 1)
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
            identity | dict(outputs=outputs, capture_logit_sd=sd, diagnostics=CHECKS),
        )
        save(projection / "births.csv", 1)
        save(
            projection / "manifest.json",
            identity
            | dict(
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
    record(report)
    save(render / "paper/index.html", STAMP)
    # This fixture exercises the analysis/report boundary. The real six-format paper
    # requires Quarto and TeX and is verified when building the release archive.
    monkeypatch.setattr(archive, "verify_paper", lambda *_: None)
    return archive, output, render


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

            record(report)
    with pytest.raises(ValueError, match=message):
        archive.collect_files(output, render, STAMP)
