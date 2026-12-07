> [!NOTE]
> AI-assisted analysis by Codex (GPT-6).

# How do register age gaps and changes in recording affect the trend together?

**Correction, 7 December 2026.** The [period weights and repeated sensitivity analyses](202612071138-recording-changes-within-register-periods.md) supersede the adjustment by elapsed years when the assumed change in recording differs between periods within a nation.

A [later check of the age and recording thresholds](202612061903-trend-thresholds.md) uses published age tables to assess which of these scenarios fit the Welsh and Scottish birth populations.

With no maternal-age gap, the median shared change stayed below zero throughout the main joint analysis, from -2.37% to -0.15% per year. Allowing the Welsh and Scottish gaps to change widened the range to **-3.51% to +0.69% per year**. At the positive extreme the 95% credible interval was -0.96% to +2.32%. Thus the median can change sign, but none of the main scenarios placed the whole shared interval above zero.

## Shared change and differences between nations

The table gives ranges of scenario medians. Each column varies the Morris risk curve, the allocation of births within age bands and the count version. The two right-hand columns also allow recording to improve or worsen by up to 1% a year within each register period. The shared row is the percentage change per year. A national difference is the first nation's annual change minus the second's, in percentage points per year.

| Quantity               | Stable recording, no age gap | Stable recording, varying gaps | Recording varies, no age gap | Recording and gaps both vary |
| ---------------------- | ---------------------------: | -----------------------------: | ---------------------------: | ---------------------------: |
| Shared                 |               -1.39 to -1.15 |                 -2.54 to -0.31 |               -2.37 to -0.15 |               -3.51 to +0.69 |
| England minus Wales    |               +0.04 to +0.09 |                 -0.62 to +1.29 |               -1.94 to +2.06 |               -2.60 to +3.23 |
| England minus Scotland |               -0.22 to -0.06 |                 -1.29 to +0.45 |               -2.19 to +1.92 |               -3.28 to +2.41 |
| Wales minus Scotland   |               -0.21 to -0.14 |                 -2.46 to +0.40 |               -2.19 to +1.83 |               -4.43 to +2.36 |

If the register age gaps were constant, even at different levels in Wales and Scotland, the shared medians in the main joint analysis were all negative (-2.43% to -0.09%). Under stable recording, changing the age assumptions shifted the shared posterior mean by -1.28 to +1.06 points compared with zero gap at the same risk curve, allocation and vintage. The corresponding shift for Wales minus Scotland was -2.64 to +1.31 points.

Holding recording stable, the largest span in the shared posterior mean from changing only the age assumptions was 2.31 percentage points per year. The largest spans from varying only the risk curve, count version or age-band allocation were 0.47, 0.07 and 0.02 points respectively. Each span compares settings that agree on all other inputs. These maxima can come from different settings and include simulation error.

With stable recording, every 95% interval for a national difference included zero, even when age gaps, curves, allocations and count versions varied. With changing recording, England minus Scotland could have an interval wholly on either side of zero. England minus Wales could have an interval wholly above zero and Wales minus Scotland one wholly below. Neither result involving Wales held across the alternatives.

The largest Welsh relative decline occurred when the Welsh maternal-age gap moved from six months younger to six months older and the Scottish gap moved in the opposite direction. This scenario changed the share aged 35 or over, used the steeper Morris curve, pooled Scottish reference ages and the latest counts. Welsh recording improved by 1% per year and Scottish recording worsened by 1%. The Wales minus Scotland median was -4.43 points (-12.41 to -0.80). A separate fit gave -4.60 (-12.53 to -0.85). These are conditional differences. The observed birth totals do not establish that either age gap or recording followed these paths.

The largest shared rise occurred when both register populations moved from six months older to six months younger through the share aged 35 or over, and recording worsened by 1% per year everywhere. It used the flatter Morris curve, pooled Scottish reference ages and the latest counts. The direct check gave +0.67% per year (-1.00% to +2.38%). Allowing the common recording change to reach 2% in either direction widened the full range of shared medians to -4.46% to +1.72% per year.

## Populations and assumptions

The analysis keeps 40 annual counts of live births of babies with Down syndrome. England contributes 2015 to 2023, Wales 2015 to 2020 and Scotland 2000 to 2024. The reference uses the latest counts, the corrected central Morris curve and the usual allocation of births within age bands. It gives each Welsh and Scottish register its published live birth total and its national age distribution for that year. The median annual change shared by the three nations is -1.27% (95% credible interval -3.01% to +0.16%) under stable recording. The shared change gives the three nations equal weight on the logarithmic scale. [Birth totals](202612061744-rescaling-register-birth-totals.md) and [shared model](../docs/models/README.md#ukb02-assumptions).

For each nation separately, the gap between the register and national mean maternal age could start and end six months younger, equal or six months older. It changes in equal steps between those dates. The paths include constant gaps, gaps that grow or narrow, and shifts in opposite directions between the nations. Scotland's path continues across the register change in 2021. Each of the 81 Welsh and Scottish path combinations is tested in two ways. One shifts births across single ages. The other changes the share aged 35 or over and holds the distribution of ages within each group fixed. The six-month gaps are assumptions about all live births in a register's population. The totals do not establish the sizes of these gaps. [Age distributions and their limits](202612061821-changing-register-maternal-ages.md).

For each allocation of births within the published age bands, we calculated that year's national age distribution first, then shifted it to the assumed register mean. We applied each of the seven Morris curves at single ages and multiplied by the total live births for that nation and year. England keeps its national birth total and age distribution under each allocation. Each curve applies to all three nations. Each combination uses either the latest counts or the first comparable counts where the same population and case definition could be verified. These versions differ in 12 of the 40 observations. Both versions use the same selected Welsh and Scottish register birth totals, which isolates revisions to the count of babies with Down syndrome. [Morris curves and three allocations](202612061635-maternal-age-sensitivity.md), [risk source](../data/sources/morris.md) and [matching revised counts](202612061622-effect-of-register-revisions.md).

## What the recording assumptions mean

The main analysis allows each of the five periods defined by register and case definition to record a share that falls by 1%, stays stable or rises by 1% per year. A 1% increase means multiplying the share by 1.01 each year. We divided each draw's national growth factor by the assumed change in recording. Where two periods contribute to a nation, we averaged their log changes by the elapsed years within each period. We omitted the single year across each change of method from that average. England and Scotland each have two periods, and Wales has one. [Period definitions and method](202612061643-register-completeness.md).

There are 6,804 combinations of age path, way of changing ages, risk curve, allocation and count version. Crossing these with the 243 recording patterns gives 1,653,372 labelled combinations. Some labels agree by construction, including the two age distributions at zero gap. For each quantity we calculated the exact limits over all 243 recording patterns. At every posterior draw, a shared trend is lowest when recording improves everywhere and highest when it worsens everywhere. A difference between two nations is lowest when recording improves in the first and worsens in the second, and highest with these changes reversed. The third nation's recording factor drops out of that difference. This ordering also bounds each median and interval limit. The two extreme rows for different national comparisons can therefore describe different recording patterns. We saved those limits, the stable results and the results when recording in every register changes by 2% per year in either direction. No probabilities were assigned to the scenarios. [Analysis code](../scripts/check_joint_register_age.py).

We also crossed all 6,804 age, curve, allocation and vintage combinations with each of the five earlier recording checks. Those models put the assumed recording factor in each year's mean count during fitting and allow the adjusted national slopes to inform one another. They include two Scottish scenarios that assume recording dropped in 2017. The late 75% figure comes from a validation of Scottish singleton live births. The earlier levels and the extension to all births are assumptions. [Scottish evidence and recording scenarios](202612061643-register-completeness.md#what-the-sources-say).

| Assumed recording pattern                                  | Shared median range with no age gap | Shared median range with varying age gaps |
| ---------------------------------------------------------- | ----------------------------------: | ----------------------------------------: |
| England improves by 1% a year and Scotland worsens by 1%   |                    -1.28% to -1.02% |                          -2.35% to -0.18% |
| Scottish linked records worsen by 1% per year              |                    -0.83% to -0.57% |                          -1.88% to +0.24% |
| Latest English and Scottish cohorts each miss a further 5% |                    -1.16% to -0.93% |                          -2.32% to -0.10% |
| Scottish linked records fall from 85% to 75% complete      |                    -1.09% to -0.85% |                     -2.16% to about 0.00% |
| Scottish linked records fall from 95% to 75% complete      |                    -0.84% to -0.58% |                          -1.89% to +0.21% |

Across the five checks, the only national difference with any 95% intervals wholly on one side of zero was England minus Scotland when English recording improved and Scottish recording worsened. In one such combination, we used the first comparable counts, a flatter curve, pooled Scottish reference ages and opposing one-year swings in the Welsh and Scottish gaps through the share aged 35 or over. The direct fit gave a shared change of -1.45% (-4.17% to +0.64%) and England minus Scotland of -2.76 points (-5.07 to -0.25).

## Calculation checks

We weighted the posterior draws jointly for the count changes and the change in expected recorded counts. The latter combines age-based expectations with any recording factor in the fitted model. We used the revised scenario's counts in the likelihood when changing expectations and allowed for the change in each register level and its prior. When too little of a fitted distribution supported a scenario, we fitted that scenario directly and tested the weights again. All retained weight sets had an effective sample size above 1,000 of 10,000 draws before allowing for correlation within chains. All 26 new fits passed the sampler checks and had no divergent transitions.

With stable recording, the central curve, standard allocation and latest counts, the joint analysis reproduced the earlier medians for all 162 age scenarios. As a separate check, we calculated all 243 recording patterns for one combination with a non-zero age gap, alternative risk curve, alternative age allocation and first comparable counts. The lowest and highest medians and both interval limits matched the calculation from the extreme patterns for the shared trend and all three national differences.

## Reproduction

Run `uv run python scripts/check_joint_register_age.py <age-run> <completeness-run>` using completed outputs from the [register age analysis](../scripts/check_register_age_sensitivity.py) and the [completeness analysis](../scripts/check_register_completeness.py). Then run `uv run python scripts/check_joint_register_age_extremes.py <joint-run>` for the two checks of extreme results. Run `20261206T183638446846Z` under `output/joint-register-age/` used age run `20261206T182100283496Z` and completeness run `20261206T172342891421Z`. It contains the annual age-based expectations, count audit, estimates, intervals, weight checks, direct fits and input checksums.
