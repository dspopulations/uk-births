> [!NOTE]
> AI-assisted draft by Claude Code (Opus 5.5). AI-assisted revision by Codex (GPT-6). AI-assisted revision by Claude Code (Opus 5.5). AI-assisted revision by Claude Code (Opus 5.6).

# Live births with Down syndrome in the UK

This repository tracks live births of babies with Down syndrome in the UK from 1989, the first calendar year of diagnosis published by NDSCR for England and Wales combined. National series start later where the sources allow. [Study period](plans/readme.md#study-period).

The [maternal-age table](data/births-by-mother-age.csv) gives annual live births for Northern Ireland, Scotland, and England and Wales combined from 1989 to 2025. The [Northern Ireland source record](data/sources/nisra.md) identifies the releases with the most age detail. The [Scottish source record](data/sources/nrs.md) gives age detail by registration year. Separate resident counts for England and Wales start in 1993. The [ONS source record](data/sources/ons.md) lists the ages available in each series.

The [annual expected births](data/expected-live-births.csv) give the number of live births with Down syndrome expected from maternal ages in the absence of prenatal screening and selective termination. Estimates start in 1989, with separate figures for England and Wales from 1993. [Calculation and assumptions](docs/data-preparation.md#expected-live-births-with-down-syndrome).

The [recorded-to-expected ratios](data/recorded-to-expected.csv) compare national register counts with expected births for the same period. The [comparison by nation](notes/202612061552-recorded-and-expected-live-births.md) describes the annual series, Welsh whole-period counts and the limits of the Scottish comparison. The [rebuild of 6 December 2026](notes/202612061725-corrected-denominators-and-trends.md) supersedes its figures.

The [register table](data/register-observations.csv) includes [NCARDRS counts](data/sources/ncardrs.md) for deliveries in England from 2015 to 2023, with original and restated figures. It also includes live births for England and Wales combined by calendar year of diagnosis from 1989 to 2013. A separate release gives financial years of diagnosis from 1989/90 to 2007/08. The [source record](data/sources/ndscr.md) explains the difference between the recorded counts and the authors' estimates.

The registers that count births with Down syndrome have changed several times:

- The National Down Syndrome Cytogenetic Register (NDSCR) covered England and Wales from 1989.
- The National Congenital Anomaly and Rare Disease Registration Service (NCARDRS) replaced it in England in 2015.
- The [CARIS figures for Wales](data/sources/caris.md) include counts for overlapping periods from 1998 and annual counts for 2015 to 2020.
- Scotland's [linked records](data/sources/sliccd.md) cover 2000 to 2021. The [CARDRISS register](data/sources/cardriss.md) covers 2021 to 2024. Each release keeps its own live birth counts.
- Northern Ireland's [PHA core tables](data/sources/pha-ni.md) report births with Down syndrome. The tables do not give a separate live birth count. [Northern Ireland studies](data/sources/ni-studies.md) give live birth counts for several periods between 1961 and 2001.

The study puts these sources into one series, keeps every published version of each figure, and compares the sources with each other and with regional EUROCAT counts. It then models the trends with PyMC. It separates three drivers: the number of births, mothers' ages, and the remaining change in estimated births relative to age-expected births. The remaining change can reflect prenatal screening and termination, other pregnancy outcomes and changes in recording. The data alone cannot attribute it to screening policy.

The [corrected trend estimates](notes/202612061725-corrected-denominators-and-trends.md) compare England, Wales and Scotland and allow for changes in register or case definition. Excluding years in which the published birth totals differ leaves England alone. A separate comparison retains Scotland using the year of registration. The [period weights of 7 December 2026](notes/202612071138-recording-changes-within-register-periods.md) correct how those estimates allow for changes in recording within a register period.

## Documentation

The [working paper](docs/paper/index.qmd) brings together the UK estimates for 1989 to 2023. The [supplementary materials](docs/paper/supplement.qmd) give the register sources, annual estimates and sensitivity checks. Run `quarto render docs/paper` to build both documents in HTML, Word and PDF in `output/paper/`. See the [paper guide](docs/paper/README.md) to preview the manuscript or rebuild its tables and figures.

| Start here                                   | Purpose                                                  |
| -------------------------------------------- | -------------------------------------------------------- |
| [Study plan](plans/readme.md)                | Aims, limits, sources, analysis and milestones           |
| [Data guide](data/readme.md)                 | Sources, the tidy data schema and source records         |
| [Data preparation](docs/data-preparation.md) | How raw files become tidy tables, and the checks on them |
| [Model inventory](docs/models/README.md)     | Planned and registered models                            |
| [Research notes](notes/README.md)            | Dated source checks, analyses and decisions              |
| [Assistant instructions](AGENTS.md)          | Rules for contributors and coding assistants             |

## Setup

Install [uv](https://docs.astral.sh/uv/getting-started/installation/), then run:

```bash
git clone https://github.com/dspopulations/uk-births.git
cd uk-births
uv sync --locked
```

uv installs Python 3.14 from `.python-version` and the packages in `uv.lock`, including this project in editable mode. Run Python through `uv run` from the repository root. On Windows PowerShell, set `$env:PYTHONUTF8 = '1'` first.

The configured platforms are Linux x86-64 and arm64, Apple Silicon macOS and Windows AMD64. Reports need the [Quarto CLI](https://quarto.org/docs/get-started/), which `uv sync` does not install.

## Checks

Install [fnm](https://github.com/Schniz/fnm) to select the Node.js version in `.nvmrc`, and [pnpm](https://pnpm.io/installation) at the version pinned in `package.json`. Then run the [checks in the contributing guide](CONTRIBUTING.md#checks-before-opening-a-pull-request).

## Data and licences

- Code uses AGPL-3.0-or-later. See [LICENSE](LICENSE).
- Documentation, reports and papers use [Creative Commons Attribution 4.0 International](docs/LICENSE).
- Data keep their source terms. Most UK sources publish under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). Each [source record](data/sources/README.md) states the terms that apply.

## Technical report and projections

The [technical report](docs/report/index.qmd) covers historical evidence, register completeness and projections from ONS births by maternal age. Build it with `quarto render docs/report`. The [run identifier](docs/paper/_analysis-run.qmd) names the fits behind the paper and the report. The [model and projection note](notes/202612081015-modern-models-and-projections.md) describes the first three fits, and the [Scottish overlap note](notes/202612081048-scottish-overlap.md) the fourth. The [refit note](notes/202612231840-refit-with-pymc-6-5.md) describes the current run. The [reviewer instructions](docs/paper/README.md#reviewer-materials) give the commands for the paper and report.
