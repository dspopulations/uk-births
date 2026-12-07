> [!NOTE]
> AI-assisted draft by Codex (GPT-6).

# Morris maternal-age risk curve

Morris, Mutton and Alberman (2002) estimated the probability of a live birth with Down syndrome at each maternal age in the absence of screening and selective termination. Their 2005 correction gives the coefficient used to calculate the original table and corrects four rounded predictions. The study uses the corrected central equation. The sensitivity analysis also uses the age-specific limits in the correction. [Original paper](https://doi.org/10.1136/jms.9.1.2) and [correction](https://doi.org/10.1258/096914105775220679).

## Release and terms

Read on 6 December 2026. The unchanged PDF is held locally in `data/raw/morris/correction-2005.pdf`. Its SHA-256 is `4a391064012fe530563f3940e236ca6c4343ce83b01b0bd7568952e0925e96cb`. The study includes the [numerical extract](../extracted/morris-2005.csv). No licence permitting redistribution of the journal PDF was identified. [Archived journal PDF](https://web.archive.org/web/20231117115856id_/https://journals.sagepub.com/doi/pdf/10.1258/096914105775220679).

## Columns and interpretation

Page 202, corrected table 2 gives the predicted odds and the endpoints of a 95% confidence interval at each completed age from 11 to 55. The extract keeps the denominator of each pair of odds printed as 1 to N. The smaller denominator gives the higher probability, 1/(1+N). These are pointwise intervals for the fitted odds. The two papers give no joint covariance matrix for the four fitted coefficients. Separate curves within the limits can be tested without assigning probabilities to them. Run `uv run python scripts/extract_morris_limits.py` to refresh the extract from the local PDF.
