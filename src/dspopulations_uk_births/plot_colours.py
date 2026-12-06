# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Colours by role for this study's figures.

A quantity keeps one colour in every figure that shows it. The roles match the
US births study, so that the two studies' figures read alike, except for the
reference colour. The US study gives references the estimated colour, but this
study compares its estimates with published ones in one figure. All colours come
from the DSE design tokens in :mod:`dse_research_utils.plot.styles`, which allow
six categorical colours. Colour is never the only signal: keep labels, markers
and line styles.

A figure that compares nations colours each nation with :data:`NATION_COLOURS`
instead of the quantity colour.
"""

from __future__ import annotations

from dse_research_utils.plot.styles import CHART_COLOURS

RECORDED_COLOUR = CHART_COLOURS[5]
"""Births with Down syndrome as a source recorded them."""

EXPECTED_COLOUR = CHART_COLOURS[0]
"""Expected live births with Down syndrome from mothers' ages, without prenatal
screening and selective termination."""

ESTIMATED_COLOUR = CHART_COLOURS[2]
"""Births with Down syndrome estimated by a model."""

REDUCTION_COLOUR = CHART_COLOURS[3]
"""Reduction: expected births not born alive, as a share or a count."""

REFERENCE_COLOUR = CHART_COLOURS[4]
"""An external reference compared with a result, such as EUROCAT or a
published estimate."""

NATION_COLOURS: dict[str, str] = {
    "England": CHART_COLOURS[0],
    "Wales": CHART_COLOURS[1],
    "Scotland": CHART_COLOURS[2],
    "Northern Ireland": CHART_COLOURS[3],
    "England and Wales": CHART_COLOURS[4],
    "United Kingdom": CHART_COLOURS[5],
}
"""One colour for each area in :data:`dspopulations_uk_births.schema.NATIONS`."""
