> [!NOTE]
> AI-assisted draft by Codex (GPT-6).

# Recorded and expected live births of babies with Down syndrome

**Correction, 6 December 2026.** The [rebuild and revised trend estimates](202612061725-corrected-denominators-and-trends.md) supersede the numerical results and denominator checks in this note.

On 6 December 2026, the study had annual counts that could be compared with expected births for England in 2015 to 2023, Wales in 2015 to 2020 and Scotland in 2000 to 2024. Scotland's comparison is approximate because the sources use different dates. Wales also had counts for longer periods beginning in 1998. The study starts in 1989, but the earliest register counted cases by year of diagnosis for England and Wales together. [Comparison data](../data/recorded-to-expected.csv) and [register observations by release](../data/register-observations.csv).

## The six years all three nations cover

| Nation, 2015 to 2020   | Recorded | Expected | Recorded / expected |
| ---------------------- | -------: | -------: | ------------------: |
| England                |    4,280 |  9,443.6 |               0.453 |
| Wales                  |      220 |    394.7 |               0.557 |
| Scotland (approximate) |      311 |    742.4 |               0.419 |

The ratio divides the total recorded count by the total expected for the same nation and years. For example, Wales recorded about 56 live births of babies with Down syndrome for every 100 expected from mothers' ages in those six years. The expected count uses the corrected Morris live birth risk curve and assumes no prenatal screening and selective termination. It already accounts for affected pregnancies that would end in miscarriage or stillbirth. Differences in case finding, missing outcomes and the assumptions behind the expected counts also affect the ratios. The gap alone cannot tell us how many pregnancies ended in termination. [Expected births and assumptions](../docs/data-preparation.md#expected-live-births-with-down-syndrome).

![Annual recorded-to-expected ratios for England, Wales and Scotland. England ranges from 0.42 to 0.47, Wales from 0.40 to 0.67 and Scotland from 0.32 to 0.58. The lines break when the source or definition changes.](figures/202612061552-recorded-to-expected.png)

## Coverage and changes in the registers

| Nation and source                            | Years        | Recorded | Expected | Recorded / expected |
| -------------------------------------------- | ------------ | -------: | -------: | ------------------: |
| England, NCARDRS full trisomy 21             | 2015 to 2017 |    2,165 |  4,788.3 |               0.452 |
| England, NCARDRS including partial trisomies | 2018 to 2023 |    4,159 |  9,317.3 |               0.446 |
| Wales, CARIS whole-period count              | 1998 to 2024 |      945 |  1,711.3 |               0.552 |
| Scotland, linked records (approximate)       | 2000 to 2020 |    1,134 |  2,530.2 |               0.448 |
| Scotland, CARDRISS (approximate)             | 2021 to 2024 |      202 |    482.8 |               0.418 |

**England.** The 2017 release gives national counts for 2015 to 2017. It includes mosaic cases and has some missing pregnancy outcomes. From 2018 the comparison uses the 2023 release, which includes partial trisomies. Its restated figures cover England residents. The original 2019 to 2021 releases also included the Crown Dependencies. For 2023, NCARDRS used 563,227 total live births and ONS counted 563,561 births to England residents. The comparison keeps the 649 cases that NCARDRS recorded and the 1,533.0 expected from ONS maternal ages. Their ratio, 0.423, therefore uses slightly different birth totals. [NCARDRS releases and definitions](../data/sources/ncardrs.md) and [ONS resident birth counts](../data/sources/ons.md).

**Wales.** CARIS counted births to mothers usually resident in Wales. It reported 945 live births in 1998 to 2024 as one figure. The six annual counts in the first table fall within that period. The other published periods starting in 1998 overlap it too. Subtracting successive releases would mix births in the extra year with revisions to earlier years. The comparison keeps each period intact and identifies its definition, including the requirement for a chromosome test in the 1998 to 1999 study. [CARIS publications and definitions](../data/sources/caris.md).

**Scotland.** Public Health Scotland dates cases by the end of pregnancy. NRS dates all live births by registration, which can fall in a later calendar year. Registration delays matter particularly for 2020. The maternal-age counts also include births to mothers living outside Scotland, whereas the published CARDRISS series requires residence in Scotland. The earlier series identified cases by linking routine records. CARDRISS also checks clinical records and supersedes that series from 2021. In the overlap year the two sources recorded 45 and 52 live births respectively. The comparison uses 52. [Linked Scottish records](../data/sources/sliccd.md), [CARDRISS](../data/sources/cardriss.md), [NRS population coverage](../data/sources/nrs.md) and [NRS on registration delays](https://www.nrscotland.gov.uk/publications/monthly-births-scotland/).

## Where the figures count different groups of babies

**England and Wales combined, 1989 to 2013.** The NDSCR 2013 report gives 750 recorded live births assigned to the 1989 diagnosis year. The maternal-age calculation gives 955.0 expected births in the 1989 birth year. A prenatal diagnosis in December can lead to a birth the following year. A diagnosis after birth can cross the year boundary in the other direction. The register gives neither birth-year counts nor a split by nation for this series. The comparison file shows the counts side by side and leaves the ratios blank. [NDSCR annual report and definitions](../data/sources/ndscr.md).

**Northern Ireland.** Devlin and Morrison counted 192 babies diagnosed in the neonatal period in 1997 to 2001. They assigned cases to the date the laboratory received the sample. The study used 114,307 total live births. NISRA gives 114,186 registered resident live births for those years, with 209.8 expected births with Down syndrome. The study omits later diagnoses and gives no individual birth years. These sources do not support a national birth-year ratio. The PHA core tables also lack a separate count of live births with Down syndrome. [Northern Ireland studies](../data/sources/ni-studies.md), [NISRA](../data/sources/nisra.md) and [PHA core tables](../data/sources/pha-ni.md).

The available counts do not support a UK-wide ratio. The comparison file retains the source, release and location of each selected figure. The register table retains the other published versions. To rebuild the figures, run `uv run python scripts/prepare_data.py` and then `uv run python scripts/plot_recorded_to_expected.py`.
