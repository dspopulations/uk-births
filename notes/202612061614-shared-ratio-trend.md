> [!NOTE]
> AI-assisted draft by Codex (GPT-6).

# A shared trend in the recorded-to-expected ratio

**Correction, 6 December 2026.** The [rebuild and revised trend estimates](202612061725-corrected-denominators-and-trends.md) supersede the numerical results and denominator checks in this note.

The recorded-to-expected ratio most likely fell across England, Wales and Scotland. The estimated shared change was -1.27% per year, with a 95% credible interval from -3.07% to +0.17%. The probability of a decline was 96%. The annual counts give little evidence that any two nations changed at different rates. The largest differences still compatible with the data involve Wales, which has only six annual observations. [Annual counts and sources](202612061552-recorded-and-expected-live-births.md).

| Series   | Years contributing        | Annual change | 95% credible interval | Probability of decline |
| -------- | ------------------------- | ------------: | --------------------- | ---------------------: |
| Shared   | All 40 nation-years below |        -1.27% | -3.07% to +0.17%      |                    96% |
| England  | 2015 to 2023              |        -1.32% | -3.14% to +0.28%      |                    95% |
| Wales    | 2015 to 2020              |        -1.34% | -5.98% to +1.84%      |                    87% |
| Scotland | 2000 to 2024              |        -1.01% | -2.01% to -0.02%      |                    98% |

Each change is relative to the previous year's ratio within a register period. For example, a 1.27% fall would take a ratio of 0.450 to about 0.444 in one year. The shared change gives each of the three nations equal weight on the log scale. A nation's estimate draws on the other series to the extent that their rates appear similar. This matters most in Wales, where the estimate using Welsh data alone was -3.2% per year, with an interval from -10.6% to +5.0%. [Separate national fits](202612061600-national-ratio-trends.md).

![Median annual changes and 95% credible intervals for the shared trend and each nation. All three intervals for differences between nations cross zero.](figures/202612061614-shared-ratio-trend.png)

## Did the national rates differ?

For each draw from the fitted model, we subtracted one nation's annual percentage change from another's. A positive difference means the first nation's ratio rose faster or fell more slowly. The table gives medians and equal-tailed intervals for those differences.

| First nation minus second | Difference in annual change (percentage points) | 95% credible interval (percentage points) |
| ------------------------- | ----------------------------------------------: | ----------------------------------------- |
| England minus Wales       |                                           +0.03 | -3.40 to +4.54                            |
| England minus Scotland    |                                           -0.19 | -2.36 to +1.35                            |
| Wales minus Scotland      |                                           -0.18 | -5.10 to +2.82                            |

For example, the Welsh annual rate of change could be about five percentage points below Scotland's or about three points above it. The median gap between the highest and lowest of the three national rates was 1.12 percentage points per year. There was a 28% probability that at least one pair differed by more than two points. Two points is an illustrative yardstick. This fit cannot establish that the rates are equal.

## What the comparison allows for

The model uses one live birth count for each nation and year. The mean count equals the Morris expectation from mothers' ages multiplied by the fitted ratio. The negative binomial distribution allows for year-to-year variation in counts. Each nation has its own constant annual rate. The fitted level can change when England began including partial trisomies in 2018 and when Scotland switched to CARDRISS in 2021. The annual rates therefore reflect changes within each method. The model cannot separate the effect of a register change from other changes at the same date. [Model specification](../docs/models/README.md#ukb02-assumptions) and [register definitions](202612061552-recorded-and-expected-live-births.md#coverage-and-changes-in-the-registers).

The expectation describes live births in the absence of prenatal screening and selective termination. The intervals treat that expectation as fixed. They do not cover uncertainty in the maternal-age risk curve, incomplete recording or future revisions. Scotland uses year of registration for expected births and year of delivery for recorded births. England and Scotland contribute observations outside the six common years, so an annual rate that itself varies over time can affect the national comparison. The overlapping Welsh totals beginning in 1998 and the joint England and Wales diagnosis-year series beginning in 1989 cannot supply additional annual birth cohorts for this fit. [Calculation of expected births](../docs/data-preparation.md#expected-live-births-with-down-syndrome) and [period matching](../docs/data-preparation.md#recorded-to-expected-ratios).

## Sensitivity to the years and the amount of sharing

Using only 2015 to 2020 gives 18 counts, six per nation. The estimated shared change is steeper at -3.65% per year, with a wider 95% interval from -7.38% to +0.05%. All three intervals for differences between nations still include zero. Scotland's longest series therefore helps determine the precision of the main estimate. The full-period result should not be read as a rate that applied in every six-year period.

With only three nations, the data say relatively little about how different their slopes can be. Widening the prior for differences moved the shared estimate from -1.27% to -1.29% and increased the probability of a gap larger than two percentage points from 28% to 36%. Narrowing it gave -1.19% per year and a 10% probability of such a gap. The narrower prior gave a shared 95% interval just below zero (-2.41% to -0.04%). All pairwise intervals still included zero under both priors. Under the main prior, the probability of a gap over two points was 59% before fitting and 28% after fitting. The counts favour smaller differences, but the probability of a sizeable gap depends on the prior.

England in 2023 used slightly different totals for all live births in the register and in the maternal-age data. Delayed birth registrations affected Scotland in 2020. Omitting those two observations gave a shared change of -0.94% per year (-2.86% to +0.56%). Each pairwise interval still included zero. [Source and denominator checks](202612061552-recorded-and-expected-live-births.md#coverage-and-changes-in-the-registers).

## Checks on the estimates

Before fitting, the middle 95% of simulated counts in 2017 were about 333 to 1,853 for England, 12 to 76 for Wales and 10 to 282 for Scotland. The three registers recorded 704, 27 and 46. After fitting, 39 of 40 counts fell inside their year-specific 95% predictive intervals. Scotland recorded 72 in 2016, one above its upper limit of 71. These checks use the same years as the fit. A separate test simulated three known slopes and a register change. It recovered the shared log slope to within 0.005 per year and correctly identified the direction of the simulated difference between Wales and Scotland. [Recovery test](../tests/test_ukb02.py).

Each of the five fits used four chains with 2,500 retained draws per chain. The largest R-hat was below 1.003, the smallest effective sample size exceeded 3,050 and none of the five reported fits had a divergent transition. An earlier run with the wider prior had one divergent transition. The reported wider-prior fit used smaller sampler steps and passed the same checks as the other fits.

Run identifier `20261206T161738451246Z`, 6 December 2026. The [fit script](../scripts/fit_shared_ratio_trend.py) saves tables for each scenario, posterior draws and a manifest of inputs, package versions and diagnostics. The [figure script](../scripts/plot_shared_ratio_trend.py) takes the scenario directory and the output image path.
