# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Scenarios for the modern register fits."""

OMIT_OVERLAP = "omit-scottish-overlap"
SCENARIOS = (
    ("UKB01", "fixed", 0.0),
    ("UKB03", "reference", 0.65),
    ("UKB03", "wide", 1.2),
    ("UKB03", OMIT_OVERLAP, 0.65),
)
