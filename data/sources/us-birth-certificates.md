> [!NOTE]
> AI-assisted draft by Claude Code (Opus 5.5).

# US birth certificate counts (us-birth-certificates)

Record dated 2026-12-10.

## What it is

The dspopulations [US birth certificate project](https://github.com/dspopulations/us-birth-certificates) aggregates the natality files of the National Center for Health Statistics (NCHS). The file here counts all births occurring in the 50 states and the District of Columbia in 2000 to 2025, including births to foreign residents. It gives counts by year of birth, maternal race and Hispanic-origin group and maternal age stratum. The project retained it with its [note on recorded trends by maternal group](https://github.com/dspopulations/us-birth-certificates/blob/ebb2abcc62962789f4dca73e0fb90a0844ff3f4a/notes/20261210-group-recorded-ds-trends.md), merged on 10 December 2026.

The counts describe what birth certificates recorded. Certificates miss an unknown share of live births with Down syndrome. This project uses the file only for the [comparison with US certificate counts](../../notes/202612101630-us-recorded-births-comparison.md). It adds no rows to the register observations.

## Terms

The US project's raw natality records are subject to the [NCHS Data Use Agreement](https://www.cdc.gov/nchs/data_access/restrictions.htm). That project tracks small aggregate tables and states that data keep their source terms. This file is such an aggregate and holds no record-level data. We commit it unchanged to this repository. [confirm whether these aggregates may be redistributed with a published paper] [US project licences](https://github.com/dspopulations/us-birth-certificates/blob/ebb2abcc62962789f4dca73e0fb90a0844ff3f4a/README.md#data-and-licences).

## Releases

| Release                            | Published   | Files in raw/us-birth-certificates/                                                                                                                                                                                   | SHA-256                                                            | Read on     |
| ---------------------------------- | ----------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------ | ----------- |
| `us-birth-certificates-2026-12-10` | 10 Dec 2026 | `2026-12-10/`[year_group_age_counts.csv](https://github.com/dspopulations/us-birth-certificates/blob/ebb2abcc62962789f4dca73e0fb90a0844ff3f4a/notes/data/20261210-group-recorded-ds-trends/year_group_age_counts.csv) | `d72b3ad32e4d639773bcebbe4be415a00befc904b5959b6b196ccd09ab63fc60` | 10 Dec 2026 |

The project's [query](https://github.com/dspopulations/us-birth-certificates/blob/ebb2abcc62962789f4dca73e0fb90a0844ff3f4a/notes/data/20261210-group-recorded-ds-trends/query.sql) defines every column.

## Case definitions

- **Recorded.** The Down syndrome item on the certificate is confirmed or pending on the 2003 revision, or yes on the 1989 certificate. The US project checked this coding against its own indicator in every record.
- **Known status.** The item is confirmed, pending or no. Births with a missing or unknown item make up the `unknown` column.
- **Expected.** The Morris chance of a live birth with Down syndrome at the mother's completed age, summed over births with a known status. For single ages from 20 to 44 it equals the count multiplied by `morris_probability` in this project. The comparison script checks this.
- **Groups.** Codes 1 to 6 are non-Hispanic White, Black, American Indian or Alaska Native, and Asian or Pacific Islander mothers, Hispanic mothers of any race, and non-Hispanic mothers of more than one race. Code 7 is mothers whose Hispanic origin is unknown. Code 6 appears only from 2014. Before then, these mothers are counted in a single-race group.
- **Age strata.** Age 19 means under 20 and age 45 means 45 and over. Other ages are single completed years.

## Changes in method

States moved from the 1989 certificate to the 2003 revision from 2003 onwards. About 200,000 births in 2014 and 2015 came from states still on the older certificate. Race coding changed in 2014, moving mothers of more than one race out of the single-race groups. [US group note, periods](https://github.com/dspopulations/us-birth-certificates/blob/ebb2abcc62962789f4dca73e0fb90a0844ff3f4a/notes/20261210-group-recorded-ds-trends.md#periods).

## Known problems

- The share of affected live births recorded is unknown and may differ between states and over time.
- Births with an unknown status nearly doubled from 2018 to 2025.
- The file has no state identifier.
