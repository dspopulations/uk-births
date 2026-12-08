> [!NOTE]
> AI-assisted draft by Codex (GPT-6).

# Render the paper and supplementary materials

Edit the [working paper](index.qmd) and [supplementary materials](supplement.qmd) separately. Both use [references.bib](references.bib). To preview it while writing, run `quarto preview docs/paper` from the repository root.

Run `quarto render docs/paper` to build the HTML, Word and PDF editions of both documents in `output/paper/`. The main files are named `index` and the supplementary files are named `supplement`, each with the appropriate format extension. To render HTML alone, run `quarto render docs/paper --to html`. The PDF edition needs a TeX installation such as [TinyTeX](https://quarto.org/docs/output-formats/pdf-engine.html).

Quarto reads the main summary table, all three figures and the ten supplementary tables from this directory, so you can render a fresh checkout before running the analysis. When the data change, use the steps below to rebuild the exhibits. The table script writes `_table-main-periods.qmd` for the working paper and `_table-coverage.qmd`, `_table-births.qmd`, `_table-nations.qmd`, `_table-historical-sensitivity.qmd`, `_table-birth-year-check.qmd`, `_table-northern-ireland.qmd`, `_table-scotland.qmd`, `_table-joint-nations.qmd` and `_table-pooled-joint.qmd`. The documents include the tables by filename.

## Reproducing the exhibits

The manuscript uses the register releases in Supplementary Table 1 and the UK analyses of 7 December 2026. On a fresh checkout, create `data/raw/ncchd/` and save the Welsh Government's 2020 maternity workbook there as `maternity-and-birth-statistics-2020.ods`. The first script verifies the workbook's SHA-256 checksum before it reads the maternal-age table. [Download the workbook](https://www.gov.wales/sites/default/files/statistics-and-research/2021-05/maternity-and-birth-statistics-2020.ods) and [check the expected SHA-256 in the source record](../../data/sources/ncchd.md#release).

The first script builds the earlier comparison based on pooled diagnosis years. The second writes the population inputs for the paper under `uk-reductions/register-completeness/`. Before 1998 they support both single diagnosis years and the two pooled periods. In 1998 to 2013 those inputs use the English birth-year estimates from [Doidge table S3](../../data/sources/doidge.md), separate national maternal-age expectations and Scottish counts from 2000. For 2014 it reads English diagnosis-year counts from the PHE 2015 release in `data/recorded-to-expected.csv`. The file `english-2014-adjustments.csv` beside the population inputs gives both overlap periods, their totals, the two multipliers and the resulting English estimates.

The table script also writes unrounded annual national contributions and the effects of varying the Scottish and Northern Irish ratios in `historical-nation-sensitivity.csv`. Its `historical-birth-year-check.csv` compares the same diagnosis-year method with the later English, Scottish and UK birth-year series. The file `northern-ireland-scenarios.csv` gives the annual inputs and unrounded totals for the two checks based on the Devlin and Morrison neonatal count in `data/register-observations.csv`. It includes 1998 to 2001 so the five-year comparison can be reproduced. The Scottish checks write annual UK totals to `scottish-scenarios.csv` and the pooled Scottish counts, predictions and ratios for both comparison periods to `scottish-comparisons.csv`. The file `joint-nation-scenarios.csv` gives the reference and four unrounded joint UK estimates for each diagnosis year from 1989 to 1997 and Scottish comparison period. The file `pooled-joint-comparison.csv` gives the unrounded UK birth totals, denominators, annual averages and prevalence in the two pooled periods for the reference and each of the eight joint scenarios. These files sit under `uk-reductions/`.

Run the commands below from the repository root. The fifth and sixth scripts rebuild the main summary table, Supplementary Tables 1 to 9 and Figures 1 and 2. Those two scripts write their input checksums under `uk-reductions/` in the selected output directory (`output/` by default, or the directory set by `DSPOP_UK_BIRTHS_OUTPUT_ROOT`). In `paper-results-inputs.json`, paths inside the checkout are relative to the repository root and paths outside it are absolute. In `paper-figure-2-inputs.json`, paths are relative to the directory containing the manifest.

```sh
uv run python scripts/estimate_uk_reductions.py
uv run python scripts/estimate_register_adjusted_births.py
uv run python scripts/estimate_births_at_2015_ages.py
uv run python scripts/estimate_period_contrasts.py
uv run python scripts/build_paper_results.py
uv run python scripts/build_paper_figure_2.py
uv run python scripts/build_paper_figure_3.py
```

The final script builds Figure 3 and Supplementary Table 10 directly from the [England and Wales table 13 extract](../../data/extracted/ndscr-2013.json), [English prenatal outcome counts](../../data/extracted/ncardrs-prenatal-outcomes.csv) and [Scottish booking cohorts, sheet 7.5](../../data/sources/phs-screening.md). To refresh the English counts, place the 2015 report and 2021 workbook beside the other workbooks in `data/raw/ncardrs/`, check the files against the [release checksums](../../data/sources/ncardrs.md#releases) and run `uv run python scripts/extract_prenatal_outcomes.py`.
