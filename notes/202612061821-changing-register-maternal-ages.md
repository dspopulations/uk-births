> [!NOTE]
> AI-assisted analysis by Codex (GPT-6).

# What if the gap in mothers' ages changed over time?

A [later check of the age and recording thresholds](202612061903-trend-thresholds.md) uses published age tables to assess which of these scenarios fit the Welsh and Scottish birth populations.

A changing age gap mattered more to the shared trend than a constant gap. With the national age distributions and the registers' own birth totals, the median annual change in the recorded-to-expected ratio was -1.27% (95% credible interval -3.00% to +0.16%). Across all assumptions tested, the median ranged from -2.28% to -0.35%. The intervals allowed zero in some scenarios. Every interval for a difference between two nations included zero.

## How much did the shared trend change?

Each row below applies the same age path to both register populations, relative to their own national populations. A negative percentage means that the ratio fell. The figures in brackets give 95% credible intervals under that row's assumptions.

| Gap in the first and last years        | Change spread across maternal ages | Change in the share aged 35 or over |
| -------------------------------------- | ---------------------------------: | ----------------------------------: |
| No gap throughout                      |          -1.27% (-3.00% to +0.16%) |           -1.27% (-3.00% to +0.16%) |
| No gap to six months older             |          -1.61% (-3.47% to -0.24%) |           -1.73% (-3.75% to -0.35%) |
| No gap to six months younger           |          -0.93% (-2.66% to +0.44%) |           -0.77% (-2.44% to +0.66%) |
| Six months younger to six months older |          -1.89% (-3.90% to -0.50%) |           -2.28% (-4.69% to -0.85%) |
| Six months older to six months younger |          -0.67% (-2.28% to +0.89%) |           -0.35% (-1.99% to +1.33%) |

When the register populations grew older relative to the national population, the expected number of births with Down syndrome increased relative to the reference. With recorded counts fixed, this made the fitted decline steeper. When the age gaps were constant, the shared medians stayed between -1.34% and -1.22% per year across both methods. A persistent difference mainly affects the fitted level of the ratio. A changing difference also affects its slope.

## Could the nations have changed at different rates?

The table gives the range of median differences across all 81 combinations for each age distribution. Each difference subtracts the second nation's annual percentage change from the first. The ranges describe separate assumptions. The credible interval for each individual comparison accounts for uncertainty within that assumption.

| Difference, percentage points per year | No age gap | Range with change spread across ages | Range with change in the share aged 35 or over |
| -------------------------------------- | ---------: | -----------------------------------: | ---------------------------------------------: |
| England minus Wales                    |      +0.04 |                       -0.22 to +0.34 |                                 -0.51 to +0.84 |
| England minus Scotland                 |      -0.21 |                       -0.73 to +0.03 |                                 -1.19 to +0.17 |
| Wales minus Scotland                   |      -0.20 |                       -1.01 to +0.05 |                                 -2.12 to +0.24 |

The largest change in a comparison involved Wales and Scotland. When the change was concentrated in the share aged 35 or over, moving Wales from six months younger to six months older and Scotland in the opposite direction gave a Wales minus Scotland median of -2.12 points per year (-10.15 to +1.33). Reversing the paths gave +0.24 points (-2.46 to +5.20). The six Welsh observations leave considerable uncertainty about its slope.

## How we varied mothers' ages

The age gap is the mean age of mothers of **all live births** in a register's population minus the national mean age for that same year. We kept the register's published total live births and its recorded count of babies with Down syndrome fixed. Each scenario changes only how we distribute the total births across maternal ages. England keeps its original expectations for 2015 to 2023. The reference gives Wales and Scotland their national age distributions every year, as in the [birth-total analysis](202612061744-rescaling-register-birth-totals.md).

For each nation we set the gap in the first and last years to six months younger, the national mean or six months older. We chose six months to measure sensitivity. The register totals supply no estimate of this gap. Between the endpoints, the gap changes in equal steps per calendar year. Each nation's nine paths include constant differences, growing and narrowing differences, and a reversal from younger to older or vice versa. Crossing the Welsh and Scottish paths gives 81 combinations. A change from six months younger to six months older spans five elapsed years in Wales (2015 to 2020) and 24 in Scotland (2000 to 2024). That amounts to 2.4 months per year in Wales and 0.5 months per year in Scotland. Scotland's gap continues across the change to CARDRISS in 2021. The model still allows a separate level for each register or case definition. [Model and case definitions](../docs/models/README.md#ukb02-assumptions), [CARIS](../data/sources/caris.md), [Scottish linked records](../data/sources/sliccd.md) and [CARDRISS](../data/sources/cardriss.md).

We tested two ways to reach each year's mean age. The first reweights births across all observed ages. Each additional year of maternal age multiplies the relative weight by the same factor, chosen to give the specified mean. The second changes only the share of births to mothers aged 35 or over, keeping the proportions by single age within the two groups. Both methods preserve the year's register total and use the corrected Morris probability at each single age. Both start from the study's usual allocation of births within age bands and give births with unstated ages the same age distribution as those with known ages. [Welsh and Scottish age data and allocation](../docs/data-preparation.md#expected-live-births-with-down-syndrome) and [Morris curve](../data/sources/morris.md).

For example, in Wales in 2020 the national age distribution gives a mean age of 29.54 years and 19.6% of births at age 35 or over. With the CARIS total of 28,781 births, this gives 63.00 expected live births with Down syndrome. With the mean age six months older, reweighting across ages gives 22.1% aged 35 or over and 69.07 expected births. Changing only the share aged 35 or over gives 24.7% and 71.45 expected births at the same mean age. The age-specific risk is high enough at older ages for this distinction to matter. [Age calculation](../src/dspopulations_uk_births/register_age.py) and [Welsh birth totals](../data/recorded-to-expected.csv).

These scenarios describe the age distribution of a register's whole birth population. For scale, CARIS had 143 more births than the ONS total of 28,638 in 2020. If CARIS covered every one of those ONS births and all 143 additional births were to mothers aged 35 or over, its share aged 35 or over would reach only 20.0%. The totals alone cannot tell us how much the two populations overlap. Nor do they resolve the difference between pregnancy-end and registration years in Scotland or measure register completeness. [ONS](../data/sources/ons.md), [CARIS](../data/sources/caris.md) and [NRS](../data/sources/nrs.md).

## Calculation and checks

We fitted UKB02 to the same 40 national observations as the birth-total check. Each scenario uses the same Morris curve, recorded counts and publication versions. Each uses the same priors and allows its own fitted level for each register or case definition. We recalculated the expected births in each year and used the corresponding model likelihood to weight the posterior draws. To cover the largest changes in the long Scottish series, we fitted each one-year swing in its age gap directly for each of the two age distributions, with Wales at its national ages. We then fitted the combination with the lowest effective sample size from weighting directly for each distribution. [Sensitivity script](../scripts/check_register_age_sensitivity.py) and [weight calculation](../src/dspopulations_uk_births/maternal_age_sensitivity.py).

The seven fits passed the sampler checks, with no divergent transitions. The smallest effective sample size from weighting was 1,685 of 10,000 draws before allowing for correlation within chains. In the two direct checks, the median shared trend and each median national difference agreed with weighting to within 0.03 percentage points per year. We give each scenario its own interval. There are no data here from which to assign probabilities to the different age paths.

Run `uv run python scripts/check_register_age_sensitivity.py` after building the comparison data. Run `20261206T182100283496Z` in `output/register-maternal-age/` contains the assumed and attained mean ages, shares aged 35 or over, annual expectations, all scenario estimates and intervals, weight checks, fitted models and input checksums.
