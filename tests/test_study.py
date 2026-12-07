# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Check the study baseline against pooled periods and release dates."""

from dspopulations_uk_births.study import read_study_observations


def test_baseline_uses_start_of_period_and_keeps_each_release(tmp_path):
    path = tmp_path / "register-observations.csv"
    path.write_text(
        "period_start,period_end,published,count\n"
        "1987-11,1989-11,1991,81\n"
        "1989-01,1989-12,1990,12\n"
        "1989-01,1989-12,1993,13\n"
        "1989-04-01,1990-03-31,2009,752\n",
        encoding="utf-8",
    )
    assert read_study_observations(path)["count"].tolist() == ["12", "13", "752"]
