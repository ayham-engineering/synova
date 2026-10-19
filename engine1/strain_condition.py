"""Strain-condition simulation: one Trivellin strain under one of their conditions, predicted.

Written for this repository by iGEM Team Al-Nahrain-IRAQ 2026 (licensed under Apache-2.0). It calls the simulate seam
(ported from synova-v7, the team's browser prototype); nothing here is ported.

The growth ratio is the strain's maximum specific growth rate (µmax) under the condition divided by CEN.PK113-7D's µmax on
20 g/L glucose, both read from the committed Trivellin et al. 2023 table (strains/data/trivellin_phenotypes.csv, CC BY 4.0).
The model's µmax is multiplied by that ratio; nothing else about the model changes. Carrying a microplate ratio into a fermenter
simulation is a modelling choice of the team, not an established step.

The bands come from the strain's own replicates. Each draw picks one of the strain's replicates for the condition and one of
CEN.PK113-7D's replicates on 20 g/L glucose. A replicate Trivellin et al. flagged as no growth gives a no-growth draw, which is
counted and left out of the bands. The bands therefore show replicate spread (n replicates), not a full uncertainty estimate: every
other value is held at its cited value.

Seventeen conditions can go through the model; twelve cannot, and each has its reason (see DISABLED_REASONS).
"""

from __future__ import annotations

import csv
import math
from functools import lru_cache
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np
from numpy.typing import NDArray

from engine1.parameters import KineticParams, Refusal
from engine1.simulate import DRAW_ATOL, DRAW_RTOL, Conditions, Environment, TimeCourse, compute_metrics, simulate_conditions
from engine1 import uncertainty

TABLE_PATH = Path(__file__).resolve().parent.parent / "strains" / "data" / "trivellin_phenotypes.csv"
REFERENCE_STRAIN = "CENPK7D"
REFERENCE_CONDITION = "Glu_20"
# The groups whose conditions sit on the 20 g/L glucose base and can be represented by a change of growth rate alone.
SIMULABLE_GROUPS = ("acid", "aldehyde", "salt")

# Why each kind of condition cannot go through the model, by the chemical the table names.
DISABLED_REASONS: dict[str, str] = {
    "ethanol": "Ethanol is already in the model as the product that slows growth, so adding it here would count it twice.",
    "glucose": "Higher glucose is already in the model as sugar that slows growth (substrate inhibition), so adding it here would count it twice.",
    "galactose": "The yeast grew on galactose, a sugar the model does not have, so the growth rate says nothing about growth on glucose.",
    "mannose": "The yeast grew on mannose, a sugar the model does not have, so the growth rate says nothing about growth on glucose.",
    "xylose": "The yeast grew on xylose, a sugar the model does not have, so the growth rate says nothing about growth on glucose.",
    "arabinose": "The yeast grew on arabinose, a sugar the model does not have, so the growth rate says nothing about growth on glucose.",
}


@dataclass(frozen=True)
class Replicate:
    replicate: int
    umax: float  # 1/h; 0 where the authors flagged no growth
    no_growth: bool


@dataclass(frozen=True)
class ConditionInfo:
    condition: str
    chemical: str
    concentration_g_per_l: float
    dose: str
    group: str
    enabled: bool
    reason: str  # why it is disabled, or "" when enabled

    @property
    def label(self) -> str:
        if self.condition == REFERENCE_CONDITION:
            return "Glucose 20 g/L (the plain medium)"
        return f"{self.chemical[0].upper()}{self.chemical[1:]} {self.concentration_g_per_l:g} g/L ({self.dose})"


@dataclass(frozen=True)
class RatioSet:
    strain: str
    condition: str
    replicates: tuple[Replicate, ...]
    reference: tuple[Replicate, ...]

    @property
    def n(self) -> int:
        return len(self.replicates)

    @property
    def k_no_growth(self) -> int:
        return sum(r.no_growth for r in self.replicates)

    @property
    def reference_mean(self) -> float:
        return float(np.mean([r.umax for r in self.reference]))

    @property
    def grew(self) -> tuple[Replicate, ...]:
        return tuple(r for r in self.replicates if not r.no_growth)

    @property
    def ratio(self) -> float | None:
        """The mean µmax of the replicates that grew over CEN.PK113-7D's mean on 20 g/L glucose; None if none grew."""
        if not self.grew:
            return None
        return float(np.mean([r.umax for r in self.grew])) / self.reference_mean


@lru_cache(maxsize=1)
def _table() -> tuple[dict[str, str], ...]:
    with TABLE_PATH.open(encoding="utf-8", newline="") as handle:
        return tuple(csv.DictReader(handle))


def _rows() -> tuple[dict[str, str], ...]:
    return _table()


def strains() -> list[str]:
    return sorted({r["strain"] for r in _rows()})


def conditions() -> list[ConditionInfo]:
    """All 29 conditions of the table, each enabled or disabled with its reason, in the table's own order."""
    seen: dict[str, ConditionInfo] = {}
    for r in _rows():
        name = r["condition"]
        if name in seen:
            continue
        chemical = r["chemical"]
        enabled = name == REFERENCE_CONDITION or r["group"] in SIMULABLE_GROUPS
        seen[name] = ConditionInfo(
            name, chemical, float(r["concentration_g_per_l"]), r["dose"], r["group"], enabled, "" if enabled else DISABLED_REASONS[chemical]
        )
    return list(seen.values())


def _replicates(strain: str, condition: str) -> tuple[Replicate, ...]:
    found = tuple(
        Replicate(int(r["replicate"]), float(r["umax"]), r["no_growth"] == "True")
        for r in _rows()
        if r["strain"] == strain and r["condition"] == condition
    )
    return tuple(sorted(found, key=lambda x: x.replicate))


def ratio_set(strain: str, condition: str) -> RatioSet:
    """The strain's replicates under the condition and CEN.PK113-7D's on 20 g/L glucose, or a Refusal saying what to pick."""
    if strain not in strains():
        raise Refusal([f"The strain \"{strain}\" is not in the Trivellin et al. table. Choose a strain from the list."], "strain")
    info = {c.condition: c for c in conditions()}.get(condition)
    if info is None:
        raise Refusal([f"The condition \"{condition}\" is not in the Trivellin et al. table. Choose a condition from the list."], "condition")
    if not info.enabled:
        raise Refusal([f"{info.label} cannot be run through the model. {info.reason} Choose one of the conditions that is not greyed out."], "condition")
    replicates = _replicates(strain, condition)
    if not replicates:
        raise Refusal([f"The table has no measurement of {strain} under {info.label}. Choose another strain or condition."], "condition")
    return RatioSet(strain, condition, replicates, _replicates(REFERENCE_STRAIN, REFERENCE_CONDITION))


@dataclass(frozen=True)
class StrainRun:
    ratios: RatioSet
    conditions: Conditions
    as_run: TimeCourse | None  # None when no replicate grew
    seed: int
    draws: int
    drawn_no_growth: int
    used: int
    refused: int
    # Per metric: (as run, 5th percentile, median, 95th percentile, draws with a value)
    metrics: dict[str, tuple[float, float, float, float, int]]


def _percentiles(values: NDArray[np.float64]) -> tuple[float, float, float, int]:
    kept = values[~np.isnan(values)]
    if kept.size == 0:
        return (math.nan, math.nan, math.nan, 0)
    low, median, high = np.percentile(kept, [uncertainty.LOW_PERCENT, 50, uncertainty.HIGH_PERCENT])
    return float(low), float(median), float(high), int(kept.size)


LAB_CONDITION = "__lab__"


def lab_ratio_set(name: str, lab_ratios: list[float], reference_ratios: list[float]) -> RatioSet:
    """A lab's own strain as a replicate set: each ratio is a lab well's rate over the reference's mean, 0 marking no growth.

    The `umax` of a replicate here is already a ratio, so the reference mean is the mean of the reference wells' own ratios (about 1)."""
    replicates = tuple(Replicate(i + 1, r, r == 0.0) for i, r in enumerate(lab_ratios))
    reference = tuple(Replicate(i + 1, r, False) for i, r in enumerate(reference_ratios or [1.0]))
    return RatioSet(name, LAB_CONDITION, replicates, reference)


def run(strain: str, condition: str, at: Conditions, params: KineticParams, env: Environment, seed: int, draws: int, ratios: RatioSet | None = None) -> StrainRun:
    """Simulate the strain: the line is the mean ratio of the replicates that grew, the bands are replicate draws."""
    ratios = ratios if ratios is not None else ratio_set(strain, condition)
    uncertainty.check_request(seed, draws)
    mean_ratio = ratios.ratio
    if mean_ratio is None:
        return StrainRun(ratios, at, None, seed, draws, draws, 0, 0, {})
    as_run = simulate_conditions(at, replace(params, mu_max=params.mu_max * mean_ratio), env)
    base = compute_metrics(as_run)
    rng = np.random.default_rng([seed, 12])
    strain_pick = rng.integers(0, ratios.n, draws)
    reference_pick = rng.integers(0, len(ratios.reference), draws)
    ethanol: list[float] = []
    biomass: list[float] = []
    depletion: list[float] = []
    no_growth = refused = 0
    for s, r in zip(strain_pick, reference_pick):
        replicate = ratios.replicates[int(s)]
        if replicate.no_growth:
            no_growth += 1
            continue
        ratio = replicate.umax / ratios.reference[int(r)].umax
        try:
            course = simulate_conditions(at, replace(params, mu_max=params.mu_max * ratio), env, rtol=DRAW_RTOL, atol=DRAW_ATOL)
        except Refusal:
            refused += 1
            continue
        m = compute_metrics(course)
        ethanol.append(m.final_ethanol_g_L)
        biomass.append(float(course.biomass[-1]))
        depletion.append(math.nan if m.depletion_time_h is None else m.depletion_time_h)
    used = len(ethanol)
    metrics: dict[str, tuple[float, float, float, float, int]] = {}
    for name, values, as_value in (
        ("final_ethanol_g_L", ethanol, base.final_ethanol_g_L),
        ("final_biomass_g_L", biomass, float(as_run.biomass[-1])),
        ("depletion_time_h", depletion, math.nan if base.depletion_time_h is None else base.depletion_time_h),
    ):
        low, median, high, reached = _percentiles(np.array(values, dtype=float))
        metrics[name] = (as_value, low, median, high, reached)
    return StrainRun(ratios, at, as_run, seed, draws, no_growth, used, refused, metrics)
