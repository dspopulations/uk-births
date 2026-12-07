> [!NOTE]
> AI-assisted draft by Codex (GPT-6).

# How the recorded-to-expected ratio changed over time

**Correction, 6 December 2026.** The [rebuild and revised trend estimates](202612061725-corrected-denominators-and-trends.md) supersede the numerical results and denominator checks in this note.

The estimated ratio fell by 1.5% per year in England, 3.2% in Wales and 0.9% in Scotland within periods when each register used the same method. All three 95% credible intervals include zero change. Scotland has the longest series and the narrowest interval. Wales has six annual counts and the widest interval. The periods differ, which limits comparisons between nations. [Annual observations and sources](202612061552-recorded-and-expected-live-births.md).

| Nation   | Birth years  | Annual counts | Estimated change per year | 95% credible interval | Probability of a decline |
| -------- | ------------ | ------------: | ------------------------: | --------------------- | -----------------------: |
| England  | 2015 to 2023 |             9 |                     -1.5% | -3.6% to +0.6%        |                      92% |
| Wales    | 2015 to 2020 |             6 |                     -3.2% | -10.6% to +5.0%       |                      78% |
| Scotland | 2000 to 2024 |            25 |                     -0.9% | -2.0% to +0.1%        |                      96% |

The change is relative to the previous year's ratio. For example, a 1.5% fall from 0.450 gives 0.443 the following year if the register uses the same method. The estimates are medians. Each interval contains the middle 95% of values for the annual change given the data and model. The probability of a decline is the proportion of draws in which the trend is below zero.

![Recorded and fitted annual ratios by nation. Wales has the widest band of uncertainty. Separate lines mark the changes of method in England and Scotland. Each panel spans the years available in that nation.](figures/202612061600-national-ratio-trends.png)

## Which counts inform the trend

The fit uses one national recorded live birth count per year, paired with the expected count from the corrected Morris maternal-age curve. This expectation describes live births in the absence of prenatal screening and selective termination. England uses the national series from the 2017 and 2023 releases of NCARDRS. Wales uses the six annual CARIS screening-table counts. Its totals from 1998 onwards cover overlapping years and include revisions. Scotland uses the latest linked-record counts through 2020 and CARDRISS from 2021. The England and Wales series beginning in 1989 dates cases by diagnosis and gives one count for both nations. The first separate national trend therefore begins in Scotland in 2000. [Comparison data](../data/recorded-to-expected.csv) and [Morris calculation](../docs/data-preparation.md#expected-live-births-with-down-syndrome).

UKB05 estimates a constant percentage change per year separately for each nation. The recorded counts can vary from year to year around the fitted trend. England's case definition broadened in 2018 to include partial trisomies. Scotland adopted CARDRISS in 2021. A new level at each change allows each nation's trend to draw on changes within either period without making the line pass through the break. The fit holds each year's expected births fixed. Its intervals omit uncertainty in the Morris curve, the distribution of ages within published bands and later register revisions. Changes in the ratio cannot on their own establish how screening, pregnancy outcomes or case finding changed. [Model and priors](../docs/models/README.md#ukb05-assumptions).

## How much the changes of method matter

At the change of definition in England, the fitted ratio in 2018 was 5.7% higher than continuation of the earlier trend would predict (95% interval -6.0% to +18.5%). For Scotland in 2021 the corresponding difference was +5.2% (-14.4% to +29.9%). These intervals allow both rises and falls. The fitted differences include anything else that changed at the same time. Scotland's registers both reported 2021, with 45 babies in the linked records and 52 in CARDRISS. The main fit counts that year once, using CARDRISS. [English definitions](../data/sources/ncardrs.md) and [Scottish overlap](../data/sources/cardriss.md).

A second fit allowed the annual trend itself to change at each break. The recent Scottish series has only four annual counts. On their own they are compatible with a fall of about 12% per year or a rise of about 10%. Most of the information about Scotland's longer trend comes from the earlier linked records.

| Nation and method                    | Birth years  | Change per year | 95% credible interval |
| ------------------------------------ | ------------ | --------------: | --------------------- |
| England, full trisomy 21             | 2015 to 2017 |           -1.4% | -7.5% to +5.3%        |
| England, including partial trisomies | 2018 to 2023 |           -1.5% | -3.8% to +0.9%        |
| Scotland, linked records             | 2000 to 2020 |           -0.9% | -2.0% to +0.1%        |
| Scotland, CARDRISS                   | 2021 to 2024 |           -1.4% | -12.1% to +10.4%      |

Two further checks tested the influence of specific choices. England's 2023 register and maternal-age data use slightly different total births. Excluding 2023 gave -1.2% per year (-3.9% to +1.6%). Scotland's expected births are dated by registration and include non-resident mothers, while the published CARDRISS counts require Scottish residence. Excluding 2020, when registration was delayed, gave -0.6% per year (-1.7% to +0.5%). Doubling the prior standard deviation for the annual change on the log scale gave -1.5% for England, -3.6% for Wales and -0.9% for Scotland. Each interval still included zero. [Denominator checks by nation](202612061552-recorded-and-expected-live-births.md#coverage-and-changes-in-the-registers).

## Checks on the estimates

Before fitting, simulations from the priors put the middle 95% of counts for 2017 at 331 to 1,794 in England, 12 to 76 in Wales and 12 to 319 in Scotland. The recorded counts were 704, 27 and 46. The priors allow a wider spread than the observations, particularly far from a register period's midpoint. A separate test simulated known declining, flat and rising trends with a change of level. The fit recovered all three annual log slopes within 0.005 of their known values. [Recovery test](../tests/test_ukb05.py).

After fitting, all 40 observed counts lay inside their own 95% predictive intervals. For England, Wales and Scotland respectively, 84%, 43% and 48% of simulated series showed as much scatter around the trend as the observations. The corresponding proportions for similarity between neighbouring years within a method were 33%, 42% and 66%. England's observations show less scatter than most simulated series. These are checks on the same years used to fit the model.

Each fit used four chains of 2,000 retained draws after 1,200 tuning steps per chain. Across all four fits the largest R-hat was below 1.002, the smallest effective sample size exceeded 5,100, and no chain had a divergent transition. These checks assess whether the chains explored the same range of parameter values. [Guide to sampler diagnostics](https://mc-stan.org/learn-stan/diagnostics-warnings.html).

First run on 6 December 2026, identifier `20261206T160315485963Z`. To reproduce the fits, run `uv run python scripts/fit_ratio_trends.py`. The script saves each scenario separately under `output/UKB05/<timestamp>/`. The file `annual-change-percent.csv` gives the trend estimates, `annual-fit.csv` gives the fitted ratios by year, and `manifest.json` identifies the exact input, code and package versions. [Fit script](../scripts/fit_ratio_trends.py).
