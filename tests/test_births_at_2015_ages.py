# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Check fixed ages use each population's age change and preserve the base year."""

import pandas as pd
import pytest

from dspopulations_uk_births.paths import REPO_ROOT


def test_scale_covered_and_missing_nations_separately(monkeypatch):
    monkeypatch.syspath_prepend(str(REPO_ROOT / "scripts"))
    from estimate_births_at_2015_ages import fixed_components

    national = pd.DataFrame(
        {
            "year": 2023,
            "nation": ["England", "Scotland", "Northern Ireland"],
            "expected": [100, 50, 30],
            "fixed_expected": [90, 60, 15],
            "older_expected": [60, 20, 15],
            "fixed_older_expected": [40, 30, 10],
        }
    )
    populations = national[["year", "nation", "expected"]].assign(
        source=["ncardrs", "cardriss", None]
    )
    components = pd.DataFrame(
        {
            "start_year": 2023,
            "end_year": 2023,
            "source": ["ncardrs", "cardriss"],
            "covered_actual": [40, 30],
            "uk_contribution": [48, 36],
        }
    )
    equal = fixed_components(national, populations, components, 1)
    assert equal.covered_actual.sum() == pytest.approx(40 * 0.9 + 30 * 1.2)
    assert equal.uk_contribution.sum() == pytest.approx(72 + (70 / 150) * 15)
    age_dependent = fixed_components(national, populations, components, 0.75)
    assert age_dependent.covered_actual.iloc[0] == pytest.approx(
        40 * (90 - 0.25 * 40) / (100 - 0.25 * 60)
    )
