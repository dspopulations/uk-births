# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Check that the Welsh release periods, outcomes and versions survive the build."""

import hashlib
from pathlib import Path

import pandas as pd
import pytest

from dspopulations_uk_births.paths import DATA_DIR
from dspopulations_uk_births.schema import check_register_observations
from dspopulations_uk_births.sources import caris


def test_annual_and_pooled_counts_keep_their_periods():
    rows = caris.register_observations(DATA_DIR)
    assert not check_register_observations(rows)
    assert set(rows.nation) == {"Wales"}
    assert set(rows.outcome) == {"live_birth"}
    annual = rows[rows.period_start.str[:4] == rows.period_end.str[:4]]
    assert annual.period_start.str[:4].tolist() == [
        str(year) for year in range(2015, 2021)
    ]
    assert annual["count"].tolist() == ["43", "46", "27", "33", "39", "32"]

    assert annual.denominator.astype(int).tolist() == [
        33119,
        33004,
        32236,
        31329,
        29728,
        28781,
    ]
    assert annual.denominator_type.eq("live_births").all()

    historical = rows[rows.release == "caris-2018-meeting"]
    assert list(zip(historical.period_end, historical["count"], strict=True)) == [
        ("2012-12-31", "524"),
        ("2016-12-31", "692"),
    ]
    review = rows.loc[rows.release == "caris-2012"].iloc[0]
    assert review["count"] == "480"
    assert "481" in review.note


@pytest.mark.parametrize(
    ("end", "count"), [("2021-12-31", "849"), ("2024-12-31", "945")]
)
def test_reissued_workbooks_keep_both_copies(end: str, count: str):
    rows = caris.register_observations(DATA_DIR)
    copies = rows[(rows.period_start == "1998-01-01") & (rows.period_end == end)]
    assert copies["count"].tolist() == [count, count]
    assert copies.vintage.tolist() == ["first_published", "restated"]
    assert copies.release.nunique() == 2


def test_caris_rows_rebuild_offline_and_match_the_register():
    rows = caris.register_observations(DATA_DIR)
    table = pd.read_csv(DATA_DIR / "register-observations.csv", dtype="string")
    pd.testing.assert_frame_equal(
        rows, table[table.source == "caris"].reset_index(drop=True)
    )


def test_source_record_matches_checksums():
    source = (DATA_DIR / "sources" / "caris.md").read_text(encoding="utf-8")
    for name, expected in caris.SHA256.items():
        assert any(name in line and expected in line for line in source.splitlines())
        path = DATA_DIR / "raw" / "caris" / name
        if path.exists():
            assert hashlib.sha256(path.read_bytes()).hexdigest() == expected


def test_rejects_a_replaced_workbook(tmp_path: Path):
    (tmp_path / "tables-2024.xlsx").write_bytes(b"changed")
    with pytest.raises(ValueError, match="checksum"):
        caris._workbook_figure(tmp_path, 2025)
