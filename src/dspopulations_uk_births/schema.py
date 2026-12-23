# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""The tidy tables that every source parser writes, and the checks on them.

Two tables in ``data/`` hold the study's data:

- ``register-observations.csv``: counts and rates of births with Down syndrome
  as each source published them. A row covers one release, nation, area,
  period, maternal-age band, outcome and case definition, and holds either
  the figure the source reported or the source's own estimate.
- ``births-by-mother-age.csv``: all births by nation, year of birth or
  registration, and mother's age. Expected births are calculated from them.

Each row names the release it came from. A restated figure is a new row with
its own release and vintage, so every published version stays in the data.

The checks return a list of problems rather than raising, so that one run
reports everything wrong with a table.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from itertools import pairwise
from pathlib import Path

import numpy as np
import pandas as pd

NATIONS: tuple[str, ...] = (
    "England",
    "Wales",
    "Scotland",
    "Northern Ireland",
    "England and Wales",
    "England and Crown Dependencies",
    "United Kingdom",
)
"""Areas a row can cover as a whole. A region within one goes in ``area``."""

OUTCOMES: tuple[str, ...] = (
    "live_birth",
    "fetal_death",
    "stillbirth",
    "late_miscarriage",
    "termination",
    "total",
    "unknown",
)
"""Pregnancy outcomes. ``total`` counts all outcomes together."""

VINTAGES: tuple[str, ...] = ("first_published", "restated", "unconfirmed")
"""Whether a figure was first published, restated, or its earlier status is unknown."""

DATED_BY: tuple[str, ...] = ("pregnancy_end", "diagnosis")
"""What places a case in a period: the date of birth or other end of
pregnancy, or the date of diagnosis."""

FIGURE_TYPES: tuple[str, ...] = ("reported", "estimated")
"""Whether a figure is the source's count as recorded, or the source's own
estimate, such as one that allows for unknown outcomes."""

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
    Column(
        "published",
        "Publication date as YYYY-MM-DD, YYYY-MM or YYYY, to the precision known.",
    ),
    Column(
        "vintage",
        "first_published, restated, or unconfirmed when an earlier publication is uncertain.",
    ),
    Column("nation", "The nation covered."),
    Column(
        "area", "A region within the nation, or empty for all of it.", required=False
    ),
    Column(
        "period_start",
        "Start of the period, as YYYY-MM-DD or YYYY-MM if the day is unknown.",
    ),
    Column(
        "period_end",
        "End of the period, as YYYY-MM-DD or YYYY-MM if the day is unknown. A calendar year ends on "
        "31 December, and a financial year runs from 1 April to 31 March.",
    ),
    Column(
        "dated_by",
        "pregnancy_end if cases fall in the period by the date of birth or other "
        "end of pregnancy, or diagnosis if by the date of diagnosis.",
    ),
    Column(
        "mother_age_low",
        "Lowest maternal age in the band, or empty for all ages or an open band "
        "such as under 20.",
        required=False,
    ),
    Column(
        "mother_age_high",
        "Highest maternal age in the band, or empty for all ages or an open band "
        "such as 45 and over.",
        required=False,
    ),
    Column(
        "outcome",
        "live_birth, fetal_death (combined losses), stillbirth, late_miscarriage, termination, unknown or total.",
    ),
    Column(
        "definition",
        "The case definition, described in the source record, such as ncardrs-full.",
    ),
    Column(
        "figure_type",
        "reported for the source's count as recorded, or estimated for the "
        "source's own estimate, such as one that allows for unknown outcomes.",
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
    Column(
        "published",
        "Publication date as YYYY-MM-DD, YYYY-MM or YYYY, to the precision known.",
    ),
    Column("nation", "The nation covered."),
    Column(
        "year",
        "Calendar year of birth for ONS, or of registration for NRS and NISRA. "
        "The source record gives the residence basis.",
    ),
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
    Column(
        "age_component",
        "band_remainder for births left after subtracting known single ages from a published subtotal.",
        required=False,
    ),
)

_REGISTER_KEY = (
    "source",
    "release",
    "nation",
    "area",
    "period_start",
    "period_end",
    "dated_by",
    "mother_age_low",
    "mother_age_high",
    "outcome",
    "definition",
    "figure_type",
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


def check_publication_order(dates: Iterable[str]) -> None:
    """Reject an unresolved chronological tie between dates of different precision.

    For validated ISO dates, text order gives calendar order whenever the
    periods are disjoint. A year or month that contains another date cannot
    tell us which release came first.
    """
    for earlier, later in pairwise(sorted(set(dates))):
        if later.startswith(earlier + "-"):
            raise ValueError(f"Ambiguous publication order: {earlier} overlaps {later}")


def _dates(frame: pd.DataFrame, column: str, problems: list[str]) -> pd.Series:
    """Parse exact dates and recognise publication years and month-only dates."""
    present = ~_missing(frame[column])
    parsed = pd.to_datetime(
        frame[column].where(present), format="%Y-%m-%d", errors="coerce"
    )
    bad = present & parsed.isna()
    expected = "YYYY-MM-DD date"
    if column == "published":
        partial = (
            frame[column]
            .astype("string")
            .str.fullmatch(r"[1-9][0-9]{3}(?:-(?:0[1-9]|1[0-2]))?", na=False)
        )
        bad &= ~partial
        expected += " or a valid publication month or year"
    else:
        month_only = (
            frame[column]
            .astype("string")
            .str.fullmatch(r"[1-9][0-9]{3}-(?:0[1-9]|1[0-2])", na=False)
        )
        bad &= ~month_only
        expected += " or a valid period month"
    if bad.any():
        problems.append(f"{column}: not a {expected} on lines {_lines(bad)}")
    return parsed


def _by_value(
    frame: pd.DataFrame, columns: Sequence[str], parsed: Mapping[str, pd.Series]
) -> pd.DataFrame:
    """Return ``columns`` as text, with each parsed column written one way.

    A year written as 2023 or 2023.0, or an age as 30 or 30.0, then compares
    equal. Values that did not parse keep their text, as other checks report
    them.
    """
    keyed = frame[list(columns)].astype("string").fillna("")
    for column, values in parsed.items():
        if column not in keyed.columns:
            continue
        if pd.api.types.is_datetime64_any_dtype(values):
            text = values.dt.strftime("%Y-%m-%d").astype("string")
        else:
            text = values.astype("string")
        keyed[column] = text.where(values.notna(), keyed[column])
    return keyed


def _check_unique(
    frame: pd.DataFrame,
    key: Sequence[str],
    parsed: Mapping[str, pd.Series],
    problems: list[str],
) -> None:
    repeated = _by_value(frame, key, parsed).duplicated(keep=False)
    if repeated.any():
        problems.append(
            f"rows repeat the key ({', '.join(key)}) on lines {_lines(repeated)}"
        )


def _age_bands(frame: pd.DataFrame, problems: list[str]) -> tuple[pd.Series, pd.Series]:
    """Return the maternal-age bounds, noting bad values and reversed bands."""
    low = _numeric(frame, "mother_age_low", problems, whole=True)
    high = _numeric(frame, "mother_age_high", problems, whole=True)
    reversed_ages = low.notna() & high.notna() & (high < low)
    if reversed_ages.any():
        problems.append(
            f"mother_age_high below mother_age_low on lines {_lines(reversed_ages)}"
        )
    return low, high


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
    frame: pd.DataFrame, low: pd.Series, high: pd.Series, year: pd.Series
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
    tables = _by_value(frame, _BIRTHS_TABLE, {"year": year})
    codes = tables.groupby(list(_BIRTHS_TABLE), sort=False).ngroup().to_numpy()
    remainder = (
        frame.age_component.eq("band_remainder").fillna(False).to_numpy(dtype=bool)
    )
    exact = (start == stop) & usable
    overlapping = np.zeros(len(frame), dtype=bool)
    for code in np.unique(codes):
        rows = np.flatnonzero((codes == code) & usable)
        shared = (start[rows, None] <= stop[None, rows]) & (
            start[None, rows] <= stop[rows, None]
        )
        # A remainder and a known single age count disjoint births at potentially overlapping ages.
        allowed = remainder[rows, None] & exact[None, rows]
        shared &= ~(allowed | allowed.T)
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
    _check_allowed(frame, "dated_by", DATED_BY, problems)
    _check_allowed(frame, "outcome", OUTCOMES, problems)
    _check_allowed(frame, "figure_type", FIGURE_TYPES, problems)
    _check_allowed(frame, "denominator_type", DENOMINATORS, problems)
    _dates(frame, "published", problems)

    start = _dates(frame, "period_start", problems)
    end = _dates(frame, "period_end", problems)
    # For ordering only, compare the earliest possible start with the latest end.
    # Keep the reported precision in the observation key.
    first = start.fillna(
        pd.to_datetime(frame["period_start"], format="%Y-%m", errors="coerce")
    )
    last_month = pd.to_datetime(frame["period_end"], format="%Y-%m", errors="coerce")
    last = end.fillna(last_month + pd.offsets.MonthEnd(0))
    reversed_period = last < first
    if reversed_period.any():
        problems.append(
            f"period_end before period_start on lines {_lines(reversed_period)}"
        )
    age_low, age_high = _age_bands(frame, problems)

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

    parsed = {
        "period_start": start,
        "period_end": end,
        "mother_age_low": age_low,
        "mother_age_high": age_high,
    }
    _check_unique(frame, _REGISTER_KEY, parsed, problems)
    _check_one_date_per_release(frame, problems)
    return problems


def check_births_by_mother_age(frame: pd.DataFrame) -> list[str]:
    """Return the problems in a births by mother's age table, or an empty list."""
    if "age_component" not in frame:
        frame = frame.assign(
            age_component=""
        )  # Older tables contain only complete bands.
    problems = _check_columns(frame, BIRTHS_COLUMNS)
    if any(p.startswith(("missing columns", "unexpected columns")) for p in problems):
        return problems

    _check_allowed(frame, "nation", NATIONS, problems)
    _dates(frame, "published", problems)
    year = _numeric(frame, "year", problems, whole=True)
    low, high = _age_bands(frame, problems)
    births = _numeric(frame, "births", problems, whole=True)

    unbounded = low.isna() & high.isna()
    if unbounded.any():
        problems.append(f"mother's age: both bounds empty on lines {_lines(unbounded)}")
    if (births < 0).any():
        problems.append(f"births: negative on lines {_lines(births < 0)}")
    _check_allowed(frame, "age_component", ("band_remainder",), problems)
    if (frame.age_component.eq("band_remainder") & low.eq(high)).any():
        problems.append(
            "age_component: a remainder needs an age band wider than one year"
        )
    overlapping = _overlapping_bands(frame, low, high, year)
    if overlapping.any():
        problems.append(
            "mother's age: bands overlap within one source, release, nation and "
            f"year on lines {_lines(overlapping)}"
        )

    parsed = {"year": year, "mother_age_low": low, "mother_age_high": high}
    _check_unique(frame, _BIRTHS_KEY, parsed, problems)
    _check_one_date_per_release(frame, problems)
    return problems


def register_frame(rows: Iterable[object]) -> pd.DataFrame:
    """Return register rows as text, in the schema's column order."""
    return _text_frame(rows, REGISTER_COLUMNS)


def births_frame(rows: Iterable[object]) -> pd.DataFrame:
    """Return maternal-age birth rows as text, in the schema's column order."""
    return _text_frame(rows, BIRTHS_COLUMNS)


def _text_frame(rows: Iterable[object], columns: Sequence[Column]) -> pd.DataFrame:
    # Object columns keep a whole count beside a missing value as "10", not "10.0".
    return pd.DataFrame(
        list(rows), columns=[column.name for column in columns], dtype="object"
    ).astype("string")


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
