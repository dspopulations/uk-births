> [!NOTE]
> AI-assisted draft by Codex (GPT-6).

# How mothers' ages affect estimates of the shared trend

**Correction, 6 December 2026.** The [rebuild and revised trend estimates](202612061725-corrected-denominators-and-trends.md) supersede the numerical results and denominator checks in this note.

Across 21 combinations of maternal-age risks and age-band allocations, the estimated shared decline in the recorded-to-expected ratio ranged from 1.14% to 1.37% per year. The baseline estimate was a decline of 1.27% per year (95% credible interval from a 3.07% decline to a 0.17% rise). Every scenario still allowed a flat shared trend. None gave clear evidence that two nations changed at different rates. [Baseline model and register definitions](202612061614-shared-ratio-trend.md).

## Shared annual change

The model gives England, Wales and Scotland equal weight in the shared annual change on the log scale. We used the same 40 recorded counts throughout: England in 2015 to 2023, Wales in 2015 to 2020 and Scotland in 2000 to 2024. We allowed separate levels on either side of the change in England's case definition in 2018 and the Scottish register change in 2021. Only the expected births changed between scenarios. These are the live births with Down syndrome that mothers' ages would predict in the absence of prenatal screening and selective termination. [Annual data and sources](202612061552-recorded-and-expected-live-births.md).

| Assumptions varied                       | Scenarios | Estimated shared annual change, range of medians |
| ---------------------------------------- | --------: | -----------------------------------------------: |
| Risk curve only, baseline age allocation |         7 |                                 -1.37% to -1.15% |
| Age allocation only, central risk curve  |         3 |                                 -1.27% to -1.26% |
| Risk curve and age allocation together   |        21 |                                 -1.37% to -1.14% |

The steepest age gradient gave the largest estimated decline. A steeper curve assigns more risk to older mothers and less to younger mothers. As the share of older mothers grows, expected births can then rise faster and the recorded-to-expected ratio can fall faster. Changing the overall level of risk can have a much larger effect on the number expected than on its trend. For England in 2023, the central curve gave 1,533 expected live births. Following the lower or upper published limits at every age gave 1,358 or 1,737 under the same allocation.

Across all 21 scenarios the probability of a shared decline ranged from 94.9% to 97.2%. Each probability and each credible interval assumes one curve and one allocation. The range of medians measures sensitivity to those choices. It carries no probability of its own.

## Differences between nations

Each entry below is the difference between two nations' annual percentage changes. A positive value means the first nation's ratio rose faster or fell more slowly. The last column compares posterior means across scenarios using the same model draws, which makes small shifts easier to measure. All values are percentage points per year.

| First nation minus second | Baseline median (95% credible interval) | Range of medians across 21 scenarios | Largest absolute shift in the mean from baseline |
| ------------------------- | --------------------------------------: | -----------------------------------: | -----------------------------------------------: |
| England minus Wales       |                  +0.03 (-3.41 to +4.55) |                     +0.031 to +0.047 |                                            0.055 |
| England minus Scotland    |                  -0.19 (-2.36 to +1.35) |                     -0.195 to -0.165 |                                            0.038 |
| Wales minus Scotland      |                  -0.18 (-5.10 to +2.82) |                     -0.196 to -0.178 |                                            0.035 |

With the baseline allocation, changing the curve moved any mean difference by at most 0.013 percentage points per year. With the central curve, changing the allocation moved a mean difference by at most 0.053 points. The largest shift when both varied was +0.055 points for England minus Wales, with the earlier rise in risk and the all-years Scottish allocation. All three 95% intervals included zero in every scenario. The data still allow differences of several percentage points per year, particularly for Wales, which contributes six annual counts.

Scotland's own result was more sensitive to the risk curve than the comparisons between nations. Its median annual change ranged from -1.13% to -0.90%. Its baseline 95% interval ended just below zero at -0.02%. In some scenarios its upper limit reached +0.08%.

## Risk curve and age-band assumptions

Morris, Mutton and Alberman published a fitted curve and confidence limits for the odds at each age from 11 to 55. Their 2005 correction gives the coefficient used for the published predictions. A confidence interval for one age does not specify how the risks at two ages vary together. We found no published joint covariance matrix for the four coefficients from which to draw whole curves with known probabilities. We therefore tested seven curves, and used each one for every nation and year. [Original paper](https://doi.org/10.1136/jms.9.1.2), [2005 correction](https://doi.org/10.1258/096914105775220679) and [source record with the table extract](../data/sources/morris.md).

- The central curve uses the corrected equation. Two other curves follow the published lower and upper risk limits at each age. Beyond the tabulated ages, each keeps the nearest end age's difference in log odds from the central curve.
- Two curves change the gap in log odds between younger and older mothers. They keep the value at the curve's midpoint (37.23 years) and make the age gradient steeper or flatter.
- Two curves keep the same shape but move the rise in risk to earlier or later ages. For each of these four changes in shape or timing, we moved as far as the first published age-specific limit allowed.

Each allocation kept every birth with a published single age at that age. For a grouped count we split births in proportion to the numbers at each age in a reference population. The baseline used England and Wales together in the same year for English and Welsh bands. To split grouped ages in that reference, and in Scotland itself, it used Scottish single ages from within two years either side of the year in question. The alternatives used Scottish reference counts for all grouped bands, first from the same five-year window, then pooled across 1989 to 2025. Both Scottish references omitted 2019 and 2021 because the published table gives incomplete single-age detail for those years. All scenarios used the same published band totals and assigned unstated ages in proportion to known ages. [Birth data and allocation rules](../docs/data-preparation.md#expected-live-births-with-down-syndrome).

The age bands covered 410,638 of 5,532,256 births in England (7.4%), 13,886 of 188,007 in Wales (7.4%) and 35 of 1,335,223 in Scotland across the years fitted. At the central risk curve, changing the reference moved any annual expectation by at most 1.50% in England, 1.31% in Wales and less than 0.001% in Scotland. The scenarios test two observed alternatives for how births fall within a band. They leave open the effects of other age distributions, age-specific risks that change over time, and incomplete recording.

## Reproduction and checks

Run `uv run python scripts/check_maternal_age_sensitivity.py` from the repository root. Run `20261206T163440242577Z` on 6 December 2026 wrote the age-specific risks, the 840 annual expectations (40 cohorts for each of 21 scenarios), and the slope and difference summaries under `output/UKB02-maternal-age/`. The two fit directories contain the draws, sampler checks and manifests. The run records the checksums of the risk extract, maternal-age tables and analysis code. The central scenario reproduced all 40 original expected counts to within 0.00000001 births. [Analysis script](../scripts/check_maternal_age_sensitivity.py) and [risk and weighting functions](../src/dspopulations_uk_births/maternal_age_sensitivity.py).

For each scenario we shifted each fitted register level to offset the average change in log expected births within that register period. We then weighted the baseline draws by how much the scenario changed the likelihood of the counts and the prior density of the shifted levels. This retains the same model and priors. Pairing the draws with their baseline values reduces simulation error in the estimated changes. The weights retained an effective sample size of at least 9,370 out of 10,000 before allowing for correlation between successive draws. The estimated simulation standard error of the largest England minus Wales shift was 0.002 percentage points per year.

We also fitted the scenario with the largest mean shift in a national comparison directly. Across the shared trend, national trends and differences, its independently fitted means were within 0.023 percentage points per year of the weighted means. Both direct fits used four chains of 2,500 retained draws. Neither had divergent transitions. The largest R-hat was below 1.002 and the smallest effective sample size exceeded 3,800. [Model specification and recovery test](../docs/models/README.md#ukb02-assumptions).
