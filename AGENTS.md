> [!NOTE]
> AI-assisted draft by Claude Code (Opus 5.5). AI-assisted revision by Claude Code (Opus 5.6).

# Repository assistant instructions

Keep `AGENTS.md`, `CLAUDE.md` and `.github/copilot-instructions.md` identical when changing these instructions. A test compares them.

## Purpose and scope

This repository tracks live births of babies with Down syndrome in each UK nation over time. Read `plans/readme.md` for the aims and limits, `data/readme.md` for sources and the data schema, and `notes/README.md` for the status of research notes.

Keep these quantities apart:

- **Recorded counts**: what a register or other source published.
- **Expected births**: births by mother's age multiplied by a maternal-age risk curve. With the Morris curve, they are the live births that mothers' ages alone would give without prenatal screening and selective termination. The curve counts live births, so it already leaves out affected pregnancies that would end in miscarriage or stillbirth. They are not an estimate of true prevalence.
- **Modelled estimates**: posterior quantities from a model. They depend on its assumptions and on external information.

A register's count is not the true number of births with Down syndrome. Registers differ in coverage, definitions and completeness, and they revise earlier years as diagnoses arrive.

## Writing

Use British English, plain language, short words, active voice and one idea per sentence. Use sentence-case headings and straight quotes. Avoid em dashes, filler, emotive judgements and unsupported claims. Give a source and date for each fact a reader may need to check. Keep dated evidence separate from current instructions. Use one line per prose paragraph, with blank lines between paragraphs.

Do not invent figures, sources, names or dates. Where a fact is not known, leave a placeholder in square brackets that says what is needed, for example `[find where the NDSCR annual reports are archived]`.

## AI disclosure

Label AI-assisted documents, pull requests, issues and comments at the top. Name the actual tool and model. Keep earlier disclosures when editing.

For Markdown:

```markdown
> [!NOTE]
> AI-assisted revision by Claude Code (Opus 5.5).
```

For Quarto, place a callout after the YAML front matter:

```markdown
::: {.callout-note title="AI-assisted"}
AI-assisted revision by Claude Code (Opus 5.5).
:::
```

## Environment and checks

Use Python 3.14 through uv from the repository root. On Windows, set `PYTHONUTF8=1`.

```bash
uv sync --locked
uv run ruff check src scripts tests
uv run ruff format --check src scripts tests
uv run ty check
uv run python scripts/validate_data.py
uv run pytest
pnpm install --frozen-lockfile
pnpm run spellcheck
pnpm run format:check
```

Run these before creating a pull request and resolve the findings. Spellcheck uses en-GB and `config/spellcheck/allow-en.txt`. Add legitimate unknown words to that file. Do not rewrite accurate prose to avoid a false positive.

The default pytest run excludes `slow` tests. Run `uv run pytest -m slow` when a change needs posterior-quality or parameter-recovery checks.

`uv run ty check` checks `src`, `scripts` and `tests` with the `[tool.ty]` settings in `pyproject.toml`. Fix the code or annotation first. For an inaccurate third-party annotation, add `# ty: ignore[rule-name]` on the line with a comment giving the reason.

Keep `uv.lock` and `pnpm-lock.yaml` committed. After changing dependencies, run `uv lock` and `uv sync --locked`. Put runtime needs in `[project.dependencies]` and tooling in the `dev` dependency group.

## Shared utilities

`pyproject.toml` takes `dse-research-utils` from a public tag of the [research repository](https://github.com/dseinternational/research). It supplies the scientific stack, including PyMC, PyTensor, nutpie and ArviZ. Add a need that other DSE research repositories share to that package, not here.

- Scripts call `dse_research_utils.environment.setup.init_script()` in `main()`.
- Notebooks call `init_workbook()`.
- Figures take their colours by role from `plot_colours.py`, which draws on the DSE design tokens.
- Use `file_io.py` to write JSON and CSV files that reports or other processes read. It replaces files atomically.

## Data rules

Read `data/readme.md` and `docs/data-preparation.md` before adding a source or changing a derivation.

- Keep each published file unchanged in `data/raw/<source>/`, with its checksum in the source record. Do not edit raw files.
- Give each source a record in `data/sources/`, using the template in `data/sources/README.md`.
- Build the tidy tables in `data/` from the raw files with code. Do not type figures into CSV files by hand. Where a figure exists only in a PDF's text, the parser must say where it was read.
- Keep every published version of a figure. A restated figure is a new row with its own `release` and `vintage`, not a replacement.
- Keep each source's period and the event that dates its cases, such as the calendar year of delivery or the financial year of diagnosis. Convert between them only under a stated assumption.
- Keep a source's own estimates, such as one that allows for unknown outcomes, apart from its recorded counts, with `figure_type`.
- Compute expected births from single years of mother's age where a source gives them. For wider bands, weight each band by births by single year of age from a reference population, and say which. Do not spread births evenly across a band: that overstates expected births in the older bands.
- Give each case definition an identifier in the `definition` column, and describe in the source record what it includes, such as partial trisomies. A change of definition gets a new identifier.
- Do not use the DHSC abortion statistics under ground E as a count of terminations for Down syndrome. The Department of Health's own matching against NDSCR found them under-reported. Use the registers' counts by outcome.
- Commit raw files only when their licence allows redistribution. Record the licence in the source record.

## Models

Statistical models use PyMC. Register each model in `src/dspopulations_uk_births/models/` and describe it in `docs/models/README.md`, following the registration checklist there. Each registered model needs:

- prior predictive checks;
- a parameter-recovery test on simulated data, marked `slow`;
- a run directory with a manifest of the data, code and package versions used;
- sampler diagnostics checked before any result is reported.

A posterior interval describes uncertainty given the model. It does not cover every bias in the sources. Report scenarios separately; do not pool their draws without justified weights.

## Notes and reports

Name notes `YYYYMMDDHHMM-slug.md` and add a row for each to `notes/README.md`. A test checks the index. A note records what was true when it was written. Correct an earlier conclusion with a notice that links to its successor.

The report book in `docs/report` renders in place to `output/report`, which git ignores: run `quarto render docs/report`. The working paper and supplement in `docs/paper` render to `output/paper`: run `quarto render docs/paper`. Scripts write the tables and figures that the paper and report include. Do not edit those files by hand. See `docs/paper/README.md` for the order to run the scripts.

## Code conventions

Every Python source file starts with:

```python
# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
```

Use Ruff for style and imports. Commit notebooks as Jupytext percent-format `.py` files; `.ipynb` files are ignored. Use Conventional Commits, such as `feat(sources): parse NCARDRS 2023 data tables`.

## Licences

- Code uses AGPL-3.0-or-later. See `LICENSE`.
- Documentation, reports and papers use CC BY 4.0. See `docs/LICENSE`.
- Data keep their source terms, recorded in each source record. They are not covered by CC BY 4.0.
