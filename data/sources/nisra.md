> [!NOTE]
> AI-assisted draft by Codex (GPT-6).

# Northern Ireland Statistics and Research Agency live births by mother's age

Record dated 6 December 2026. The Northern Ireland Statistics and Research Agency (NISRA) counts babies born alive to mothers resident in Northern Ireland. The year is the calendar year of registration. A multiple birth contributes one count for each baby born alive. The annual tables start in 1974 and cover resident births from 1981. The study starts in 1989. [Registrar General's 2025 birth tables, definitions and notes](https://www.nisra.gov.uk/publications/registrar-general-annual-report-2025-births).

## Ages and choice of release

For a series with the most age detail, use `nisra-vs1048` for 2021 and 2022 and `nisra-births-2025` for every other year from 1989 to 2025. Each release covers the same births as the other releases for that year. Select one before adding the age rows.

The annual workbooks give single ages from 12 to 49 and an open band for age 50 and over. The build reads the "All Births" sheet in the 2021 workbook and table 3.3 in the later workbooks. Each row in the dataset identifies its source cell. In the earlier workbooks some cells contain a dash. Throughout the study period the later workbooks report zero at those same ages. The parser checks the age counts against the "All Ages" total for each year and release.

NISRA's separate table VS1048 gives the mother's age and number of previous liveborn children. The build sums the babies in column D across numbers of previous children for each year and maternal age. Each output row cites the cells included. The table lists only combinations with births. For 2021 it gives one birth at age 50 and one at 51. For 2022 it gives one at age 50 and one at 52. The single ages reconcile with every age category in table 3.3, including the 50-and-over totals. [NISRA user-requested tables](https://www.nisra.gov.uk/publications/vital-statistics-user-requested-data-tables).

## Releases and terms

The dates below identify the editions. The 2022 report appeared on 26 October 2023. NISRA issued a correction to table 3.8a on 24 November 2023. The repository holds the revised workbook. The 2024 workbook gives 20 November 2025 as its release date and the current download is filed under February 2026. The date for VS1048 is the production date printed on its cover. The age counts agree across overlapping annual editions throughout the study period. [2022 correction notice](https://www.nisra.gov.uk/publications/registrar-general-annual-report-2022-births), [archived 2023 release page](https://web.archive.org/web/20250222060103/https://www.nisra.gov.uk/publications/registrar-general-annual-report-2023-births) and [2024 release page](https://www.nisra.gov.uk/publications/registrar-general-annual-report-2024-births).

Contains public sector information licensed under the Open Government Licence v3.0. Source: Northern Ireland Statistics and Research Agency, Crown copyright. The repository holds the published workbooks unchanged in `data/raw/nisra/`, including their original cover sheets. All files were read on 6 December 2026. [NISRA Crown copyright terms](https://www.nisra.gov.uk/crown-copyright) and [Open Government Licence](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).

| Release file                                                                                                                       | Edition date | SHA-256                                                            |
| ---------------------------------------------------------------------------------------------------------------------------------- | ------------ | ------------------------------------------------------------------ |
| [nisra-births-2021.xlsx](https://www.nisra.gov.uk/files/nisra/publications/live_births_age_mother_1974_2021%20-%20COMPLETE.xlsx)   | 2022-11-21   | `f65d6c4974992213756aec475d704f1aff1ef9f10a40aef02d28e70c7b008de5` |
| [nisra-births-2022.xlsx](https://www.nisra.gov.uk/system/files/statistics/Section%203%20-%20Births_Tables_2022_Revised_Final.xlsx) | 2023-11-24   | `01adb145bfa0f185d5e1d2c50fdfdfc45e063f41f0a83eeffd7a0278d78cadf7` |
| [nisra-births-2023.xlsx](https://www.nisra.gov.uk/system/files/statistics/Section%203%20-%20Births_Tables_2023.xlsx)               | 2024-11-21   | `a1ecf6b9e69fdf0da8a06e9d856f6dfc5e967e0f401a0d7c67510bbc8f9c4191` |
| [nisra-births-2024.xlsx](https://www.nisra.gov.uk/system/files/statistics/2026-02/Section%203%20-%20Births_Tables_2024-Final.xlsx) | 2025-11-20   | `3374c302e36e0a68dbae4efc7df7d7a5770b7f198bac3ea7adb8b4a33e0e4c54` |
| [nisra-births-2025.xlsx](https://www.nisra.gov.uk/system/files/statistics/2026-11/Section%203%20-%20Births_Tables_2025.xlsx)       | 2026-11-19   | `4dd44101b3ae97e3edb8ce27f8063459eb6e0bf2c7647a40270321ff35f82430` |
| [nisra-vs1048.xlsx](https://www.nisra.gov.uk/files/nisra/publications/VS1048.xlsx)                                                 | 2024-03-22   | `dd401348e53d4770f5630c1ec653eef4bd6a62ef8e42612ef1af0cdbe7b6b125` |
