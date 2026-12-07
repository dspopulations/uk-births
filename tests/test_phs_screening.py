# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Check the Scottish screening evidence table against the May 2026 revision."""

from hashlib import sha256

import pytest
from python_calamine import CalamineWorkbook

from dspopulations_uk_births.paths import DATA_DIR, RAW_DIR, REPO_ROOT

RELEASE = RAW_DIR / "phs-screening/2026-05-12"
RECORD = DATA_DIR / "sources/phs-screening.md"
NOTE = REPO_ROOT / "notes/202612071350-screening-diagnoses-and-outcomes.md"

# Source sheet, Excel row and the corresponding measure in the paper.
ROWS = {
    "t1_coveragefirstline.xlsx": [
        ("1.1", 7, "All singleton bookings"),
        ("1.1", 13, "Likely to be eligible for first-line screening"),
        ("1.1", 16, "Any first-line result"),
    ],
    "t3_coveragesecondline.xlsx": [
        ("3.1", 13, "Any higher-chance first-line result"),
        ("3.1", 14, "With a second-line NIPT result"),
    ],
    "t5_ipds.xlsx": [
        ("5.1", 10, "Eligible for invasive testing on their final screening result"),
        ("5.1", 13, "Of those eligible, had an invasive test"),
        ("5.1", 36, "Had an invasive test for any reason"),
    ],
    "t7_babieswith_ds_es_ps.xlsx": [
        ("7.4", 11, "Higher-chance final T21 screen and confirmed T21 at any time"),
        ("7.5", 11, "All confirmed T21, including outside screening"),
        ("7.5", 12, "Live births among all confirmed T21"),
        ("7.5", 13, "Pregnancy losses among all confirmed T21"),
        ("7.5", 14, "Terminations among all confirmed T21"),
    ],
}


@pytest.mark.parametrize("filename", ROWS)
def test_release_checksum(filename):
    digest = sha256((RELEASE / filename).read_bytes()).hexdigest()
    (entry,) = (
        line for line in RECORD.read_text().splitlines() if f"[{filename}]" in line
    )
    assert f"`{digest}`" in entry


def test_scottish_table_and_rates():
    note = NOTE.read_text()
    section = note.split("## Scotland before and after the change in offer\n", 1)[
        1
    ].split("\n## ", 1)[0]
    table = [
        [cell.strip() for cell in line.strip("|").split("|")]
        for line in section.splitlines()
        if line.startswith("|")
    ]
    assert table[0][1:] == [
        "2019/20",
        "1 Apr to 27 Sep 2020",
        "28 Sep 2020 to 31 Mar 2021",
        "2021/22",
        "2022/23",
    ]
    published = []
    for filename, measures in ROWS.items():
        with CalamineWorkbook.from_path(RELEASE / filename) as workbook:
            for sheet, row, measure in measures:
                cells = workbook.get_sheet_by_name(sheet).to_python(
                    skip_empty_area=False
                )
                assert cells[5][1:6] == [
                    "2019/20",
                    "2020/21a[1]",
                    "2020/21b[1]",
                    "2021/22",
                    "2022/23",
                ]
                values = [
                    "Outside programme" if v == "[z1]" else f"{v:,.0f}"
                    for v in cells[row - 1][1:6]
                ]
                published.append([measure, *values])
    assert table[2:] == published

    # The invasive-testing comparison uses all bookings in sheet 5.1.
    with CalamineWorkbook.from_path(RELEASE / "t5_ipds.xlsx") as workbook:
        cells = workbook.get_sheet_by_name("5.1").to_python(skip_empty_area=False)
    pairs = []
    for col in (1, 5):
        tested, booked = cells[12][col], cells[6][col]
        assert isinstance(tested, (float, int)) and isinstance(booked, (float, int))
        pairs.append((tested, booked))
    fractions = " and ".join(f"{n:,.0f}/{d:,.0f}" for n, d in pairs)
    rates = " and ".join(f"{10000 * n / d:.1f}" for n, d in pairs)
    (comparison,) = (
        line
        for line in note.splitlines()
        if line.startswith("| Scotland, new screening pathway")
    )
    assert fractions in comparison
    assert f"({rates} per 10,000 bookings)" in comparison

    # Check the two quoted coverage percentages at the end of the most recent cohort.
    latest = {label: int(values[-1].replace(",", "")) for label, *values in published}
    for numerator, denominator in [
        ("Any first-line result", "Likely to be eligible for first-line screening"),
        ("With a second-line NIPT result", "Any higher-chance first-line result"),
    ]:
        assert f"({100 * latest[numerator] / latest[denominator]:.1f}%)" in section
