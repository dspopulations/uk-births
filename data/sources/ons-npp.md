> [!NOTE]
> AI-assisted draft by Codex (GPT-6).

# ONS national population projections

On 21 May 2026 the Office for National Statistics published the 2024-based national population projections in long format (release 3436). The births field gives projected births by mother's age at her last birthday for England, Wales, Scotland and Northern Ireland. These are demographic projections under stated assumptions. Read on 8 December 2026. [Release and fields](https://www.ons.gov.uk/peoplepopulationandcommunity/populationandmigration/populationprojections/adhocs/34362024basednationalpopulationprojectionslongformatdataset).

The CSV contains public sector information under the Open Government Licence v3.0, attributed to the Office for National Statistics. Keep the large original locally. [ONS terms](https://www.ons.gov.uk/help/termsandconditions/openlicence).

## Release used

The original CSV is `data/raw/ons-npp/2024basednpplongformat.csv`. Its SHA-256 is `bca2bd0ae038d6d4d18fa64023cf38be07dfba2aa3cc70aa249e9e3950f4e252`. Save the unchanged file there to refresh the extract. [Download the CSV](https://www.ons.gov.uk/file?uri=/peoplepopulationandcommunity/populationandmigration/populationprojections/adhocs/34362024basednationalpopulationprojectionslongformatdataset/2024basednpplongformat.csv).

Run `uv run python scripts/extract_projection_births.py` to rebuild `data/extracted/ons-projected-births.csv`. The parser verifies the checksum and the complete grid of births for ages 15 to 46, all four nations, years ending at mid-year from 2027 to 2036, and the principal, high and low fertility variants. Births appear on the female rows, classified by mother's age. The count includes babies of both sexes. The extract preserves ONS's integer counts. The paper's historical series uses calendar years for most birth counts. [ONS methods](https://www.ons.gov.uk/peoplepopulationandcommunity/populationandmigration/populationprojections/methodologies/nationalpopulationprojectionsqmi).

The central calculation uses each age as labelled. A separate check treats ages 15 and 46 as open bands and weights the ages within each band by the Scottish single-age distribution of births in 2022 to 2025. These two calculations test the treatment of the tails. Neither adds births to the ONS total.

On 8 December 2026 we summed the principal variant across ages and nations for each of the ten years. Every UK total agreed with the separate ONS principal UK summary workbook, sheet PERSONS, row Births, after converting thousands to births. The year ending mid-2027 total was 648,104 and the year ending mid-2036 total was 629,068. [UK principal summary, table A1-1](https://www.ons.gov.uk/peoplepopulationandcommunity/populationandmigration/populationprojections/datasets/tablea11principalprojectionuksummary).
