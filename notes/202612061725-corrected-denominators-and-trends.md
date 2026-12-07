> [!NOTE]
> AI-assisted draft by Codex (GPT-6).

# Which national trends can we compare after checking the birth totals?

**Correction, 7 December 2026.** The [period weights and repeated sensitivity analyses](202612071138-recording-changes-within-register-periods.md) supersede the adjustment by elapsed years when the assumed change in recording differs between periods within a nation.

On 6 December 2026 we rebuilt the data and refitted the trends in recorded live births of babies with Down syndrome relative to the number expected from mothers' ages. The full series supports a three-nation estimate if we accept the differences between the registers' populations and the populations used to calculate expected births. Excluding every known difference leaves England alone. There is then no shared trend or difference between nations to estimate. [Rebuilt comparisons](../data/recorded-to-expected.csv).

## Which years remain?

The check compares the total number of live births in the national register's source with the total used to calculate the expectation. Each source keeps its published figure. A difference flags a mismatch in the population totals. Its size does not tell us which babies had Down syndrome or how much the mismatch affects the ratio.

| Selection                                                                 | Annual observations                                                           | Trend that can be estimated, with 95% credible interval                                                                              |
| ------------------------------------------------------------------------- | ----------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------ |
| Full series                                                               | England 2015 to 2023, Wales 2015 to 2020, Scotland 2000 to 2024 (40)          | Three-nation mean annual change of -1.25% (-3.05% to +0.16%). All three pairwise differences can be estimated.                       |
| Exclude known differences                                                 | England 2015 to 2022 (8). The register total is unavailable for 2015 to 2017. | England alone, -1.16% per year (-3.88% to +1.73%).                                                                                   |
| Require a published match                                                 | England 2018 to 2022 (5)                                                      | England alone, -1.08% per year (-4.42% to +2.71%).                                                                                   |
| Exclude known differences except for the Scottish registration-year proxy | England 2015 to 2022 and Scotland 2000 to 2019 and 2021 to 2024 (32)          | Two-nation mean of -0.80% per year (-2.10% to +0.47%). England minus Scotland was -0.14 percentage points per year (-2.65 to +1.83). |

All six annual CARIS totals differ from the corresponding ONS totals. The difference ranges from 160 fewer to 143 more births. The Scottish registers count pregnancies by year of pregnancy end, while NRS counts births by year of registration. All 25 selected Scottish totals differ, from 393 fewer to 861 more births than NRS. The last comparison in the table deliberately accepts this difference. It omits Scotland in 2020 because of the interruption to birth registrations and also omits England in 2023. It cannot estimate a Welsh difference. The two-nation mean gives equal weight to England and Scotland on the log scale. Its difference from the full estimate reflects both the change in years and the change in nations. [CARIS](../data/sources/caris.md), [Scottish linked records](../data/sources/sliccd.md), [CARDRISS](../data/sources/cardriss.md) and [comparison methods](../docs/data-preparation.md#recorded-to-expected-ratios).

## Full-series results

In the shared model, the estimated annual change was -1.32% in England (-3.10% to +0.26%), -1.34% in Wales (-5.97% to +1.89%) and -1.02% in Scotland (-2.01% to -0.03%). The model allows a change in level when the register or case definition changes. It uses the national series to inform one another. Each interval describes uncertainty conditional on those assumptions. Restricting the full fit to the six years all three nations cover, 2015 to 2020, gave a shared change of -3.67% (-7.40% to +0.10%). That restriction still includes the mismatched totals.

| Difference in annual change, first nation minus second | Median, percentage points per year | 95% credible interval |
| ------------------------------------------------------ | ---------------------------------: | --------------------: |
| England minus Wales                                    |                              +0.02 |        -3.43 to +4.54 |
| England minus Scotland                                 |                              -0.20 |        -2.29 to +1.36 |
| Wales minus Scotland                                   |                              -0.19 |        -5.00 to +2.92 |

All three intervals include zero, so the data allow both a faster and a slower change in the first nation. The separate national model, which does not borrow information on slopes between nations, gave -1.53% per year in England (-3.59% to +0.57%), -3.11% in Wales (-10.71% to +5.19%) and -0.94% in Scotland (-2.00% to +0.18%). [Model specifications and scripts](../docs/models/README.md).

## Data corrections

- The Welsh extraction now reads the total live births as well as the Down syndrome counts from slide 14. The Scottish extraction reads the total live births from CARDRISS table 1c and from the linked-records denominator sheet where published. It cites the cells from each release and keeps the separate versions. [CARIS](../data/sources/caris.md), [CARDRISS](../data/sources/cardriss.md) and [Scottish linked records](../data/sources/sliccd.md).
- The Scottish age table keeps the known single ages for 29 of 30 births to mothers under 16 in 2019 and four of five to mothers aged 50 or over in 2021. Only the one remaining birth in each band needs allocation. This gives two births requiring allocation across the 1,335,223 Scottish births in the fitted years. [NRS age cells and subtotals](../data/sources/nrs.md).
- The NISRA 2022 workbook now carries its revision date of 24 November 2023. Its correction concerned another table. The selection of Northern Ireland maternal ages stays the same. [NISRA release history](../data/sources/nisra.md).
- The comparison code now returns an empty table with the usual columns when there are no eligible observations, including when the input contains only financial years of diagnosis. [Selection and regression tests](../tests/test_comparison.py).

## Revisions, maternal age and register completeness

These analyses use the full three-nation series and retain its population differences. Switching from first to latest counts where they cover the same population changed the mean shared trend by -0.005 percentage points per year. The largest shift in a national difference was -0.18 points for England minus Scotland. Across seven Morris curves and three allocations of births within age bands, the shared median ranged from -1.36% to -1.15% per year with the latest counts and stable recording. [Revision analysis](../scripts/check_ratio_revisions.py) and [maternal-age analysis](../scripts/check_maternal_age_sensitivity.py).

When recording completeness could rise or fall by up to 1% a year in each register period, we tested 10,206 combinations of recording, risk curve, age allocation and count version. The shared median ranged from -2.33% to -0.15% per year. Its 95% interval lay wholly below zero in 3,578 combinations. The England minus Scotland interval lay wholly below zero in 693 combinations. Both differences involving Wales included zero throughout. Allowing a common change of up to 2% in recording in either direction gave shared medians from -3.29% to +0.87%. The scenarios have no assigned probabilities, so their frequencies do not give the probability of a decline. [Recording analysis](../scripts/check_register_completeness.py) and [joint analysis](../scripts/check_joint_sensitivity.py).

## Reproducing the estimates

Run the [data build](../scripts/prepare_data.py), then the scripts below from the repository root. Each writes a dated directory under `output/`. The shared run includes `denominator-selections.csv` for each nation and year and `comparison-availability.csv` for the contrasts that remain. All 23 fits passed their sampler checks. Across them there were no divergent transitions, the largest R-hat was below 1.002 and the smallest effective sample size exceeded 2,840. These checks assess the simulations. They cannot establish that the population totals or recording methods are comparable.

| Script                                                                                                      | Output directory under `output/`            |
| ----------------------------------------------------------------------------------------------------------- | ------------------------------------------- |
| [National trends](../scripts/fit_ratio_trends.py)                                                           | `UKB05/20261206T172342889965Z`              |
| [Shared trends](../scripts/fit_shared_ratio_trend.py)                                                       | `UKB02/20261206T172342890031Z`              |
| [Revisions](../scripts/check_ratio_revisions.py)                                                            | `UKB02-revisions/20261206T172342954124Z`    |
| [Maternal age](../scripts/check_maternal_age_sensitivity.py)                                                | `UKB02-maternal-age/20261206T172342895041Z` |
| [Completeness](../scripts/check_register_completeness.py)                                                   | `UKB02-completeness/20261206T172342891421Z` |
| [Joint sensitivity](../scripts/check_joint_sensitivity.py), with the completeness directory as its argument | `UKB02-joint/20261206T172638251014Z`        |
