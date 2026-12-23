# Copyright (c) 2026 Down Syndrome Education International and contributors
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Save Matplotlib figures without leaving a partial file."""

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.figure import Figure

from dspopulations_uk_births.file_io import write_atomically


def save_figure(figure: Figure, path: Path, *, dpi: int = 160) -> None:
    """Write a PNG on a white background, then close the figure."""
    if path.suffix.lower() != ".png":
        raise ValueError(f"Figures are saved as PNG files, not {path.name}")
    write_atomically(
        path,
        lambda target: figure.savefig(target, format="png", dpi=dpi, facecolor="white"),
    )
    plt.close(figure)
