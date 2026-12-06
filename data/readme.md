> [!NOTE]
> AI-assisted draft by Claude Code (Opus 5.5).

# Data

No data have been collected yet. This guide sets out where the data will come from and how they will be stored.

## Layout

| Path                        | Contents                                                     |
| --------------------------- | ------------------------------------------------------------ |
| `raw/<source>/`             | Published files, unchanged, one directory per source         |
| `sources/<source>.md`       | One record per source: what it is, its terms and its changes |
| `register-observations.csv` | Counts and rates of births with Down syndrome, as published  |
| `births-by-mother-age.csv`  | All births by nation, year and mother's age                  |

Parsers in `src/dspopulations_uk_births/sources/` build the two tidy tables from the raw files. Nobody edits them by hand. Run `uv run python scripts/validate_data.py` to check them against the schema.

## Schema

The columns of both tables, and the checks on them, are defined in [`schema.py`](../src/dspopulations_uk_births/schema.py). In brief:

- Each row names its `source`, the `release` it was read from, the release's `published` date and the `location` of the figure within it.
- A register row covers one nation, or a region of one in `area`, and one period. `period_start` and `period_end` give its first and last days, so a financial year runs from 1 April to 31 March. `dated_by` says whether cases fall in the period by the end of pregnancy or by diagnosis.
- A register row covers all maternal ages, or one band given by `mother_age_low` and `mother_age_high`. It has one outcome (`live_birth`, `fetal_death`, `termination` or `total`) and one case `definition`.
- `figure_type` separates the count a source recorded (`reported`) from the source's own estimate (`estimated`), such as one that allows for unknown outcomes.
- A restated figure is a new row with `vintage` set to `restated`. Earlier versions stay.
- Counts, denominators, rates and intervals are optional, because sources publish different subsets. Where all are given, the checks confirm that they agree, to half the last digit of the rate as published. A rate or denominator needs its `denominator_type`.
- In the births table, the maternal-age bands for one source, release, nation and year must not overlap, so that no birth is counted twice.
- The checks compare numbers and dates by value, so 2023 and 2023.0 are the same year.
- Each `source` needs a record in `sources/`.

## Sources

See the [study plan](../plans/readme.md#sources) for why each source is needed, and the [source review](../notes/202612051600-uk-register-sources.md) for what is known about each.

| Identifier | Source                                                                                                          | Nation            | Status  |
| ---------- | --------------------------------------------------------------------------------------------------------------- | ----------------- | ------- |
| `ncardrs`  | National Congenital Anomaly and Rare Disease Registration Service                                               | England           | Planned |
| `ndscr`    | National Down Syndrome Cytogenetic Register                                                                     | England and Wales | Planned |
| `caris`    | Congenital Anomaly Register and Information Service                                                             | Wales             | Planned |
| `ons`      | Office for National Statistics births                                                                           | England and Wales | Planned |
| `eurocat`  | EUROCAT prevalence tables                                                                                       | England, Wales    | Planned |
| `cardriss` | Congenital Anomalies Register and Information Service for Scotland, and earlier Public Health Scotland releases | Scotland          | Planned |
| `nrs`      | National Records of Scotland births                                                                             | Scotland          | Planned |
| `pha-ni`   | Public Health Agency core tables                                                                                | Northern Ireland  | Planned |
| `nisra`    | Northern Ireland Statistics and Research Agency births                                                          | Northern Ireland  | Planned |

The DHSC abortion statistics under ground E are not used. See the [assistant instructions](../AGENTS.md#data-rules) for the reason.

## Licences

Data keep their source terms, which each source record states. Most UK government sources publish under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). Commit a raw file only if its terms allow redistribution.
