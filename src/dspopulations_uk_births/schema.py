# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""The tidy tables that every source parser writes, and the checks on them.

Two tables in ``data/`` hold the study's data:

- ``register-observations.csv``: counts and rates of births with Down syndrome
  as each source published them, one row per release, nation, area, period,
  outcome and case definition.
- ``births-by-mother-age.csv``: all births by nation, year and mother's age,
  the denominators for expected births.

Each row names the release it came from. A restated figure is a new row with
its own release and vintage, so every published version stays in the data.

The checks return a list of problems rather than raising, so that one run
reports everything wrong with a table.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

NATIONS: tuple[str, ...] = (
    "England",
    "Wales",
    "Scotland",
    "Northern Ireland",
    "England and Wales",
    "United Kingdom",
)
"""Areas a row can cover as a whole. A region within one goes in ``area``."""

OUTCOMES: tuple[str, ...] = ("live_birth", "fetal_death", "termination", "total")
"""Pregnancy outcomes. ``total`` counts all outcomes together."""

VINTAGES: tuple[str, ...] = ("first_published", "restated")
"""Whether a release first published a figure or revised an earlier one."""

DENOMINATORS: tuple[str, ...] = ("live_births", "total_births")
"""Births a rate is expressed over. Total births include stillbirths."""

REGISTER_FILE = "register-observations.csv"
BIRTHS_FILE = "births-by-mother-age.csv"


@dataclass(frozen=True)
class Column:
    """A column of a tidy table."""

    name: str
    description: str
    required: bool = True
    """Whether every row needs a value."""


REGISTER_COLUMNS: tuple[Column, ...] = (
    Column(
        "source", "Source identifier with a record in data/sources/, such as ncardrs."
    ),
    Column(
        "release", "The publication the figure was read from, such as ncardrs-2023."
    ),
    Column("published", "Publication date of the release, as YYYY-MM-DD."),
    Column(
        "vintage", "first_published, or restated for a revision of an earlier year."
    ),
    Column("nation", "The nation covered."),
    Column(
        "area", "A region within the nation, or empty for all of it.", required=False
    ),
    Column("year_start", "First birth year covered."),
    Column("year_end", "Last birth year covered. Equal to year_start for one year."),
    Column("outcome", "live_birth, fetal_death, termination or total."),
    Column(
        "definition",
        "The case definition, described in the source record, such as ncardrs-2020.",
    ),
    Column("count", "Babies or pregnancies with Down syndrome.", required=False),
    Column("denominator_type", "live_births or total_births.", required=False),
    Column("denominator", "Births in the denominator.", required=False),
    Column("rate_per_10000", "Published rate per 10,000 births.", required=False),
    Column("ci_low", "Lower bound of the published 95% interval.", required=False),
    Column("ci_high", "Upper bound of the published 95% interval.", required=False),
    Column("location", "Where the figure appears, such as a table, page or sentence."),
    Column("note", "Anything needed to interpret the row.", required=False),
)

BIRTHS_COLUMNS: tuple[Column, ...] = (
    Column("source", "Source identifier with a record in data/sources/, such as ons."),
    Column("release", "The publication the figures were read from."),
    Column("published", "Publication date of the release, as YYYY-MM-DD."),
    Column("nation", "The nation covered."),
    Column("year", "Birth year."),
    Column(
        "mother_age_low",
        "Lowest age in the band, or empty for an open band such as under 20.",
        required=False,
    ),
    Column(
        "mother_age_high",
        "Highest age in the band, or empty for an open band such as 45 and over.",
        required=False,
    ),
    Column("births", "Live births."),
    Column("location", "Where the figures appear, such as a table or sheet."),
)

_REGISTER_KEY = (
    "source",
    "release",
    "nation",
    "area",
    "year_start",
    "year_end",
    "outcome",
    "definition",
    "denominator_type",
)
_BIRTHS_KEY = (
    "source",
    "release",
    "nation",
    "year",
    "mother_age_low",
    "mother_age_high",
)
_BIRTHS_TABLE = ("source", "release", "nation", "year")
"""Columns that pick out one set of maternal-age bands, which must not overlap."""


def _lines(mask: pd.Series, limit: int = 5) -> str:
    """Name the CSV lines where ``mask`` holds, counting the header as line 1."""
    lines = [str(i + 2) for i in mask.to_numpy().nonzero()[0]]
    shown = ", ".join(lines[:limit])
    return shown + (f" and {len(lines) - limit} more" if len(lines) > limit else "")


def _missing(values: pd.Series) -> pd.Series:
    """True where a value is absent or blank, as a plain boolean Series."""
    blank = values.astype("string").str.strip().eq("").fillna(False)
    return (values.isna() | blank).astype(bool)


def _numeric(
    frame: pd.DataFrame, column: str, problems: list[str], *, whole: bool = False
) -> pd.Series:
    """Return ``column`` as floats, noting values that are not numbers."""
    present = ~_missing(frame[column])
    values = pd.to_numeric(frame[column].where(present), errors="coerce").astype(float)
    bad = present & values.isna()
    if bad.any():
        problems.append(f"{column}: not a number on lines {_lines(bad)}")
    if whole:
        fractional = values.notna() & (values % 1 != 0)
        if fractional.any():
            problems.append(
                f"{column}: not a whole number on lines {_lines(fractional)}"
            )
    return values


def _check_columns(frame: pd.DataFrame, columns: Sequence[Column]) -> list[str]:
    names = [c.name for c in columns]
    absent = [n for n in names if n not in frame.columns]
    extra = [n for n in frame.columns if n not in names]
    problems = []
    if absent:
        problems.append("missing columns: " + ", ".join(absent))
    if extra:
        problems.append("unexpected columns: " + ", ".join(map(str, extra)))
    if problems:
        return problems
    for column in columns:
        if column.required:
            blank = _missing(frame[column.name])
            if blank.any():
                problems.append(f"{column.name}: empty on lines {_lines(blank)}")
    return problems


def _check_allowed(
    frame: pd.DataFrame, column: str, allowed: Sequence[str], problems: list[str]
) -> None:
    present = ~_missing(frame[column])
    bad = present & ~frame[column].astype("string").isin(allowed)
    if bad.any():
        problems.append(
            f"{column}: not one of {', '.join(allowed)} on lines {_lines(bad)}"
        )


def _check_dates(frame: pd.DataFrame, column: str, problems: list[str]) -> None:
    present = ~_missing(frame[column])
    parsed = pd.to_datetime(
        frame[column].where(present), format="%Y-%m-%d", errors="coerce"
    )
    bad = present & parsed.isna()
    if bad.any():
        problems.append(f"{column}: not a YYYY-MM-DD date on lines {_lines(bad)}")


def _check_unique(frame: pd.DataFrame, key: Sequence[str], problems: list[str]) -> None:
    repeated = (
        frame.astype("string").fillna("").duplicated(subset=list(key), keep=False)
    )
    if repeated.any():
        problems.append(
            f"rows repeat the key ({', '.join(key)}) on lines {_lines(repeated)}"
        )


def _check_one_date_per_release(frame: pd.DataFrame, problems: list[str]) -> None:
    dates = frame.astype("string").groupby(["source", "release"])["published"].nunique()
    for source, release in dates[dates > 1].index:
        problems.append(f"release {source}/{release} has more than one published date")


def _rate_tolerance(rates: pd.Series) -> pd.Series:
    """Half a unit in the last digit of each rate, as published.

    A rate published as 12 allows a gap of 0.5, as 11.5 a gap of 0.05 and as
    11.54 a gap of 0.005.
    """
    text = rates.astype("string").str.strip()
    decimals = text.str.extract(r"\.(\d+)$", expand=False).str.len()
    return 0.5 * 10.0 ** -decimals.astype(float).fillna(0.0)


def _overlapping_bands(
    frame: pd.DataFrame, low: pd.Series, high: pd.Series
) -> pd.Series:
    """True for each maternal-age band that shares an age with another band
    of the same source, release, nation and year.

    An empty bound is open, so under 18 and under 20 overlap. Rows with no
    usable bound are left out, because other checks report them.
    """
    unreadable = (~_missing(frame["mother_age_low"]) & low.isna()) | (
        ~_missing(frame["mother_age_high"]) & high.isna()
    )
    usable = ((low.notna() | high.notna()) & ~unreadable).to_numpy(copy=True)
    start = low.fillna(-np.inf).to_numpy()
    stop = high.fillna(np.inf).to_numpy()
    tables = frame[list(_BIRTHS_TABLE)].astype("string").fillna("")
    codes = tables.groupby(list(_BIRTHS_TABLE), sort=False).ngroup().to_numpy()
    overlapping = np.zeros(len(frame), dtype=bool)
    for code in np.unique(codes):
        rows = np.flatnonzero((codes == code) & usable)
        shared = (start[rows, None] <= stop[None, rows]) & (
            start[None, rows] <= stop[rows, None]
        )
        np.fill_diagonal(shared, False)
        overlapping[rows[shared.any(axis=1)]] = True
    return pd.Series(overlapping, index=frame.index)


def check_register_observations(frame: pd.DataFrame) -> list[str]:
    """Return the problems in a register observations table, or an empty list."""
    problems = _check_columns(frame, REGISTER_COLUMNS)
    if any(p.startswith(("missing columns", "unexpected columns")) for p in problems):
        return problems

    _check_allowed(frame, "vintage", VINTAGES, problems)
    _check_allowed(frame, "nation", NATIONS, problems)
    _check_allowed(frame, "outcome", OUTCOMES, problems)
    _check_allowed(frame, "denominator_type", DENOMINATORS, problems)
    _check_dates(frame, "published", problems)

    start = _numeric(frame, "year_start", problems, whole=True)
    end = _numeric(frame, "year_end", problems, whole=True)
    reversed_years = start.notna() & end.notna() & (end < start)
    if reversed_years.any():
        problems.append(f"year_end before year_start on lines {_lines(reversed_years)}")

    count = _numeric(frame, "count", problems, whole=True)
    denominator = _numeric(frame, "denominator", problems, whole=True)
    rate = _numeric(frame, "rate_per_10000", problems)
    low = _numeric(frame, "ci_low", problems)
    high = _numeric(frame, "ci_high", problems)

    for name, values in (
        ("count", count),
        ("rate_per_10000", rate),
        ("ci_low", low),
        ("ci_high", high),
    ):
        if (values < 0).any():
            problems.append(f"{name}: negative on lines {_lines(values < 0)}")
    if (denominator <= 0).any():
        problems.append(
            f"denominator: not positive on lines {_lines(denominator <= 0)}"
        )

    untyped = (denominator.notna() | rate.notna()) & _missing(frame["denominator_type"])
    if untyped.any():
        problems.append(
            "denominator_type: empty beside a denominator or rate on lines "
            f"{_lines(untyped)}"
        )

    computed = count / denominator * 10_000
    off = (
        rate.notna()
        & computed.notna()
        & ((computed - rate).abs() > _rate_tolerance(frame["rate_per_10000"]) + 1e-9)
    )
    if off.any():
        problems.append(
            "rate_per_10000: differs from count / denominator by more than half "
            f"its last published digit on lines {_lines(off)}"
        )

    half_interval = low.notna() ^ high.notna()
    if half_interval.any():
        problems.append(
            f"ci_low and ci_high: only one given on lines {_lines(half_interval)}"
        )
    reversed_interval = low.notna() & high.notna() & (low > high)
    if reversed_interval.any():
        problems.append(f"ci_low above ci_high on lines {_lines(reversed_interval)}")
    outside = (
        rate.notna()
        & low.notna()
        & high.notna()
        & ~reversed_interval
        & ((rate < low) | (rate > high))
    )
    if outside.any():
        problems.append(
            f"rate_per_10000: outside its interval on lines {_lines(outside)}"
        )

    _check_unique(frame, _REGISTER_KEY, problems)
    _check_one_date_per_release(frame, problems)
    return problems


def check_births_by_mother_age(frame: pd.DataFrame) -> list[str]:
    """Return the problems in a births by mother's age table, or an empty list."""
    problems = _check_columns(frame, BIRTHS_COLUMNS)
    if any(p.startswith(("missing columns", "unexpected columns")) for p in problems):
        return problems

    _check_allowed(frame, "nation", NATIONS, problems)
    _check_dates(frame, "published", problems)
    _numeric(frame, "year", problems, whole=True)
    low = _numeric(frame, "mother_age_low", problems, whole=True)
    high = _numeric(frame, "mother_age_high", problems, whole=True)
    births = _numeric(frame, "births", problems, whole=True)

    unbounded = low.isna() & high.isna()
    if unbounded.any():
        problems.append(f"mother's age: both bounds empty on lines {_lines(unbounded)}")
    reversed_ages = low.notna() & high.notna() & (high < low)
    if reversed_ages.any():
        problems.append(
            f"mother_age_high below mother_age_low on lines {_lines(reversed_ages)}"
        )
    if (births < 0).any():
        problems.append(f"births: negative on lines {_lines(births < 0)}")
    overlapping = _overlapping_bands(frame, low, high)
    if overlapping.any():
        problems.append(
            "mother's age: bands overlap within one source, release, nation and "
            f"year on lines {_lines(overlapping)}"
        )

    _check_unique(frame, _BIRTHS_KEY, problems)
    _check_one_date_per_release(frame, problems)
    return problems


def read_table(path: Path) -> pd.DataFrame:
    """Read a tidy table as text, with blank cells as missing values.

    Blank lines are kept as empty rows, so that the checks report them and the
    line numbers in problems match the file. A byte-order mark is ignored.
    """
    return pd.read_csv(
        path,
        dtype="string",
        keep_default_na=False,
        na_values=[""],
        skip_blank_lines=False,
        encoding="utf-8-sig",
    )


def check_source_records(frame: pd.DataFrame, sources_dir: Path) -> list[str]:
    """Report source identifiers that have no record in ``sources_dir``."""
    if "source" not in frame.columns:
        return []
    names = frame["source"].astype("string").str.strip()
    unknown = sorted(
        {
            name
            for name in names.dropna().unique()
            if name and not (sources_dir / f"{name}.md").is_file()
        }
    )
    if not unknown:
        return []
    return [
        f"source: no record in {sources_dir.as_posix()} for {', '.join(unknown)} "
        f"on lines {_lines(names.isin(unknown).fillna(False).astype(bool))}"
    ]


def validate_data_dir(
    data_dir: Path, sources_dir: Path | None = None
) -> dict[str, list[str]]:
    """Check each tidy table present in ``data_dir``.

    Returns the problems found in each table, keyed by file name. A table that
    does not exist yet is left out. Each source a table names needs a record
    in ``sources_dir``, by default ``data_dir / "sources"``.
    """
    sources_dir = data_dir / "sources" if sources_dir is None else sources_dir
    checks = {
        REGISTER_FILE: check_register_observations,
        BIRTHS_FILE: check_births_by_mother_age,
    }
    results: dict[str, list[str]] = {}
    for name, check in checks.items():
        path = data_dir / name
        if not path.exists():
            continue
        frame = read_table(path)
        results[name] = check(frame) + check_source_records(frame, sources_dir)
    return results
