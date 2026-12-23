> [!NOTE]
> AI-assisted draft by Claude Code (Opus 5.5). AI-assisted revision by Codex (GPT-6). AI-assisted revision by Claude Code (Opus 5.5). AI-assisted revision by Claude Code (Opus 5.6).

# Data preparation

Run `uv run python scripts/prepare_data.py` to rebuild the register table offline from the [NDSCR](../data/sources/ndscr.md), [NCARDRS](../data/sources/ncardrs.md), [CARIS](../data/sources/caris.md), [SLiCCD](../data/sources/sliccd.md), [CARDRISS](../data/sources/cardriss.md) and [Northern Ireland study](../data/sources/ni-studies.md) files and their numerical extracts.

The same command builds the maternal-age table from the [ONS workbooks](../data/sources/ons.md). The combined figures come from the published birth totals by age. The separate country counts come from sums across local authorities of residence and, from 2023, published country totals by age band. Each output row identifies its workbook, worksheet and cells. For a country series with the most age detail, select the corrected district workbook through 2021, the next district workbook for 2022 and 2023, and the latest birth registrations tables for 2024 and 2025.

For Scotland the build reads table BT.02 from three [NRS time series releases](../data/sources/nrs.md). It checks each year's counts against the published total after allowing for births with maternal age unstated. Each row retains the worksheet and cell that supplies its count.

For Northern Ireland the build reads the "All Births" sheet and Registrar General table 3.3 from the [NISRA workbooks](../data/sources/nisra.md). It checks every year against the "All Ages" column. For 2021 and 2022 it also sums the birth counts in VS1048 by mother's age and checks them against the annual table, including the 50-and-over band.

To refresh the NDSCR extract, save the [archived PDF](https://web.archive.org/web/20210226234608id_/http://www.binocar.org/content/annrep2013_FINAL.pdf) as `data/raw/ndscr/annrep2013_FINAL.pdf`. Run `uv run python scripts/extract_ndscr_2013.py` before the build. The script checks the published file against the checksum in the source record. It writes the figures to `data/extracted/ndscr-2013.json`. Git ignores the local PDF.

To refresh the NCARDRS extracts, download the 2015 report, 2016 tables PDF, 2020 release page and 2021 workbook from the [source record](../data/sources/ncardrs.md#releases). Save them under the listed filenames in `data/raw/ncardrs/`. Run `uv run python scripts/extract_ncardrs.py`, then rebuild. The script checks each file against the checksum in the source record before reading it. The other six workbooks are in the repository. To refresh the [English prenatal outcome counts](../data/extracted/ncardrs-prenatal-outcomes.csv) and the [English outcome counts across all timings](../data/extracted/ncardrs-all-timing-outcomes.csv), also save the 2015 report and 2021 workbook there and run `uv run python scripts/extract_prenatal_outcomes.py`. It writes both files and makes the same checks.

To refresh the CARIS extract, save the locally held originals listed in the [Welsh source record](../data/sources/caris.md#releases) under their listed filenames in `data/raw/caris/`. The recent data workbooks are included in the repository. The 2022 screening slide contains an image of a table. For this extract only, set `TESSDATA_PREFIX` to a directory containing the [English OCR data file](https://github.com/tesseract-ocr/tessdata_fast/blob/main/eng.traineddata), then run `uv run --with pillow --with tesserocr==2.13.0 python scripts/extract_caris.py`. The script checks the source files before reading the tables. The ordinary offline build reads the resulting numerical extract.

The Scottish workbooks are included in full. The build reads each release separately and records the sheet and count cell. A year can have a first publication in each Scottish source because both methods cover 2021.

To refresh the Northern Ireland extract, save the four study PDFs listed in the [source record](../data/sources/ni-studies.md#releases-and-terms) in `data/raw/ni-studies/` and run `uv run python scripts/extract_ni_studies.py`. The December 2004 letter has no separate neonatal count. The offline build uses the numerical extract.

## Steps

1. **Record the source.** Write `data/sources/<source>.md` from the [template](../data/sources/README.md), including its terms.
2. **Save the raw files.** Put each published file, unchanged, in `data/raw/<source>/`. Record its SHA-256 checksum and the date it was read. `.gitattributes` turns off line-ending conversion under `data/raw/`, so a checkout keeps the published bytes.
3. **Parse.** Add `src/dspopulations_uk_births/sources/<source>.py`. SLiCCD shares `cardriss.py`, because both come from Public Health Scotland, and NDSCR has a module for each publication. Each module checks its raw files against the source record with `check_raw_file`, then returns frames with the [schema](../src/dspopulations_uk_births/schema.py) columns. For each figure, it records where it was read: a sheet and cell range, a table, or a page and passage.
4. **Test the parser** against the raw files, with expected values for a few figures checked by eye against the publication.
5. **Build the tidy tables.** Run `uv run python scripts/prepare_data.py` to write the register observations, maternal-age counts, annual expected births and the recorded-to-expected ratios.
6. **Validate.** Run `uv run python scripts/validate_data.py`. CI runs it too.

## Expected live births with Down syndrome

The build writes one [annual estimate](../data/expected-live-births.csv) for each geography with maternal-age counts. It covers 1989 to 2025 for Scotland, Northern Ireland and England and Wales combined. Separate resident counts for England and Wales begin in 1993. The combined ONS series also includes births to mothers resident elsewhere. It overlaps the two country series. ONS uses the year of birth, with its allowance for late registrations. NRS and NISRA use the year of registration. [ONS](../data/sources/ons.md), [NRS](../data/sources/nrs.md) and [NISRA](../data/sources/nisra.md).

For each completed year of maternal age, the build multiplies the number of births by the Morris probability of a live birth with Down syndrome. It adds those products across ages. This estimates how many babies with Down syndrome would be born alive given the mothers' ages, in the absence of prenatal screening and selective termination. The same curve applies to every nation and year. Its use at ages above 55 extends beyond the authors' published table. [Morris, Mutton and Alberman (2002)](https://doi.org/10.1136/jms.9.1.2) and [their 2005 correction](https://doi.org/10.1258/096914105775220679).

For age $a$, the corrected probability is

$$
p(a) = \frac{1}{1 + \exp\left(7.330 - \frac{4.211}{1 + \exp[-0.2815(a - 37.23)]}\right)}.
$$

### Selecting the birth counts

| Geography                    | Counts used                                                                                                                                                                                                                                                                                                                                                                         |
| ---------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| England and Wales combined   | The historical ONS workbooks through 2012. In 2013, ages under 20 come from the historical series and ages 20 and over from the characteristics of mother workbook. From 2014 use the latest parents' characteristics edition for each year through 2022, then the latest birth registrations edition for each year.                                                                |
| England and Wales separately | Use the corrected ONS district counts through 2021 and the next district release for 2022 and 2023. For 2018 to 2023, column G of table 6 in the 2025 birth registrations workbook splits the resident 40-and-over total into ages 40 to 44 and 45 and over. The build checks that these add to the district figure. For 2024 and 2025 use the latest country tables for each year. |
| Scotland                     | The 2025 NRS time series. Use every published single age. Allocate one additional birth under 16 in 2019 and one aged 50 or over in 2021 within their reported bands.                                                                                                                                                                                                               |
| Northern Ireland             | NISRA's VS1048 table for 2021 and 2022 gives single ages above 49. For all other years use the 2025 birth tables, which group ages 50 and over.                                                                                                                                                                                                                                     |

### Grouped and unstated ages

Each single-age count enters the calculation directly. For a band, the build distributes its births across the ages in the band in proportion to births in a reference population. The fractions sum to the count that needs allocation. For an NRS band with an unresolved birth, the build adds those fractions to the known single-age counts. This matters at older ages because the probability rises with each year of age while births generally become less common.

For England and Wales separately, the reference is the combined ONS age distribution for the same year. To divide the youngest and oldest bands in that combined series, the build uses Scottish single-age counts within two calendar years either side of the target year, including the target year where available. It uses the same Scottish reference for grouped ages in Scotland and Northern Ireland. The window stays within the study period. It excludes 2019 and 2021 from the Scottish reference because their single ages do not account for every birth of known age. If the reference has no births in a band with a positive target count, the build uses Scottish single-age counts pooled over the full study period, with the same two years excluded. These weights assume that mothers within a published band have a similar age distribution in the target and reference populations.

For unstated ages, the build applies the average probability among births of known age in the same geography and year. The file gives the expected count before and after this allowance. The all-age totals come from the "All" row in NRS table BT.02 and the "All ages" maternal and paternal rows for all registrations in ONS 2025 table 6, column G. Before 2018 the English and Welsh resident district age counts sum to their published totals. The build checks this, and checks that later age counts do not exceed their totals. The original district workbook's 2013 figures for England are the one exception, described in the [ONS source record](../data/sources/ons.md). NISRA age counts reconcile to all births in every study year. [Source workbooks and their checks](../data/readme.md#sources).

## Recorded-to-expected ratios

The build matches national, all-age recorded live births from 1989 onwards to annual expectations for the same geography. It sums the unrounded expectations for every calendar year in the published period, including the allowance for unstated maternal ages. It divides the recorded count by this sum. Each year must have exactly one expectation. Releases with the same cases, overlapping periods, regional counts and source estimates for unknown outcomes cannot be added together. [Selection by source and period](../notes/202612061552-recorded-and-expected-live-births.md).

The field `comparison_basis` identifies how the sources match:

- `birth_year` pairs the registered cases with the expectation for the same national birth period.
- `birth_year_totals_differ` flags a difference between the register's published all-birth total and the total used in the expectation. The comparison uses each source's own figures.
- `registration_year_proxy` pairs Scottish births with the expectation for the same registration year. Delays in registration and differences in residence rules can affect this ratio.
- `diagnosis_period_only` gives the count by diagnosis period alongside expected births for the corresponding calendar years. The ratio is blank. For example, the English count of 671 in 2014 refers to cases diagnosed that year. Table 5.2 does not identify the year of each birth. [NCARDRS source record](../data/sources/ncardrs.md#coverage-and-case-definitions).

The [supplement](paper/supplement.qmd#estimating-births-in-2014) describes the separate calculation for 2014. It multiplies the English diagnosis-year count by the sum of the Doidge English birth-year estimates divided by the sum of the English diagnosis-year counts in 2011 to 2013. The sensitivity calculation uses 2005 to 2013. The comparison file retains the published dating rule.

In the [comparison file](../data/recorded-to-expected.csv), `register_all_live_births` gives the live birth denominator if the selected register observation supplies one. `population_live_births` gives the total births used to calculate the expectation. The separate field `denominator_check` records whether the totals are equal (`matched`), unequal (`different`) or the register total is missing (`unavailable`). Scotland keeps its registration-year flag even when the published totals differ. The ratio itself always uses expected live births with Down syndrome as its denominator.

For 1989 to 1997 the [supplement](paper/supplement.qmd#estimating-births-from-1989-to-1997) uses NDSCR table 13 reported live births by calendar year of diagnosis. It keeps the two pooled periods and also applies the same correction to each single year. The later comparison holds the 1998 English recording share fixed through 2013, divides the corrected count by the combined register population's age-based expectation, and applies that ratio to each target population. [Paper build instructions](paper/README.md#reproducing-the-exhibits).

## Checks across sources

The schema checks cover one table at a time. These checks compare sources or releases:

- The build compares each register's live birth denominator with the total births used in the expectation. It records the result in `denominator_check`.
- `scripts/build_paper_results.py` compares pooled EUROCAT counts with the study's rate for Great Britain. The exports give no separate count for each register, so they cannot check NCARDRS or CARIS directly. [EUROCAT source record](../data/sources/eurocat.md#counts-and-limits).
- The [note on register revisions](../notes/202612061622-effect-of-register-revisions.md) compares first published counts with later restatements. The [revised trend estimates](../notes/202612061725-corrected-denominators-and-trends.md) supersede its numerical results.

## Figures from PDF text

Some figures appear only in a report's text, for example where a table is published as an image. A parser may read such a figure from the PDF's extracted text. Its `location` names the page and the passage or table. A test pins the value.

## Projection inputs

The [ONS projection source record](../data/sources/ons-npp.md) identifies the release, checksum, selected variants and timing. The selection retains every UK country and maternal-age cell in the ten projection years. The historical comparison uses the study's original age inputs. [Projection calculations and sensitivity checks](report/projections.qmd).
