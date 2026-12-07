> [!NOTE]
> AI-assisted draft by Codex (GPT-6).

# Scottish Linked Congenital Conditions Dataset (SLiCCD)

The Information Services Division of NHS National Services Scotland published the first national tables in November 2019. Public Health Scotland published the later editions. The predecessor to CARDRISS linked routine records to identify babies with congenital conditions. It first covered pregnancies ending in Scotland from 2012 to 2017. The next release extended coverage back to 2000. [Scottish Government account of the first two releases](https://www.gov.scot/publications/rare-disease-final-progress-report/pages/6/), [Public Health Scotland dataset description](https://publichealthscotland.scot/resources-and-tools/health-intelligence-and-data-management/national-data-catalogue/national-datasets/search-the-datasets/scottish-linked-congenital-conditions-dataset-sliccd/).

## Terms

The Information Services Division of NHS National Services Scotland permits organisations to copy and publish its material with attribution. Its waiver excludes photographs and the NHS logo. The 2019 workbook contains neither. The Public Health Scotland workbooks are available under the Open Government Licence v3.0. The repository includes the unchanged national tables. [ISD copyright terms](https://web.archive.org/web/20200127123323id_/https://www.isdscotland.org/Copyright.asp), [Public Health Scotland release and licence](https://publichealthscotland.scot/publications/congenital-conditions-in-scotland/congenital-conditions-in-scotland-2000-to-2021/).

## Releases

Files checked on 6 December 2026. The date in each filename is the publication or revision date.

| Release and local filename | Years of pregnancy end | Published workbook                                                                                                                                                                         | SHA-256                                                            |
| -------------------------- | ---------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------ |
| `sliccd-2019-11-26`        | 2012 to 2017           | [2019-11-26.xlsx](https://web.archive.org/web/20220119065304id_/https://www.isdscotland.org/Health-Topics/Maternity-and-Births/Publications/2019-11-26/2019-11-26-Table-1-Prevalence.xlsx) | `2e7819b6dedc70c2718499bf6d402ac1becbf8cc810b535f59f7d20b62fbb443` |
| `sliccd-2020-10-06`        | 2000 to 2018           | [2020-10-06.xlsx](https://publichealthscotland.scot/media/6686/2020-10-06-table-1-prevalence.xlsx)                                                                                         | `9e2c7e05047eab9cc3db3c21d679918ec180156d14a87b19e584c2d579d4c6a8` |
| `sliccd-2021-10-05`        | 2000 to 2019           | [2021-10-05.xlsx](https://publichealthscotland.scot/media/9487/2021-10-05-congenitalanomaliesinscotland2019-table-1-prevalence.xlsx)                                                       | `c32d4b0b638dcc653394dab40677d30dcf14e1bdac38e4ad8a03b3643b5b6074` |
| `sliccd-2023-02-14`        | 2000 to 2020           | [2023-02-14.xlsx](https://web.archive.org/web/20230531182850id_/https://publichealthscotland.scot/media/17527/2023-02-14_congenitalconditionsinscotland2020_table1_prevalence.xlsx)        | `79e7e58dd61075e5a1137aebd95120cd3e30630cad1e6c46db82a4fdeb42b7aa` |
| `sliccd-2023-08-01`        | 2000 to 2020           | [2023-08-01.xlsx](https://publichealthscotland.scot/media/21101/2023-08-01_congenitalconditionsinscotland2020_table1_prevalence.xlsx)                                                      | `90b1150e8e0f74c53a1ae9867586fe3af1315d0d8a8696581ee9ea3d83a0dcf4` |
| `sliccd-2023-12-19`        | 2000 to 2021           | [2023-12-19.xlsx](https://web.archive.org/web/20231220003041id_/https://www.publichealthscotland.scot/media/24239/2023-19-12_congenitalconditionsinscotland_table1_prevalence.xlsx)        | `40f146e1d9607ca122d0dfb5cdde71d6f9659e328ae274c6b21584c3b88de879` |
| `sliccd-2025-02-25`        | 2000 to 2021           | [2025-02-25.xlsx](https://publichealthscotland.scot/media/31857/2023-19-12_congenitalconditionsinscotland_table1_prevalence_revision.xlsx)                                                 | `93dddf7add82aee8828ea8c039371d919685007ce6908d339e1fb7e6204bb4c8` |

The [maternal-age workbook from the February 2025 revision](https://publichealthscotland.scot/media/31859/2023-19-12_congenitalconditionsinscotland_table3_maternalage_revision.xlsx) is stored as `2025-02-25-maternal-age.xlsx`, SHA-256 `ae64c69e947fd2e8c4956f786f4cc1e24c0622e7c332a18d4765ab1fcaf53a39`. The sheet `Total No of births` gives all births, including stillbirths, by age at pregnancy end. Its all-ages column includes unknown ages. We use it to check age assumptions for 2000 to 2020. CARDRISS supplies the equivalent figures from 2021.

## Case definition and method

`sliccd-q90` covers Down syndrome (trisomy 21), ICD-10 Q90. The tables count live births at any gestation with a recorded diagnosis during pregnancy or before the first birthday. The year is the calendar year the pregnancy ended. Each observation uses the national table across all maternal ages. For pregnancies ending in 2018, the October 2020 workbook gives 48 live births among 90 cases across all outcomes. [2019 code list](https://web.archive.org/web/20220119162633id_/https://www.isdscotland.org/Health-Topics/Maternity-and-Births/Publications/2019-11-26/2019-11-26-Congenital-Anomalies-in-Scotland-2017-ICD10-Codes.xlsx), [Public Health Scotland, 2000 to 2018](https://publichealthscotland.scot/publications/congenital-conditions-in-scotland/congenital-anomalies-in-scotland-2000-to-2018/).

## Revisions and overlap

The November 2019 and October 2020 workbooks have a sheet for each year. The parser reads the number of live births with Down syndrome from column B and the total live births from the footnote in column A. For example, cell A82 gives 52,942 on the 2017 sheet in the first workbook and 51,315 on the 2018 sheet in the second. [Workbooks by release](#releases).

From October 2021 the parser reads cases from the `Data_table1` sheet behind the year selector. It joins these to the same year's national live births in column C of the `Live and Stillbirths` sheet in that release. The observation cites both cells. Each edition keeps its own row for every year it covers. The first appearance of a year within this series is marked `first_published`. Later appearances are marked `restated`, including those where the count stayed the same.

The August 2023 revision changed the list of codes for congenital conditions and updated the denominators. Its Down syndrome live birth counts agree with the February workbook for all 21 years. In February 2025 Public Health Scotland reissued the December 2023 workbook with a notice that CARDRISS supersedes its 2021 figures. Both workbooks retain the same counts for all 22 years. [August 2023 revision](https://publichealthscotland.scot/publications/congenital-conditions-in-scotland/congenital-conditions-in-scotland-2000-to-2020/), [February 2025 revision](https://publichealthscotland.scot/publications/congenital-conditions-in-scotland/congenital-conditions-in-scotland-2000-to-2021/).

The following birth years changed count between successive linked-records releases. The two revisions listed above left the live birth counts unchanged.

| Release       | Changes in live birth counts by year of pregnancy end                          |
| ------------- | ------------------------------------------------------------------------------ |
| October 2020  | 2012 from 61 to 63, 2016 from 68 to 69                                         |
| October 2021  | 2015 from 53 to 54, 2016 from 69 to 70, 2018 from 48 to 52                     |
| February 2023 | 2016 from 70 to 71                                                             |
| December 2023 | 2001 from 45 to 46, 2002 from 34 to 35, 2011 from 60 to 61, 2016 from 71 to 72 |

CARDRISS uses additional sources and checks the clinical records. For trends, Public Health Scotland recommends switching to [CARDRISS](cardriss.md) in 2021. Differences in case finding affect comparisons across that change. [Public Health Scotland, 2021 to 2022](https://publichealthscotland.scot/publications/congenital-conditions-in-scotland/congenital-conditions-in-scotland-2021-to-2022/).

## Validation of recorded live births

Sebire and colleagues (2026) compared singleton pregnancies in SLiCCD with records enhanced by genetic testing for April 2019 to December 2020. Table S11 reports 70 live births with Down syndrome in both sources, 74 in SLiCCD and 93 in the enhanced records. This gives 75% sensitivity (95% confidence interval 65% to 84%) against the enhanced records. The study identifies possible under-recording in most health boards from 2017. The [trend sensitivity analysis](../../notes/202612061643-register-completeness.md) tests alternative levels before that date. [Study](https://doi.org/10.1016/j.lanepe.2026.101639) and [supplementary table S11](https://ars.els-cdn.com/content/image/1-s2.0-S2666776226000517-mmc1.docx).
