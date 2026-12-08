> [!NOTE]
> AI-assisted draft by Codex (GPT-6).

# EUROCAT regional prevalence export

Record dated 8 December 2026.

## Source and selection

The European Commission's Joint Research Centre publishes pooled counts by birth year and pregnancy outcome. We selected Down syndrome / trisomy 21 and the five registers in de Graaf and colleagues' source list that covered both 2014 and 2015. These were Northern England, South West England, Thames Valley, Wales and Wessex. We combined the registers and requested each birth year separately. [EUROCAT prevalence guide](https://eu-rd-platform.jrc.ec.europa.eu/eurocat/eurocat-data/prevalence/guide_en) and [de Graaf et al., corrected supplement, p. 31](https://media.springernature.com/full/springer-static/esm/art%3A10.1038%2Fs41431-022-01124-8/MediaObjects/41431_2022_1124_MOESM1_ESM.pdf#page=32).

## Case definition

EUROCAT subgroup `al89`, "Down syndrome / trisomy 21", uses ICD-10 code Q90. The definition includes a full extra chromosome 21, mosaic trisomy 21 (the extra copy occurs in some cells) and Down syndrome due to a translocation (extra chromosome 21 material is attached to another chromosome). It also includes diagnoses recorded as Down syndrome with the form unspecified (Q90.9). [EUROCAT Guide 1.5, subgroup codes](https://eu-rd-platform.jrc.ec.europa.eu/system/files/public/eurocat/Guide_1.5_Chapter_3.3.pdf#page=6), [subgroup descriptions](https://eu-rd-platform.jrc.ec.europa.eu/system/files/public/eurocat/Guide_1.5_Chapter_3.6.pdf#page=9) and [EUROCAT chromosome coding examples, July 2011](https://eu-rd-platform.jrc.ec.europa.eu/sites/default/files/EUROCAT-Chromosome-Coding-July-2011.pdf#page=1).

EUROCAT's coding examples place one partial duplication of chromosome 21 under Q90.9. Cases coded only as other partial trisomies (Q92) fall outside this subgroup. The August 2026 export gives one live birth count for the subgroup in each year. We cannot tell whether any partial trisomy 21 cases contributed to the 2014 or 2015 counts. The English national series used for 2015 counts full trisomy 21, including mosaic cases, and explicitly excludes partial trisomies. [EUROCAT chromosome coding examples, p. 1](https://eu-rd-platform.jrc.ec.europa.eu/sites/default/files/EUROCAT-Chromosome-Coding-July-2011.pdf#page=1) and [Public Health England, 2017 report, chapter 5 and box 3](https://assets.publishing.service.gov.uk/media/5d3ecbc340f0b604e09fd940/NCARDRS_congenital_anomaly_stats_2017.pdf#page=25).

## Release and terms

The workbook identifies the August 2026 upload and the access date of 8 December 2026. We kept the original as `data/raw/eurocat/five-registers-2014-2015-2026-08.xlsx`. Its SHA-256 is `43e8a45857cfc168de2a26ffd404be1e62bb665ab611e37955a18f8dcae9e693`. The public export link serves the available release, which can change. [Download the selected EUROCAT export](https://eu-rd-platform.jrc.ec.europa.eu/services/graphs/export_excel?registries=73,84,68,57,70&anomalies=89&reg_sel=c&reg_desc=Manual%20selection&ano_sel=i&year_from=2014&year_to=2015&year_sel=i&fields=cases,pop,total,plive,pstill,ptopfa,rlive,rstill,rtopfa).

For the running averages we saved two more exports from the same upload on 8 December 2026. The first covers the same five registers over a longer period. The second adds East Midlands and South Yorkshire, which de Graaf and colleagues list through 2012. The five registers had data after 2015 in the August 2026 release. De Graaf and colleagues list them only through 2015. [Published register years, p. 31](https://media.springernature.com/full/springer-static/esm/art%3A10.1038%2Fs41431-022-01124-8/MediaObjects/41431_2022_1124_MOESM1_ESM.pdf#page=32).

| Export                                                                                                                                                                                                                                                                                           | File in `data/raw/eurocat/`             | SHA-256                                                            |
| ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | --------------------------------------- | ------------------------------------------------------------------ |
| [Five registers, 2008–2017](https://eu-rd-platform.jrc.ec.europa.eu/services/graphs/export_excel?registries=73,84,68,57,70&anomalies=89&reg_sel=c&reg_desc=Manual%20selection&ano_sel=i&year_from=2008&year_to=2017&year_sel=i&fields=cases,pop,total,plive,pstill,ptopfa,rlive,rstill,rtopfa)   | `five-registers-2008-2017-2026-08.xlsx` | `6ab03910245f6a880a62304474f07b8352d43daf17c04de10acf42e69959db62` |
| [Six registers, 2008–2012](https://eu-rd-platform.jrc.ec.europa.eu/services/graphs/export_excel?registries=73,84,68,57,70,72&anomalies=89&reg_sel=c&reg_desc=Manual%20selection&ano_sel=i&year_from=2008&year_to=2012&year_sel=i&fields=cases,pop,total,plive,pstill,ptopfa,rlive,rstill,rtopfa) | `six-registers-2008-2012-2026-08.xlsx`  | `1842b22914ae6bfbeb00869e2fe54bc2f3a73cf1f20aa5415ccba9981118307d` |

Each workbook credits the European Platform on Rare Diseases Registration and gives copyright to the European Union, 2026. The Commission permits redistribution of EU-owned material under CC BY 4.0 with attribution and an indication of changes. We keep the workbooks unchanged. [European Commission copyright notice](https://commission.europa.eu/legal-notice_en#copyright-notice).

## Counts and limits

The `Data` sheet gives the birth year, birth population and recorded live births with Down syndrome in C4:E5. Columns F and G give fetal deaths from 20 weeks and terminations for fetal anomaly separately. We used column E as the numerator and column D as the denominator. The workbook labels its denominator "Population" and allows substitution of total births where a live birth denominator is unavailable. Our Great Britain estimates use all live births in England, Wales and Scotland.

The same three columns occupy C4:E13 in the 2008–2017 export and C4:E8 in the 2008–2012 export. The six-register totals already include the other five registers. We take one row per year from the relevant export before pooling years. [Running-average calculations](../../notes/202612081341-eurocat-running-averages.md).

The five-register pool supplies a regional comparison for the supplement. It includes no Scottish register and gives no separate count for each register. We could not verify the counts or denominators in the earlier release used by de Graaf and colleagues.
