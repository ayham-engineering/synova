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
    label = "your lab's own plate conditions" if r.ratios.condition == strain_condition.LAB_CONDITION else {c.condition: c for c in strain_condition.conditions()}[r.ratios.condition].label
    reference = r.ratios.reference
    is_lab = r.ratios.condition == strain_condition.LAB_CONDITION
    replicates = [
        {
            "n": rep.replicate,
            "umax": "no growth" if rep.no_growth else ("given as a ratio" if is_lab else num(rep.umax, 3)),
            "ratio": "no growth" if rep.no_growth else num(rep.umax / r.ratios.reference_mean, 2),
            "grew": not rep.no_growth,
        }
        for rep in r.ratios.replicates
    ]
    base = {
        "strain": r.ratios.strain,
        "is_lab": is_lab,
        "condition": label,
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


MAX_LAB_WELLS = 96
LAB_NAME_FIELD = "lab_name"


def _floats(raw: str, key: str, allow_zero: bool) -> list[float]:
    values = []
    for part in raw.split(","):
        part = part.strip()
        try:
            value = float(part)
        except ValueError:
            value = math.nan
        if not math.isfinite(value) or value < 0 or (value == 0 and not allow_zero):
            raise Refusal([f"The address carries a growth ratio \"{part}\" that is not a usable number. Go back to Lab data and use its link again."], None)
        values.append(value)
    if not 1 <= len(values) <= MAX_LAB_WELLS:
        raise Refusal([f"The address carries {len(values)} growth ratios, and 1 to {MAX_LAB_WELLS} are accepted. Go back to Lab data and use its link again."], None)
    return values


def lab_view(name: str | None, ratios: str | None, reference: str | None) -> dict[str, Any] | None:
    """The lab strain handed over by Lab data (an explicit transfer carried in the address), or None if none was handed over."""
    if not ratios:
        return None
    label = (name or "").strip()[:60] or "your lab's strain"
    lab = _floats(ratios, "lab_ratios", True)
    ref = _floats(reference, "lab_reference_ratios", False) if reference else []
    mean_grown = [r for r in lab if r > 0]
    return {
        "name": label,
        "ratios": ",".join(f"{r:.6f}" for r in lab),
        "reference": ",".join(f"{r:.6f}" for r in ref),
        "n": len(lab),
        "k": len(lab) - len(mean_grown),
        "mean": num(sum(mean_grown) / len(mean_grown) / (sum(ref) / len(ref) if ref else 1.0), 2) if mean_grown else None,
    }


def run_lab(values: dict[str, str]) -> strain_condition.StrainRun:
    lab = lab_view(values.get("lab_name"), values.get("lab_ratios"), values.get("lab_reference_ratios"))
    if lab is None:
        raise Refusal(["No lab strain was handed over. Go back to Lab data and use its link to Engine 1."], None)
    ratios = strain_condition.lab_ratio_set(lab["name"], _floats(lab["ratios"], "lab_ratios", True), _floats(lab["reference"], "lab_reference_ratios", False) if lab["reference"] else [])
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
    return strain_condition.run(lab["name"], strain_condition.LAB_CONDITION, Conditions(temperature, sugar, yeast, hours), params_from_config(kinetics), env, seed, draws, ratios)
