> [!NOTE]
> AI-assisted draft by Codex (GPT-6).

# How revisions affect the shared trend and differences between nations

**Correction, 6 December 2026.** The [rebuild and revised trend estimates](202612061725-corrected-denominators-and-trends.md) supersede the numerical results and denominator checks in this note.

Replacing the earliest comparable counts with the latest restatements moved the median shared change from -1.26% to -1.27% per year. Its 95% credible interval was -2.92% to +0.15% with the original counts and -3.07% to +0.17% with restatements. Both fits gave a 96% probability that the recorded-to-expected ratio declined. The largest shift in a median national contrast was for England minus Scotland, from -0.08 to -0.19 percentage points per year. All three contrasts included zero under both versions. [Shared trend model and first fit](202612061614-shared-ratio-trend.md).

## Which counts could be matched?

Among the 40 annual observations in the model, 26 had both a first publication and a restatement for the same register, population, case definition, outcome and birth year. Twelve counts rose and 14 were repeated unchanged. For the other 14 observations, both fits use the same count. The original scenario is therefore a change to the 26 matched observations within the full study series. It draws on several publication dates. [Register observations by release](../data/register-observations.csv).

| Series                                | Paired years | Years with a change | First count summed over paired years | Latest count summed over paired years | Increase |
| ------------------------------------- | -----------: | ------------------: | -----------------------------------: | ------------------------------------: | -------: |
| England, NCARDRS                      |            2 |                   2 |                                1,424 |                                 1,444 |       20 |
| Scotland, linked records through 2020 |           21 |                   7 |                                1,120 |                                 1,134 |       14 |
| Scotland, CARDRISS from 2021          |            3 |                   3 |                                  145 |                                   149 |        4 |

**England.** The same national series rose from 731 to 746 in 2018 and from 693 to 698 in 2022. For 2019 to 2021, the first publications also covered the Crown Dependencies, while the restatements cover residents of England. We held the England-only figures fixed in both fits. The other four English years had a single national version for the selected case definition. [NCARDRS coverage and release history](../data/sources/ncardrs.md#original-and-restated-live-birth-counts).

**Scotland.** The linked-record changes were +1 in 2001, +1 in 2002, +1 in 2011, +2 in 2012, +1 in 2015, +4 in 2016 and +4 in 2018. CARDRISS revised 2021 from 51 to 52, 2022 from 53 to 54, and 2023 from 41 to 43. Its 2024 count had one version. We compared 2021 within CARDRISS. The predecessor's count of 45 in the same year came from a different method. [Scottish linked records](../data/sources/sliccd.md#revisions-and-overlap) and [CARDRISS](../data/sources/cardriss.md#revisions-and-overlap).

**Wales.** The six annual counts for 2015 to 2020 each have one verified release. Their earlier publication history is unknown. Both fits use the same six counts. CARIS also published updated copies of pooled counts, but those figures cannot identify revisions by birth year. [Welsh releases and limits](../data/sources/caris.md#versions-and-missing-years).

## Trends and national differences

Both fits used the same expected births from mothers' ages, years of observation, priors and register breaks. England has a change of level in 2018 and Scotland in 2021. The shared trend gives the three national log slopes equal weight. The estimates below are posterior medians with the middle 95% of draws in parentheses. The annual trends are relative percentage changes in the ratio. The national comparisons subtract the second nation's annual percentage change from the first in each draw.

| Annual change |  Original where matched |                  Latest |
| ------------- | ----------------------: | ----------------------: |
| Shared        | -1.26% (-2.92 to +0.15) | -1.27% (-3.07 to +0.17) |
| England       | -1.24% (-2.96 to +0.43) | -1.32% (-3.14 to +0.28) |
| Wales         | -1.34% (-5.49 to +1.93) | -1.34% (-5.98 to +1.84) |
| Scotland      | -1.11% (-2.12 to -0.09) | -1.01% (-2.01 to -0.02) |

| Difference in annual change (percentage points) | Original where matched |                 Latest |
| ----------------------------------------------- | ---------------------: | ---------------------: |
| England minus Wales                             | +0.05 (-3.28 to +4.37) | +0.03 (-3.40 to +4.54) |
| England minus Scotland                          | -0.08 (-2.01 to +1.62) | -0.19 (-2.36 to +1.35) |
| Wales minus Scotland                            | -0.13 (-4.49 to +3.01) | -0.18 (-5.10 to +2.82) |

The probability that the highest and lowest national rates differed by more than two percentage points per year rose from 25% to 28%. The two-point threshold is the same illustrative threshold used in the first fit. Wales can show a change in its estimates and intervals even with identical counts because the model shares information across nations.

## Why the shared trend moved so little

The larger English addition was in 2018, at the start of the later English series. Several Scottish additions came late in the linked-record period. To isolate the contributions, we switched one nation's counts at a time and estimated the change in the posterior **mean** annual rate. Moving only England from its original to its latest comparable counts, with Scotland at its latest counts, shifted the shared mean by -0.083 percentage points per year. Moving only Scotland to its latest counts, with England at its latest counts, shifted it by +0.067. Moving both together shifted it by -0.015. These one-nation checks use different baselines, so their contributions need not add exactly.

To resolve changes this small, we also evaluated how well the original counts fitted each draw of the model fitted to the latest counts. We weighted each draw by the likelihood of the original counts divided by that of the latest counts. The priors, exposures and all other inputs are identical. This allows both means to use the same draws and reduces the simulation noise in their difference. For the full comparison, the weights had an effective size of 7,035 out of 10,000 draws before allowance for correlation along the chains. The simulation standard error of the shared mean shift was 0.007 percentage points, estimated from consecutive batches within each chain. The credible intervals in the tables come from the two direct fits. They describe uncertainty about the trends under each version. [Calculation of the shifts](../scripts/summarise_ratio_revisions.py).

## Checks and limits

Dropping the three English years with different original coverage left the same 37 observations in each fit. The median shared change moved from -1.36% to -1.38% per year. The England-minus-Scotland median moved from -0.18 to -0.38 percentage points, and all three national difference intervals still included zero. The revision check covers changes seen in the releases held by the study. It cannot establish how much the latest years will change in future releases or whether reporting in Wales has changed.

Run `uv run python scripts/check_ratio_revisions.py` to rebuild the audit and all four fits. Run identifier `20261206T162511661780Z`, 6 December 2026. Each fit used four chains of 2,500 retained draws. Across the four fits the largest R-hat was below 1.002, the smallest effective sample size exceeded 3,480 and there were no divergent transitions. The run directory contains `count-audit.csv` with the release and table location for each matched value, `revision-shifts.csv` with the main comparisons, and the corresponding tables for the restricted analyses. Its manifests identify the inputs, code, package versions and sampler diagnostics. [Fit script](../scripts/check_ratio_revisions.py) and [model assumptions](../docs/models/README.md#ukb02-assumptions).
