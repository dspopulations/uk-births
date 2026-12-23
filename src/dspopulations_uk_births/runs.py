# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Create run folders, record what a run used and check it before reuse.

Nothing here imports PyMC, so a script that only reads fits starts quickly.
"""

import json
import math
import platform
import re
import sys
from collections.abc import Iterable, Mapping
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from dse_research_utils.metadata.provenance import (
    git_snapshot,
    package_versions,
    sha256_file,
)

from dspopulations_uk_births import PACKAGE_LIST
from dspopulations_uk_births.paths import REPO_ROOT, resolve_output_root

MAX_RHAT = 1.01
MIN_ESS = 400
MIN_BFMI = 0.3


def run_stamp() -> str:
    """Return the UTC time to the microsecond, in a form that sorts by date."""
    return datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")


def require_run_stamp(text: str) -> str:
    """Return the text if it has the form of a run stamp. It becomes part of a path."""
    if not re.fullmatch(r"\d{8}T\d{12}Z", text):
        raise ValueError(f"Expected a run stamp such as {run_stamp()}, not {text!r}")
    return text


def create_run(name: str) -> Path:
    """Create, print and return ``<output root>/<name>/<run stamp>``."""
    run = resolve_output_root() / name / run_stamp()
    run.mkdir(parents=True)
    print(run, flush=True)
    return run


def read_json(path: Path | str) -> Any:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def file_label(path: Path | str, base: Path = REPO_ROOT) -> str:
    """Name a file by its path below ``base``, or in full when it is elsewhere."""
    resolved = Path(path).resolve()
    if resolved.is_relative_to(base.resolve()):
        resolved = resolved.relative_to(base.resolve())
    return resolved.as_posix()


def file_hashes(paths: Iterable[Path | str], base: Path = REPO_ROOT) -> dict[str, str]:
    """Map each file's label to its SHA-256 checksum."""
    return {file_label(path, base): sha256_file(path) for path in paths}


def verify_hashes(hashes: Mapping[str, str], base: Path = REPO_ROOT) -> None:
    """Raise ``ValueError`` if a file from ``file_hashes`` is missing or has changed."""
    for name, checksum in hashes.items():
        path = base / name
        if not path.is_file():
            raise ValueError(f"Recorded input is missing: {path}")
        if sha256_file(path) != checksum:
            raise ValueError(f"Input has changed since it was recorded: {path}")


def project_code() -> list[Path]:
    """List the repository's modules and scripts that this process has loaded.

    A list typed by hand misses a module when an import changes. Call this at the
    end of a script, after every import has run.
    """
    roots = (REPO_ROOT / "src", REPO_ROOT / "scripts")
    loaded = {
        Path(file).resolve()
        for module in tuple(sys.modules.values())
        if (file := getattr(module, "__file__", None))
    }
    return sorted(
        path for path in loaded if any(path.is_relative_to(root) for root in roots)
    )


def environment_record() -> dict[str, Any]:
    """Return the commit and the versions of Python and the main packages."""
    return {
        "git": asdict(git_snapshot(REPO_ROOT)),
        "python": platform.python_version(),
        "packages": package_versions(PACKAGE_LIST),
    }


def diagnostics_pass(checks: Mapping[str, Any]) -> bool:
    """Apply the study's one rule for accepting a fit's sampler diagnostics.

    A value that is missing, not finite or of the wrong type fails.
    """
    for name in ("max_rhat", "min_ess", "min_bfmi"):
        value = checks.get(name)
        if (
            not isinstance(value, (float, int))
            or isinstance(value, bool)
            or not math.isfinite(value)
            or value <= 0
        ):
            return False
    divergences = checks.get("n_divergences")
    return (
        checks.get("unassessable") in ([], ())
        and type(divergences) is int
        and divergences == 0
        and checks["max_rhat"] <= MAX_RHAT
        and checks["min_ess"] >= MIN_ESS
        and checks["min_bfmi"] >= MIN_BFMI
    )
