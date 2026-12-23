# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Generated sentences must follow from the fits that they describe."""

from dataclasses import replace

import build_technical_results as report
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest

from dspopulations_uk_births.figures import save_figure
from dspopulations_uk_births.runs import require_run_stamp, run_stamp


@pytest.fixture
def fit() -> report.Fit:
    annual = pd.DataFrame(
        {
            "recorded": [50.0] * 5,
            "prior_count_low": 10,
            "prior_count_high": 90,
            "predictive_count_low": 40,
            "predictive_count_high": 60,
        }
    )
    projection = pd.DataFrame(
        {
            "nation": ["United Kingdom"],
            "variant": ["principal"],
            "year": [2036],
            "trend_years": [0],
            "mean_low": [900.0],
            "mean_median": [1000.0],
            "mean_high": [1100.0],
        }
    )
    return report.Fit(
        model="UKB03",
        manifest={
            "chains": 4,
            "draws": 1500,
            "tune": 1200,
            "diagnostics": {"max_rhat": 1.001, "min_ess": 2000, "min_bfmi": 0.9},
        },
        annual=annual,
        projection=projection,
        changes={"Scotland": np.array([-7.0, -2.0, 3.0])},
        scottish_ratio=np.array([0.36, 0.44, 0.55]),
        files=(),
    )


def test_overlap_text_counts_the_observations_and_reads_the_direction(fit):
    omitted = replace(fit, annual=fit.annual.iloc[2:])
    text = report.overlap_text(fit, omitted)
    assert text.startswith("With all 5 annual counts, the median")
    assert "With the two counts omitted" in text
    assert text.endswith("trend intervals allow for a fall or a rise.\n")
    falling = replace(omitted, changes={"Scotland": np.array([-7.0, -4.0, -1.0])})
    assert "allow for a fall or a rise" not in report.overlap_text(fit, falling)


def test_checks_text_reads_the_settings_from_the_manifests(fit):
    text = report.checks_text({"reference": fit, "wide": fit})
    assert text.startswith(
        "Four chains each supplied 1,500 draws after 1,200 tuning iterations. "
        "Across the two fits, the largest R-hat was 1.0010"
    )
    assert "every annual count fell inside" in text
    other = replace(fit, manifest={**fit.manifest, "draws": 1000})
    with pytest.raises(ValueError, match="different sampler settings"):
        report.checks_text({"reference": fit, "wide": other})
    outside = replace(fit, annual=fit.annual.assign(recorded=[50, 50, 50, 50, 70]))
    text = report.checks_text({"reference": outside})
    assert "reference predictive_count: 1 outside." in text


def test_run_stamps_cannot_point_outside_the_output_folder():
    stamp = run_stamp()
    assert require_run_stamp(stamp) == stamp
    for text in ("../other", "20261208", stamp + "/..", ""):
        with pytest.raises(ValueError, match="Expected a run stamp"):
            require_run_stamp(text)


def test_a_figure_keeps_the_extension_of_its_format(tmp_path):
    figure = plt.figure()
    with pytest.raises(ValueError, match="saved as PNG files, not trend.svg"):
        save_figure(figure, tmp_path / "trend.svg")
    save_figure(figure, tmp_path / "trend.png")
    assert (tmp_path / "trend.png").read_bytes().startswith(b"\x89PNG")
