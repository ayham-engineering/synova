"""Builds the run-level notes block every Engine 1 run returns.

See docs/ARCHITECTURE.md ("Engine 1") for why each of the three
limitations below is a standing one, stated on every run rather than only
when it happens to bind.
"""

from engine1.bounds import DECISION_VARIABLE_BOUNDS
from engine1.parameters import ENGINE1_PARAMETERS
from engine1.schemas import EnforcedBounds, Limitation, ParameterNote, RunNotes
from process_context import PROCESS_FRAMING

STRAIN_MISMATCH = Limitation(
    key="strain_mismatch",
    statement=(
        "Every parameter set behind this run comes from a different strain "
        "than this project's own: molasses kinetics from a flocculating "
        "industrial strain, cardinal temperatures averaged across 13 wine "
        "and industrial strains, the validation target from its own "
        "isolate. An absolute predicted titer inherits a strain-level "
        "error that cannot be quantified, while the ordering of conditions "
        "largely survives it - so results are stated as relative rankings, "
        "not absolute titers."
    ),
)

TEMPERATURE_INDEPENDENT_INHIBITION = Limitation(
    key="temperature_independent_inhibition",
    statement=(
        "Inhibition parameters (critical ethanol concentration and the "
        "sugar half-saturation constant) are held constant with "
        "temperature; only the maximum specific growth rate varies with "
        "it, through the cardinal-temperature relation. The molasses work "
        "surveyed for this model found that ethanol and sugar inhibition "
        "both strengthen with temperature, so this model understates "
        "inhibition at the warm end of its range."
    ),
)

LUMPED_TOTAL_SUGAR = Limitation(
    key="lumped_total_sugar",
    statement=(
        "Fermentable sugars are modelled as one pooled substrate rather "
        "than glucose and fructose tracked separately. Hydrolysed sucrose "
        "and date sugars are both roughly equal glucose and fructose "
        f"({PROCESS_FRAMING}). Under this "
        "simplification, a stall in the model can only ever mean ethanol "
        "inhibition - the model cannot represent a fructose-residual "
        "stall at all. This is an absence of representation, not a claim "
        "that fructose-residual stalling does not occur in a real "
        "fermentation."
    ),
)

STANDING_LIMITATIONS: list[Limitation] = [
    STRAIN_MISMATCH,
    TEMPERATURE_INDEPENDENT_INHIBITION,
    LUMPED_TOTAL_SUGAR,
]


def build_run_notes() -> RunNotes:
    """The notes block for a run: every cited parameter, every enforced
    bound, and all three standing limitations in full."""

    return RunNotes(
        parameters=[ParameterNote(**vars(p)) for p in ENGINE1_PARAMETERS],
        enforced_bounds=[EnforcedBounds(**vars(b)) for b in DECISION_VARIABLE_BOUNDS],
        limitations=list(STANDING_LIMITATIONS),
    )
