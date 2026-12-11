> [!NOTE]
> AI-assisted analysis by Claude Code (Opus 5.5).

# UK estimates compared with US birth certificate counts, 2015 to 2023

Analysis dated 10 December 2026. We compared the change in estimated UK live births of babies with Down syndrome between 2015 to 2020 and 2021 to 2023 with the change in US birth certificate records over the same years. US certificates record an unknown share of these births. We assumed that the share stayed constant. It then cancels from every percentage change, but the US levels stay unknown. The UK reference does not hold recording fixed throughout. It assumes 90% recording in each register, except that Scottish recording moves to the linked-record validation results between 2016 and 2019 and stays there in 2020. See the [register corrections](202612070948-register-adjusted-births.md#how-we-used-the-evidence).

- **Births.** Between the two periods, estimated UK births fell 7.9% and recorded US births fell 9.0%.
- **Why they fell.** In the UK, fewer births overall contributed −8.7%, older mothers +7.3% and the remaining change −6.5%. In the US the same contributions were −4.6%, +8.8% and −13.3%.
- **Prevalence.** UK prevalence per 10,000 live births rose 0.8%. Recorded US prevalence fell 4.5%. Older mothers raised both by 8% to 9%. In the US the remaining fall was large enough to outweigh that rise.
- **Recording.** Across the UK's 32 recording paths, the UK remaining change ranged from −11.9% to −0.8% of births. The US remaining fall of 13.3% lies just beyond that range. The US fall in prevalence lies inside the UK range for prevalence, −5.1% to +7.0%.

## Question and assumption

For a population in year $t$, write

$$
\text{recorded}_{t} = r \times \text{live births with Down syndrome}_{t}.
$$

Here $r$ is the share of affected live births that certificates record. If $r$ stays constant, a percentage change in recorded births or recorded births per 10,000 equals the percentage change in live births or live birth prevalence. The level of either needs $r$, which must come from outside evidence. The [US note on maternal groups](https://github.com/dspopulations/us-birth-certificates/blob/ebb2abcc62962789f4dca73e0fb90a0844ff3f4a/notes/20261210-group-recorded-ds-trends.md#question-and-assumption) makes the same assumption within each group.

## Data

The UK figures are the reference estimates behind the working paper and the [period-contrast note](202612071515-period-contrasts.md). They combine register counts, assumed recording, national live births and the Morris maternal-age curve. Wales contributes counts through 2020 and Northern Ireland is estimated from the ratio in the covered nations.

The US figures come from the [retained US counts](../data/sources/us-birth-certificates.md). They cover all births occurring in the 50 states and the District of Columbia, by year, maternal group and maternal age. Recorded means confirmed or pending on the revised certificate, or yes on the 1989 certificate. The rates use births with a known status as their denominator. To give a count for all births, we assumed that births with an unknown status had the same rate. The US expected births use the same Morris curve as the UK estimates. The script checks this for each single year of age from 20 to 44.

We matched the UK periods. Some US states still used the 1989 certificate in 2015, so we repeated the US comparison from 2016. The US data also run to 2025, so we also compared 2016 to 2020 with 2021 to 2025.

## Method

We used the calculation in the [period-contrast note](202612071515-period-contrasts.md#how-we-calculated-the-contributions). In each period, three numbers multiply to give the annual count: live births per year, expected births per live birth from mothers' ages, and the ratio of actual to expected births. We changed one number at a time and averaged over the six possible orders. The three contributions add to the net change. The UK calculation treats the four nations as separate populations. We treated the US as one population and repeated the calculation with the seven maternal groups as separate populations.

For annual trends we fitted a straight line to the logarithm of each annual value by least squares. These trends have no intervals.

## Change between the two periods

Each value is a percentage of the 2015 to 2020 level. The UK ranges in parentheses come from the 32 recording paths. Each path is compared with its own earlier level.

| Contribution         | UK births             | US recorded births | UK prevalence         | US recorded prevalence |
| -------------------- | --------------------- | -----------------: | --------------------- | ---------------------: |
| Fewer births overall | −8.7% (−8.9 to −8.4)  |              −4.6% | 0.0%                  |                   0.0% |
| Older mothers        | +7.3% (+7.1 to +7.5)  |              +8.8% | +7.6% (+7.4 to +7.8)  |                  +9.0% |
| Remaining change     | −6.5% (−11.9 to −0.8) |             −13.3% | −6.8% (−12.4 to −0.9) |                 −13.6% |
| Net change           | −7.9% (−13.2 to −2.3) |              −9.0% | +0.8% (−5.1 to +7.0)  |                  −4.5% |

Estimated UK births fell from 944.8 to 869.7 a year, and prevalence rose from 12.79 to 12.89 per 10,000. US recorded births, scaled to all births, fell from 2,063.8 to 1,877.0 a year, and recorded prevalence fell from 5.39 to 5.14 per 10,000.

In a single population, a change in total births cancels from prevalence. The UK contribution of total births to prevalence is close to zero because the four nations' shares of UK births barely changed.

The US results change little with the period or the populations:

- **From 2016.** Recorded births fell 9.1% and prevalence fell 5.3%. The remaining change was −13.1% of births.
- **2016 to 2020 against 2021 to 2025.** Recorded births fell 9.6% and prevalence fell 5.7%. The remaining change was −15.0% of births.
- **Seven groups.** The remaining change was −13.4% of births. Shifts between groups added 0.4% to prevalence.

## Annual trends

The US counts are recorded births scaled to all births. The US ratios use recorded births.

| Measure, % a year, 2015 to 2023       |    UK |    US |
| ------------------------------------- | ----: | ----: |
| All live births                       | −2.19 | −1.29 |
| Live births with Down syndrome        | −2.13 | −1.80 |
| Prevalence per 10,000                 | +0.06 | −0.52 |
| Expected per 10,000 from maternal age | +1.70 | +2.06 |
| Ratio of actual to expected           | −1.61 | −2.53 |

Starting in 2016 makes both falls in the ratio steeper, at −1.92% a year in the UK and −3.01% in the US. For 2016 to 2025, the US ratio fell 2.89% a year and recorded prevalence 0.97%. The US group note's Poisson trends for all births were −2.9% and −1.0% a year.

## Levels

The UK's expected rate was 24.6 per 10,000 live births in 2015 to 2020 and 26.6 in 2021 to 2023. The US expected rate was 20.8 and 22.8. UK mothers were older on average.

The UK ratio of estimated to expected births was 0.52 and then 0.49. The US ratio of recorded to expected births was 0.26 and then 0.23. For the US ratio of live births to expected births to equal the UK's, certificates would have to record 50% of affected live births in 2015 to 2020 and 46% in 2021 to 2023. This is arithmetic, not evidence about US recording. With constant recording, the US ratio fell further than the UK's.

## Interpretation

If the recording assumptions hold, the remaining change measures the change in live births relative to the Morris expectation. It can reflect changes in prenatal diagnosis and termination, in pregnancy loss and in how well the Morris curve fits each population. These data cannot separate those influences or identify the effect of a screening policy.

In both countries, older mothers raised the expected number of affected births by 7% to 9%. In both, fewer live births occurred relative to that expectation. The US fall was about twice the UK reference fall.

The two counts fell by similar percentages for different reasons. UK live births fell faster, by 8.6% between the periods against 4.7% in the US. In the US the larger remaining fall did most of the work.

The US conclusion depends on recording as much as the UK one does. A fall in US recording of 2.5% a year would produce the whole US fall in the ratio from 2015 to 2023 by itself. In England, the paths that move recording between 85% and 95% over 2015 to 2023 change it by about 1.4% a year. Those paths are enough to reverse the direction of the UK change in prevalence. See the [register corrections](202612070948-register-adjusted-births.md#how-we-used-the-evidence).

## Limits

- **US recording.** Constant recording is assumed, not tested. Recording may differ between states, and the counts have no state identifier.
- **US unknown status.** Births with an unknown status nearly doubled from 2018 to 2025. We assumed they had the same rate as births with a known status.
- **US certificate change.** Some states still used the 1989 certificate in 2015. Starting in 2016 changed the results little.
- **UK recording and coverage.** The UK reference assumes 90% recording in each register except Scotland in 2017 to 2020. No register has a direct validation estimate after 2020. The Scottish change of register in 2021 coincides with the period boundary. Welsh counts end in 2020 and Northern Ireland has no count.
- **Populations.** The US counts include births to foreign residents occurring in the US.
- **Uncertainty.** Neither comparison includes count variation. The UK ranges show only recording paths, with no probability weights. The annual trends rest on eight or nine years and depend on the first year.

## Reproduction

From the repository root, save the Welsh maternity workbook listed in the [NCCHD source record](../data/sources/ncchd.md) to `data/raw/ncchd/`, then run:

```sh
uv run python scripts/estimate_uk_reductions.py
uv run python scripts/estimate_register_adjusted_births.py
uv run python scripts/estimate_period_contrasts.py
uv run python scripts/compare_us_period_change.py
```

The [comparison script](../scripts/compare_us_period_change.py) checks the US file against its checksum and the Morris curve. It reuses the paper's calculation of contributions. It writes `period-split.csv`, `annual.csv`, `trends.csv`, `levels.csv` and an input manifest to `output/us-comparison/`. Its [tests](../tests/test_compare_us_period_change.py) check the US counts and contributions.
