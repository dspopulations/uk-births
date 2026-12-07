# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Extract odds denominators from the 2005 correction, p. 202, table 2."""

import re

import pandas as pd
from dse_research_utils.environment.setup import init_script
from dse_research_utils.metadata.provenance import sha256_file
from pypdf import PdfReader

from dspopulations_uk_births.file_io import write_atomically
from dspopulations_uk_births.paths import DATA_DIR, RAW_DIR


def main() -> None:
    init_script()
    path = RAW_DIR / "morris/correction-2005.pdf"
    if (
        sha256_file(path)
        != "4a391064012fe530563f3940e236ca6c4343ce83b01b0bd7568952e0925e96cb"
    ):
        raise ValueError("Unexpected Morris correction PDF")
    page = PdfReader(path).pages[0].extract_text().split("Table 2 Observed", 1)[1]
    records = re.findall(
        r"^(\d+) 1:[\d—]+ 1:(\d+) 1:(\d+) 1:(\d+) 1:\d+$", page, flags=re.MULTILINE
    )
    table = pd.DataFrame(
        records,
        columns=[
            "age",
            "predicted_denominator",
            "smaller_denominator",
            "larger_denominator",
        ],
    ).astype(int)
    if table.age.tolist() != list(range(11, 56)):
        raise ValueError("Missing ages in corrected table 2")
    write_atomically(
        DATA_DIR / "extracted/morris-2005.csv",
        lambda dest: table.to_csv(dest, index=False, lineterminator="\n"),
    )


if __name__ == "__main__":
    main()
