> [!NOTE]
> AI-assisted draft by Codex (GPT-6). AI-assisted revision by Claude Code (Opus 5.6).

# English linkage study of live births with Down syndrome

Doidge and colleagues (2020) linked live birth diagnoses in the National Down Syndrome Cytogenetic Register (NDSCR) to English hospital records for birth years 1998 to 2013. We read their supplementary table S3 on 7 December 2026. It gives the number of NDSCR live birth diagnoses and the authors' estimated total after allowing for errors in diagnosis, errors in linking records and cases missed by both sources. Dividing the first count by the last gives an annual estimate of the share recorded. The authors rounded the estimated counts to integers. [Study and licence](https://ijpds.org/article/view/1157) and [appendix 2, table S3, PDF p. 12](https://ijpds.org/index.php/ijpds/article/download/1157/3053#page=12).

The authors published the supplement under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The unchanged file is `data/raw/doidge/2020-supplement.pdf`. Its SHA-256 checksum is `faf14d690e5863d48bf75342c1993210126798a1a3fdda4d092e695ae66ef03c`.

The working paper uses the final column of table S3 directly for English birth years 1998 to 2013. It uses the first column for the corresponding recorded NDSCR count. The analytical extract identifies this population as `doidge-ndscr`: the register included live birth diagnoses with no postcode evidence of residence outside England. The linked hospital birth cohort used diagnostic code Q90 and excluded babies born outside hospital. We treat the authors' adjusted totals as estimates for resident births in England. Before 1998 the paper uses the 1998 recording fraction as the reference assumption for the combined England and Wales register. The authors caution against transferring their estimates to NCARDRS, which used different data sources. [Doidge et al. (2020), methods and limitations](https://ijpds.org/article/view/1157).

The paper and `scripts/estimate_period_contrasts.py` also use the authors' plausible ranges for prevalence per 10,000 births. [Find where the article gives 12.3 with a range of 11.6 to 12.7 for 1998 to 2013, and a range of 11.7 to 12.5 for 2013.]
