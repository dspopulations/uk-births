> [!NOTE]
> AI-assisted draft by Claude Code (Opus 5.5). AI-assisted revision by Codex (GPT-6). AI-assisted revision by Claude Code (Opus 5.6).

# Data

The [register observations](register-observations.csv) include all diagnoses, reported live births and estimated live births in England and Wales combined. The 2013 annual report covers calendar years of diagnosis from 1989 to 2013. The BMJ release covers financial years of diagnosis from 1989/90 to 2007/08. The periods overlap. Use one series at a time. The [NDSCR source record](sources/ndscr.md) gives both publications and their terms.

The [NCARDRS figures](sources/ncardrs.md) cover deliveries in England from 2015 to 2023 and live birth outcomes of cases diagnosed in England from 2005 to 2014. Use `dated_by` to select the event. Each release keeps its own dates, coverage and case definitions. Select the period, area, definition and release before adding counts. Some early rows cover three years or a group of regions.

The [CARIS figures for Wales](sources/caris.md) include annual live birth counts for 2015 to 2020 and counts for overlapping periods beginning in 1998. Select single calendar years to use the annual series.

The [Scottish linked records](sources/sliccd.md) cover 2000 to 2021 and [CARDRISS](sources/cardriss.md) covers 2021 to 2024. Both give annual national counts. Use CARDRISS for 2021 when combining the series.

The [Northern Ireland studies](sources/ni-studies.md) give national counts for overlapping periods from 1974 to 2001. The Newry and Mourne District counts cover two decades from 1961.

The [ONS live births by mother's age](births-by-mother-age.csv) cover England and Wales combined from 1989 to 2025. Separate counts by mother's usual residence start in 1993. They give single ages from 20 to 39 through 2023 and wider bands for 2024 and 2025. Select one geography and release for each year. The [ONS source record](sources/ons.md) lists the age ranges, missing ages and revisions.

The same table includes Scottish live births by year of registration from 1989 to 2025. NRS gives single ages except where the published under-16 band in 2019 and the 50-and-over band in 2021 each include one birth beyond the single-age counts. Use the 2025 release for the full series. [NRS source record](sources/nrs.md).

For Northern Ireland the table covers births registered to resident mothers from 1989 to 2025. Use `nisra-vs1048` for single ages in 2021 and 2022. For the other years, `nisra-births-2025` gives single ages from 12 to 49 and a final band of 50 and over. [NISRA source record](sources/nisra.md).

The [expected live births with Down syndrome](expected-live-births.csv) use the corrected Morris curve. Each row gives one annual estimate for one geography. `release` identifies the maternal-age counts selected. `live_births` is the all-age total. `births_in_age_bands` counts births reported in groups wider than a single year, and `births_age_unstated` counts births without a maternal age. `expected_known_age` covers births with an age or age band. `expected_live_births` also allows for unstated ages. Fractional results are expected counts. [Calculation and assumptions](../docs/data-preparation.md#expected-live-births-with-down-syndrome).

The [comparison table](recorded-to-expected.csv) matches each selected national count to expected live births across its whole period. Use `period_type=annual` for annual trends. The pooled periods overlap the annual series and each other. A blank ratio means the cases were dated by diagnosis. The table flags approximate Scottish comparisons. A separate field, `denominator_check`, records whether the register and population birth totals match, differ or could not be checked. [Matching rules](../docs/data-preparation.md#recorded-to-expected-ratios) and [results by nation](../notes/202612061552-recorded-and-expected-live-births.md).

The [ONS 2024-based population projections](sources/ons-npp.md) supply births by maternal age for the ten years ending in June 2027 to 2036. The [numerical extract](extracted/ons-projected-births.csv) retains three fertility variants for all four nations. These inputs are separate from the historical live birth tables.

## Layout

The study baseline is 1 January 1989. Use the following reader for analysis. It selects rows by the start of the published observation period and retains every release. The full register table also preserves earlier periods, including those that cross the baseline.

```python
from dspopulations_uk_births.study import read_study_observations

observations = read_study_observations()
```

| Path                        | Contents                                                         |
| --------------------------- | ---------------------------------------------------------------- |
| `raw/<source>/`             | Published files, unchanged, one directory per source             |
| `sources/<source>.md`       | One record per source: what it is, its terms and its changes     |
| `extracted/`                | Figures read from published files, some of which we keep locally |
| `register-observations.csv` | Counts and rates of births with Down syndrome, as published      |
| `births-by-mother-age.csv`  | All births by nation, year and mother's age                      |
| `expected-live-births.csv`  | Expected live births with Down syndrome by geography and year    |
| `recorded-to-expected.csv`  | Recorded counts, expected births and ratios by published period  |

Run `uv run python scripts/prepare_data.py` to rebuild the source tables, annual estimates and comparisons. Run `uv run python scripts/validate_data.py` to check the two source tables against the schema.

## Schema

The columns of both source tables, and the checks on them, are defined in [`schema.py`](../src/dspopulations_uk_births/schema.py). In brief:

- A publication date can give just the year or the year and month when that is all the source gives. Each row names its `source`, the `release` it was read from, the release's `published` date and the `location` of the figure within it.
- A register row covers one nation, or a region of one in `area`, and one period. `period_start` and `period_end` give its first and last days, so a financial year runs from 1 April to 31 March. A boundary given only to the month keeps the form YYYY-MM. `dated_by` says whether cases fall in the period by the end of pregnancy or by diagnosis.
- A register row covers all maternal ages, or one band given by `mother_age_low` and `mother_age_high`. It has one outcome (`live_birth`, `fetal_death`, `stillbirth`, `late_miscarriage`, `termination`, `unknown` or `total`) and one case `definition`.
- `figure_type` separates the count a source recorded (`reported`) from the source's own estimate (`estimated`), such as one that allows for unknown outcomes.
- Publication dates retain the precision the source gives. When choosing between releases for the same observations, the build stops if a year-only or month-only date contains a more precise release date. A day or month cannot be inferred from the order of the rows.
- A restated figure is a new row with `vintage` set to `restated`. Earlier versions stay. An `unconfirmed` vintage means that the count is verified but its earlier publication history is unknown.
- Counts, denominators, rates and intervals are optional, because sources publish different subsets. Where all are given, the checks confirm that they agree, to half the last digit of the rate as published. A rate or denominator needs its `denominator_type`.
- In the births table, age groups for one source, release, nation and year cover distinct births. An optional `age_component` of `band_remainder` marks the excess of a published subtotal over its single-age counts. Only this remainder may overlap the ages reported singly. Other rows leave the field blank.
- The checks compare numbers and dates by value, so 2023 and 2023.0 are the same year.
- Each `source` needs a record in `sources/`.

## Sources

See the [study plan](../plans/readme.md#sources) for why each source is needed, and the [source review](../notes/202612051600-uk-register-sources.md) for what is known about each.

| Identifier              | Source                                                            | Nation            | Status                                                                                   |
| ----------------------- | ----------------------------------------------------------------- | ----------------- | ---------------------------------------------------------------------------------------- |
| `ncardrs`               | National Congenital Anomaly and Rare Disease Registration Service | England           | [2015 to 2023 releases parsed](sources/ncardrs.md)                                       |
| `ndscr`                 | National Down Syndrome Cytogenetic Register                       | England and Wales | [BMJ 2009 and 2013 annual report parsed](sources/ndscr.md)                               |
| `ncchd`                 | National Community Child Health Database                          | Wales             | [Maternal-age check against CARIS totals](sources/ncchd.md)                              |
| `caris`                 | Congenital Anomaly Register and Information Service               | Wales             | [CARIS releases through the 2024 birth cohort](sources/caris.md)                         |
| `ons`                   | Office for National Statistics births                             | England and Wales | [1989 to 2025, with separate country figures from 1993](sources/ons.md)                  |
| `eurocat`               | EUROCAT prevalence tables                                         | England, Wales    | [Regional live birth counts and five-year averages](sources/eurocat.md)                  |
| `sliccd`                | Scottish Linked Congenital Conditions Dataset                     | Scotland          | [2000 to 2021, including revisions](sources/sliccd.md)                                   |
| `cardriss`              | Congenital and Rare Conditions Registry Service for Scotland      | Scotland          | [2021 to 2024, including revisions](sources/cardriss.md)                                 |
| `phs-screening`         | Public Health Scotland pregnancy screening statistics             | Scotland          | [Revised May 2026 workbooks for the five booking cohorts](sources/phs-screening.md)      |
| `nrs`                   | National Records of Scotland births                               | Scotland          | [1989 to 2025 by age at birth](sources/nrs.md)                                           |
| `ni-studies`            | Northern Ireland clinical and register studies                    | Northern Ireland  | [National and district counts for several periods](sources/ni-studies.md)                |
| `pha-ni`                | Public Health Agency core tables                                  | Northern Ireland  | [Core tables checked. No separate live birth count.](sources/pha-ni.md)                  |
| `nisra`                 | Northern Ireland Statistics and Research Agency births            | Northern Ireland  | [1989 to 2025 by maternal age](sources/nisra.md)                                         |
| `morris`                | Morris maternal-age risk curve, 2002, with the 2005 correction    | England and Wales | [Risk by single year of maternal age](sources/morris.md)                                 |
| `doidge`                | Doidge and colleagues' linkage study, 2020                        | England           | [Estimated live births by birth year, 1998 to 2013](sources/doidge.md)                   |
| `de-graaf`              | Published UK estimates by de Graaf and colleagues, 2021 and 2022  | UK                | [Rates for comparison, and a Northern Ireland share used in checks](sources/de-graaf.md) |
| `ons-npp`               | ONS 2024-based national population projections                    | UK nations        | [Projected births by maternal age, years ending June 2027 to 2036](sources/ons-npp.md)   |
| `us-birth-certificates` | US birth certificate counts, aggregated from NCHS natality files  | United States     | [Recorded births for comparison only, 2000 to 2025](sources/us-birth-certificates.md)    |

The DHSC abortion statistics under ground E are not used. See the [assistant instructions](../AGENTS.md#data-rules) for the reason.

## Licences

Data keep their source terms, which each source record states. Most UK government sources publish under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). Commit a raw file only if its terms allow redistribution.
