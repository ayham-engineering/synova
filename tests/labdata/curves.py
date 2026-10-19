"""Loads the committed Trivellin et al. raw curves (tests/labdata/fixtures/PROVENANCE.json) for the tests."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from numpy.typing import NDArray

FIXTURES = Path(__file__).parent / "fixtures"
STRAIN_FILES = {"CENPK7D": "cenpk7d", "ETRED": "etred"}


def load_plate(strain: str) -> tuple[NDArray[np.float64], pd.DataFrame]:
    """Time in hours, and the green values with one column per well."""
    curves = pd.read_csv(FIXTURES / f"trivellin_{STRAIN_FILES[strain]}_cultivation1_gv.csv")
    return curves["time"].to_numpy() / 60.0, curves.drop(columns="time")


def published_umax() -> pd.DataFrame:
    return pd.read_csv(FIXTURES / "trivellin_published_umax.csv")
