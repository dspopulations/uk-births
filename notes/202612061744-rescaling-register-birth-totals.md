> [!NOTE]
> AI-assisted analysis by Codex (GPT-6).

# How much do the Welsh and Scottish birth totals affect the trends?

Using each register's total live births made the estimated shared annual change in the recorded-to-expected ratio 0.014 percentage points more negative. The posterior mean moved from -1.305% to -1.319% per year. The largest shift in a mean difference between nations was 0.021 percentage points per year. The 95% credible interval for each national difference still included zero. These estimates use the same 40 observations as the [full-series analysis of 6 December 2026](202612061725-corrected-denominators-and-trends.md).

## Which mothers' ages does this assume?

For each Welsh and Scottish year we divided the expected number of live births with Down syndrome by the total live births in the maternal-age data. This gives the mean Morris risk per birth for that nation and year. We multiplied that risk by the register's published total live births for the same year and release. We kept the recorded number of babies with Down syndrome fixed. [Calculation of expected births](../docs/data-preparation.md#expected-live-births-with-down-syndrome), [Morris risk curve](../data/sources/morris.md) and [annual register and population totals](../data/recorded-to-expected.csv).

This is equivalent to increasing or decreasing the number of births at every maternal age by the same proportion. It assumes the register population has the same average age-specific risk as the national births used in the calculation. Having the same proportions of births at each age would satisfy that assumption. Having the same **mean age** alone would not, because the Morris risk increases by different amounts at different ages. If the register population has a larger share of births at higher-risk ages than the national population, this calculation understates the expected count and overstates the recorded-to-expected ratio. A difference in age mix that changes over time could also change the trend.

The check covers Wales in 2015 to 2020 and Scotland in 2000 to 2024. It retains England in 2015 to 2023 with its original expectations, including the English mismatch in 2023, to isolate the two changes requested. Scotland still pairs pregnancy-end years with registration years. The count and total come from the same release, but the total cannot identify the ages of mothers whose births moved between registration years or crossed a residence boundary. Rescaling also gives no information about how completely the register found babies with Down syndrome. Excluding all known mismatches still leaves England alone. [CARIS](../data/sources/caris.md), [Scottish linked records](../data/sources/sliccd.md), [CARDRISS](../data/sources/cardriss.md), [NRS](../data/sources/nrs.md) and [results after exclusions](202612061725-corrected-denominators-and-trends.md#which-years-remain).

## Changes in the annual expectations

| Nation   | Change in expected births across individual years | Largest absolute adjustment                                                                                       |
| -------- | ------------------------------------------------: | ----------------------------------------------------------------------------------------------------------------- |
| Wales    |                                  -0.48% to +0.50% | In 2020 CARIS gave 28,781 births and ONS gave 28,638. The expected count rose from 62.68 to 63.00.                |
| Scotland |                                  -0.79% to +1.84% | In 2020 the linked records gave 47,670 births and NRS gave 46,809. The expected count rose from 117.03 to 119.18. |

The Welsh register total was below the ONS total in 2015 and above it in each later year. Rescaling therefore raised the first year's ratio and lowered each subsequent year's ratio. In Scotland the adjustment varied in direction, even in adjacent years. In 2019 it reduced the expected count by 0.79%. In 2020 it increased it by 1.84%. A change in level that is similar across years has less effect on an annual trend than a sustained change in the difference between totals. [Yearly counts, totals and comparisons](../data/recorded-to-expected.csv).

## Shared and national trends

The table gives posterior means before and after rescaling both nations. A shift of -0.014 points means an additional decline of 0.014 percentage points per year. The intervals describe uncertainty in the rescaled trend or national difference. The shared model allows a separate level for each register or case definition and gives each nation equal weight in the mean log change. [Model description](../docs/models/README.md#ukb02-assumptions).

| Quantity               | Original mean | Rescaled mean | Shift, percentage points per year | Rescaled 95% credible interval |
| ---------------------- | ------------: | ------------: | --------------------------------: | -----------------------------: |
| Shared annual change   |       -1.305% |       -1.319% |                            -0.014 |               -3.06% to +0.14% |
| England                |       -1.350% |       -1.355% |                            -0.006 |               -3.10% to +0.25% |
| Wales                  |       -1.531% |       -1.558% |                            -0.027 |               -6.02% to +1.85% |
| Scotland               |       -1.021% |       -1.030% |                            -0.009 |               -2.02% to -0.04% |
| England minus Wales    | +0.182 points | +0.202 points |                            +0.021 |          -3.40 to +4.60 points |
| England minus Scotland | -0.329 points | -0.325 points |                            +0.003 |          -2.29 to +1.37 points |
| Wales minus Scotland   | -0.510 points | -0.528 points |                            -0.017 |          -5.07 to +2.90 points |

Rescaling Wales alone moved the shared mean by -0.009 percentage points per year. Rescaling Scotland alone moved it by -0.005. The English estimate can move in the shared model because the three national slopes inform one another. When each nation's slope was fitted separately, the Welsh mean moved from -3.01% to -3.12% per year, a shift of -0.108 points. The Scottish mean moved from -0.927% to -0.936%, a shift of -0.010 points. The separate English model uses identical inputs in both scenarios.

## Calculation and checks

We fitted both models using the original expectations and again using the rescaled expectations. To measure changes smaller than the sampling error of subtracting two separate fits, we also used the same baseline draws for both scenarios. We weighted each draw by how well it supported the adjusted expectations, allowing for the change in each register's fitted level and its prior. The table reports these paired comparisons. Their simulation standard error was below 0.001 percentage points per year for every shared-model shift when both nations were rescaled. The weights retained an effective sample size of 9,994 out of 10,000 shared-model draws before allowing for correlation within chains. [Weight calculation](../src/dspopulations_uk_births/maternal_age_sensitivity.py) and [paired simulation error](../scripts/summarise_ratio_revisions.py).

As a check, the direct refit gave a median shared change of -1.27% per year (-3.00% to +0.16%). The weighted estimate was also -1.27% (-3.06% to +0.14%). All three difference intervals included zero in both calculations. All four fits passed the sampler checks and had no divergent transitions. The intervals assume the same mean Morris risk for both populations within a nation and year. They do not measure uncertainty about an unobserved difference in the mothers' ages.

Run `uv run python scripts/check_register_birth_totals.py` after building the comparison data. Run `20261206T174425137995Z` under `output/register-birth-totals/` contains the annual rescaling factors and both ratios in `annual-rescaling.csv`, the scenario estimates in `trend-comparisons.csv`, the weight checks and the four fitted models. The manifests identify the inputs, code, packages and sampler settings. [Analysis script](../scripts/check_register_birth_totals.py).
