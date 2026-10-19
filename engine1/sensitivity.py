"""One-at-a-time sensitivity of a batch to the model's four modelling choices.

Ported from synova-v7, the team's browser prototype (the one-at-a-time sensitivity
of packages/core/src/economics.ts, the `tornado` function), which moves each input
by a fraction of its value with everything else held, and shows no swing for an
input at zero. This version moves a kinetic parameter instead of a cost and reads
the batch's outputs, and uses a fraction of 20%. Copyright iGEM Team
Al-Nahrain-IRAQ 2026, licensed under Apache-2.0.

The four values are Ki_S, n_x, n_p and kd, which no source supports (see
docs/research/engine1-modelling-choices-source-search.md). Each is moved to 80%
and to 120% of the value the run uses, and the batch is solved again. A value of
zero has no 20% to move, so kd's row says it was not computed. When a user enters
a death rate above zero, that value is the reference and the row is computed.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

from engine1.parameters import KineticParams
from engine1.simulate import Conditions, Environment, TimeCourse, compute_metrics, simulate_conditions

# The fraction each value is moved down and up.
SWING = 0.2
# The parameters this module moves, in the order the page lists them.
CHOICES = ("Ki_S", "n_x", "n_p", "kd")

NOT_COMPUTED_REASON = (
    "A change of 20% of zero is zero, so there is nothing to move. The model's death rate is zero because no source "
    "gives one. Enter a death rate above zero in the form and predict the batch again to see how much it matters."
)


@dataclass(frozen=True)
class Outcome:
    depletion_time_h: float | None  # None when the sugar is not used up within the run
    final_ethanol_g_L: float
    final_biomass_g_L: float


@dataclass(frozen=True)
class SensitivityRow:
    key: str
    reference: float
    low_value: float | None
    high_value: float | None
    low: Outcome | None
    high: Outcome | None
    not_computed_reason: str


@dataclass(frozen=True)
class Sensitivity:
    baseline: Outcome
    rows: list[SensitivityRow]


def _outcome(course: TimeCourse) -> Outcome:
    return Outcome(
        depletion_time_h=compute_metrics(course).depletion_time_h,
        final_ethanol_g_L=float(course.ethanol[-1]),
        final_biomass_g_L=float(course.biomass[-1]),
    )


def analyse(conditions: Conditions, params: KineticParams, env: Environment) -> Sensitivity:
    """The batch at `params`, and at 80% and 120% of each modelling choice in turn."""

    def run(changed: KineticParams) -> Outcome:
        return _outcome(simulate_conditions(conditions, changed, env))

    rows: list[SensitivityRow] = []
    for key in CHOICES:
        reference = float(getattr(params, key))
        if reference == 0:
            rows.append(SensitivityRow(key, reference, None, None, None, None, NOT_COMPUTED_REASON))
            continue
        low_value, high_value = reference * (1 - SWING), reference * (1 + SWING)
        rows.append(
            SensitivityRow(
                key,
                reference,
                low_value,
                high_value,
                run(replace(params, **{key: low_value})),
                run(replace(params, **{key: high_value})),
                "",
            )
        )
    return Sensitivity(baseline=run(params), rows=rows)
