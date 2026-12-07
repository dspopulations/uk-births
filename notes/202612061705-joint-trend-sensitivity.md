> [!NOTE]
> AI-assisted draft by Codex (GPT-6).

# Joint sensitivity of the shared trend and the differences between nations

**Correction, 7 December 2026.** The [period weights and repeated sensitivity analyses](202612071138-recording-changes-within-register-periods.md) supersede the adjustment by elapsed years when the assumed change in recording differs between periods within a nation.

**Correction, 6 December 2026.** The [rebuild and revised trend estimates](202612061725-corrected-denominators-and-trends.md) supersede the numerical results and denominator checks in this note.

The estimated shared trend remained a decline when the share of eligible live births recorded in each register period could rise or fall by up to 1% per year. Across the 10,206 combinations tested, the median decline ranged from 0.13% to 2.35% per year. The baseline decline was 1.27% (95% credible interval from a 3.07% decline to a 0.17% rise). A sustained fall in completeness of about 1.13% to 1.37% per year across all periods would explain the median decline, depending on the maternal-age assumptions and the version of the counts. The registers do not establish that recording fell at that rate. [Baseline model](202612061614-shared-ratio-trend.md) and [evidence on completeness](202612061643-register-completeness.md).

## Shared trend

Each row below uses 42 combinations of seven Morris curves, three ways to allocate grouped births by mother's age, and two versions of the recorded counts. A 1% fall in completeness would take the share recorded from 90% to 89.1% in one year. The table gives the lowest and highest posterior medians and probabilities of decline across the 42 combinations. Each probability describes uncertainty under one combination. We did not assign probabilities to the assumptions or combine their draws.

| Annual change in completeness, the same in every period | Range of estimated shared annual changes | Probability of decline |
| ------------------------------------------------------- | ---------------------------------------: | ---------------------: |
| Falls by 2%                                             |                         +0.64% to +0.89% |             13% to 19% |
| Falls by 1%                                             |                         -0.38% to -0.13% |             57% to 70% |
| Stable                                                  |                         -1.37% to -1.13% |             95% to 97% |
| Rises by 1%                                             |                         -2.35% to -2.10% |    Over 99% throughout |
| Rises by 2%                                             |                         -3.31% to -3.06% |  Over 99.9% throughout |

With stable recording, all 42 credible intervals included zero. A common 1% improvement put all 42 intervals below zero. A common 2% deterioration reversed all 42 medians, though all their intervals still included zero. The largest median decline in the main grid used the steeper Morris curve, the baseline allocation and the latest counts, with recording improving by 1%. The smallest decline in the main grid used the flatter curve, the all-years Scottish allocation and the original counts where matched, with recording worsening by 1%.

## Differences between nations

The main grid lets completeness rise by 1%, stay stable or fall by 1% independently in five register periods. These give 243 recording patterns. For each one we compared the same 42 combinations of curves, allocations and count versions. The shared trend gives the three national log slopes equal weight. To compare nations we subtracted their annual percentage changes in each draw. Negative values mean that the first nation's ratio fell faster or rose more slowly.

| Difference in annual change (percentage points per year) | Baseline median (95% credible interval) | Range of medians across the main grid |
| -------------------------------------------------------- | --------------------------------------: | ------------------------------------: |
| England minus Wales                                      |                  +0.03 (-3.40 to +4.54) |                        -1.95 to +2.05 |
| England minus Scotland                                   |                  -0.19 (-2.36 to +1.35) |                        -2.17 to +1.93 |
| Wales minus Scotland                                     |                  -0.18 (-5.10 to +2.82) |                        -2.17 to +1.86 |

Each pair changed order under some assumptions. Every 95% interval for a comparison involving Wales included zero. England minus Scotland depended on differential recording and on how the model shared information. Suppose England's recording improved by 1% a year, Scotland's worsened by 1% and Wales stayed stable. Adjusting the fitted recorded trends gave England minus Scotland between -2.17 and -2.02 points across the 42 combinations, with every interval below zero. Fitting the same recording pattern while allowing the nations to share information about their **adjusted** trends gave -1.88 to -1.44 points. Every interval then included zero. The data cannot establish which nation had the faster underlying decline.

## How much each choice mattered

For each row we changed only that factor, held the other three fixed, and took the largest span between posterior means over the main grid. The recording row allows all five register periods to vary. The entries are percentage points of annual change. The last column gives the largest span for any of the three national differences.

| Factor varied                         | Shared trend | Largest change in a national difference |
| ------------------------------------- | -----------: | --------------------------------------: |
| Completeness over time                |        1.977 |                                   3.959 |
| Morris risk curve                     |        0.218 |                                   0.026 |
| Allocation within published age bands |        0.007 |                                   0.062 |
| First or latest comparable counts     |        0.018 |                                   0.187 |

The Morris choice affected the shared trend more than it affected national differences because each scenario uses the same age-specific risks in all three nations. Revisions had their largest effect on England minus Scotland. We also compared each joint result with the baseline mean plus the four changes obtained by varying one factor at a time. Across the main grid, this approximation differed from the jointly calculated mean by at most 0.004 points for the shared trend and 0.013 points for any national difference. These figures describe the tested scenarios at the precision of the simulation. They do not establish independence between the sources of error.

## Scottish recording and delayed reports

We also crossed five specific patterns of recording with all 42 combinations. These fits apply the recording pattern to each year's expected recorded count and allow the adjusted national trends to draw on one another. All three national difference intervals included zero in every one of the 210 combinations.

| Assumed recording pattern, with other registers stable unless specified | Range of shared median annual changes |
| ----------------------------------------------------------------------- | ------------------------------------: |
| Scottish linked records fell from 85% to 75% completeness in 2017       |                      -1.06% to -0.81% |
| Scottish linked records fell from 95% to 75% in 2017                    |                      -0.80% to -0.57% |
| Scottish linked records became 1% less complete each year               |                      -0.83% to -0.58% |
| Latest English and Scottish cohorts each 5% less complete               |                      -1.15% to -0.92% |
| England improved by 1% a year and Scotland worsened by 1%               |                      -1.32% to -1.01% |

The late Scottish level comes from a validation study of singleton live births in April 2019 to December 2020. The earlier levels, the date of the drop and its application to all eligible births are assumptions. Each scenario retains a separate level for CARDRISS from 2021. Likewise, in the latest-cohort check the 5% shortfall means additional cases still missed under the chosen publication version. A case added in a restatement already contributes to that count. The analysis cannot identify the overlap between delayed reporting and changes in completeness. [Scottish validation and its limits](202612061643-register-completeness.md#what-the-sources-say).

## Inputs, calculation and checks

All comparisons use the same 40 observations: England in 2015 to 2023, Wales in 2015 to 2020 and Scotland in 2000 to 2024. Each register or case definition has its own level. The annual-age calculation keeps the finest published ages and every band total. The seven curves vary the level, steepness or timing of the age-related rise in risk within the published Morris limits. The three allocations use the study's usual reference, nearby Scottish years or all Scottish reference years. The two count versions use the latest figures or the first publication for the same population and definition where verified. There are 26 matched cohorts, including 12 with changed counts. Both versions use identical counts for the other 14 cohorts, including all six in Wales. [Maternal-age assumptions](202612061635-maternal-age-sensitivity.md) and [count matching](202612061622-effect-of-register-revisions.md).

For each of six fitted recording models we first weighted its draws by the likelihood of the chosen counts at the baseline expectation. We then applied the change in expectation using those same chosen counts. This second step allows for the shift in each register's fitted level and its prior. Using both likelihood ratios gives the joint effect of the counts and the expectation. For the 243 annual recording patterns, we then divided each national growth factor by its assumed change in completeness. We averaged log changes over elapsed years within each register period, excluding the year across a change of method. The two common 2% scenarios use the same calculation. The other five recording patterns use slopes from models fitted with the assumed recording changes already included.

Under stable recording and the latest counts, the joint calculation reproduced all 21 earlier maternal-age scenarios, including their interval limits. Under a common change in recording, the medians and interval limits also matched a direct calculation from each stable-recording scenario. The smallest effective sample size from weighting was 5,950 out of 10,000 draws before allowing for correlation along the chains. As a check, we fitted one combination directly in PyMC: England's recording improved, Scotland's worsened, the counts were the originals where matched, the Morris curve was flatter and the age allocation used all Scottish reference years. The direct fit gave a shared median of -1.04% (-3.10% to +0.53%), compared with -1.01% (-3.12% to +0.60%) from weighting. The direct England minus Scotland median was -1.51 points (-3.90 to +0.41), compared with -1.46 (-3.93 to +0.45). Both methods allowed zero for every national difference. The direct fit had no divergent transitions, a maximum R-hat below 1.002 and a minimum effective sample size above 2,760. The six input fits also passed the study's sampler checks.

Run `uv run python scripts/check_register_completeness.py` to build the six input fits. Then run `uv run python scripts/check_joint_sensitivity.py <completeness-run-directory>`. Run `20261206T170500255438Z` (6 December 2026) used completeness run `20261206T164355499129Z`. Its directory under `output/UKB02-joint/` contains the scenario estimates and intervals, matched-count audit, risk profiles, annual expectations, factor comparisons, weight checks and direct fit. The manifest records the input and code checksums. [Analysis script](../scripts/check_joint_sensitivity.py).
