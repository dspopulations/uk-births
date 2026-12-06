> [!NOTE]
> AI-assisted draft by Claude Code (Opus 5.5).

# Data preparation

No source has a parser yet. This guide describes the pipeline each one will follow.

## Steps

1. **Record the source.** Write `data/sources/<source>.md` from the [template](../data/sources/README.md), including its terms.
2. **Save the raw files.** Put each published file, unchanged, in `data/raw/<source>/`. Record its SHA-256 checksum and the date it was read. `.gitattributes` turns off line-ending conversion under `data/raw/`, so a checkout keeps the published bytes.
3. **Parse.** Add `src/dspopulations_uk_births/sources/<source>.py`. It reads the raw files and returns frames with the [schema](../src/dspopulations_uk_births/schema.py) columns. For each figure, it records where it was read: a sheet and cell range, a table, or a page and sentence.
4. **Test the parser** against the raw files, with expected values for a few figures checked by eye against the publication.
5. **Build the tidy tables.** A preparation script, still to be written, runs every parser and writes `data/register-observations.csv` and `data/births-by-mother-age.csv`.
6. **Validate.** Run `uv run python scripts/validate_data.py`. CI runs it too.

## Checks across sources

These need more than one source, so they live in analysis scripts and notes rather than in the schema checks:

- register denominators against ONS, NRS and NISRA births;
- NCARDRS against EUROCAT for England, and CARIS against EUROCAT for Wales;
- each release against the previous one, listing every revised figure.

## Figures from PDF text

Some figures appear only in a report's text, for example where a table is published as an image. A parser may read such a figure from the PDF's extracted text. Its `location` names the page and quotes enough of the sentence to find it. A test pins the value.
