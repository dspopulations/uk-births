> [!NOTE]
> AI-assisted analysis by Codex (GPT-6).

# How much does each register period tell us about the trend?

The four CARDRISS years from 2021 to 2024 contribute 0.64% of the information about the Scottish slope in the baseline fit. The 21 linked-record years from 2000 to 2020 contribute 99.36%. Our earlier adjustment gave CARDRISS 13.04%, based on three elapsed years out of 23. That overstated how much a change confined to recent years could alter the fitted trend. [Scottish register sources](../data/sources/cardriss.md) and [completeness calculation](../scripts/check_register_completeness.py).

## A change confined to CARDRISS

We assumed that CARDRISS recorded a 1% larger share of eligible births each year and held recording stable elsewhere. For example, a share of 90% would rise to 90.9% after one year. The table gives the median annual percentage change in the ratio of live births with Down syndrome to births expected from maternal age under that assumption. The ranges are 95% credible intervals conditional on the model and scenario.

| Method                                      |                  Scotland | Shared across three nations |
| ------------------------------------------- | ------------------------: | --------------------------: |
| Stable recording throughout                 | -1.02% (-2.01% to -0.03%) |   -1.25% (-3.05% to +0.16%) |
| Earlier adjustment by elapsed years         | -1.15% (-2.14% to -0.16%) |   -1.30% (-3.09% to +0.12%) |
| Adjustment by information about the slope   | -1.03% (-2.02% to -0.03%) |   -1.25% (-3.05% to +0.16%) |
| Direct fit with changing CARDRISS recording | -1.02% (-2.03% to +0.02%) |   -1.27% (-3.01% to +0.11%) |

The adjusted and directly fitted Scottish medians differ by less than 0.01 percentage points per year. Their upper interval limits fall on opposite sides of zero. The direct fit allows the national estimates to draw on one another again after the recording assumption changes. Its interval includes zero. It had no divergent transitions, a maximum R-hat below 1.002, and a minimum effective sample size above 3,900. [Model assumptions](../docs/models/README.md#ukb02-assumptions).

## Calculating the weights

Years farther from a period's centre tell us more about its slope. Years whose counts the model estimates more precisely also tell us more. For each draw from the stable-recording fit, let $m$ be the fitted mean count in one year and $a$ the negative binomial dispersion parameter. The variance is $m+m^2/a$, so the information about the log mean is $w=m/(1+m/a)$. Within each period we take the weighted mean year $c$ and calculate $\sum w(t-c)^2$, where $t$ is the calendar year. Centring within each period lets each register or case definition have its own level.

We average this sum across draws, then divide each period's result by the national total. England's 2015 to 2017 definition receives 10.50% of the English weight. The 2018 to 2023 definition receives 89.50%. Wales has one period. We use these baseline weights to average the assumed annual log changes in recording within each nation. This estimates a local change around the baseline fit. Changes in how the national slopes inform one another require a direct fit. [After-fit calculation](../scripts/check_register_completeness.py) and [thresholds fitted inside the model](202612070855-fitted-recording-thresholds.md).

## What changed across the scenarios?

The joint analysis tested 10,206 combinations of recording changes of up to 1% per year, Morris risk curves, age-band allocations and count versions. The median shared change ranged from -2.33% to -0.15% per year under both weighting methods. The extremes occur when recording changes in the same direction in both periods of a nation. The choice of period weights matters when the recording changes differ within a nation.

With information weights, the shared 95% interval fell wholly below zero in 3,764 combinations, compared with 3,578 using elapsed years. The interval for England minus Scotland fell wholly below zero in 1,134 combinations, compared with 693 before. Both differences involving Wales included zero throughout. The scenarios have no assigned probabilities. These frequencies describe sensitivity to assumptions. [Joint analysis](../scripts/check_joint_sensitivity.py) and [earlier results](202612061725-corrected-denominators-and-trends.md#revisions-maternal-age-and-register-completeness).

When we also allowed the Welsh and Scottish register populations to have different maternal ages from the national populations, the shared medians still ranged from -3.51% to +0.69% per year. The ranges for all three national differences also reproduced the earlier results. At either limit, every period within a nation has the same assumed recording change, so the weights do not affect that nation's adjustment. [Joint maternal-age and recording analysis](202612061836-joint-register-age-sensitivity.md).

The new recording fit is `output/UKB02-completeness/20261207T113423764927Z`. Its `register-periods.csv` gives all five weights. Its `cardriss-recording-up` directory contains the direct fit and diagnostics. The joint results are in `output/UKB02-joint/20261207T113744945800Z` and `output/joint-register-age/20261207T113750698937Z`.
