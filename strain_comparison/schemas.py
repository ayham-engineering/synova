"""Wire format of Strain comparison's JSON endpoint."""

from __future__ import annotations

from collections import Counter
from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field, computed_field, field_validator, model_validator

from strain_comparison.profiles import PROFILES, Hint, Profile, ProfileNote, notes_for

EVIDENCE_TYPE: Literal["measured"] = "measured"
EVIDENCE_LABEL = "measured — Trivellin et al. 2023"
CITATION = "Trivellin et al. 2023 (online 2023-10-30), Life Sci Alliance 7(1):e202302215"
DOI = "10.26508/lsa.202302215"
DOI_URL = f"https://doi.org/{DOI}"

# The dataset's fixed limits, shown on every page and in every response.
DATASET_LIMITS = [
    "30 °C only",
    "Aerobic shaken microplates",
    "Glucose 20–65 g/L",
    "No fructose or sucrose tested",
]

ETHANOL_CHEMICAL = "ethanol"  # the chemical column's value for the ethanol stressor
FUTURE_WORK = (
    "Future work: add Iraqi S. cerevisiae isolates, measured under the same 29 conditions "
    "with reference strains as controls, so they can be ranked alongside the published strains."
)
UNKNOWN_PROFILE_NOTICE = (
    "The process profile \u201c{profile}\u201d is not available (it may have been removed). "
    "Showing No profile."
)

N_REPLICATES = 3  # replicates per strain x condition in the Trivellin data

ROBUSTNESS_DISABLED_MESSAGE = "Select 2 or more conditions to see robustness scores"
ROBUSTNESS_LABEL = "Robustness R (over your {n} selected conditions)"
ROBUSTNESS_DIRECTION = "closer to zero = more robust"
ROBUSTNESS_PAPER_NOTE = "The paper's values correspond to the full set of 29 conditions."
ROBUSTNESS_DEFINITION = (
    "Per strain and replicate: mean x̄ and standard deviation σ over your selected conditions "
    "(missing values removed); Fano factor = -σ²/x̄; divided by m, the mean of x̄ over all "
    "strains and replicates; R is the mean over the replicates where it is defined. After "
    "Trivellin's scripts/robusntess.Rmd (docs/DATA.md)."
)
ROBUSTNESS_NOT_RANKED = "R is shown beside the table and is never used for ranking or sorting."
ROBUSTNESS_MODE = (
    "tool: the Yp = 0.0 the committed table holds for EtOH_45 and EtOH_90 is left out of R; "
    "the paper's code includes it."
)
YP_ETHANOL_NO_DATA = (
    "Yp is not a measurement in an ethanol condition: ethanol yield cannot be separated "
    "from the added ethanol"
)
YP_ETHANOL_NOTE = (
    "Excludes EtOH_45/EtOH_90, where Yp is not a measurement; "
    "differs from the paper's published Yp R."
)

# Labels the page and the CSV share, so the two cannot drift apart.
SINGLE_REPLICATE_LABEL = "n = 1: single replicate, no spread estimate"
NO_RESULT_LABEL = "no result (0 of {n})"
REPLICATES_LABEL = "({k} of {n} replicates)"
# How a cell without a mean reads; with a sort it also says where the
# strain went, because no growth is ranked (last, tied) and no data is not.
NO_GROWTH_LABELS = {False: "no growth", True: "ranked last (no growth)"}
NO_DATA_LABELS = {False: "no data", True: "not ranked (no data)"}
SORT_NOTE = (
    "Sorted by {condition}, best first. A strain that did not grow reads "
    f"\"{NO_GROWTH_LABELS[True]}\", tied with any other; a strain with no data "
    f"reads \"{NO_DATA_LABELS[True]}\"."
)

WEAK_SD_NOTE = "SD from two replicates is a very weak estimate of spread"
LAG_GREW_ONLY_NOTE = (
    "Mean covers only the wells that grew: a well that did not grow has no lag"
)


def repeated_conditions(condition_ids: list[str]) -> str | None:
    """The one message for a condition chosen twice, for the URL and the JSON."""
    twice = [c for c, n in Counter(condition_ids).items() if n > 1]
    if not twice:
        return None
    return f"Condition(s) given more than once: {', '.join(twice)}."


def format_number(value: float) -> str:
    """A number exactly as it parses back: 300.0 as "300", never rounded."""
    text = repr(value)
    return text.removesuffix(".0")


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


class Direction(str, Enum):
    LOWER_BETTER = "lower_better"
    HIGHER_BETTER = "higher_better"


# Fixed per phenotype: lag is a delay, so lower is better; the rest are
# amounts or rates, so higher is better.
LOWER_IS_BETTER = {Phenotype.lag}


def direction_of(phenotype: Phenotype) -> Direction:
    return Direction.LOWER_BETTER if phenotype in LOWER_IS_BETTER else Direction.HIGHER_BETTER


class CellStatus(str, Enum):
    OK = "ok"
    NO_GROWTH = "no_growth"  # every well in the cell had umax = 0
    NO_DATA = "no_data"  # no well survived the paper's preprocessing


class CellFlag(str, Enum):
    SINGLE_REPLICATE = "single_replicate"  # n = 1: no SD
    WEAK_SD = "weak_sd"  # n = 2: SD shown, but a very weak estimate
    SOME_NO_GROWTH = "some_no_growth"  # some wells grew, some did not


class SugarType(str, Enum):
    sucrose = "sucrose"
    glucose = "glucose"
    fructose = "fructose"


class ProcessInput(BaseModel):
    """The user's process, all optional. It changes the gap statements
    only, never a rank, mean or R."""

    sugar_type: SugarType | None = None
    sugar_g_per_l: float | None = Field(default=None, gt=0, allow_inf_nan=False)
    process_temperature_c: float | None = Field(default=None, allow_inf_nan=False)

    @model_validator(mode="after")
    def _sugar_is_a_pair(self) -> ProcessInput:
        if (self.sugar_type is None) != (self.sugar_g_per_l is None):
            raise ValueError("Give both a sugar type and a concentration, or neither.")
        return self


class ProfileInput(BaseModel):
    """The process profile: one rule, one message, for the JSON and page routes."""

    profile: Profile = Profile.none

    @field_validator("profile", mode="before")
    @classmethod
    def _known_profile(cls, value: object) -> object:
        try:
            return Profile(value)
        except ValueError:
            raise ValueError(f"Unknown profile: {value}") from None


class ComparisonRequest(ProcessInput, ProfileInput):
    phenotype: Phenotype  # required: no default, so no silent choice
    condition_ids: list[str] = Field(min_length=1)

    @field_validator("condition_ids")
    @classmethod
    def _each_condition_once(cls, value: list[str]) -> list[str]:
        if message := repeated_conditions(value):
            raise ValueError(message)
        return value


class GapStatements(BaseModel):
    """Chemistry on the user's inputs (docs/DATA.md); no data in here."""

    sugar_type: SugarType | None = None
    sugar_g_per_l: float | None = None
    basis: str | None = None
    hexose_equivalent_g_per_l: float | None = None
    ratio: float | None = None
    ethanol_max_g_per_l: float | None = None
    osmolarity_osmol_per_l: float | None = None
    osmolarity_hydrolysed_osmol_per_l: float | None = None  # sucrose only
    nacl_reference_osmol_per_l: float | None = None
    sugar_clause: str | None = None
    ethanol_clause: str | None = None
    osmolarity_clause: str | None = None
    note: str | None = None
    process_temperature_c: float | None = None
    temperature_clause: str | None = None


class Condition(BaseModel):
    id: str
    chemical: str
    dose: str  # derived by us (ranked concentrations); see docs/DATA.md
    concentration_g_per_l: float
    initial_glucose_g_per_l: float

    @computed_field  # type: ignore[prop-decorator]
    @property
    def condition_label(self) -> str:
        """The upstream concentration always travels with the derived dose
        label (docs/DATA.md): "HMF 6 g/L (high)", never "high" alone."""
        return f"{self.chemical} {self.concentration_g_per_l:g} g/L ({self.dose})"


class Cell(BaseModel):
    """One strain x condition. The mean follows the paper's preprocessed
    table: a no-growth well holds 0 for CDW, Yx, Yp and umax, so those
    zeros are in the mean, but its lag is NA (the paper turns lag = 0
    into NA), so a lag mean covers only the wells that grew. `n` is the
    number of values in the mean."""

    status: CellStatus
    mean: float | None = None
    sd: float | None = None  # omitted at n = 1
    n: int = 0
    n_no_growth: int = 0
    flags: list[CellFlag] = Field(default_factory=list)


class UndefinedReason(str, Enum):
    NO_DATA = "no_data"  # the strain has no values in the selected conditions
    NO_GROWTH = "no_growth"  # x̄ = 0 in every replicate: the paper's 0/0
    TOO_FEW_VALUES = "too_few_values"  # values exist, but no replicate has an SD


class RobustnessEntry(BaseModel):
    """Robustness R for one strain. R is the mean of the replicates where
    it is defined (k of n_replicates); undefined in all gives r = None."""

    r: float | None
    k: int
    n_replicates: int = N_REPLICATES
    undefined_reason: UndefinedReason | None = None
    no_growth_in: list[str] = Field(default_factory=list)  # for NO_GROWTH

    @computed_field  # type: ignore[prop-decorator]
    @property
    def undefined_text(self) -> str | None:
        if self.undefined_reason is UndefinedReason.NO_DATA:
            return "undefined (no data in the selected conditions)"
        if self.undefined_reason is UndefinedReason.NO_GROWTH:
            return f"undefined (no growth in: {', '.join(self.no_growth_in)})"
        if self.undefined_reason is UndefinedReason.TOO_FEW_VALUES:
            return "undefined (fewer than 2 values per replicate)"
        return None


class RobustnessInfo(BaseModel):
    """Whether R is shown for this selection, and how it is labelled."""

    enabled: bool
    label: str | None  # None while R is disabled
    disabled_message: str | None = None
    yp_ethanol_note: str | None = None


class StrainRow(BaseModel):
    strain: str
    strain_category: str
    cells: dict[str, Cell]
    # Per-condition rank (1 = best, ties share the lower rank); absent
    # where the strain has no data. No growth is ranked: last, tied.
    ranks: dict[str, int] = Field(default_factory=dict)
    robustness: RobustnessEntry | None = None  # None while R is disabled

    @computed_field  # type: ignore[prop-decorator]
    @property
    def n_ranked(self) -> int:
        """Conditions where the strain has a rank."""
        return len(self.ranks)

    @computed_field  # type: ignore[prop-decorator]
    @property
    def avg_rank(self) -> float | None:
        return sum(self.ranks.values()) / len(self.ranks) if self.ranks else None


class ComparisonResult(BaseModel):
    evidence_type: Literal["measured"] = EVIDENCE_TYPE
    evidence_label: str = EVIDENCE_LABEL
    doi: str = DOI
    doi_url: str = DOI_URL
    dataset_limits: list[str] = Field(default_factory=lambda: list(DATASET_LIMITS))
    phenotype: Phenotype
    direction: Direction
    sorted_by: str | None
    n_conditions: int
    conditions: list[Condition]
    strains: list[StrainRow]
    robustness: RobustnessInfo
    gaps: GapStatements | None = None  # None until a sugar or temperature is given
    profile: Profile = Profile.none
    hints: dict[str, Hint] = Field(default_factory=dict)  # selected conditions only

    @computed_field  # type: ignore[prop-decorator]
    @property
    def profile_status(self) -> str | None:
        """The profile's validation status; None for the "none" profile."""
        return PROFILES[self.profile].status

    @computed_field  # type: ignore[prop-decorator]
    @property
    def profile_notes(self) -> list[ProfileNote]:
        return notes_for(self.profile)
