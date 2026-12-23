# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Sample every registered model in the same way."""

import math
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass
from typing import Any, NamedTuple

import numpy as np
import pandas as pd
import pymc as pm
import xarray as xr
from dse_research_utils.statistics.sampling_quality import (
    SamplingQuality,
    sampling_quality,
)

SAMPLER = "PyMC NUTS, C backend"


@dataclass(frozen=True)
class SamplerSettings:
    """Draws, tuning and seeds for one fit. Its manifest records the same object."""

    prior_draws: int
    tune: int
    draws: int
    target_accept: float
    seed: int
    chains: int = 4

    @property
    def seeds(self) -> list[int]:
        """Seeds for the prior draws, the posterior draws and the predictive draws."""
        return [self.seed, self.seed + 1, self.seed + 2]


class FitDraws(NamedTuple):
    prior: xr.Dataset
    prior_count: xr.DataArray
    trace: xr.DataTree
    posterior: xr.Dataset
    predictive_count: xr.DataArray
    quality: SamplingQuality


def sample(
    model: pm.Model, settings: SamplerSettings, parameters: Sequence[str]
) -> FitDraws:
    """Draw from the prior, the posterior and the predictive count.

    ``parameters`` names the variables whose sampler diagnostics must pass.
    """
    prior_seed, fit_seed, predictive_seed = settings.seeds
    with model:
        prior = pm.sample_prior_predictive(
            draws=settings.prior_draws, random_seed=prior_seed, backend="c"
        )
        trace = pm.sample(
            settings.draws,
            tune=settings.tune,
            chains=settings.chains,
            cores=1,
            random_seed=fit_seed,
            target_accept=settings.target_accept,
            nuts_sampler="pymc",
            backend="c",
            progressbar=False,
        )
        predictive = pm.sample_posterior_predictive(
            trace,
            var_names=["count"],
            random_seed=predictive_seed,
            backend="c",
            progressbar=False,
        )
    return FitDraws(
        prior=prior.children["prior"].dataset,
        prior_count=prior.children["prior_predictive"].dataset["count"],
        trace=trace,
        posterior=trace.children["posterior"].dataset,
        predictive_count=predictive.children["posterior_predictive"].dataset["count"],
        quality=sampling_quality(trace, var_names=list(parameters)),
    )


def diagnostics_record(quality: SamplingQuality) -> dict[str, Any]:
    """Return the diagnostics for a manifest, with null for a value that is not finite.

    JSON cannot hold NaN. ``runs.diagnostics_pass`` rejects null, so a fit whose
    diagnostics could not be computed still leaves a manifest that says so.
    """
    return {
        name: None if isinstance(value, float) and not math.isfinite(value) else value
        for name, value in asdict(quality).items()
    }


def annual_quantiles(
    arrays: Mapping[str, xr.DataArray], labels: tuple[str, str, str]
) -> pd.DataFrame:
    """Return the 2.5%, 50% and 97.5% quantiles of each array for each observation.

    Column names join the array's name to each label, such as ``ratio_median``.
    """
    columns = {}
    for name, array in arrays.items():
        draws = array.values.reshape(-1, array.sizes["observation"])
        for label, values in zip(
            labels, np.quantile(draws, [0.025, 0.5, 0.975], axis=0), strict=True
        ):
            columns[f"{name}_{label}"] = values
    return pd.DataFrame(columns)
