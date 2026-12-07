> [!NOTE]
> AI-assisted draft by Codex (GPT-6).

# National Down Syndrome Cytogenetic Register (NDSCR)

Record dated 6 December 2026.

## What it is

Joan K Morris and Eva Alberman published counts from the register for England and Wales combined. Table 1 groups cases by the financial year of diagnosis. A baby born in April after a diagnosis in March belongs to the financial year that ended in March. The table gives no separate counts for England and Wales. [Morris and Alberman, BMJ, 2009](https://doi.org/10.1136/bmj.b3794).

## Terms

The authors published the article under the Creative Commons Attribution-NonCommercial 2.0 Generic licence. The repository includes the unchanged XML for non-commercial research with attribution. The same restriction applies when redistributing that file. [Article and licence notice](https://www.bmj.com/content/339/bmj.b3794), [licence terms](https://creativecommons.org/licenses/by-nc/2.0/).

## Releases

| Release          | Published  | File in raw/ndscr/                            | SHA-256                                                            | Read on    |
| ---------------- | ---------- | --------------------------------------------- | ------------------------------------------------------------------ | ---------- |
| `ndscr-bmj-2009` | 2009-10-27 | [PMC2767483.xml](../raw/ndscr/PMC2767483.xml) | `7e351370b99eea0874474779e0146619c2343a36c7c29d03b34310833841a06f` | 2026-12-06 |

The publication date follows the BMJ article page. The XML gives 26 October as the electronic publication date. The file comes from [Europe PMC](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC2767483/fullTextXML).

## Case definitions

`ndscr-bmj-2009` covers diagnoses that clinical cytogenetics laboratories reported to the register before or after birth. Laboratories were asked to report trisomy 21 and its variants. The paper does not list which partial trisomies qualified. The "All" column counts diagnoses across pregnancy outcomes, including cases whose outcome was unknown. [Methods and table 1](https://www.bmj.com/content/339/bmj.b3794).

## Changes in method

The authors report slower follow-up at some laboratories in the later years. The table gives recorded live births and a separate estimate that treats 6% of pregnancies with an unknown outcome as live births. The dataset retains both published columns for each April to March period. It also retains the count of all diagnoses. The percentages for terminations and pregnancy losses refer only to antenatal diagnoses with known outcomes. [Methods and table 1](https://www.bmj.com/content/339/bmj.b3794).

## Known problems

The 19 annual counts sum to 26,488 diagnoses and 12,563 reported live births, in agreement with the total row. The annual live birth estimates sum to 12,641. The authors give 12,640 for the whole period. Rounding the annual estimates separately can account for the difference. The dataset keeps the published annual values. [Table 1](https://www.bmj.com/content/339/bmj.b3794).

This release gives no yearly birth denominators. The authors cite an estimate of 93% coverage for diagnosed births and terminations together. The paper gives no separate estimate of completeness for live births in each year. [Methods](https://www.bmj.com/content/339/bmj.b3794).

## 2013 annual report

Joan K Morris and Anna Springett, Queen Mary University of London, dated the report December 2014. The cover gives no day. Table 13 counts cases across England and Wales by the calendar year of diagnosis. It includes 1989 to 2013. Earlier annual reports had already covered years through 2012. The new dataset marks these historical rows as restated, without implying that every number changed. The BMJ financial years cover different months. [Annual report, pp. 17 to 18](https://www.binocar.org/content/annrep2013_FINAL.pdf#page=18), [university announcement of the 2012 release](https://www.qmul.ac.uk/news/latest-news/2014/smd/detection-of-down-syndrome-during-pregnancy-improves-for-younger-women.html).

| Release      | Published | File in raw/ndscr/                  | SHA-256                                                            | Read on    |
| ------------ | --------- | ----------------------------------- | ------------------------------------------------------------------ | ---------- |
| `ndscr-2013` | 2014-12   | `annrep2013_FINAL.pdf` (local copy) | `c01f0b80f0b166dea72055f06685e657888465b81083a481b044aae540e7b723` | 2026-12-06 |

The report gives no licence for redistributing the PDF. This repository stores the extracted figures with attribution and keeps the PDF out of version control. The archived download is the copy used for the checksum. [Archived report](https://web.archive.org/web/20210226234608id_/http://www.binocar.org/content/annrep2013_FINAL.pdf).

The case definition `ndscr-2013` covers trisomy 21 and its cytogenetic variants reported by laboratories in England and Wales. The register includes diagnoses before birth, after live birth or stillbirth, and after miscarriage beyond 20 weeks. It excludes diagnoses made after miscarriage before 20 weeks. The report gives no rule specific to partial trisomies. It treats the 2013 figures as provisional because cases and outcomes can arrive late. [Annual report, pp. 3 to 4 and 7](https://www.binocar.org/content/annrep2013_FINAL.pdf#page=4).

### Figures extracted

The [numerical extract](../extracted/ndscr-2013.json) keeps rows in printed column order. Table 13 gives all diagnoses, prenatal diagnoses and their percentage, reported and estimated live births, unknown outcomes, and three percentages among prenatal diagnoses with known outcomes. Its final row covers all years. The register table uses the annual counts and keeps the authors' estimates as published. The authors allow for live births among pregnancies whose outcome remained unknown by counting 6% of those pregnancies. [Table 13, p. 18](https://www.binocar.org/content/annrep2013_FINAL.pdf#page=19).

For 2013, table 1 gives outcomes by stage of diagnosis. The register table adds the two counts of stillbirth or miscarriage to give 40 fetal deaths. The outcome counts reconcile to 1,886 diagnoses: 716 reported live births, 925 terminations, 40 fetal deaths and 205 pregnancies with an unknown outcome. The authors estimate 728 live births. The text gives 95% intervals for the two prevalence rates. We multiply the rates and interval limits by ten to express them per 10,000. For all diagnoses, we use the total-birth denominator named in table 9. The paragraph on page 7 says only "births", and the caption of figure 1 refers to live births for both curves. [Page 7 and table 1](https://www.binocar.org/content/annrep2013_FINAL.pdf#page=8), [table 9](https://www.binocar.org/content/annrep2013_FINAL.pdf#page=15), [figure 1](https://www.binocar.org/content/annrep2013_FINAL.pdf#page=18).

Table 5 gives all diagnoses by mother's age at the observed or expected delivery date. The seven age bands sum to 1,706. The extract keeps the 180 cases with missing age. They count towards the all-age total. The text above the table gives 1,708 mothers of known age, two more than the table rows. [Table 5, p. 10](https://www.binocar.org/content/annrep2013_FINAL.pdf#page=11).

Table 9 gives diagnosis rates for Wales and nine English regions by the mother's residence. Eight cases lacked a region. The interval beside each regional rate belongs to the percentage diagnosed prenatally. Table 10 gives prenatal diagnoses by region and reason for testing. Table 11 gives termination counts by region. Its ten regions sum to 924, with one further termination of unknown region. These tables give no separate live birth counts for England or Wales. [Tables 9 to 11, pp. 14 to 15](https://www.binocar.org/content/annrep2013_FINAL.pdf#page=15).
