# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Scenario specifications and acceptance criteria for the modern register fits."""

import math

OMIT_OVERLAP = "omit-scottish-overlap"
SCENARIOS = (
    ("UKB01", "fixed", 0.0),
    ("UKB03", "reference", 0.65),
    ("UKB03", "wide", 1.2),
    ("UKB03", OMIT_OVERLAP, 0.65),
)


def diagnostics_pass(checks: dict) -> bool:
    for name in ("max_rhat", "min_ess", "min_bfmi"):
        value = checks.get(name)
        if not isinstance(value, (float, int)) or not math.isfinite(value):
            return False
    return (
        checks.get("unassessable") in ([], ())
        and checks.get("n_divergences") == 0
        and checks["max_rhat"] <= 1.01
        and checks["min_ess"] >= 400
        and checks["min_bfmi"] >= 0.3
    )
