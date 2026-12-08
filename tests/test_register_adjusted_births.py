# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Check published recording factors and imputation of early English outcomes."""

import pytest

from dspopulations_uk_births.paths import REPO_ROOT


def test_validation_rates_and_register_changes(monkeypatch):
    monkeypatch.syspath_prepend(str(REPO_ROOT / "scripts"))
    from estimate_register_adjusted_births import english_evidence, recording

    evidence = english_evidence()
    # Doidge table S3, penultimate column, before the allowance for unseen cases.
    assert evidence.loc[2011:2013, "linked_before_undetected"].tolist() == [
        819,
        866,
        810,
    ]
    for path in ("improving", "declining"):
        assert recording("ndscr", 2001, path, evidence, 70 / 93)[0] == pytest.approx(
            550 / 741
        )
        capture, confirmed = recording("sliccd", 2020, path, evidence, 70 / 93)
        assert 74 * confirmed / capture == pytest.approx(93)
    assert recording("cardriss", 2021, "improving", evidence, 70 / 93)[
        0
    ] == pytest.approx(0.85)
    assert recording("ncardrs", 2023, "declining", evidence, 70 / 93)[
        0
    ] == pytest.approx(0.85)


def test_impute_outcomes_within_diagnosis_stage(monkeypatch):
    monkeypatch.syspath_prepend(str(REPO_ROOT / "scripts"))
    from estimate_register_adjusted_births import unknown_live_births

    outcomes = unknown_live_births()
    assert outcomes.national_unknown.sum() == 815
    result = outcomes.loc[outcomes.year.eq(2015)].imputed_live.sum()
    assert result == pytest.approx(195 * 44 / 503 + 6 * 312 / 352)


def test_prevalence_uses_one_england_wales_total_and_pools_births(monkeypatch):
    import pandas as pd

    monkeypatch.syspath_prepend(str(REPO_ROOT / "scripts"))
    from estimate_register_adjusted_births import with_prevalence

    births = pd.DataFrame(
        [
            (1992, "England and Wales", 80),
            (1992, "Scotland", 15),
            (1992, "Northern Ireland", 5),
            (1993, "England and Wales", 280),
            (1993, "England", 230),
            (1993, "Wales", 20),
            (1993, "Scotland", 40),
            (1993, "Northern Ireland", 10),
        ],
        columns=["year", "nation", "live_births"],
    )
    estimates = pd.DataFrame(
        [(1992, 1993, 3), (1993, 1993, 1)],
        columns=["start_year", "end_year", "uk_estimated_actual"],
    )
    result = with_prevalence(estimates, births)
    assert result.uk_live_births.tolist() == [400, 300]
    assert result.uk_prevalence_per_10000.tolist() == pytest.approx([75, 10000 / 300])
    with pytest.raises(ValueError, match="Missing UK live birth denominator"):
        with_prevalence(
            estimates,
            births.loc[~((births.nation == "Scotland") & (births.year == 1992))],
        )


def test_annual_transfer_uses_english_linkage_once_and_adjusts_scotland(monkeypatch):
    import pandas as pd

    monkeypatch.syspath_prepend(str(REPO_ROOT / "scripts"))
    from estimate_register_adjusted_births import (
        english_evidence,
        make_paths,
        period_contributions,
    )

    # Use unequal national and register expectations for Scotland. England
    # contributes its published total directly and the missing nations share
    # the covered populations' joint ratio, weighted by their expectations.
    cells = pd.DataFrame(
        [
            ("England", "ndscr", "doidge-ndscr", 579, 702, 1000, 1000),
            ("Scotland", "sliccd", "sliccd-q90", 45, None, 120, 100),
            ("Wales", None, None, None, None, 60, None),
            ("Northern Ireland", None, None, None, None, 30, None),
        ],
        columns=[
            "nation",
            "source",
            "definition",
            "recorded_live_births",
            "published_estimate",
            "expected",
            "register_expected",
        ],
    ).assign(year=2000)
    known = cells.dropna(subset=["source"])
    paths = make_paths(
        known, english_evidence(), pd.DataFrame(columns=["year", "imputed_live"])
    )
    ref = paths.loc[paths.path.eq("reference")]
    parts = period_contributions(
        cells, pd.DataFrame({"start_year": [2000], "end_year": [2000]}), ref
    ).set_index("source")
    assert parts.at["ndscr", "covered_actual"] == 702
    assert parts.at["sliccd", "covered_actual"] == pytest.approx(45 / 0.9 * 120 / 100)
    assert parts.uk_contribution.sum() == pytest.approx((702 + 60) * (1120 + 90) / 1120)


def test_english_diagnosis_year_adjustment_uses_pooled_totals(monkeypatch):
    import pandas as pd

    monkeypatch.syspath_prepend(str(REPO_ROOT / "scripts"))
    from estimate_register_adjusted_births import (
        LONG_OVERLAP,
        english_diagnosis_adjustments,
        english_evidence,
    )

    comparisons = pd.read_csv(REPO_ROOT / "data/recorded-to-expected.csv")
    evidence = english_evidence()
    english, adjustments = english_diagnosis_adjustments(comparisons, evidence)
    assert english.dated_by == "diagnosis" and english.recorded_live_births == 671
    factors = adjustments.set_index("path")
    for path, numerator, denominator in [
        ("reference", 2519, 2155),
        (LONG_OVERLAP, 7298, 6419),
    ]:
        assert factors.at[path, "diagnosis_year_count"] == denominator
        assert factors.at[path, "birth_year_estimate"] == numerator
        assert factors.at[path, "england_2014"] == pytest.approx(
            671 * numerator / denominator
        )
    missing = comparisons.loc[
        ~(
            comparisons.release.eq("ncardrs-2015")
            & comparisons.period_start.eq("2010-01-01")
        )
    ]
    with pytest.raises(ValueError, match="diagnosis-year count"):
        english_diagnosis_adjustments(missing, evidence)


def test_fixed_recording_comparison_omits_all_of_2014(monkeypatch):
    import pandas as pd

    monkeypatch.syspath_prepend(str(REPO_ROOT / "scripts"))
    from estimate_register_adjusted_births import LONG_OVERLAP, make_paths

    covered = pd.DataFrame(
        [
            ("ncardrs", "ncardrs-cytogenetic-diagnosis", 2014, 671),
            ("sliccd", "sliccd-q90", 2014, 56),
            ("sliccd", "sliccd-q90", 2015, 60),
        ],
        columns=["source", "definition", "year", "recorded_live_births"],
    ).assign(published_estimate=None)
    adjustments = pd.DataFrame(
        {"path": ["reference", LONG_OVERLAP], "england_2014": [784.34, 762.9]}
    )
    paths = make_paths(
        covered,
        pd.DataFrame(),
        pd.DataFrame(columns=["year", "imputed_live"]),
        adjustments,
    )
    fixed = paths.loc[paths.path.eq("fixed90")]
    assert fixed.year.tolist() == [2015]
    assert fixed.register_estimated_actual.item() == pytest.approx(60 / 0.9)
    reference = paths.loc[paths.year.eq(2014) & paths.path.eq("reference")]
    assert set(reference.source) == {"ncardrs", "sliccd"}
    assert (
        paths.loc[paths.path.eq(LONG_OVERLAP), "register_estimated_actual"].item()
        == 762.9
    )
