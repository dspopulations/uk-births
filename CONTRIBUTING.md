> [!NOTE]
> AI-assisted draft by Claude Code (Opus 5.5).

# Contributing

We welcome corrections, new sources, code and interpretation. Submit repository changes by pull request.

## Sources and data

If you know of a source of counts of births with Down syndrome in any UK nation, or of an error in one we use, open an issue. Say what the source covers, where it is published and under what terms.

This study uses published aggregate figures only. Do not send record-level data about individual births or pregnancies.

## Code, models and reports

Follow the [assistant instructions](AGENTS.md), which apply to everyone. In particular:

- give each new source a record in `data/sources/`;
- build tidy tables from raw files with code, never by hand;
- register each model and describe it in the [model inventory](docs/models/README.md);
- add a row to the [notes index](notes/README.md) for each new note.

Code uses AGPL-3.0-or-later. Documentation and reports use CC BY 4.0. See the [code licence](LICENSE) and the [documentation licence](docs/LICENSE).

Identify the AI tool and model near the top of any assisted document, pull request, issue or comment, and keep earlier attribution.

## Checks before opening a pull request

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

Run `uv run pytest -m slow` as well when a change affects a model. Run `pnpm run format` to apply Markdown formatting.

## Commit messages

Use a [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/) subject, such as `docs(notes): record the CARIS source check`. Put the reasons in the body, and issue-closing references such as `Closes #12` in the body or the pull request description.
