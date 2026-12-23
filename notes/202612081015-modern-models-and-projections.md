> [!NOTE]
> AI-assisted analysis by Codex (GPT-6). AI-assisted revision by Claude Code (Opus 5.6).

# Recent trends, register recording and projections

**Update, 23 December 2026.** The [later four-fit analysis](202612081048-scottish-overlap.md) adds a fit that removes the overlap between the Scottish annual counts and the validation study. The paper and technical report now use a [refit of those four fits](202612231840-refit-with-pymc-6-5.md).

Analysis dated 8 December 2026. UKB01 estimates trends using fixed recording assumptions. UKB03 allows uncertain recording and uses the Scottish validation counts jointly. We fitted both models to 24 observations for England, Wales and Scotland in 2015–2023. The wider UKB03 recording prior is a separate sensitivity fit. The selected run identifier is `20261208T100830861181Z`. All four-chain fits had zero divergences, R-hat below 1.01, effective sample sizes above 2,100 and minimum energy diagnostics above 0.88. Simulated-data recovery passed for both models. [Inputs, priors and checks](../docs/report/models.qmd).

The English annual change in the ratio after 2019 was −1.1% under reference UKB03 recording (central 95% interval −3.6% to +2.2%). The same fit gave −2.2% for Wales (−9.3% to +5.4%) and −2.4% for Scotland (−7.1% to +2.4%). Wales had one recorded year after the 2019 join. Without external calibration, the national count identifies the product of the ratio and recording more closely than it identifies either quantity separately.

Under the ONS principal projection, holding each nation's last fitted ratio fixed and transferring the covered nations' ratio to Northern Ireland gave a median UK annual mean of 893 in the year ending June 2027 and 961 in the year ending June 2036. The 2036 interval for the mean was 873 to 1,158. The conditional interval for the count was 852 to 1,162. High and low fertility gave separate 2036 medians of 1,084 and 833. [Source record](../data/sources/ons-npp.md) and [projection results](../docs/report/projections.qmd).
