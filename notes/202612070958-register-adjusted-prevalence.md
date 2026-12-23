> [!NOTE]
> AI-assisted draft by Codex (GPT-6). AI-assisted revision by Claude Code (Opus 5.5). AI-assisted revision by Claude Code (Opus 5.6).

# UK live birth prevalence of Down syndrome under changing register completeness

**Update, 7 December 2026.** The [working paper](../docs/paper/index.qmd#results) now gives annual estimates for 1998 to 2013 using English birth-year estimates from Doidge and Scottish counts from 2000. This note records the earlier analysis of pooled diagnosis years.

**Update, 23 December 2026.** The commands at the end now write the later version. They no longer reproduce the rows below for 1995 to 2013.

**Update, 8 December 2026.** The [supplement to the working paper](../docs/paper/supplement.qmd#estimating-births-in-2014) now estimates UK births in 2014 from the English diagnosis-year count. Where this note says 2014 has no UK estimate, it describes the earlier analysis.

Under the reference recording assumptions, an estimated **1 in 782 UK live births** was a baby with Down syndrome in 2015 to 2020. This is 5,669 estimated births among 4,431,592 live births, or **12.79 per 10,000**. In 2021 to 2023 the estimate was **1 in 776**, or **12.89 per 10,000** (2,609 among 2,024,556). Although the estimated annual number of babies with Down syndrome fell from 945 to 870, all UK live births also fell, from an average of 738,599 to 674,852 per year. [Register-adjusted counts and evidence](202612070948-register-adjusted-births.md) and [national birth totals](../data/expected-live-births.csv).

## Prevalence over time

Each rate gives estimated live births of babies with Down syndrome per 10,000 live births. The final column spans 32 combinations of improving or declining recording across the five registers. These scenarios have no probability weights. The range excludes other sources of uncertainty, including error in the historical English linkage estimates and the assumptions for missing nations.

| Period       | All live births | Fixed 90% recording | Reference recording assumptions | Range across 32 scenarios |
| ------------ | --------------: | ------------------: | ------------------------------: | ------------------------: |
| 1989 to 1994 |       4,659,611 |               11.14 |                           11.85 |            10.87 to 12.93 |
| 1995 to 1999 |       3,606,698 |               10.68 |                           11.46 |            11.28 to 11.63 |
| 2000 to 2004 |       3,427,253 |               10.95 |                           12.27 |            12.21 to 12.36 |
| 2005 to 2009 |       3,826,758 |               12.14 |                           12.44 |            12.39 to 12.50 |
| 2010 to 2013 |       3,205,975 |               11.44 |                           11.98 |            11.96 to 12.00 |
| 2015 to 2020 |       4,431,592 |               12.45 |                           12.79 |            12.55 to 13.06 |
| 2021 to 2023 |       2,024,556 |               12.89 |                           12.89 |            12.40 to 13.43 |
| 2023 alone   |         656,832 |               12.52 |                           12.52 |            11.89 to 13.23 |

![Estimated UK prevalence per 10,000 live births for pooled early periods and individual years from 2015 to 2023. The reference estimate ranges from 11.46 to 12.44 in the early periods and from 12.40 to 13.33 in the individual years.](figures/202612070958-register-adjusted-prevalence.png)

In the reference scenario prevalence rose by 0.10 per 10,000 between 2015 to 2020 and 2021 to 2023. We also compared those periods under each of the 32 recording paths, keeping the same path for both periods. In the 16 paths where English NCARDRS recording improved from 85% to 95% over 2015 to 2023, estimated UK prevalence fell by 0.62 to 0.66 per 10,000. In the 16 where English recording declined from 95% to 85%, prevalence rose by 0.83 to 0.87 per 10,000. Improving recording means a smaller allowance for missed births in later years. We have no independent measure of English recording for those years to choose between these directions. [Recording paths and published evidence](202612070948-register-adjusted-births.md#how-we-used-the-evidence).

## Calculation and coverage

We divided the unrounded estimated UK count by all live births in the same population and years, then multiplied by 10,000. For multi-year periods we summed births before dividing. This is prevalence among babies born alive under each recording assumption. The Morris no-screening expectation enters the adjustments for population coverage. The denominator for prevalence is all live births, including births with mother's age unstated. [Count calculation](202612070920-uk-reductions.md#how-we-estimated-the-difference) and [birth totals and age coverage](../docs/data-preparation.md).

We used the combined ONS England and Wales total for 1989 to 1992, which includes births to some non-residents. From 1993 we used separate resident totals for England and Wales. We added Scottish and Northern Irish registrations in each year. Scottish registrations include some non-residents. Birth and registration can fall in different years. Early numerators also pool England and Wales cases by diagnosis year. These differences limit how closely the estimates represent a UK resident birth cohort. [ONS](../data/sources/ons.md), [NRS](../data/sources/nrs.md) and [NISRA](../data/sources/nisra.md).

Each estimate assumes missing nations had the same ratio of actual to age-expected births as the covered nations. Northern Ireland has no comparable annual count in this series. Scotland contributes from 2000. Wales has annual counts alongside England and Scotland in 2015 to 2020, then drops out of the annual comparison. There was too little register coverage for a UK rate in 2014, 2024 or 2025. [Coverage by period](202612070920-uk-reductions.md#which-births-could-we-count).

Run `uv run python scripts/estimate_uk_reductions.py` and `uv run python scripts/estimate_register_adjusted_births.py`. For each year or pooled period, `output/uk-reductions/register-completeness/uk-births.csv` gives the estimated count, the all-birth denominator and prevalence per 10,000 for every scenario. [Calculation script](../scripts/estimate_register_adjusted_births.py).
