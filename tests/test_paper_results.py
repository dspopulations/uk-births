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


def table_entries(manuscript, number):
    section = manuscript.split(f"<!-- table {number} -->")[1].split(
        f"<!-- end table {number} -->"
    )[0]
    rows = [
        line.strip("|").split("|")
        for line in section.splitlines()
        if line.startswith("|")
    ]
    for row in rows[2:]:
        label, *cells = (cell.strip() for cell in row)
        years = label.removesuffix(" (pooled)").split("–")
        yield (int(years[0]), int(years[-1])), cells


def test_tables_against_national_totals_and_selected_registers():
    manuscript = (REPO_ROOT / "docs/paper/results.md").read_text(encoding="utf-8")
    births = pd.read_csv(DATA_DIR / "expected-live-births.csv")
    # Use the combined series only until separate resident birth totals are available.
    births = births.loc[
        ~(births.nation.eq("England and Wales") & births.year.ge(1993))
    ].copy()
    # The NDSCR supplied one count for England and Wales together.
    historical = births.year.le(2013) & births.nation.isin(["England", "Wales"])
    births.loc[historical, "nation"] = "England and Wales"
    counts = pd.read_csv(DATA_DIR / "recorded-to-expected.csv")
    ndscr = counts.loc[
        counts.release.eq("ndscr-2013") & counts.period_type.eq("annual")
    ]
    selected = pd.concat([ndscr, annual_counts(counts)], ignore_index=True)
    selected["year"] = selected.period_start.str[:4].astype(int)
    covered = births.merge(
        selected[["year", "nation"]], on=["year", "nation"], validate="many_to_one"
    )
    coverage_years = []
    for (start, end), cells in table_entries(manuscript, 1):
        coverage_years.extend(range(start, end + 1))
        direct = covered.loc[
            covered.year.between(start, end)
        ].expected_live_births.sum()
        total = births.loc[births.year.between(start, end)].expected_live_births.sum()
        assert cells[-1] == f"{100 * direct / total:.1f}%"
    assert coverage_years == list(range(1989, 2024))

    entries = dict(table_entries(manuscript, 2))
    for (start, end), cells in entries.items():
        recorded = selected.loc[
            selected.year.between(start, end)
        ].recorded_live_births.sum()
        population = births.loc[births.year.between(start, end)]
        assert cells[0] == f"{recorded:,.0f}"
        assert cells[1] == f"{population.expected_live_births.sum():,.0f}"
        assert cells[4] == f"{population.live_births.sum():,}"
    # In 2014 only the Scottish count can be dated to a birth cohort.
    recorded, _, estimated, missing, _, per_year, rate = entries[2014, 2014]
    assert recorded == "56"
    assert [estimated, missing, per_year, rate] == ["·"] * 4
    assert entries[2015, 2020][2:] == ["5,669", "173", "4,431,592", "945", "12.79"]
    assert entries[2021, 2023][2:] == ["2,609", "172", "2,024,556", "870", "12.89"]
