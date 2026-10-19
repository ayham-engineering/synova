"""Shapes the strain-condition simulation for the Engine 1 page (see engine1/strain_condition.py)."""

from __future__ import annotations

import math
from typing import Any

from engine1 import strain_condition, uncertainty
from engine1.parameters import Refusal, load_kinetics_config, params_from_config
from engine1.simulate import MAX_RUN_HOURS, Conditions
from engine1.view import _environment, _number, _whole, num

DEFAULT_VALUES = {
    "sc_strain": strain_condition.REFERENCE_STRAIN,
    "sc_condition": strain_condition.REFERENCE_CONDITION,
    # The medium behind every simulable condition is 20 g/L of glucose; the rest are the batch form's starting values.
    "sc_temperature_c": "30",
    "sc_initial_sugar_g_per_l": "20",
    "sc_inoculum_g_per_l": "0.1",
    "sc_duration_hours": "72",
    "sc_seed": str(uncertainty.DEFAULT_SEED),
    "sc_draws": str(uncertainty.DEFAULT_DRAWS),
}

METRIC_ROWS = (
    ("final_ethanol_g_L", "Ethanol at the end of the run", "g/L", 1),
    ("final_biomass_g_L", "Yeast at the end of the run", "g/L", 2),
    ("depletion_time_h", "Time until the sugar is used up", "h", 1),
)


def form_view(values: dict[str, str]) -> dict[str, Any]:
    entered = {**DEFAULT_VALUES, **values}
    return {
        "entered": entered,
        "strains": strain_condition.strains(),
        "conditions": [
            {"key": c.condition, "label": c.label, "enabled": c.enabled, "reason": c.reason, "group": c.group}
            for c in strain_condition.conditions()
        ],
        "enabled_count": sum(c.enabled for c in strain_condition.conditions()),
        "disabled": [(c.label, c.reason) for c in strain_condition.conditions() if not c.enabled],
        "min_draws": uncertainty.MIN_DRAWS,
        "max_draws": uncertainty.MAX_DRAWS,
        "default_seed": uncertainty.DEFAULT_SEED,
        "default_draws": uncertainty.DEFAULT_DRAWS,
        "reference": strain_condition.REFERENCE_STRAIN,
    }


def run(values: dict[str, str]) -> strain_condition.StrainRun:
    strain = values.get("sc_strain", "").strip()
    condition = values.get("sc_condition", "").strip()
    if not strain:
        raise Refusal(["Choose a strain to simulate."], "sc_strain")
    if not condition:
        raise Refusal(["Choose a condition to simulate."], "sc_condition")
    try:
        strain_condition.ratio_set(strain, condition)
    except Refusal as refusal:
        refusal.field = {"strain": "sc_strain", "condition": "sc_condition"}.get(refusal.field or "", refusal.field)
        raise
    temperature = _number(values.get("sc_temperature_c", ""), "sc_temperature_c", "temperature", "degrees Celsius", "30")
    sugar = _number(values.get("sc_initial_sugar_g_per_l", ""), "sc_initial_sugar_g_per_l", "sugar at the start", "grams per litre", "20")
    yeast = _number(values.get("sc_inoculum_g_per_l", ""), "sc_inoculum_g_per_l", "yeast at the start", "grams per litre", "0.1")
    hours = _number(values.get("sc_duration_hours", ""), "sc_duration_hours", "run length", "hours", "72")
    seed = _whole(values.get("sc_seed", ""), "sc_seed", "random seed", uncertainty.DEFAULT_SEED)
    draws = _whole(values.get("sc_draws", ""), "sc_draws", "number of draws", uncertainty.DEFAULT_DRAWS)
    try:
        uncertainty.check_request(seed, draws)
    except Refusal as refusal:
        refusal.field = {"seed": "sc_seed", "draws": "sc_draws"}.get(refusal.field or "", refusal.field)
        raise
    if hours <= 0 or hours > MAX_RUN_HOURS:
        raise Refusal([f"The run length must be greater than zero and at most {MAX_RUN_HOURS:g} h. Enter a length such as 72 h."], "sc_duration_hours")
    env, kinetics, _ = _environment()
    params = params_from_config(kinetics)
    try:
        return strain_condition.run(strain, condition, Conditions(temperature, sugar, yeast, hours), params, env, seed, draws)
    except Refusal as refusal:
        refusal.field = {
            "initial_sugar_g_L": "sc_initial_sugar_g_per_l",
            "inoculum_g_L": "sc_inoculum_g_per_l",
            "duration_h": "sc_duration_hours",
        }.get(refusal.field or "", refusal.field)
        raise


def _fmt(value: float, places: int) -> str:
    return "not reached" if math.isnan(value) else num(value, places)


def result_view(r: strain_condition.StrainRun) -> dict[str, Any]:
    info = {c.condition: c for c in strain_condition.conditions()}[r.ratios.condition]
    reference = r.ratios.reference
    replicates = [
        {
            "n": rep.replicate,
            "umax": "no growth" if rep.no_growth else num(rep.umax, 3),
            "ratio": "no growth" if rep.no_growth else num(rep.umax / r.ratios.reference_mean, 2),
            "grew": not rep.no_growth,
        }
        for rep in r.ratios.replicates
    ]
    base = {
        "strain": r.ratios.strain,
        "condition": info.label,
        "n": r.ratios.n,
        "k": r.ratios.k_no_growth,
        "replicates": replicates,
        "reference_mean": num(r.ratios.reference_mean, 3),
        "reference_n": len(reference),
        "reference_low": num(min(x.umax for x in reference), 3),
        "reference_high": num(max(x.umax for x in reference), 3),
        "seed": r.seed,
        "draws": r.draws,
        "used": r.used,
        "drawn_no_growth": r.drawn_no_growth,
        "refused": r.refused,
        "hours": f"{r.conditions.duration_h:g}",
    }
    if r.as_run is None:
        return {**base, "outcome": "no_growth", "ratio": None, "rows": [], "time_course": []}
    rows = []
    for key, label, unit, places in METRIC_ROWS:
        as_value, low, median, high, reached = r.metrics[key]
        rows.append({
            "label": label, "unit": unit, "as_run": _fmt(as_value, places), "low": _fmt(low, places), "median": _fmt(median, places),
            "high": _fmt(high, places), "reached": f"{reached} of {r.used}",
        })
    ratio = r.ratios.ratio
    course = r.as_run
    samples = [round(i * (len(course.t) - 1) / 8) for i in range(9)]
    time_course = [
        {"t": num(float(course.t[i]), 1), "biomass": num(float(course.biomass[i]), 2), "sugar": num(float(course.sugar[i]), 1),
         "ethanol": num(float(course.ethanol[i]), 1), "glycerol": num(float(course.glycerol[i]), 2)}
        for i in samples
    ]
    return {**base, "outcome": "grew", "ratio": num(ratio if ratio is not None else math.nan, 2), "rows": rows, "time_course": time_course}
