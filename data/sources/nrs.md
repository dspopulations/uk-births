> [!NOTE]
> AI-assisted draft by Codex (GPT-6).

# National Records of Scotland live births by mother's age

Record dated 6 December 2026. National Records of Scotland (NRS) publishes the number of live births registered in Scotland each calendar year by the mother's age at the birth. The time series starts in 1945. The study uses registration years from 1989. These counts cover all live births, including those to mothers who usually live outside Scotland. [NRS birth statistics](https://www.nrscotland.gov.uk/statistics-and-data/births-deaths-marriages-and-life-expectancy/) and [Scottish Government dataset description](https://data.gov.scot/dataset/births).

## Releases and terms

The table below identifies the published files in `data/raw/nrs/`. Each workbook was read on 6 December 2026. Source: National Records of Scotland, Crown copyright. NRS publishes the data under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). The repository includes the three workbooks unchanged. Each release has its own rows. Use one release per registration year. The 2025 edition covers the full study period. [NRS 2023 release](https://www.nrscotland.gov.uk/publications/births-time-series-data-2023/), [2024 release](https://www.nrscotland.gov.uk/publications/births-time-series-data-2024/) and [2025 release](https://www.nrscotland.gov.uk/publications/births-time-series-data/).

| Release file                                                                                          | Published  | Worksheet   | SHA-256                                                            |
| ----------------------------------------------------------------------------------------------------- | ---------- | ----------- | ------------------------------------------------------------------ |
| [nrs-births-2023.xlsx](https://www.nrscotland.gov.uk/media/tajpimmh/bt2-2023-births-time-series.xlsx) | 2024-07-30 | BT.02       | `5033706e679bd7359b7aafdff38d120ba4e2d6940609278b53bc225676edfacf` |
| [nrs-births-2024.xlsx](https://www.nrscotland.gov.uk/media/qsjpqkkr/data.xlsx)                        | 2025-08-26 | Table_2     | `982e5a9049d6752a9789979332e58e6a0523eff4139cb70a4438b683598c7691` |
| [nrs-births-2025.xlsx](https://www.nrscotland.gov.uk/media/uwbfoukw/births-time-series-25.xlsx)       | 2026-08-25 | Table_BT.02 | `59320301bb84211d929d06a1bf3114380194da6e2bbac8deb78effd1386be3cd` |

## Age detail and checks

The 2023 and 2024 workbooks give individual ages from 12 to 56. The 2025 edition extends the rows to age 58. Each workbook also gives age-band subtotals. The build keeps every published single-age count. Where the sum falls short of the subtotal, it records the difference in the narrowest published band. Two bands need this treatment in all three editions.

| Registration year | Published band | Band count | Sum of the individual ages shown |
| ----------------- | -------------- | ---------: | -------------------------------: |
| 2019              | Under 16       |         30 |                               29 |
| 2021              | 50 and over    |          5 |                                4 |

Only the one remaining birth in each band needs an age allocation. The exact age of the additional mother in each band cannot be verified from the table. The original workbooks preserve all the individual cells. A dash in the 2023 workbook corresponds to a reported zero in the later editions. The figures agree wherever the three editions report the same year and age.

NRS gives a separate count for maternal age "Not stated". These births have no age band and remain in the workbook. The build checks that each year's age counts plus "Not stated" equal the published "All" count. In 1989 the total was 63,480, including 101 with age unstated. In 2025 it was 45,067, including three with age unstated.
