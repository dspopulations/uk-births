# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Check the manuscript's coverage, period totals and input checksums."""

from hashlib import sha256
from pathlib import Path

import pandas as pd

from dspopulations_uk_births.models.ukb05 import annual_counts
from dspopulations_uk_births.paths import DATA_DIR, REPO_ROOT


def test_input_checksums_identify_the_selected_run(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(REPO_ROOT / "scripts"))
    import build_paper_results

    checkout = tmp_path / "checkout"
    checkout.mkdir()
    monkeypatch.chdir(checkout)
    monkeypatch.setattr(build_paper_results, "REPO_ROOT", checkout.resolve())
    inputs = [
        Path("data/births.csv"),
        Path("output/uk-reductions/uk-births.csv"),
        Path("another-run/uk-reductions/uk-births.csv"),
        tmp_path / "external-run/uk-reductions/uk-births.csv",
    ]
    for path in inputs:
        path.parent.mkdir(parents=True)
        path.write_bytes(path.as_posix().encode())

    hashes = build_paper_results.input_checksums(inputs)
    assert set(hashes) == {path.as_posix() for path in inputs}
    for name, digest in hashes.items():
        assert sha256((checkout / name).read_bytes()).hexdigest() == digest


def table_entries(filename, *, sensitivity=False):
    table = (REPO_ROOT / "docs/paper" / filename).read_text(encoding="utf-8")
    rows = [
        line.strip("|").split("|")
        for line in table.splitlines()
        if line.startswith("|")
    ]
    for row in rows[2:]:
        label, *cells = (cell.strip() for cell in row)
        if label.endswith(" (sensitivity)") != sensitivity:
            continue
        years = label.split(" (")[0].split("–")
        yield (int(years[0]), int(years[-1])), cells


def test_tables_against_national_totals_and_selected_registers(monkeypatch):
    monkeypatch.syspath_prepend(str(REPO_ROOT / "scripts"))
    from estimate_register_adjusted_births import english_evidence

    linkage = english_evidence().reset_index().assign(nation="England")
    births = pd.read_csv(DATA_DIR / "expected-live-births.csv")
    # Use the combined series only until separate resident birth totals are available.
    births = births.loc[
        ~(births.nation.eq("England and Wales") & births.year.ge(1993))
    ].copy()
    # The NDSCR supplied one count for England and Wales together.
    historical = births.year.lt(1998) & births.nation.isin(["England", "Wales"])
    births.loc[historical, "nation"] = "England and Wales"
    counts = pd.read_csv(DATA_DIR / "recorded-to-expected.csv")
    ndscr = counts.loc[
        counts.release.eq("ndscr-2013") & counts.period_type.eq("annual")
    ]
    selected = pd.concat(
        [
            ndscr.loc[ndscr.period_start.str[:4].astype(int).lt(1998)],
            annual_counts(counts),
        ],
        ignore_index=True,
    )
    selected["year"] = selected.period_start.str[:4].astype(int)
    selected = pd.concat(
        [selected, linkage.rename(columns={"ndscr_recorded": "recorded_live_births"})],
        ignore_index=True,
    )
    english_2014 = counts.loc[
        counts.release.eq("ncardrs-2015")
        & counts.dated_by.eq("diagnosis")
        & counts.period_start.eq("2014-01-01")
    ].assign(year=2014)
    selected = pd.concat([selected, english_2014], ignore_index=True)
    covered = births.merge(
        selected[["year", "nation"]], on=["year", "nation"], validate="many_to_one"
    )
    coverage_years = []
    for (start, end), cells in table_entries("_table-coverage.qmd"):
        coverage_years.extend(range(start, end + 1))
        direct = covered.loc[
            covered.year.between(start, end)
        ].expected_live_births.sum()
        total = births.loc[births.year.between(start, end)].expected_live_births.sum()
        assert cells[-1] == f"{100 * direct / total:.1f}%"
    assert coverage_years == list(range(1989, 2024))

    entries = dict(table_entries("_table-births.qmd"))
    for (start, end), cells in entries.items():
        recorded = selected.loc[
            selected.year.between(start, end)
        ].recorded_live_births.sum()
        population = births.loc[births.year.between(start, end)]
        if start == end == 2014:
            assert cells[0] == "671 E / 56 S"
        else:
            assert cells[0] == f"{recorded:,.0f}"
        assert cells[1] == f"{population.expected_live_births.sum():,.0f}"
        assert cells[4] == f"{population.live_births.sum():,}"
    assert entries[2014, 2014] == [
        "671 E / 56 S",
        "1,808",
        "909",
        "62",
        "776,161",
        "909",
        "11.71",
    ]
    alternate = dict(table_entries("_table-births.qmd", sensitivity=True))
    assert alternate == {
        (2014, 2014): ["671 E / 56 S", "1,808", "886", "60", "776,161", "886", "11.41"]
    }
    assert entries[2015, 2020][2:] == ["5,669", "173", "4,431,592", "945", "12.79"]
    assert entries[2021, 2023][2:] == ["2,609", "172", "2,024,556", "870", "12.89"]

    assert set(entries) == {(1989, 1994), (1995, 1997), (2015, 2020), (2021, 2023)} | {
        (y, y) for y in range(1989, 2024)
    }

    # Reconstruct the transfer from the published English estimates. The table
    # rounds the Scottish contribution and each missing nation's estimate.
    detailed = dict(table_entries("_table-nations.qmd"))
    assert set(detailed) == {(y, y) for y in range(1998, 2015)}
    assert detailed[2014, 2014] == ["784", "56", "63", "34", "28", "909"]
    assert dict(table_entries("_table-nations.qmd", sensitivity=True)) == {
        (2014, 2014): ["763", "56", "63", "33", "27", "886"]
    }
    for r in linkage.itertuples():
        year = r.year
        expected = (
            births.loc[births.year.eq(year)].set_index("nation").expected_live_births
        )
        cells = detailed[year, year]
        assert cells[0] == str(r.estimated_total)
        known = ["England"]
        total = r.estimated_total
        rounding = 0.0
        estimates = {
            "Scotland": cells[2],
            "Wales": cells[3],
            "Northern Ireland": cells[4],
        }
        if year >= 2000:
            scot = selected.loc[
                selected.nation.eq("Scotland") & selected.year.eq(year)
            ].iloc[0]
            assert cells[1] == f"{scot.recorded_live_births:,.0f}"
            known.append("Scotland")
            total += int(estimates.pop("Scotland"))
            rounding = 0.5
        else:
            assert cells[1] == "·"
        for nation, value in estimates.items():
            weight = expected[nation] / expected[known].sum()
            assert abs(int(value) - total * weight) <= 0.5 + rounding * weight
        weight = expected.sum() / expected[known].sum()
        uk = int(cells[-1].replace(",", ""))
        assert abs(uk - total * weight) <= 0.5 + rounding * weight
        assert cells[-1] == entries[year, year][2]


def test_historical_assumptions_and_birth_year_comparison():
    estimates = dict(table_entries("_table-births.qmd"))
    sensitivity = dict(table_entries("_table-historical-sensitivity.qmd"))
    comparison = dict(table_entries("_table-birth-year-check.qmd"))
    assert set(sensitivity) == {(y, y) for y in range(1989, 1998)}
    assert set(comparison) == {(y, y) for y in range(1998, 2014)}
    assert estimates[1989, 1994][5] == "920"
    assert estimates[1995, 1997][5] == "820"

    births = pd.read_csv(DATA_DIR / "expected-live-births.csv").pivot(
        index="year", columns="nation", values="expected_live_births"
    )
    counts = pd.read_csv(DATA_DIR / "recorded-to-expected.csv")
    historical = counts.loc[
        counts.release.eq("ndscr-2013") & counts.period_type.eq("annual")
    ]
    for r in historical.itertuples():
        year = int(r.period_start[:4])
        countries = births.loc[year].dropna()
        if year >= 1993:
            countries = countries.drop("England and Wales")
        ratio = r.recorded_live_births * 707 / (598 * r.expected_live_births)
        uk = countries.sum() * ratio
        if year >= 1998:
            row = comparison[year, year]
            assert row[0] == f"{uk:,.0f}"
            assert row[1] == estimates[year, year][2]
            assert (row[-1] == "·") == (year < 2000)
            continue
        row = sensitivity[year, year]
        assert row[2] == estimates[year, year][2] == f"{uk:,.0f}"
        scotland = countries["Scotland"] * ratio
        ni = countries["Northern Ireland"] * ratio
        assert row[:2] == [f"{scotland:.0f}", f"{ni:.0f}"]
        for column, contribution in zip(
            row[3:], (scotland, ni, scotland + ni), strict=True
        ):
            change = contribution * 0.25
            assert column == f"{uk - change:,.0f}–{uk + change:,.0f}"
    assert comparison[2001, 2001][2:] == ["-92", "-92", "+7"]


def test_northern_ireland_sensitivity_preserves_reference_and_uses_unrounded_counts():
    reference = dict(table_entries("_table-births.qmd"))
    alternatives = dict(table_entries("_table-northern-ireland.qmd"))
    # Pin the UK totals from the independent calculation using the full
    # five-year NI reference (138.5253) and maternal-age expectation (209.7829).
    expected = [
        (1014, 999),
        (997, 985),
        (996, 985),
        (894, 888),
        (838, 835),
        (858, 855),
        (780, 780),
        (816, 816),
        (897, 895),
    ]
    assert list(alternatives) == [(year, year) for year in range(1989, 1998)]
    for year, (relative, fixed) in enumerate(expected, start=1989):
        key = (year, year)
        assert alternatives[key] == [reference[key][2], f"{relative:,}", f"{fixed:,}"]


def test_scottish_checks_match_both_periods_across_the_change_of_source():
    reference = dict(table_entries("_table-births.qmd"))
    alternatives = dict(table_entries("_table-scotland.qmd"))
    # Independent estimates using the English/Welsh diagnosis series through
    # 1997, Doidge in 1998 and 1999, and adjusted Scottish cohorts from 2000.
    expected = [
        (993, 966, 993, 967),
        (976, 953, 977, 954),
        (976, 952, 976, 953),
        (876, 860, 876, 861),
        (821, 809, 821, 810),
        (841, 829, 842, 830),
        (764, 758, 765, 759),
        (800, 792, 800, 793),
        (880, 867, 880, 868),
        (828, 820, 824, 821),
        (824, 817, 821, 818),
    ]
    assert list(alternatives) == [(year, year) for year in range(1989, 2000)]
    for year, totals in enumerate(expected, start=1989):
        key = (year, year)
        assert alternatives[key] == [
            reference[key][2],
            *(f"{value:,}" for value in totals),
        ]


def test_joint_checks_replace_both_nations_before_rounding():
    reference = dict(table_entries("_table-births.qmd"))
    joint = dict(table_entries("_table-joint-nations.qmd"))
    assert list(joint) == [(year, year) for year in range(1989, 1998)]
    # 1989 distinguishes every column, including rounding after summing.
    assert joint[1989, 1989] == [
        "999",
        "1,007 / 1,008",
        "992 / 993",
        "981 / 982",
        "966 / 967",
    ]
    for key, (baseline, *scenarios) in joint.items():
        assert baseline == reference[key][2]
        assert len(scenarios) == 4
        for pair in scenarios:
            longer, shorter = (int(x.replace(",", "")) for x in pair.split(" / "))
            assert abs(shorter - longer) <= 1


def test_pooled_joint_changes_use_whole_periods_and_the_same_scenario():
    lines = (
        (REPO_ROOT / "docs/paper/_table-pooled-joint.qmd").read_text().splitlines()[2:]
    )
    rows = [[cell.strip() for cell in line.strip("|").split("|")] for line in lines]
    assert rows[0] == [
        "Reference",
        "Reference",
        "n/a",
        "920.2",
        "820.4",
        "-99.8",
        "11.85",
        "11.24",
        "-0.61",
    ]
    # Match all eight paired changes to a separate calculation on pooled counts.
    expected = {
        ("Relative", "Relative"): [(-101.1, -0.63), (-101.2, -0.63)],
        ("Relative", "Fixed"): [(-93.5, -0.53), (-93.5, -0.53)],
        ("Fixed", "Relative"): [(-90.8, -0.50), (-90.7, -0.50)],
        ("Fixed", "Fixed"): [(-83.1, -0.40), (-83.1, -0.40)],
    }
    scenarios = {
        (s, n, p): (float(change), float(rate))
        for s, n, p, _, _, change, _, _, rate in rows[1:]
    }
    assert len(rows) == 9 and len(scenarios) == 8
    for (scotland, ni), changes in expected.items():
        for period, change in zip(("2000–2013", "2000–2004"), changes, strict=True):
            assert scenarios[scotland, ni, period] == change
