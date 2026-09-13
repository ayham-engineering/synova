"""Shapes for Engine 1's HTTP surface.

See docs/ARCHITECTURE.md ("Engine 1: the mechanistic yield model and
conditions optimizer") and ADR-0004 (measured and predicted evidence are
never fused into one number).
"""

from typing import Literal

from pydantic import BaseModel, Field, model_validator


class VariableGrid(BaseModel):
    """One decision variable's requested sweep: bounds and step."""

    low: float
    high: float
    step: float = Field(gt=0)

    @model_validator(mode="after")
    def bounds_not_inverted(self) -> "VariableGrid":
        if self.low >= self.high:
            raise ValueError(
                f"low ({self.low}) must be less than high ({self.high}) - "
                "bounds are inverted or equal"
            )
        return self


class GridSpecification(BaseModel):
    """A run request: a grid over the three decision variables plus the
    fixed fermentation horizon.

    The response surface, ranking and time-course this would produce are
    not computed by this ticket - only the run-level notes are filled in.
    """

    temperature_c: VariableGrid
    initial_sugar_g_per_100g: VariableGrid
    inoculum_percent: VariableGrid
    duration_hours: float = Field(gt=0)


class ParameterNote(BaseModel):
    """One cited kinetic or cardinal-temperature parameter, echoed as-is
    from `engine1.parameters.ENGINE1_PARAMETERS`."""

    name: str
    symbol: str
    status: Literal["verified", "gap"]
    unit: str
    value: float | None
    measured_range: tuple[float, float] | None
    citation: str
    source_location: str
    strain: str
    substrate: str
    note: str


class EnforcedBounds(BaseModel):
    """The enforced search range for one decision variable, echoed from
    `engine1.bounds.DECISION_VARIABLE_BOUNDS`."""

    variable: str
    unit: str
    status: Literal["verified", "gap"]
    low: float | None
    high: float | None
    citation: str
    note: str


class Limitation(BaseModel):
    """One of the three standing limitations, stated in full on every run."""

    key: str
    statement: str


class RunNotes(BaseModel):
    """The run-level notes block: what this run's model would use, what a
    search over it would have been allowed to consider, and what it
    cannot claim."""

    parameters: list[ParameterNote]
    enforced_bounds: list[EnforcedBounds]
    limitations: list[Limitation]


class RunResult(BaseModel):
    """Engine 1's response to a grid specification.

    `evidence_type` is always "predicted" - Engine 1's counterpart to
    Engine 2's "measured" label - so the two are never mistaken for each
    other when shown side by side (ADR-0004).
    """

    evidence_type: Literal["predicted"] = "predicted"
    notes: RunNotes
    response_surface: list[dict] = Field(default_factory=list)
    ranking: list[dict] = Field(default_factory=list)
    time_course: list[dict] = Field(default_factory=list)
