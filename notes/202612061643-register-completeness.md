> [!NOTE]
> AI-assisted draft by Codex (GPT-6).

# How changing register completeness affects the trends

**Correction, 7 December 2026.** The [period weights and repeated sensitivity analyses](202612071138-recording-changes-within-register-periods.md) supersede the adjustment by elapsed years when the assumed change in recording differs between periods within a nation.

**Correction, 6 December 2026.** The [rebuild and revised trend estimates](202612061725-corrected-denominators-and-trends.md) supersede the numerical results and denominator checks in this note.

If the registers recorded a 1.27% smaller share of eligible live births with Down syndrome each year, that change alone would explain the median shared decline. If recording improved, the underlying decline would have been steeper than the recorded decline. The counts tell us how the recorded ratio changed. They cannot tell us which share of that change came from recording. [Baseline analysis](202612061614-shared-ratio-trend.md).

## Shared trend

Completeness is the share of eligible live births with Down syndrome that reached the register and were recorded as live births. A 1% relative fall would take completeness from 90% to 89.1% in one year. The recorded-to-expected ratio is the underlying ratio multiplied by this share, assuming correct classification. For example, if the recorded ratio falls by 1.27% and completeness falls by 1%, dividing 0.9873 by 0.99 gives an underlying annual fall of about 0.28%. Any constant level of completeness cancels from this calculation.

| Annual change in completeness in every register period | Median adjusted annual change in the ratio | 95% credible interval | Probability of decline |
| ------------------------------------------------------ | -----------------------------------------: | --------------------: | ---------------------: |
| Falls by 2%                                            |                                     +0.74% |      -1.09% to +2.21% |                    16% |
| Falls by 1%                                            |                                     -0.28% |      -2.09% to +1.18% |                    65% |
| Stable                                                 |                                     -1.27% |      -3.07% to +0.17% |                    96% |
| Rises by 1%                                            |                                     -2.25% |      -4.03% to -0.82% |                  99.8% |
| Rises by 2%                                            |                                     -3.21% |      -4.97% to -1.80% |             Over 99.9% |

The 1.27% threshold is the change needed to explain the median. A flat underlying trend is already within the baseline 95% interval. Completeness would fall from 90% to about 70% over 20 years at that threshold. A sustained improvement is also constrained by how close a register started to complete recording. We chose 1% to test changes in either direction on the scale of the historical English linkage comparison below. The 2% scenarios test a larger sustained change. These choices carry no probability weights.

## Differences between nations

We allowed completeness to rise by 1%, stay stable or fall by 1% per year independently in each of five periods. England contributed 2015 to 2017 and 2018 to 2023, on either side of a change in case definition. Wales contributed 2015 to 2020. Scotland contributed the linked records for 2000 to 2020 and CARDRISS for 2021 to 2024. The 243 combinations all used the same 40 counts, years and Morris expectations. [Register counts and matching rules](202612061552-recorded-and-expected-live-births.md).

| Difference in annual change, first nation minus second | Stable recording, median (95% credible interval) | Range of medians across 243 scenarios |
| ------------------------------------------------------ | -----------------------------------------------: | ------------------------------------: |
| England minus Wales                                    |                           +0.03 (-3.40 to +4.54) |                        -1.94 to +2.01 |
| England minus Scotland                                 |                           -0.19 (-2.36 to +1.35) |                        -2.17 to +1.79 |
| Wales minus Scotland                                   |                           -0.18 (-5.10 to +2.82) |                        -2.16 to +1.79 |

All entries are percentage points per year. If completeness changed at the same rate everywhere, the ordering of national trends stayed the same. Different rates of recording could reverse any of the three comparisons. Both comparisons involving Wales included zero in every 95% interval. Wales has only six annual observations. The median recording change needed to explain the England minus Scotland gap is small. England's annual recording growth factor would have to be 0.19% lower than Scotland's. The 95% interval for this threshold is -2.37% to +1.37%.

England minus Scotland was more sensitive. For example, if England's recording improved by 1% each year and Scotland's worsened by 1%, with Wales stable, England's adjusted ratio fell faster by a median of 2.17 points per year (95% interval for England minus Scotland, -4.32 to -0.63). A separate fit let the nations share information about their trends **after** allowing for those differences in recording. That gave -1.87 points (-4.34 to +0.24). Evidence of a difference therefore depends on both the assumed recording changes and how the model shares information.

A fall in just one period also matters. A 1% annual fall confined to the earlier English series gave a median shared change of -1.18%, compared with -1.04% if confined to the later English series. The corresponding figures were -0.94% for CARIS, -0.99% for the Scottish linked records and -1.23% for CARDRISS. Scotland's linked records contribute 20 within-method annual changes, compared with three for CARDRISS.

## What the sources say

**England.** Doidge and colleagues linked NDSCR records to English hospital records for 1998 to 2013. They estimated that the register identified 74% to 88% of live birth cases across those years. Prevalence rose by an estimated 0.4% per year in the register alone and fell by 0.1% per year in their linked analysis. This gives a historical comparison for the scale of recording changes. NCARDRS subsequently reported less complete pregnancy outcome data in its newer regions in 2015 to 2017. Neither study supplies an annual live birth completeness correction for NCARDRS in 2015 to 2023. [Doidge et al. (2020)](https://ijpds.org/article/view/1157) and [NCARDRS 2017, chapter 5](https://assets.publishing.service.gov.uk/media/5d3ecbc340f0b604e09fd940/NCARDRS_congenital_anomaly_stats_2017.pdf#page=26).

**Wales.** CARIS combines reports from clinicians with other sources, including genetic tests, and checks the data each year. Each of the six verified annual counts comes from the same 2022 release. We found no annual validation series for the share of eligible Welsh live births recorded in these years. [Public Health Wales, April 2026](https://phw.nhs.wales/knowledge-article/about-caris/how-caris-works/) and [Welsh releases](../data/sources/caris.md).

**Scotland.** Sebire and colleagues compared the linked records with records enhanced by genetic testing. Of 93 singleton live births with Down syndrome in the enhanced records from April 2019 to December 2020, 70 appeared with that diagnosis in both sources. The estimated share found was 75% (95% confidence interval 65% to 84%). Of 74 live births identified by the routine records, 70 were confirmed in the enhanced records. The authors describe a change in neonatal reporting in 2002 and diagnostic coding problems in most health boards from 2017. The validation gives one late-period estimate. It cannot establish how complete the earlier records were or how quickly recording changed. [Sebire et al. (2026)](https://doi.org/10.1016/j.lanepe.2026.101639) and [supplementary table S11](https://ars.els-cdn.com/content/image/1-s2.0-S2666776226000517-mmc1.docx).

The older Scottish source recorded 45 live births in 2021, compared with 52 in the later CARDRISS release. This overlap shows that the two methods gave different counts. A single overlap year cannot estimate a trend in either method's completeness. The model keeps their levels separate. Similarly, a revision shows how many records a later release added or removed. Cases missed by both releases remain unknown. [Scottish source comparison](../data/sources/cardriss.md#revisions-and-overlap) and [revision analysis](202612061622-effect-of-register-revisions.md).

## Checks for changes concentrated in particular years

We used the Scottish validation to test a drop in recording confined to the linked records. We assumed 75% completeness across 2017 to 2020, then compared two earlier levels, 85% and 95%. Both the earlier level and the timing of the drop are assumptions. Extending a study of singleton live births in 2019 and 2020 to all eligible live births over four years is also an assumption. The CARDRISS years retained their own level. If the older register was equally incomplete throughout, its shortfall would have no effect on its trend.

| Scottish linked records before and from 2017 | Shared annual change (95% credible interval) | Scottish annual change (95% credible interval) |
| -------------------------------------------- | -------------------------------------------: | ---------------------------------------------: |
| Stable completeness                          |                    -1.27% (-3.07% to +0.17%) |                      -1.01% (-2.01% to -0.02%) |
| 85% to 75%                                   |                    -0.94% (-2.82% to +0.44%) |                      -0.53% (-1.56% to +0.50%) |
| 95% to 75%                                   |                    -0.69% (-2.73% to +0.79%) |                      -0.11% (-1.15% to +0.96%) |

Both drops bring Scotland's estimated trend closer to zero. In both fits all three 95% intervals for differences between nations included zero.

A different check assumed the latest English cohort (2023) and Scottish cohort (2024) each had 5% lower completeness than earlier cohorts under the same method. CARIS stayed fixed because the Welsh annual counts came from a historical presentation. The shared change was -1.04% per year (-2.75% to +0.38%). All three intervals for national differences included zero. In a separate fit assuming a 1% annual fall only in the Scottish linked records, the shared estimate was -0.72% (-2.79% to +0.74%). Both checks pool the adjusted national trends.

## Calculation and checks

For the 243 scenarios we first fitted the recorded rates with the study's UKB02 model. We divided each draw of a nation's annual growth factor by the assumed annual growth factor for recording in each register period. For nations with two periods we averaged the adjusted log changes over years within each period. For example, the two English periods contribute two and five year-to-year comparisons. We excluded the year crossing each change of method. The shared trend gives the three nations equal weight on the log scale. The national differences subtract their annual percentage changes in each draw. This procedure retains the baseline model's assumptions about the similarity of the **recorded** trends. [Model specification](../docs/models/README.md#ukb02-assumptions).

In the direct fits we instead included the assumed recording pattern in the mean recorded count. Each register level absorbed any constant undercount. We kept the original expected births, likelihood and priors and fitted one adjusted slope per nation. The relative recording factors in the saved observations have geometric mean one within each register period. A factor of one means typical recording for that period. None of these fits estimates how many cases the registers missed. The intervals describe uncertainty conditional on the recording assumption and do not cover changes in false diagnoses.

All six direct fits used four chains of 2,500 retained draws. None had a divergent transition. Across the fits the largest R-hat was below 1.002 and the smallest effective sample size exceeded 2,850. The stable-recording scenario reproduced the baseline trend and all three national comparisons. We also checked the adjusted annual changes against the growth from the first to the last year of each period.

Run `uv run python scripts/check_register_completeness.py` to reproduce the calculations. Run `20261206T164355499129Z`, 6 December 2026, saved the full results under `output/UKB02-completeness/`. In `sensitivity.csv`, the five definition columns give the assumed relative change in completeness in percent per year. `thresholds.csv` gives the recording changes required for a flat shared trend or equal trends in two nations. For a pair, its threshold is the first nation's annual recording growth factor divided by the second's, expressed as a percentage change. Each direct fit has its own observations, draws, intervals and manifest. [Analysis script](../scripts/check_register_completeness.py).
