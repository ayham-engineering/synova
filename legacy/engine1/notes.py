"""Builds the run-level notes block every Engine 1 run returns.

See docs/ARCHITECTURE.md ("Engine 1") for why each limitation below is a
standing one, stated on every run rather than only when it happens to
bind. `VALIDATION_FAILURE` and `MODELLING_CHOICES` are also shown on the
Engine 1 page before any run (issue #43).
"""

from legacy.engine1.bounds import DECISION_VARIABLE_BOUNDS
from legacy.engine1.kinetics import T_MAX, T_MIN, T_OPT
from legacy.engine1.parameters import ENGINE1_PARAMETERS
from legacy.engine1.schemas import EnforcedBounds, Limitation, ParameterNote, RunNotes
from legacy.engine1.sweep import SEED_CULTURE_BIOMASS_G_PER_L, SUGAR_G_PER_100G_TO_G_PER_L
from process_context import PROCESS_FRAMING

STRAIN_MISMATCH = Limitation(
    key="strain_mismatch",
    statement=(
        "Every parameter set behind this run comes from a different strain "
        "than any the user is likely to run: the kinetic constants from S. "
        "cerevisiae NRRL-Y-132 on bagasse hydrolysate (Ghose and Tyagi "
        "1979), the cardinal temperatures as ranges across 13 industrial "
        "strains in microtiter plates (Lip et al. 2020). An absolute predicted "
        "titer inherits a strain-level error that cannot be quantified. "
        "Results are shown as relative rankings, but no source shows that "
        "the ordering of conditions survives that error either, and the "
        "one validation check run on it fails (see the validation notice)."
    ),
)

TEMPERATURE_INDEPENDENT_INHIBITION = Limitation(
    key="temperature_independent_inhibition",
    statement=(
        "Inhibition parameters (critical ethanol concentration and the "
        "sugar half-saturation constant) are held constant with "
        "temperature; only the maximum specific growth rate varies with "
        "it, through the cardinal-temperature relation. The ethanol "
        "production rate does not vary with temperature either. Any real "
        "temperature dependence of inhibition or production is outside "
        "what this model can express."
    ),
)

LUMPED_TOTAL_SUGAR = Limitation(
    key="lumped_total_sugar",
    statement=(
        "Fermentable sugars are modelled as one pooled substrate rather "
        "than glucose and fructose tracked separately. Hydrolysed sucrose "
        "is equal moles of glucose and fructose by stoichiometry; no date "
        "sugar composition has been verified against a source "
        f"({PROCESS_FRAMING}). Under this "
        "simplification, a stall in the model can only ever mean ethanol "
        "inhibition - the model cannot represent a fructose-residual "
        "stall at all. This is an absence of representation, not a claim "
        "that fructose-residual stalling does not occur in a real "
        "fermentation."
    ),
)

# The validation notice is shown on the page as three short lines (what
# failed, why, what it means) and the modelling choices as a list. The
# sentences are the ones the API's `statement` has always carried, split at
# their own boundaries rather than reworded.
VALIDATION_WHAT_FAILED = (
    "Checked against the published date-palm-waste optimum of Ahmad et al. "
    "(2021) (30 °C, 25% inoculum), the model's top-ranked condition lands "
    "at the coldest temperature searched instead (docs/ENGINEERING_v2.md, "
    "cycle 19)."
)
VALIDATION_WHY = (
    "The cause is the model's structure, not one parameter value: "
    "temperature acts on growth only, and growth uses sugar that would "
    "otherwise become ethanol, so a titer ranking favours the coldest "
    "temperature that still finishes the fermentation. Varying each "
    "parameter by 20% does not change this (cycle 20)."
)
VALIDATION_MEANING = (
    "These rankings are not usable for choosing a temperature or an "
    "inoculum size."
)

VALIDATION_FAILURE = Limitation(
    key="validation_failure",
    statement=" ".join(
        ["Validation fails.", VALIDATION_WHAT_FAILED, VALIDATION_WHY, VALIDATION_MEANING]
    ),
)

MODELLING_CHOICE_ITEMS = [
    (
        "Modelling choice, no source: the inoculum is converted to "
        f"starting biomass with an assumed seed-culture density of "
        f"{SEED_CULTURE_BIOMASS_G_PER_L:g} g/L."
    ),
    (
        "Modelling choice, no source: initial sugar in g/100 g is read as "
        f"g/100 mL and multiplied by {SUGAR_G_PER_100G_TO_G_PER_L:g} to give g/L."
    ),
    (
        "Modelling choice, no source: the cardinal temperatures are the "
        f"midpoints of the cited ranges (T_min {T_MIN:g} °C, T_opt {T_OPT:g} °C, "
        f"T_max {T_MAX:g} °C), not any one strain's values."
    ),
]

MODELLING_CHOICES = Limitation(
    key="modelling_choices",
    statement=" ".join(MODELLING_CHOICE_ITEMS),
)

STANDING_LIMITATIONS: list[Limitation] = [
    VALIDATION_FAILURE,
    STRAIN_MISMATCH,
    TEMPERATURE_INDEPENDENT_INHIBITION,
    LUMPED_TOTAL_SUGAR,
    MODELLING_CHOICES,
]

PAGE_NOTICES: list[Limitation] = [VALIDATION_FAILURE, MODELLING_CHOICES]


def build_run_notes() -> RunNotes:
    """The notes block for a run: every cited parameter, every enforced
    bound, and every standing limitation in full."""

    return RunNotes(
        parameters=[ParameterNote(**vars(p)) for p in ENGINE1_PARAMETERS],
        enforced_bounds=[EnforcedBounds(**vars(b)) for b in DECISION_VARIABLE_BOUNDS],
        limitations=list(STANDING_LIMITATIONS),
    )
