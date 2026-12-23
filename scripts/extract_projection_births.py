# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Extract births by maternal age, country and fertility variant from ONS release 3436."""

from pathlib import Path

import numpy as np
import pandas as pd
from dse_research_utils.environment.setup import init_script

from dspopulations_uk_births.file_io import save_table
from dspopulations_uk_births.paths import DATA_DIR, RAW_DIR
from dspopulations_uk_births.sources import check_raw_file

COUNTRIES = {"en": "England", "wa": "Wales", "sc": "Scotland", "ni": "Northern Ireland"}
VARIANTS = {"ppp": "principal", "hpp": "high fertility", "lpp": "low fertility"}
YEARS = range(2027, 2037)


def extract(path: Path) -> pd.DataFrame:
    check_raw_file(path, "ons-npp")
    parts = []
    cols = ["variant", "country", "sex", "age", "year", "births"]
    for chunk in pd.read_csv(path, usecols=cols, chunksize=100_000):
        parts.append(
            chunk.loc[
                chunk.variant.isin(VARIANTS)
                & chunk.year.isin(YEARS)
                & chunk.births.notna()
            ]
        )
    rows = pd.concat(parts, ignore_index=True)
    if (
        not rows.sex.eq("F").all()
        or (rows.births < 0).any()
        or not np.equal(rows.births % 1, 0).all()
    ):
        raise ValueError("Invalid projected birth counts or sex of parent")
    keys = ["variant", "country", "year", "age"]
    expected = pd.MultiIndex.from_product(
        [VARIANTS, COUNTRIES, YEARS, range(15, 47)], names=keys
    )
    if not rows.set_index(keys).sort_index().index.equals(expected.sort_values()):
        raise ValueError(
            "The age, year, nation or variant grid has missing or duplicate cells"
        )
    return (
        rows.assign(
            variant=rows.variant.map(VARIANTS), nation=rows.country.map(COUNTRIES)
        )
        .astype({"year": "int64", "age": "int64", "births": "int64"})[
            ["variant", "nation", "year", "age", "births"]
        ]
        .sort_values(["variant", "nation", "year", "age"])
    )


def main():
    init_script()
    frame = extract(RAW_DIR / "ons-npp/2024basednpplongformat.csv")
    save_table(frame, DATA_DIR / "extracted/ons-projected-births.csv")


if __name__ == "__main__":
    main()
