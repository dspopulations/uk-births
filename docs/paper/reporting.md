> [!NOTE]
> AI-assisted draft by Codex (GPT-6). AI-assisted revision by Claude Code (Opus 5.5). AI-assisted revision by Claude Code (Opus 5.6).

# Reporting and independent review

The [GATHER checklist](https://www.who.int/publications/m/item/gather-checklist) covers estimates assembled from several sources across populations and time. Use this map with the study files in the reviewer archive.

| Topic                                         | Where to check it                                                                                                                                                                                                            |
| --------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Indicator, geography, population and years    | Paper objectives and methods. Supplementary Tables 1 to 3 distinguish delivery and diagnosis cohorts. The prenatal outcome section and Supplementary Table 10 describe the Scottish booking cohorts.                         |
| Sources, eligibility, access and extraction   | `data/readme.md`, `docs/data-preparation.md` and the individual records in `data/sources/`. The records identify publishers, definitions, dates, licences and release files.                                                 |
| Source quality and bias                       | Supplement sections on register coverage, recording assumptions, the change of Scottish register, historical comparisons and unknown outcomes.                                                                               |
| Estimation, adjustments and alternatives      | Paper methods, supplement, and the technical report chapters on historical estimates and the modern models. The unrounded projection table identifies each separate scenario.                                                |
| Uncertainty and model assessment              | Supplement section on checks on key comparisons. The technical report gives prior predictions, simulated-data recovery, sampler checks and limits of future projections. Run manifests record the samples and versions used. |
| Access to code, inputs and estimates          | Reproduction instructions, dated archive, model inputs and unrounded outputs. Provide a reviewer-accessible copy or permanent identifier when sharing externally.                                                            |
| Comparisons, interpretation and limitations   | Paper Discussion and Supplementary Tables 11 to 17. Tables 16 and 17 compare regional EUROCAT rates with Great Britain estimates and test five-year averages against de Graaf and colleagues' UK chart.                      |
| Funding, affiliations and competing interests | For the authors to settle at submission.                                                                                                                                                                                     |

## Checks for an independent reader

1. Trace the UK estimates for 2015–2020 and 2021–2023 from `output/uk-reductions/register-completeness/uk-births.csv`. Select the reference scenario and the pooled rows. Divide each estimated UK total by the full period's birth denominator before multiplying by 10,000.
2. For 2014, compare the two published overlap periods in `english-2014-adjustments.csv` in the same directory. Check that the 671 English cases were dated by diagnosis and that the Scottish count was dated by pregnancy end.
3. Rebuild the exhibits and compare the tabulated values with the distributed versions. Follow the source records for any restricted original. Inspect the PDF tables and figures after rendering.
4. Ask a register specialist to check the case definitions, timing and transfer assumptions. Seek input from people with Down syndrome and families on the interpretation and language. Record reviews once they have occurred.

## Checks on the first three fits, 8 December 2026

A rebuild in a fresh Python environment from the unpacked reviewer archive reproduced the four historical data tables, the ONS age extract and the eleven generated manuscript table files byte for byte. All 23 historical analysis CSVs also matched the distributed run. A separate calculation from national inputs gave 944.780 and 869.730 births per year for the two recent periods. The projected all-birth totals agreed with the ONS UK summary in each of the ten principal projection years. All three model fits produced the same posterior draws in the fresh environment. All projection CSVs and both generated technical report tables matched. The manuscript and supplement also rendered from the archive. Codex ran these checks. External scientific and community review remains open.

## Scottish overlap check, 8 December 2026

Codex refitted the three models and recording scenarios described above and added a fourth fit with the two overlapping Scottish counts omitted. All four passed the sampler checks. The simulated-data tests recovered a decline before 2019 and a rise afterwards. The [dated analysis note](../../notes/202612081048-scottish-overlap.md) gives the comparison. The projection tables in the report now read the intervals from the unrounded outputs for each scenario.

## Coverage of the rebuild check, 8 December 2026

The fresh rebuild of the first three fits covered the main summary table and Supplementary Tables 1 to 10. Commit `31d9182` later added Supplementary Tables 11 to 17. That rebuild did not cover them.

## Repeat of the exhibit scripts and refit, 23 December 2026

Claude Code (Opus 5.6) reran the seven exhibit scripts in a copy of the checkout. Every generated table, including Supplementary Tables 11 to 17, matched the committed file byte for byte. Figures 1 and 2 also matched. Text in Figure 3 moved by a few pixels, with the same data and labels. We replaced the committed figure. This was not a rebuild from the unpacked archive in a fresh environment. [Repeat the rebuild from the archive and record the result.]

Claude Code (Opus 5.6) then refitted the four recent models with PyMC 6.5.1 and rebuilt the report's exhibits. All four fits passed the sampler checks. The [refit note](../../notes/202612231840-refit-with-pymc-6-5.md) compares the projections with the earlier run.
