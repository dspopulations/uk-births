# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Check the helpers that every source parser uses."""

import pytest

from dspopulations_uk_births.sources import (
    cardriss,
    excel_column_name,
    ncardrs,
    ndscr_2013,
    whole_number,
)


@pytest.mark.parametrize(("value", "expected"), [(10, 10), (10.0, 10), ("898", 898)])
def test_whole_numbers(value, expected):
    result = whole_number(value, "a table")
    assert result == expected and isinstance(result, int)


@pytest.mark.parametrize("value", [10.7, -1, "", "10.7", "-", "1,234", None])
def test_other_cells_are_refused_with_their_location(value):
    with pytest.raises(ValueError, match="Expected a whole number in Table 1!B3"):
        whole_number(value, "Table 1!B3")


@pytest.mark.parametrize(
    ("number", "name"), [(1, "A"), (26, "Z"), (27, "AA"), (45, "AS"), (703, "AAA")]
)
def test_excel_column_names(number, name):
    assert excel_column_name(number) == name


def test_ncardrs_refuses_a_fractional_count():
    with pytest.raises(ValueError, match="NCARDRS"):
        ncardrs._main_phe_rows(
            2018, [700.7, 5, 2, 900, 1607.7], "24.5 (23.3-25.7)", (6e5, 6.1e5), None, ""
        )


def test_ndscr_refuses_a_second_decimal_place():
    assert ndscr_2013._per_10000("2.7") == 27
    with pytest.raises(ValueError, match="one decimal place"):
        ndscr_2013._per_10000("1.08")


def test_scottish_parser_checks_each_file_before_reading(tmp_path):
    folder = tmp_path / "raw" / "sliccd"
    folder.mkdir(parents=True)
    (folder / "2019-11-26.xlsx").write_bytes(b"not the published workbook")
    with pytest.raises(ValueError, match="sliccd source record"):
        cardriss.register_observations(tmp_path)
