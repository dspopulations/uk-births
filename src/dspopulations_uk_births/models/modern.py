# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""UKB01 and UKB03: annual ratios with fixed or uncertain recording, 2015 to 2023."""

import numpy as np
import pandas as pd
import pymc as pm
import pytensor.tensor as pt

NATIONS = ["England", "Wales", "Scotland"]
MATCHED = (70, 23, 4)  # Sebire table S11: both, enhanced only, routine only.


def observations(populations: pd.DataFrame, paths: pd.DataFrame) -> pd.DataFrame:
    rows = populations.loc[
        populations.curve.eq("central")
        & populations.year.between(2015, 2023)
        & populations.source.notna()
    ]
    recording = paths.loc[paths.path.eq("reference")]
    rows = rows.merge(
        recording,
        on=["year", "source", "definition"],
        validate="one_to_one",
        how="left",
    ).sort_values(["nation", "year"], ignore_index=True)
    if (
        rows.recorded.isna().any()
        or not rows.recorded.eq(rows.recorded_live_births).all()
    ):
        raise ValueError("Recording paths must match each published count")
    # Conditional allocation used by the paper for English unknown outcomes.
    rows["known_fraction"] = rows.recorded / (
        rows.recorded + rows.imputed_outcomes_live
    )
    return rows


def build_model(
    rows: pd.DataFrame,
    model_id: str,
    *,
    capture_sd: float = 0.65,
    validation: tuple[int, int, int] = MATCHED,
) -> pm.Model:
    if model_id not in {"UKB01", "UKB03"}:
        raise ValueError("Expected UKB01 or UKB03")
    nation = pd.Index(NATIONS).get_indexer(rows.nation)
    if (nation < 0).any() or rows.duplicated(["nation", "year"]).any():
        raise ValueError("Each row must identify one study nation and year")
    groups = pd.Index(sorted(rows.definition.unique()))
    group = groups.get_indexer(rows.definition)
    year = rows.year.to_numpy()
    t = year - 2019
    coords = {
        "nation": NATIONS,
        "method": groups.tolist(),
        "observation": (rows.nation + "-" + rows.year.astype(str)).tolist(),
    }
    with pm.Model(coords=coords) as model:
        level = pm.Normal("level", np.log(0.5), 0.40, dims="nation")
        slope = pm.Normal("slope", 0, 0.045, dims="nation")
        bend = pm.Normal("bend", 0, 0.025, dims="nation")
        # Two joined log-linear segments, centred on 2019. Each slope has its own meaning.
        ratio = pm.Deterministic(
            "ratio",
            pm.math.exp(
                level[nation] + slope[nation] * t + bend[nation] * np.maximum(t, 0)
            ),
            dims="observation",
        )
        capture = rows.assumed_capture.to_numpy()
        confirmed = rows.assumed_confirmed_share.to_numpy()
        if model_id == "UKB03":
            shift = pm.Normal("capture_shift", 0, capture_sd, dims="method")
            drift = pm.Normal("capture_drift", 0, 0.10, dims="method")
            centred = (
                year - rows.groupby("definition").year.transform("mean").to_numpy()
            )
            log_odds = np.log(capture / (1 - capture))
            free_capture = pm.math.sigmoid(
                log_odds + shift[group] + centred * drift[group]
            )
            # A single multinomial preserves the shared numerator of sensitivity and PPV.
            mix = pm.Dirichlet("validation_share", np.ones(3))
            pm.Multinomial(
                "validation_cells", n=sum(validation), p=mix, observed=validation
            )
            # Transfer validation only to the Scottish linked series in 2019 and 2020.
            calibrated = rows.source.eq("sliccd").to_numpy() & (year >= 2019)
            capture = pm.math.where(
                calibrated, mix[0] / (mix[0] + mix[1]), free_capture
            )
            confirmed = pm.math.where(calibrated, mix[0] / (mix[0] + mix[2]), confirmed)
        pm.Deterministic("capture", pt.as_tensor_variable(capture), dims="observation")
        extra = pm.HalfNormal("extra_cv", 0.08)
        mean = (
            rows.register_expected.to_numpy()
            * rows.known_fraction.to_numpy()
            * ratio
            * capture
            / confirmed
        )
        pm.NegativeBinomial(
            "count",
            mu=mean,
            alpha=1 / extra**2,
            observed=rows.recorded.to_numpy(int),
            dims="observation",
        )
    return model
