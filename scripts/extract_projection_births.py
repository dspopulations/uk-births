# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Extract births by maternal age, country and fertility variant from ONS release 3436."""

from pathlib import Path

import numpy as np
import pandas as pd
from dse_research_utils.environment.setup import init_script
from dse_research_utils.metadata.provenance import sha256_file

from dspopulations_uk_births.file_io import write_atomically
from dspopulations_uk_births.paths import DATA_DIR, RAW_DIR

CHECKSUM = "bca2bd0ae038d6d4d18fa64023cf38be07dfba2aa3cc70aa249e9e3950f4e252"
COUNTRIES = {"en": "England", "wa": "Wales", "sc": "Scotland", "ni": "Northern Ireland"}
VARIANTS = {"ppp": "principal", "hpp": "high fertility", "lpp": "low fertility"}
YEARS = range(2027, 2037)


def extract(path: Path) -> pd.DataFrame:
    if sha256_file(path) != CHECKSUM:
        raise ValueError("Unexpected ONS release checksum")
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
    write_atomically(
        DATA_DIR / "extracted/ons-projected-births.csv",
        lambda dest: frame.to_csv(dest, index=False, lineterminator="\n"),
    )


if __name__ == "__main__":
    main()
