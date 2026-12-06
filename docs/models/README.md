> [!NOTE]
> AI-assisted draft by Claude Code (Opus 5.5).

# Model inventory

No model is registered yet. UKB identifiers record the order of development; a larger number does not mean a preferred model.

## Planned models

| Model | Data                                | Structure                                                                                                   | Question                                                                    |
| ----- | ----------------------------------- | ----------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------- |
| UKB01 | Live births, one source per nation  | Negative binomial counts around expected births times a smooth ratio over years                             | How has the ratio of live births to expected births changed?                |
| UKB02 | As UKB01, all nations               | One UK trend with a deviation for each nation                                                               | Do the nations differ, once small counts borrow strength?                   |
| UKB03 | Several sources per nation and year | Each source a noisy reading of one latent count, with completeness factors and steps at changes of register | How much do the sources disagree, and does the trend survive their changes? |
| UKB04 | Counts by outcome                   | All affected pregnancies, then the share born alive                                                         | How much of the trend comes from prenatal diagnosis and termination?        |

Expected births come from births by mother's age and the Morris maternal-age curve. See [expected.py](../../src/dspopulations_uk_births/expected.py).

## Registering a new model

1. Give it the next UKB identifier and add a module in `src/dspopulations_uk_births/models/`.
2. Add a row to the table above, moving it from planned to registered, with its role.
3. Write prior predictive checks, and show the priors give plausible counts.
4. Add a parameter-recovery test on simulated data, marked `slow`.
5. Write each fit to a run directory with a manifest of its data, code and package versions.
6. Check sampler diagnostics before reporting any result.
7. Record the first fit in a dated note.
