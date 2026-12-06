> [!NOTE]
> AI-assisted draft by Claude Code (Opus 5.5).

# Live births with Down syndrome in the UK

This repository tracks how many babies with Down syndrome are born alive in each nation of the UK, and how that number changes over time.

> [!WARNING]
> This study has only just started. The repository holds its plan and scaffolding, and no data or results yet.

The registers that count births with Down syndrome have changed several times:

- The National Down Syndrome Cytogenetic Register (NDSCR) covered England and Wales from 1989.
- The National Congenital Anomaly and Rare Disease Registration Service (NCARDRS) replaced it in England in 2015.
- Wales has its own register, CARIS, from 1998.
- Scotland's register, CARDRISS, counts births from 2021.
- Northern Ireland has no register.

The study puts these sources into one series, keeps every published version of each figure, and checks the sources against each other and against EUROCAT. It then models the trends with PyMC. It separates three drivers: the number of births, mothers' ages, and the reduction in live births that follows prenatal screening and termination.

## Documentation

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

Install [fnm](https://github.com/Schniz/fnm) to select the Node.js version in `.nvmrc`, and [pnpm](https://pnpm.io/installation) at the version pinned in `package.json`. Then run:

```bash
uv run ruff check src scripts tests
uv run ruff format --check src scripts tests
uv run ty check
uv run python scripts/validate_data.py
uv run pytest
pnpm install --frozen-lockfile
pnpm run spellcheck
pnpm run format:check
```

The default pytest run excludes slow model fits. Run `uv run pytest -m slow` when a change needs them.

## Data and licences

- Code uses AGPL-3.0-or-later. See [LICENSE](LICENSE).
- Documentation, reports and papers use [Creative Commons Attribution 4.0 International](docs/LICENSE).
- Data keep their source terms. Most UK sources publish under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). Each [source record](data/sources/README.md) states the terms that apply.
