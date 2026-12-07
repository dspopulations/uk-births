> [!NOTE]
> AI-assisted draft by Codex (GPT-6).

# Public Health Scotland pregnancy screening statistics

Record dated 7 December 2026. The source identifier is `phs-screening`.

## What the source counts

Public Health Scotland (PHS) links antenatal bookings, screening results, diagnostic tests and pregnancy outcomes. The four workbooks below describe women with singleton pregnancies who booked in Scotland from 1 April 2019 to 31 March 2023. PHS split the 2020/21 booking cohort at 28 September 2020, when the screening offer changed. This gives five cohorts. The [paper's evidence table](../../notes/202612071350-screening-diagnoses-and-outcomes.md#scotland-before-and-after-the-change-in-offer) uses these cohorts to compare testing before and after the change. They are dated by booking and can include pregnancies ending in a later year. [PHS revised release](https://publichealthscotland.scot/publications/pregnancy-screening-for-down-s-syndrome-edwards-syndrome-and-patau-s-syndrome-in-scotland/pregnancy-screening-for-down-s-syndrome-edwards-syndrome-and-patau-s-syndrome-in-scotland-1-april-2019-to-31-march-2023-revision/).

## Terms

PHS licenses its public information under the Open Government Licence v3.0. It excludes images, logos and material credited to other copyright holders. These four workbooks contain data and text. We found no images, logos or third-party copyright credits in them and retain the files unchanged. [PHS reuse terms](https://publichealthscotland.scot/contact-us/permission-to-reproduce-our-content/) and [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).

## Release and files

Release `phs-screening-2026-05-12`, published 12 May 2026. On 7 December 2026 we compared fresh downloads from the release with the copies used for the paper and verified identical SHA-256 checksums. The filenames below match those in [the archived release directory](../raw/phs-screening/2026-05-12/).

| Supporting table                    | Published workbook                                                                                       | SHA-256                                                            |
| ----------------------------------- | -------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------ |
| 1. First-line coverage              | [t1_coveragefirstline.xlsx](https://publichealthscotland.scot/media/38714/t1_coveragefirstline.xlsx)     | `f2f2c4772e98f1fd723f8e1a511de8acc18b2b489e4f54c13d0e5103f36e4197` |
| 3. Second-line coverage             | [t3_coveragesecondline.xlsx](https://publichealthscotland.scot/media/38716/t3_coveragesecondline.xlsx)   | `8b1f8fde847a512470b8e93fd6ae1fd8cd049c589a2b687da6c738fc08c2dac4` |
| 5. Invasive prenatal diagnosis      | [t5_ipds.xlsx](https://publichealthscotland.scot/media/38718/t5_ipds.xlsx)                               | `b3ca92b9e0998360f3ca78c98f5aa81f836237a177266f6f2722cc472079b950` |
| 7. Confirmed diagnoses and outcomes | [t7_babieswith_ds_es_ps.xlsx](https://publichealthscotland.scot/media/38720/t7_babieswith_ds_es_ps.xlsx) | `f318766b812713abdc52144e5c664799f6aff6039042472e44c8e4ba4b198627` |

## Definitions and revision

For first-line coverage, PHS identified women likely to be eligible. The pregnancy had to be ongoing and the woman resident in Scotland at 11 weeks, with booking before 20 weeks and the number of babies recorded as one or missing. In the revision, PHS also included women whose records failed those criteria if it could link a screening result to that singleton pregnancy. The denominator for second-line coverage is women with any higher-chance first-line result. A second-line test failure counts as an available result. [Revised report, p. 27, footnote xxiii](https://publichealthscotland.scot/media/38726/2026-05-12_pregnancyscreening_ds-es-ps_mainreport_final.pdf#page=28) and [supporting table 3, Notes](https://publichealthscotland.scot/media/38716/t3_coveragesecondline.xlsx).

The May 2026 release revised the 24 June 2025 publication. PHS added outcomes for 2022/23 and updated earlier outcomes from the congenital condition register. Table 7 counts genetically confirmed Down syndrome. Confirmation can follow birth or pregnancy loss. [Revised report, introduction](https://publichealthscotland.scot/media/38726/2026-05-12_pregnancyscreening_ds-es-ps_mainreport_final.pdf#page=8).

## Reproducing the comparison

In the five sheets used here, columns B to F are the five booking cohorts. The paper uses rows 7, 13 and 16 of sheet 1.1, rows 13 and 14 of sheet 3.1, rows 10, 13 and 36 of sheet 5.1, row 11 of sheet 7.4 and rows 11 to 14 of sheet 7.5. In sheet 3.1, B14 has the code `[z1]` because second-line screening was outside the programme in 2019/20.

The before-and-after rate counts women who had an invasive test following a qualifying final screen, per 10,000 women who booked with a singleton pregnancy. Use row 13 of sheet 5.1 for the numerator and row 7 for all bookings. Compare column B (2019/20) with column F (2022/23). Mothers could also have had a reason for testing other than their screening result. [Supporting table 5, Notes and sheet 5.1](https://publichealthscotland.scot/media/38718/t5_ipds.xlsx).

Run `uv run pytest tests/test_phs_screening.py` from the repository root to check the four file hashes, all five cohort columns in the evidence table and the quoted rates against the workbooks.
