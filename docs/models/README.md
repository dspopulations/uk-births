> [!NOTE]
> AI-assisted draft by Claude Code (Opus 5.5). AI-assisted revision by Codex (GPT-6). AI-assisted revision by Claude Code (Opus 5.6).

# Model inventory

## Registered models

| Model                                                       | Data                                                                | Quantity estimated                                                                               | First fit                                                                    |
| ----------------------------------------------------------- | ------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------ | ---------------------------------------------------------------------------- |
| [UKB01](../../src/dspopulations_uk_births/models/modern.py) | Modern register counts and fixed recording                          | National trends in estimated actual births relative to age-expected births                       | [8 December 2026](../../notes/202612081015-modern-models-and-projections.md) |
| [UKB03](../../src/dspopulations_uk_births/models/modern.py) | Modern register counts and Scottish validation cells                | National trends and register recording under explicit priors                                     | [8 December 2026](../../notes/202612081015-modern-models-and-projections.md) |
| [UKB02](../../src/dspopulations_uk_births/models/ukb02.py)  | Annual recorded and expected counts for England, Wales and Scotland | Shared annual trend and differences in the rates of change between nations                       | [6 December 2026](../../notes/202612061614-shared-ratio-trend.md)            |
| [UKB05](../../src/dspopulations_uk_births/models/ukb05.py)  | Annual recorded and expected counts for England, Wales and Scotland | Relative change per year within each nation, allowing a change in level at each change of method | [6 December 2026](../../notes/202612061600-national-ratio-trends.md)         |

### UKB02 assumptions

UKB02 uses the same annual counts, expected births, register levels and negative binomial count distribution as UKB05 below. It fits an annual log change for each nation. A nation's slope equals the shared slope plus its own deviation. The deviations sum to zero, so the shared slope is the equally weighted mean of the fitted nations' log changes. On the percentage scale this gives the geometric mean of their annual change factors, expressed as a percentage change. The main fit covers England, Wales and Scotland over the years available for each. [Model and fitted results](../../notes/202612061614-shared-ratio-trend.md).

The prior for the shared slope is normal with mean zero and standard deviation 0.10. The deviations have a zero-sum normal distribution with scale $s$. The prior for $s$ is the positive half of a normal distribution centred at zero with standard deviation 0.03. Conditional on $s$, the difference between two log slopes has standard deviation $\sqrt{2}s$. The fit estimates $s$ from the data, so the nations can differ while short series draw on information from longer ones. The separate level and extra count variation priors follow UKB05. [PyMC zero-sum normal distribution](https://www.pymc.io/projects/docs/en/stable/api/distributions/generated/pymc.ZeroSumNormal.html).

The sensitivity analysis can fit an assumed recording fraction in each year as a multiplier of the expected count. It also estimates the effect of small changes after fitting. That approximation weights each register period by how much its annual counts tell us about the national slope after allowing for a separate period level. A direct fit also lets the amount of sharing between nations change. [Period weights and comparison with a direct fit](../../notes/202612071138-recording-changes-within-register-periods.md).

Run `uv run python scripts/fit_shared_ratio_trend.py` after building the comparison data. Each scenario under `output/UKB02/<timestamp>/` has a manifest, selected data, posterior draws, prior and posterior predictive summaries, annual percentage changes and direct differences in percentage points per year. The fit script checks the sampler before writing the result tables. The [recovery test](../../tests/test_ukb02.py) checks the shared change, national slopes, their differences and the register levels against known values. Run it with `uv run pytest -m slow tests/test_ukb02.py`.

The denominator checks record the selected years and available comparisons. Excluding all known differences leaves England alone. Requiring confirmed matches removes three more English years. UKB05 fits England in both cases. A separate UKB02 fit retains the Scottish registration-year proxy except in 2020 and estimates the England–Scotland difference and two-nation mean. [Rebuilt data and fitted results](../../notes/202612061725-corrected-denominators-and-trends.md).

To measure the effect of different birth totals while retaining the same years, run `uv run python scripts/check_register_birth_totals.py`. This check uses each Welsh and Scottish register total with the national average Morris risk for that year. [Assumption about mothers' ages and fitted trends](../../notes/202612061744-rescaling-register-birth-totals.md).

The [register maternal-age analysis](../../notes/202612061821-changing-register-maternal-ages.md) keeps each Welsh and Scottish birth total fixed and lets the difference from national maternal ages change over time. Run `uv run python scripts/check_register_age_sensitivity.py` to reproduce the annual expectations, shared trend and national differences.

The [revision analysis](../../notes/202612061622-effect-of-register-revisions.md) refits UKB02 with the earliest and latest counts for the same national population and definition. Run `uv run python scripts/check_ratio_revisions.py` to reproduce the fits and the count-by-count audit.

The [maternal-age sensitivity analysis](../../notes/202612061635-maternal-age-sensitivity.md) varies the risk curve and the allocation of grouped births while holding all 40 recorded counts fixed. Run `uv run python scripts/check_maternal_age_sensitivity.py` for the expected counts, shared and national trends, and pairwise differences under all 21 combinations.

The [register completeness analysis](../../notes/202612061643-register-completeness.md) varies the share of eligible live births recorded over time. It applies assumed changes to the fitted recorded trends and also fits selected changes using a known relative recording factor in the mean count. Run `uv run python scripts/check_register_completeness.py` for the shared and national results.

The [joint sensitivity analysis](../../notes/202612061705-joint-trend-sensitivity.md) crosses changes in register completeness with the maternal-age risk curves, age-band allocations and matched count versions. Run `uv run python scripts/check_joint_sensitivity.py <completeness-run-directory>` for the full scenario tables, including uncertainty in national differences.

The [joint register age analysis](../../notes/202612061836-joint-register-age-sensitivity.md) also varies the Welsh and Scottish age distributions at their published register totals. It compares each national difference and the shared trend with the same assumptions at zero age gap. Run `uv run python scripts/check_joint_register_age.py <register-age-run> <completeness-run>`, then `uv run python scripts/check_joint_register_age_extremes.py <joint-register-age-run>`.

The [threshold analysis](../../notes/202612061903-trend-thresholds.md) calculates how much recording would have to change for the shared median or a national difference to cross zero. It checks the assumed maternal ages against published age groups in Wales and Scotland. Run `uv run python scripts/check_trend_thresholds.py <joint-register-age-run>`, then `uv run python scripts/check_threshold_age_evidence.py <threshold-run>`. The second script needs the [Welsh workbook](../../data/sources/ncchd.md) in `data/raw/ncchd/`.

The [comparison of recording thresholds](../../notes/202612070855-fitted-recording-thresholds.md) fits the recording change in the mean count for the shared trend and each direction of the three national differences. It compares both methods within the same published maternal-age bounds. Run `uv run python scripts/fit_recording_thresholds.py <threshold-run>`, then `uv run python scripts/check_fitted_recording_thresholds.py <fitted-run>`. A script stops if an earlier run used code or data that have since changed. Repeat the earlier run first.

### UKB05 assumptions

For each nation and year the mean recorded count is the expected count from mothers' ages multiplied by a fitted ratio. The logarithm of the ratio is a straight line in time. Each nation has its own slope. Each register or case definition has its own level at the mean year of that period. This allows an abrupt change of level between methods without requiring the annual trend to explain it. The negative binomial distribution allows the annual counts to vary more than a Poisson distribution. If the mean count is $m$ and the extra relative standard deviation is $c$, the variance is $m + (cm)^2$. Years are conditionally independent given these parameters. [PyMC count distribution](https://www.pymc.io/projects/docs/en/stable/api/distributions/generated/pymc.NegativeBinomial.html).

Before fitting, the log ratio at each midpoint has a normal distribution with mean $\log(0.5)$ and standard deviation 0.4. The log change per year has mean zero and standard deviation 0.10. This places 95% prior probability between a fall of about 18% and a rise of about 22% per year. Each nation's $\log(c)$ has mean $\log(0.06)$ and standard deviation 0.8. These parameters have independent priors. The fit treats the Morris expectations as fixed. The sensitivity analyses widen the slope prior, allow a separate slope for each method, or restrict the data by agreement between published birth totals.

Run `uv run python scripts/fit_ratio_trends.py` after building the comparison data. Each fit has its own directory under `output/UKB05/<timestamp>/`, with the selected observations, posterior draws, annual fitted values, prior and posterior predictive summaries, and a manifest with the input and code hashes, package versions, sampler settings and diagnostics. The [recovery test](../../tests/test_ukb05.py) checks the slopes, register levels and extra variation with simulated counts. Run it with `uv run pytest -m slow tests/test_ukb05.py`.

### UKB01 and UKB03 assumptions

Both modern models use the 2015–2023 register counts and the same register-population expectations as the paper. UKB01 holds recording fixed. UKB03 fits register-specific changes in recording and uses the overlap of routine and enhanced records in the Scottish singleton validation study. Its wider-prior sensitivity tests how strongly the result depends on prior information. The [technical report](../report/models.qmd) gives the likelihood, priors, limits on identification and predictive checks. The [recovery tests](../../tests/test_modern_models.py) check both slopes before and after 2019, the product of recording and the ratio, and externally calibrated recording. A fourth fit omits the 2019 and 2020 Scottish annual counts that overlap the validation study. It retains the validation cells and the reference priors. The four scenario directories include checked manifests, posterior draws and annual fits. [Reproduction instructions](../paper/README.md#reviewer-materials).

## Planned models

| Model | Data              | Structure                                           | Question                                                             |
| ----- | ----------------- | --------------------------------------------------- | -------------------------------------------------------------------- |
| UKB04 | Counts by outcome | All affected pregnancies, then the share born alive | How much of the trend comes from prenatal diagnosis and termination? |

Expected births come from births by mother's age and the Morris maternal-age curve. See [expected.py](../../src/dspopulations_uk_births/expected.py).

## Registering a new model

1. Give it the next UKB identifier and add a module in `src/dspopulations_uk_births/models/`.
2. Add a row to the table above, moving it from planned to registered, with its role.
3. Write prior predictive checks, and show the priors give plausible counts.
4. Add a parameter-recovery test on simulated data, marked `slow`.
5. Write each fit to a run directory with a manifest of its data, code and package versions.
6. Check sampler diagnostics before reporting any result.
7. Record the first fit in a dated note.
