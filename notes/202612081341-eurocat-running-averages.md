> [!NOTE]
> AI-assisted draft by Codex (GPT-6).

# Five-year EUROCAT averages and de Graaf's UK estimates for 2014 and 2015

On 8 December 2026 we tested the effect of the choice of years on the [UK prevalence comparison](202612081131-uk-prevalence-comparison.md). Using the five years ending in each target year gave UK estimates of 10.19 per 10,000 live births in 2014 and 10.26 in 2015. De Graaf and colleagues' chart shows about 9.5 and 9.7 respectively. We read the solid line at the final two birth years against the prevalence scale and report it to one decimal place. Their tabulated UK rate of 10.32 covers all five years from 2011 to 2015. [UK chart, printed p. 180](https://media.springernature.com/full/springer-static/esm/art%3A10.1038%2Fs41431-022-01124-8/MediaObjects/41431_2022_1124_MOESM1_ESM.pdf#page=181) and [five-year rate, p. 249](https://media.springernature.com/full/springer-static/esm/art%3A10.1038%2Fs41431-022-01124-8/MediaObjects/41431_2022_1124_MOESM1_ESM.pdf#page=250).

## Which years and registers entered the calculation?

The authors pooled regional data and used five-year running averages where national data were unavailable. Their UK section gives no rule for the years at the end of the series. Northern England, South West England, Thames Valley, Wales and Wessex contributed through 2015. East Midlands and South Yorkshire also contributed through 2012. None of these registers covered Scotland. We used the August 2026 six-register totals through 2012 and the five-register totals from 2013 onwards. A separate check held the five registers fixed for every year. [General methods, p. 3](https://media.springernature.com/full/springer-static/esm/art%3A10.1038%2Fs41431-022-01124-8/MediaObjects/41431_2022_1124_MOESM1_ESM.pdf#page=4), [UK methods, p. 15](https://media.springernature.com/full/springer-static/esm/art%3A10.1038%2Fs41431-022-01124-8/MediaObjects/41431_2022_1124_MOESM1_ESM.pdf#page=16) and [register list, p. 31](https://media.springernature.com/full/springer-static/esm/art%3A10.1038%2Fs41431-022-01124-8/MediaObjects/41431_2022_1124_MOESM1_ESM.pdf#page=32).

## From regional counts to UK rates

We summed the recorded live births with Down syndrome (`LB N`) and the reported birth populations (`Population`) over each period. This weights each year by the births it contributes. We applied the resulting proportion to all live births in Great Britain in the target year. For Northern Ireland we used 77% of our age-based expectation, following de Graaf and colleagues' estimate of about 23% fewer births than expected in 2010–2015. We divided the sum of the two estimated counts by all UK live births in the target year and multiplied by 10,000. [EUROCAT workbooks, column definitions and checksums](../data/sources/eurocat.md), [national birth totals and age-based expectations](../data/expected-live-births.csv) and [Northern Ireland assumption, p. 16](https://media.springernature.com/full/springer-static/esm/art%3A10.1038%2Fs41431-022-01124-8/MediaObjects/41431_2022_1124_MOESM1_ESM.pdf#page=17).

| Input or result                                                 |      2014 |      2015 |
| --------------------------------------------------------------- | --------: | --------: |
| Five years ending in the target year                            | 2010–2014 | 2011–2015 |
| Recorded regional live births with Down syndrome                |     1,128 |     1,048 |
| Regional birth denominator                                      | 1,132,711 | 1,047,535 |
| Regional rate per 10,000 births                                 |      9.96 |     10.00 |
| All live births in Great Britain                                |   751,767 |   752,776 |
| Age-expected live births with Down syndrome in Northern Ireland |     55.34 |     56.80 |
| Estimated Northern Ireland births at 77% of expectation         |     42.61 |     43.74 |
| All UK live births                                              |   776,161 |   776,991 |
| Estimated UK rate per 10,000 live births                        |     10.19 |     10.26 |

For example, the 2014 UK estimate is 10,000 × [(1,128 / 1,132,711) × 751,767 + 0.77 × 55.34] / 776,161 = 10.19 per 10,000. The build uses the unrounded inputs in both years.

## How much did the choice of years matter?

Among five-year periods containing the target year and ending by 2015, there are two choices for 2014. Moving from 2010–2014 to 2011–2015 raised the 2014 UK rate by less than 0.05 per 10,000, to 10.24. For 2015, the only such period is 2011–2015. Keeping only the five continuing registers throughout raised the regional rates to 10.07 and 10.12 and the UK rates to 10.30 and 10.37. [Supplementary Table 17, all periods and estimates](../docs/paper/_table-eurocat-windows.qmd).

Centred periods cut short at 2015 gave UK rates of 10.17 (2012–2015 for 2014) and 10.67 (2013–2015 for 2015). Including the later years in the current release gave 10.68 (2012–2016) and 10.98 (2013–2017). In 2016 the five registers recorded 222 affected live births among 173,349 births, or 12.81 per 10,000. These full centred periods go beyond the years the authors list. [EUROCAT exports](../data/sources/eurocat.md#release-and-terms).

With single-year counts the UK estimates were 11.73 and 10.48. Averaging the five years ending in each target year therefore moved 2014 much closer to the published chart. The change in 2015 was smaller. Every scenario in Table 17 remained above the chart in both years. We cannot assign the remaining differences to a particular cause without the authors' regional counts, denominators and choice of years.

## Reproducing the table

Run `uv run python scripts/build_paper_results.py` after preparing the national inputs. It writes the table for the supplement and the unrounded counts, denominators and rates for all twelve combinations of scenario and target year to `output/uk-reductions/eurocat-running-averages.csv` by default. The input manifest records the checksums of the original workbooks. [Paper build instructions](../docs/paper/README.md#reproducing-the-exhibits) and [source record](../data/sources/eurocat.md).
