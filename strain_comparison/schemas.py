"""Wire format of Strain comparison's JSON endpoint."""

from __future__ import annotations

from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field

EVIDENCE_TYPE: Literal["measured"] = "measured"
EVIDENCE_LABEL = "measured — Trivellin et al. 2023"
DOI = "10.26508/lsa.202302215"
DOI_URL = f"https://doi.org/{DOI}"

# The dataset's fixed limits, shown on every page and in every response.
DATASET_LIMITS = [
    "30 °C only",
    "Aerobic shaken microplates",
    "Glucose 20–65 g/L",
    "No fructose or sucrose tested",
]

WEAK_SD_NOTE = "SD from two replicates is a very weak estimate of spread"


class Phenotype(str, Enum):
    CDW = "CDW"
    Yx = "Yx"
    Yp = "Yp"
    umax = "umax"
    lag = "lag"


PHENOTYPE_LABELS = {
    Phenotype.CDW: "CDW",
    Phenotype.Yx: "Yx",
    Phenotype.Yp: "Yp",
    Phenotype.umax: "µmax",
    Phenotype.lag: "lag",
}

# Fixed per phenotype: lag is a delay, so lower is better; the rest are
# amounts or rates, so higher is better.
LOWER_IS_BETTER = {Phenotype.lag}


def direction_of(phenotype: Phenotype) -> Literal["lower_better", "higher_better"]:
    return "lower_better" if phenotype in LOWER_IS_BETTER else "higher_better"


class ComparisonRequest(BaseModel):
    phenotype: Phenotype  # required: no default, so no silent choice
    condition_ids: list[str] = Field(min_length=1)


class Condition(BaseModel):
    id: str
    chemical: str
    dose: str  # derived by us (ranked concentrations); see docs/DATA.md
    concentration_g_per_l: float
    initial_glucose_g_per_l: float


class Cell(BaseModel):
    status: Literal["ok", "no_growth", "no_data"]
    mean: float | None = None
    sd: float | None = None  # omitted at n = 1
    n: int = 0
    n_no_growth: int = 0
    flags: list[str] = Field(default_factory=list)


class StrainRow(BaseModel):
    strain: str
    strain_category: str
    cells: dict[str, Cell]


class ComparisonResult(BaseModel):
    evidence_type: Literal["measured"] = EVIDENCE_TYPE
    evidence_label: str = EVIDENCE_LABEL
    doi: str = DOI
    doi_url: str = DOI_URL
    dataset_limits: list[str] = Field(default_factory=lambda: list(DATASET_LIMITS))
    phenotype: Phenotype
    direction: Literal["lower_better", "higher_better"]
    sorted_by: str | None
    conditions: list[Condition]
    strains: list[StrainRow]
