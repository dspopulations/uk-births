# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Check that register revisions describe the same national birth cohort."""

import numpy as np
import pandas as pd
import pytest

from dspopulations_uk_births.models.ukb05 import annual_counts
from dspopulations_uk_births.paths import DATA_DIR
from dspopulations_uk_births.revisions import original_counts


def test_comparable_vintages_keep_population_and_case_definition_fixed():
    latest = annual_counts(pd.read_csv(DATA_DIR / "recorded-to-expected.csv"))
    original, audit = original_counts(
        latest, pd.read_csv(DATA_DIR / "register-observations.csv")
    )
    pd.testing.assert_frame_equal(
        original[["nation", "year", "definition", "expected_live_births"]],
        latest[["nation", "year", "definition", "expected_live_births"]],
    )
    np.testing.assert_allclose(
        original.recorded_to_expected,
        original.recorded_live_births / original.expected_live_births,
        atol=5e-9,
    )
    matched = audit.loc[audit.status.eq("matched")]
    assert matched.groupby("nation").size().to_dict() == {"England": 2, "Scotland": 24}
    assert matched.groupby("nation").revision.sum().to_dict() == {
        "England": 20,
        "Scotland": 18,
    }
    assert audit.loc[audit.status.eq("different_population"), "year"].tolist() == [
        2019,
        2020,
        2021,
    ]
    assert audit.loc[audit.status.ne("matched"), "revision"].isna().all()
    assert (
        audit.loc[audit.nation.eq("Wales"), "status"]
        == "publication_history_unconfirmed"
    ).all()
    overlap = original.loc[
        original.nation.eq("Scotland") & original.year.eq(2021)
    ].iloc[0]
    assert (overlap.source, overlap.recorded_live_births) == ("cardriss", 51)
    early = original.loc[
        original.nation.eq("Scotland") & original.year.between(2000, 2018)
    ]
    assert len(early) == 19 and early.register_all_live_births.notna().all()
    assert early.loc[early.year.eq(2018), "register_all_live_births"].item() == 51315
    assert (matched.revision.eq(0)).sum() == 14


def test_revision_weights_require_support_across_draws(monkeypatch):
    monkeypatch.syspath_prepend(str(DATA_DIR.parent / "scripts"))
    from summarise_ratio_revisions import revision_weights

    weights, ess = revision_weights(np.zeros((2, 15)), "uniform")
    np.testing.assert_array_equal(weights, 1)
    assert ess == pytest.approx(30)
    for unsupported in (np.r_[0.0, np.full(29, -1000.0)], np.full(30, np.nan)):
        with pytest.raises(ValueError, match="Insufficient weight overlap"):
            revision_weights(unsupported, "revised counts")
