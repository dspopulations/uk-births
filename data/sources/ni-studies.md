> [!NOTE]
> AI-assisted draft by Codex (GPT-6).

# Northern Ireland studies of live births with Down syndrome

Record dated 6 December 2026. The identifier `ni-studies` groups four studies. Each release names the paper that reported the count. The studies cover overlapping periods and used different ways to find cases.

## Releases and terms

The links identify the published PDFs used for extraction. Save them under the filenames shown in `data/raw/ni-studies/`. The journals retain their own terms. No licence permitting redistribution of these copies was identified. Only the numerical extract is included in the repository.

| Release        | Published     | File                                                                                                                                                  | SHA-256                                                            |
| -------------- | ------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------ |
| little-1989    | April 1989    | [little-1989.pdf](https://www.cambridge.org/core/services/aop-cambridge-core/content/view/0CE82E16D27E1B0CDAAFAB96EE7EFE18/S0001566000002786a.pdf)    | `f56974b55c3daf91dc482ce551e93c18f19f2d17b09f5bdf4af54f3ff0250d24` |
| tubman-1991    | 15 June 1991  | [tubman-1991.pdf](https://web.archive.org/web/20231203114137id_/https://www.bmj.com/content/bmj/302/6790/1425.full.pdf)                               | `cbaa9140fa889a68a4bfd6b86e986df7dbe61cdddbbeb0ac95f2745613736113` |
| dean-2000      | December 2000 | [dean-2000.pdf](https://web.archive.org/web/20231118051314id_/https://oem.bmj.com/content/oemed/57/12/793.full.pdf)                                   | `be9b11a7be74b627670480ec9b5552df773e3927b6395009be19269f408e4605` |
| devlin-2004-05 | May 2004      | [devlin-2004-05.pdf](https://web.archive.org/web/20221025160257id_/https://www.ncbi.nlm.nih.gov/pmc/articles/PMC2475449/pdf/ulstermedj00003-0007.pdf) | `666b26a1dfcf2c69f9711ebf7b6041338c5ca75fc20888980a51315afd4e48fc` |
| devlin-2004-12 | December 2004 | [devlin-2004-12.pdf](https://web.archive.org/web/20230628224403id_/http://www.ncbi.nlm.nih.gov/pmc/articles/PMC1719755/pdf/v089p01177b.pdf)           | `e929ade1efc26acc719f7d74a8278b4f139fdf9c60d88750ed07527bb3e984a4` |

## Counts and case definitions

- `little-singleton` and `little-twin`. Little and Nevin reported 259 babies born alive from singleton pregnancies and three born alive from twin pregnancies in 1974 to 1979. The study excluded triplets and births for which the number of babies in the pregnancy was unknown. A medical geneticist agreed the diagnoses after review of notification, clinical and genetics records. The counts in table 8 cover all six years. The paper also reports shorter periods for other conditions. [Little and Nevin, pp. 2 to 3, 6 and 14](https://doi.org/10.1017/S0001566000002786).
- `tubman-newborn`. Paediatricians and obstetricians referred newborns with suspected Down syndrome to the regional cardiology service. The investigators cross-checked referrals with the genetics service and confirmed each diagnosis by chromosome analysis. They recorded 81 newborns among 53,847 live births. The paper describes two years between November 1987 and November 1989 and gives no boundary days. [Tubman and colleagues, pp. 1425 to 1426](https://doi.org/10.1136/bmj.302.6790.1425).
- `dean-ni`. Dean and colleagues used the Lowry committee's live birth records for 1974 to 1984 and the Northern Ireland EUROCAT register for 1985 to 1997. Table 6 gives **956 live births** for the combined period in a footnote. The national figures by mother's age in the body of the table include an allowance for 74 terminations. The paper does not specify which chromosome variants the two sources recorded. [Dean and colleagues, p. 800, table 6 and accompanying text](https://doi.org/10.1136/oem.57.12.793).
- `dean-district`. The investigators counted live births to residents of Newry and Mourne District. They used hospital, genetics, death and other records and checked these against the Belfast register from 1970. They found 37 babies born alive with Down syndrome in 1961 to 1970 and 33 in 1971 to 1980. Tables 4 and 6 give the counts by mother's age for each decade and for both decades together. The authors estimated the total number of live births in the district for years before 1974. The dataset keeps the recorded Down syndrome counts. The paper gives no rule for including partial trisomies. [Dean and colleagues, pp. 795, 797 to 798 and 800](https://doi.org/10.1136/oem.57.12.793).
- `devlin-neonatal`. The regional genetics service checked its laboratory and clinical records for diagnoses from 1 January 1997 to 31 December 2001. It included full trisomy 21, translocations and mosaic cases. The authors identified 192 births in the neonatal period among 114,307 live births. They dated cases by receipt of the sample. A child diagnosed later falls outside the neonatal count. [Devlin and Morrison, pp. 5 and 10](https://pmc.ncbi.nlm.nih.gov/articles/PMC2475449/).

## Release history and limits

Tubman and colleagues and Devlin and Morrison reported their own newborn studies. Dean and colleagues combined earlier records. The dataset marks the Dean figures as `unconfirmed` because the earlier publication history of those exact counts has not been established.

Devlin and Morrison's December letter reported 208 postnatal diagnoses, including adults. It repeated the live birth denominator and prevalence but did not give the neonatal count again. There is no verified restatement in the five publications checked. [Devlin and Morrison, December 2004, pp. 1177 to 1178](https://doi.org/10.1136/adc.2003.031765).

The national figures overlap in 1974 to 1979, in 1987 to 1989 and in 1997. The studies give no annual breakdown for those periods. The district figures cover only part of Northern Ireland. Select one period, area and age grouping before using the counts.

A [review of the Lowry committee and historical EUROCAT releases](../../notes/202612061325-northern-ireland-annual-counts.md) traced the sources behind Dean's national figures and checked which tables give counts by year.

Ulster University reported 30 cases in Northern Ireland in 2008 from the Chief Medical Officer's report. The source includes stillbirths. The regional genetics laboratory reported 43 positive tests, with possible repeat testing before and after birth. Neither figure gives a separate live birth count. [Ulster University, pp. 34 to 36](https://pure.ulster.ac.uk/files/11591830/NICAREport.pdf#page=35).

The 2026 mortality study of people with Down syndrome born in 1990 to 2023 reports 1,441 patients in a clinical database. The authors give the size of the patient cohort but no separate count of live births. [Megraw and colleagues, 2026](https://adc.bmj.com/content/111/Suppl_1/A296.1).
