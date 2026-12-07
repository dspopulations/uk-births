# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Check that population transfers and UK percentages use the right denominators."""

import pandas as pd
import pytest

from dspopulations_uk_births.paths import REPO_ROOT


def test_uk_rate_weights_expected_births_and_allows_for_missed_cases(monkeypatch):
    monkeypatch.syspath_prepend(str(REPO_ROOT / "scripts"))
    from estimate_uk_reductions import TRANSFER, estimates

    population = pd.DataFrame(
        {
            "nation": ["England", "Scotland", "Northern Ireland"],
            "expected": [80, 10, 10],
            "register_expected": [80, 8, None],
            "recorded_live_births": [32, 6, None],
            "curve": "central",
        }
    )
    result = estimates(population)
    corrected = result.loc[result.assumed_completeness.eq(0.8)].set_index(
        "missing_population_assumption"
    )
    # Covered actuals are 32 / 0.8 and (6 / 0.8) * (10 / 8).
    covered = 40 + 7.5 * 10 / 8
    assert corrected.loc[TRANSFER, "uk_estimated_actual"] == pytest.approx(
        covered * 100 / 90
    )
    assert corrected.loc[
        "no reduction in missing populations", "uk_reduction_percent"
    ] == pytest.approx(100 - (covered + 10))
    assert corrected.loc[TRANSFER, "covered_recorded"] == 38
