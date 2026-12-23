> [!NOTE]
> AI-assisted draft by Claude Code (Opus 5.5). AI-assisted revision by Codex (GPT-6). AI-assisted revision by Claude Code (Opus 5.5). AI-assisted revision by Claude Code (Opus 5.6).

# Study aims and plan

The [paper plan](uk-live-births-paper.md) sets out the UK birth and prevalence estimates, the contribution of maternal age, and the evidence needed to assess changes in screening and termination policy.

## Aims

1. Build a yearly series of live births with Down syndrome for each UK nation from 1989, where sources give annual counts. Keep every published version of each figure.
2. Separate the three drivers of that series: the number of births, mothers' ages, and the remaining change in estimated births relative to age-expected births. The remaining change can reflect prenatal screening and termination, other pregnancy outcomes and changes in recording.
3. Model the trends with PyMC, with stated uncertainty, and project them from official projections of births.
4. Later, and only if the data review supports it, model the factors behind the trends, such as changes in prenatal screening.

## Study period

The study starts on 1 January 1989. This is the start of the first calendar year of diagnosis in NDSCR table 13 for England and Wales combined. The separate NDSCR financial-year series begins on 1 April 1989. Each nation enters the analysis when its sources provide figures at the required level of detail. [NDSCR source record](../data/sources/ndscr.md#2013-annual-report).

Use observations whose published period starts in 1989 or later for trends and models. Retain earlier observations in the source table, including totals for periods that cross the baseline. A pooled count cannot show how many cases fell on either side of that date.

## Approach

Live births with Down syndrome in a year can be written as:

> live births = Σ over mother's age (births × chance of Down syndrome at that age) × ratio

The ratio is estimated actual live births divided by age-expected births.

The chance of Down syndrome at each maternal age comes from the Morris curve, which was fitted to NDSCR diagnoses in England and Wales from 1989 to 1998, against births from 1990 to 1998 ([Morris, Mutton and Alberman 2002](https://doi.org/10.1136/jms.9.1.2), with the [2005 correction](https://doi.org/10.1258/096914105775220679)). The sum gives expected births: the live births with Down syndrome that mothers' ages alone would produce without prenatal screening and selective termination. The curve counts live births, so it already leaves out affected pregnancies that would end in miscarriage or stillbirth. Its authors counted each terminated pregnancy at the chance it would have ended in a live birth: 57% for terminations before 14 weeks, and 77% for later ones.

The estimated reduction is the difference between expected and estimated actual live births, divided by expected births. It equals one minus the ratio. It measures a shortfall relative to the age-based expectation, not a count of terminations. If the case definition and population match, and recorded cases are correctly classified, the recorded-to-expected ratio equals the actual-to-expected ratio multiplied by the share of eligible births recorded.

This calculation can quantify the contribution of total births and mothers' ages. Attributing the remaining change to screening and termination policy requires evidence on prenatal diagnoses, pregnancy outcomes and what would have happened under the previous policy. Earlier studies used age-based expectations for England and Wales and for Europe. [Wu and Morris (2013)](https://doi.org/10.1038/ejhg.2012.288), [de Graaf, Buckley and Skotko (2021)](https://www.nature.com/articles/s41431-020-00748-y) and the [related US births study](https://github.com/dspopulations/us-birth-certificates).

## What the data can establish

- Registers count diagnoses that reach them. A fall in recorded births can reflect fewer births or less complete recording. Comparing sources helps to separate the two, but cannot rule out a bias they share.
- Registers revise earlier years as late diagnoses arrive. The latest year of any release is the least complete.
- Definitions change. NCARDRS included partial trisomies in the main tables for 2018 and 2019, while its dedicated trisomy tables for those years excluded them. The dedicated figures included partial trisomies from 2020. The inclusion of early fetal losses also changed in 2018. See the [NCARDRS source record](../data/sources/ncardrs.md#coverage-and-case-definitions).
- Sources count over different periods and events. The NCARDRS 2017 report counts babies delivered in each calendar year. Morris and Alberman 2009 give NDSCR figures by financial year of diagnosis, from April to March. The study keeps each source's period, and converts between them only under a stated assumption.
- Some sources give an estimate beside the recorded count, such as live births allowing for pregnancies with unknown outcomes. The study keeps both and marks which is which.
- Some sources give births only in maternal-age bands. The chance of Down syndrome rises steeply with age, so expected births then depend on how births spread within each band, and a change in the bands published could create a trend on its own. Births fall with age above the early thirties, so spreading them evenly across a band overstates its chance. [Wu and Morris 2013](https://doi.org/10.1038/ejhg.2012.288) had ONS births only in five-year bands, and used 15.2 per 1,000 for mothers aged 40 to 44, where an even spread gives 18.3. The study uses single years of age where they exist. Otherwise it weights each band by births by single year of age from a reference population, and says which.
- The Morris curve was fitted to NDSCR data for 1989 to 1998. Its authors found no change in risk between 1989 to 1993 and 1994 to 1998. If the chance of Down syndrome at a given maternal age has changed since, expected births will be biased. The study cannot test this without independent data.
- Northern Ireland has historical register and clinical counts for overlapping periods. The [studies](../data/sources/ni-studies.md) leave gaps in annual national coverage.

## Sources

Phase 1 is England and Wales, which have the longest series. See the [data guide](../data/readme.md) for the status of each source.

| Phase | Source                                                                                                                                                          | Coverage                                                                                                                                                               |
| ----: | --------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
|     1 | NCARDRS annual reports and data tables, including the restated tables                                                                                           | England, 2015 to 2023; outcomes less complete in newer regions in 2015 to 2017                                                                                         |
|     1 | NDSCR: [Morris and Alberman 2009](https://www.bmj.com/content/339/bmj.b3794) and the [2013 annual report](https://www.binocar.org/content/annrep2013_FINAL.pdf) | England and Wales, by financial year of diagnosis from 1989/90 to 2007/08, and diagnoses to 2013 in the annual report                                                  |
|     1 | CARIS annual reviews and data tables                                                                                                                            | Wales, 1998 to 2024                                                                                                                                                    |
|     1 | [ONS live births by mother's age](../data/sources/ons.md)                                                                                                       | England and Wales                                                                                                                                                      |
|     2 | EUROCAT prevalence tables for UK registries                                                                                                                     | Wales, England through NCARDRS, and former English regional registers such as Wessex                                                                                   |
|     3 | [SLiCCD linked records](../data/sources/sliccd.md) and the [CARDRISS register](../data/sources/cardriss.md)                                                     | Scotland, 2000 to 2024. Both methods cover 2021.                                                                                                                       |
|     3 | [NRS births by mother's age](../data/sources/nrs.md)                                                                                                            | Scotland                                                                                                                                                               |
|     3 | Public Health Agency core tables and [NISRA births by mother's age](../data/sources/nisra.md)                                                                   | Northern Ireland, 1999 to 2024 in the [PHA core tables](../data/sources/pha-ni.md). Historical [studies](../data/sources/ni-studies.md) give pooled live birth counts. |
|     4 | Published estimates for comparison, such as de Graaf et al. 2021                                                                                                | Varies                                                                                                                                                                 |

The DHSC abortion statistics under ground E are excluded. The Department of Health's matching against NDSCR found terminations for Down syndrome under-reported ([2012 data](https://assets.publishing.service.gov.uk/media/5a7dd4b640f0b65d8b4e3c3c/data_matching_and_under_reporting_HSA4s_final_230514.pdf), [2013 data](https://www.gov.uk/government/publications/reporting-of-abortions-with-fetal-abnormalities-2013)). The registers count terminations themselves.

## Checks on the data

- Counts divided by denominators reproduce the published rates and intervals.
- Compare register denominators with ONS, NRS and NISRA births, and flag each difference. The English totals match in 2018 to 2022, and the register gives none for 2015 to 2017. The English total for 2023 differs, as does every Welsh and Scottish total used in the trends. [Denominator check](../notes/202612061725-corrected-denominators-and-trends.md#which-years-remain).
- Compare the UK and Great Britain rates with pooled counts from regional EUROCAT registers. The export gives no separate count for each register, so it cannot check NCARDRS or CARIS alone. [EUROCAT source record](../data/sources/eurocat.md#counts-and-limits).
- Every revision between releases is listed.
- NDSCR and NCARDRS overlap. The NCARDRS 2015 report gives live birth outcomes for English diagnoses from 2005 to 2014. The NDSCR 2013 report gives England and Wales combined to 2013. Both series are dated by diagnosis. [NCARDRS source record](../data/sources/ncardrs.md) and [NDSCR source record](../data/sources/ndscr.md).
- On 8 December 2026, no register release in the [register table](../data/register-observations.csv) gave live births with Down syndrome by maternal age. NDSCR table 5 gives all diagnoses by mother's age band. The Dean study gives live births by age band for one Northern Ireland district. [NDSCR source record](../data/sources/ndscr.md#2013-annual-report) and [Northern Ireland studies](../data/sources/ni-studies.md).

## Analysis

1. **Descriptive trends.** Expected births and the ratio of recorded to expected live births. The [first note](../notes/202612061552-recorded-and-expected-live-births.md) compared them by nation and period.
2. **UKB01.** Recent register counts in each nation and year are negative binomial around age-expected births times the ratio, with recording fixed at reference values. The log ratio follows two straight segments joined in 2019. [Technical report](../docs/report/models.qmd).
3. **UKB02.** A shared trend with a deviation for each nation. The [first fit](../notes/202612061614-shared-ratio-trend.md) covers England, Wales and Scotland over their observed years and allows for changes of method. The [corrected fit](../notes/202612061725-corrected-denominators-and-trends.md) supersedes its results.
4. **UKB03.** UKB01 with recording estimated for each register definition, and the Scottish validation study informing capture in 2019 and 2020. Recording is identified mainly by its priors where no validation data exist. [Technical report](../docs/report/models.qmd#how-completeness-enters-the-fit).
5. **UKB04.** Planned. Model all affected pregnancies, then the share born alive within them. This separates rising prenatal diagnosis from rising maternal age, and needs counts by outcome.
6. **UKB05.** A separate annual trend for each nation, with a new level at each change of register or case definition. [First fit](../notes/202612061600-national-ratio-trends.md) and [corrected results](../notes/202612061725-corrected-denominators-and-trends.md#full-series-results).
7. **Projections.** Posterior predictions from projected births by mother's age. [Results](../docs/report/projections.qmd).
8. **Factors.** Only if the data review supports it: screening changes as covariates, such as non-invasive prenatal testing from 30 April 2018 in Wales and 1 June 2021 in England, and regional differences.

## Milestones

1. Scaffold the repository. Done on 5 December 2026.
2. Wrote the phase 1 source records and parsers, and a [descriptive note](../notes/202612061552-recorded-and-expected-live-births.md), on 6 December 2026. They include the [NDSCR financial-year and calendar-year series](../data/sources/ndscr.md).
3. Checked EUROCAT on 8 December 2026. Its historical register profile reproduces the England and Wales source. The August 2026 public chart groups live births with stillbirths. The spreadsheet export lists live births separately in the `LB N` column for the selected registers pooled. Supplementary Table 16 uses that column for five registers in 2014 and 2015. [EUROCAT source record and export](../data/sources/eurocat.md) and [source comparison](../docs/report/sources.qmd).
4. Used the Northern Irish neonatal count for 1997 to 2001 to [check the historical estimates](../docs/paper/supplement.qmd#using-the-northern-irish-neonatal-count). The search for annual Northern Ireland figures closed on 6 December 2026. [Search record](../notes/202612061325-northern-ireland-annual-counts.md).
5. Fitted UKB01, UKB02, UKB03 and UKB05. The [technical report](../docs/report/index.qmd) covers the data checks, historical estimates, recent models and projections.
6. Produced [projections through mid-2036](../docs/report/projections.qmd) under three ONS fertility assumptions and two assumptions about future trends.

## Open decisions

- Move the Morris curve from the US births study into `dse-research-utils`, so both studies use one copy.
