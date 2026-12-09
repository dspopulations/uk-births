# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Check the different case populations used in Figure 3."""

from dspopulations_uk_births.paths import REPO_ROOT


def test_figure_3_keeps_each_case_population(monkeypatch):
    monkeypatch.syspath_prepend(str(REPO_ROOT / "scripts"))
    from build_paper_figure_3 import OUTCOMES, figure_data

    early, england, england_all, scotland = figure_data()
    assert early.year.tolist() == list(range(1989, 2014))
    assert tuple(early[["prenatal", "total"]].sum()) == (21134, 37379)
    assert early.iloc[-1].termination_pct == 90
    assert england.year.tolist() == list(range(2014, 2023))
    assert england.definition.tolist() == [
        "ncardrs-cytogenetic-diagnosis",
        *(["ncardrs-full-2015-17"] * 3),
        *(["ncardrs-full"] * 2),
        *(["ncardrs-including-partial"] * 3),
    ]
    assert england.dated_by.tolist() == ["diagnosis", *(["delivery"] * 8)]
    assert england.loc[
        england.year.between(2015, 2017), ["total", "unknown"]
    ].sum().tolist() == [3420, 785]
    assert england.iloc[-1][OUTCOMES].tolist() == [114, 901, 9, 0]
    assert scotland.total.tolist() == [141, 68, 77, 150, 118]
    assert scotland.iloc[-1][OUTCOMES].tolist() == [33, 72, 13, 0]
    # All timings: national live birth counts as published, and prenatal cases included.
    assert england_all.year.tolist() == england.year.tolist()
    assert england_all.total.gt(england.total).all()
    assert england_all.live_birth.tolist() == [
        671,
        720,
        741,
        704,
        722,
        685,
        673,
        700,
        693,
    ]
    assert england_all.loc[england_all.year.eq(2018), OUTCOMES].values.tolist() == [
        [722, 799, 41, 8]
    ]
    assert england_all.iloc[-1][["total", *OUTCOMES]].tolist() == [
        1751,
        693,
        1014,
        44,
        0,
    ]
