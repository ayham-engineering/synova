"""What Engine 1's page shows, laid out from the model's results.

Pure presentation plus input parsing. The numbers shown are the model's own
outputs and the cited config values; this module formats them, words them and
attaches the provenance tags that say where each came from. Nothing here
clips or corrects an input: a value the model cannot use is refused with a
reason beside its field.
"""

from __future__ import annotations

import math
import time
from dataclasses import dataclass, replace
from typing import Any

import numpy as np

from engine1 import figures, optimizer, sensitivity, uncertainty
from engine1.environment import CardinalTemps, cardinal_spreads, no_growth_at, working_cardinals
from engine1.parameters import (
    YPS_THEORETICAL_MAX,
    KineticParams,
    CONDITION_FIELDS,
    VERIFICATION_LEVELS,
    Refusal,
    load_checked_kinetics_config,
    load_environment_config,
    load_kinetics_config,
    params_from_config,
)
from engine1.simulate import (
    DEPLETION_THRESHOLD_G_L,
    MAX_RUN_HOURS,
    Conditions,
    Environment,
    Metrics,
    TimeCourse,
    compute_metrics,
    simulate_conditions,
)

MINUS = "−"

# The starting values are the prototype's own example run (the one its
# reference output was made from), shown so the form is never empty. They are
# not recommendations and the page says so.
DEFAULT_VALUES = {
    "temperature_c": "30",
    "initial_sugar_g_per_l": "100",
    "inoculum_g_per_l": "0.1",
    "duration_hours": "72",
    "ethanol_yield_g_per_g": "",
    "death_rate_per_h": "",
    "b_temperature_c": "",
    "b_initial_sugar_g_per_l": "",
    "b_inoculum_g_per_l": "",
    "b_duration_hours": "",
    "seed": str(uncertainty.DEFAULT_SEED),
    "draws": str(uncertainty.DEFAULT_DRAWS),
    # The optimizer's own form. Its ranges are search settings, not claims: the temperature range is the
    # 12 to 40 °C the cited plates covered; sugar and yeast have no cited range, so these are the team's choices.
    "opt_objective": "titre",
    "opt_temperature_low": "12",
    "opt_temperature_high": "40",
    "opt_sugar_low": "50",
    "opt_sugar_high": "300",
    "opt_inoculum_low": "0.05",
    "opt_inoculum_high": "5",
    "opt_duration_hours": "72",
    # The same 1 g/L the page counts as "sugar used up", so the starting search never recommends a batch that leaves sugar unused.
    "opt_max_residual": f"{DEPLETION_THRESHOLD_G_L:g}",
    "opt_seed": str(uncertainty.DEFAULT_SEED),
    "opt_draws": str(uncertainty.DEFAULT_DRAWS),
}

FIELDS: list[dict[str, str]] = [
    {"key": "temperature_c", "label": "Temperature", "unit": "°C", "tag": "setting"},
    {"key": "initial_sugar_g_per_l", "label": "Sugar at the start", "unit": "g/L", "tag": "setting"},
    {"key": "inoculum_g_per_l", "label": "Yeast at the start", "unit": "g/L", "tag": "setting"},
    {"key": "duration_hours", "label": "Run length", "unit": "h", "tag": "setting"},
]
# Condition names used at the simulate seam -> the form field that holds them.
FIELD_OF_CONDITION = {
    "initial_sugar_g_L": "initial_sugar_g_per_l",
    "inoculum_g_L": "inoculum_g_per_l",
    "duration_h": "duration_hours",
}
# The second batch's fields: the same four, each blank meaning "the same as the first batch".
B_FIELDS: list[dict[str, str]] = [{**f, "key": "b_" + f["key"], "label": f["label"] + ", batch B"} for f in FIELDS]
B_FIELD_OF_CONDITION = {k: "b_" + v for k, v in FIELD_OF_CONDITION.items()}
SEED_FIELD = {"key": "seed", "label": "Random seed", "unit": "a whole number"}
DRAWS_FIELD = {"key": "draws", "label": "Number of draws", "unit": "a whole number"}
YIELD_FIELD = {"key": "ethanol_yield_g_per_g", "label": "Ethanol yield on sugar", "unit": "g/g"}
DEATH_FIELD = {"key": "death_rate_per_h", "label": "Yeast death rate", "unit": "1/h"}

# Symbol (as in the cited papers), the parameter in words, and its unit's
# plain reading, for the table of values the run used.
PARAMETER_WORDS: dict[str, str] = {
    "mu_max": "Maximum growth rate (µmax)",
    "Ks": "Sugar level for half-speed growth (Ks)",
    "Ki_S": "Sugar level at which sugar starts to slow growth (Ki,S)",
    "Pmax_x": "Ethanol level that stops growth (Pmax,x)",
    "n_x": "How sharply ethanol slows growth (nx)",
    "m_s": "Sugar used just to stay alive (ms)",
    "Pmax_p": "Ethanol level that stops ethanol production (Pmax,p)",
    "n_p": "How sharply ethanol slows the sugar used for upkeep (np)",
    "Yxs": "Yeast made per gram of sugar (Yxs)",
    "Yps": "Ethanol made per gram of sugar (Yps)",
    "Ygs": "Glycerol made per gram of sugar (Ygs)",
    "kd": "Yeast death rate (kd)",
}

# Config statuses -> provenance tags. An "assumption" is a modelling choice
# even where a paper is named for the form of the value.
STATUS_TAG = {"literature_measured": "paper", "assumption": "choice"}

# Labels for the measurement conditions every parameter record holds, in the order the page shows them.
CONDITION_LABELS = {
    "strain": "Yeast",
    "aeration": "Air",
    "culture_mode": "How it was grown",
    "medium": "Medium",
    "pH": "Acidity (pH)",
    "temperature": "Temperature",
}
assert tuple(CONDITION_LABELS) == CONDITION_FIELDS


def spread_text(uncertainty: dict[str, Any], unit: str) -> str:
    """The spread the source published, in words, or that it published none."""
    kind = uncertainty.get("kind")
    unit_text = "" if unit == "-" else f" {unit}"
    if kind == "sd":
        return f"± {uncertainty['value']:g}{unit_text}, a standard deviation as the paper prints it"
    if kind == "range":
        return f"{uncertainty['low']:g} to {uncertainty['high']:g}{unit_text}, the range the paper reports"
    return "None published"


def record_view(spec: dict[str, Any]) -> dict[str, Any]:
    """The part of a parameter or temperature record the page shows beside its number."""
    verification = spec["verification"]
    fed_batch = "fed-batch" in spec["measured"]["culture_mode"].lower()
    return {
        "warning_label": "Aerated fed-batch" if fed_batch else "Check the conditions",
        "location": spec["location"],
        "conditions": [(CONDITION_LABELS[f], spec["measured"][f]) for f in CONDITION_FIELDS],
        "verification_level": verification["level"],
        "verification_label": VERIFICATION_LEVELS[verification["level"]],
        "verification_how": verification["how"],
        "mismatch": spec["mismatch"] or "",
    }


@dataclass
class Parsed:
    conditions: Conditions
    yield_override: float | None
    death_rate_override: float | None
    scenario_b: Conditions | None = None
    seed: int = uncertainty.DEFAULT_SEED
    draws: int = uncertainty.DEFAULT_DRAWS


def _whole(raw: str, key: str, name: str, default: int) -> int:
    """A whole number, or the default when the box is blank."""
    text = raw.strip()
    if not text:
        return default
    try:
        value = float(text)
    except ValueError:
        value = math.nan
    if not math.isfinite(value) or value != int(value):
        raise Refusal([f"The {name} must be a whole number. Enter a number such as {default}."], key)
    return int(value)


def _number(raw: str, key: str, name: str, unit: str, example: str) -> float:
    text = raw.strip()
    try:
        value = float(text)
    except ValueError:
        value = math.nan
    if not math.isfinite(value):
        raise Refusal(
            [f"The {name} must be a number, in {unit}. Enter a number such as {example}."],
            key,
        )
    return value


def parse(values: dict[str, str]) -> Parsed:
    """The typed form as numbers, or a Refusal naming the field and saying
    what to do. Whether the numbers describe a runnable batch is the
    simulation's to decide, so its refusals look the same as these."""
    temperature = _number(values["temperature_c"], "temperature_c", "temperature", "degrees Celsius", "30")
    sugar = _number(values["initial_sugar_g_per_l"], "initial_sugar_g_per_l", "sugar at the start", "grams per litre", "100")
    yeast = _number(values["inoculum_g_per_l"], "inoculum_g_per_l", "yeast at the start", "grams per litre", "0.1")
    hours = _number(values["duration_hours"], "duration_hours", "run length", "hours", "72")
    raw_yield = values.get("ethanol_yield_g_per_g", "").strip()
    override = _number(raw_yield, "ethanol_yield_g_per_g", "ethanol yield", "grams of ethanol per gram of sugar", "0.43") if raw_yield else None
    raw_death = values.get("death_rate_per_h", "").strip()
    death = _number(raw_death, "death_rate_per_h", "yeast death rate", "1/h, per hour", "0.01") if raw_death else None
    if death is not None and death < 0:
        raise Refusal(
            ["The yeast death rate must be zero or more, in 1/h, because a negative rate would make the yeast multiply on their own. Enter 0 or a positive number such as 0.01."],
            "death_rate_per_h",
        )
    conditions = Conditions(temperature, sugar, yeast, hours)
    seed = _whole(values.get("seed", ""), "seed", "random seed", uncertainty.DEFAULT_SEED)
    draws = _whole(values.get("draws", ""), "draws", "number of draws", uncertainty.DEFAULT_DRAWS)
    return Parsed(conditions, override, death, _parse_second_batch(values, conditions), seed, draws)


def _parse_second_batch(values: dict[str, str], first: Conditions) -> Conditions | None:
    """The second batch: each blank field is the first batch's value. All four blank means no comparison."""
    raw = {f["key"]: values.get(f["key"], "").strip() for f in B_FIELDS}
    if not any(raw.values()):
        return None
    names = {"temperature_c": ("temperature of the second batch", "degrees Celsius", "35"),
             "initial_sugar_g_per_l": ("sugar at the start of the second batch", "grams per litre", "150"),
             "inoculum_g_per_l": ("yeast at the start of the second batch", "grams per litre", "0.1"),
             "duration_hours": ("run length of the second batch", "hours", "72")}
    same = {"temperature_c": first.temperature_C, "initial_sugar_g_per_l": first.initial_sugar_g_L,
            "inoculum_g_per_l": first.inoculum_g_L, "duration_hours": first.duration_h}
    numbers = {}
    for key, (name, unit, example) in names.items():
        text = raw["b_" + key]
        numbers[key] = _number(text, "b_" + key, name, unit, example) if text else same[key]
    return Conditions(numbers["temperature_c"], numbers["initial_sugar_g_per_l"], numbers["inoculum_g_per_l"], numbers["duration_hours"])


def _environment() -> tuple[Environment, dict[str, Any], dict[str, Any]]:
    kinetics = load_kinetics_config()
    env_config = load_environment_config()
    reference_T = float(kinetics["parameters"]["mu_max"]["reference_temperature_C"])
    return Environment(working_cardinals(env_config), reference_T), kinetics, env_config


@dataclass
class Run:
    parsed: Parsed
    params: KineticParams
    timecourse: TimeCourse
    metrics: Metrics
    cardinals: CardinalTemps
    no_growth: bool
    sensitivity: sensitivity.Sensitivity
    plan: uncertainty.SpreadPlan
    ensemble: uncertainty.Ensemble
    course_b: TimeCourse | None = None
    comparison: uncertainty.Comparison | None = None


def _second_batch_refusal(refusal: Refusal) -> Refusal:
    """Say which batch a refusal concerns, and point at the second batch's own field."""
    return Refusal(["The second batch cannot be run. " + " ".join(refusal.reasons)], B_FIELD_OF_CONDITION.get(refusal.field or "", refusal.field))


def run(values: dict[str, str]) -> Run:
    """Parse, simulate and summarise. Raises Refusal, with the field the
    reasons concern, if anything cannot be run."""
    parsed = parse(values)
    env, kinetics, _ = _environment()
    params = params_from_config(kinetics)
    if parsed.yield_override is not None:
        params = replace(params, Yps=parsed.yield_override)
    if parsed.death_rate_override is not None:
        params = replace(params, kd=parsed.death_rate_override)
    try:
        timecourse = simulate_conditions(parsed.conditions, params, env)
    except Refusal as refusal:
        # The simulate seam names the condition it refused; the page names the field.
        refusal.field = FIELD_OF_CONDITION.get(refusal.field or "", refusal.field)
        if refusal.field is None and parsed.yield_override is not None:
            # With only the yield changed, a stoichiometry refusal is about it.
            refusal.field = YIELD_FIELD["key"]
        raise
    typed = {k for k, v in (("Yps", parsed.yield_override), ("kd", parsed.death_rate_override)) if v is not None}
    plan = uncertainty.plan_from_config(kinetics, load_environment_config(), typed)
    course_b: TimeCourse | None = None
    comparison: uncertainty.Comparison | None = None
    if parsed.scenario_b is None:
        ensemble = uncertainty.run_ensemble(parsed.conditions, params, env, plan, parsed.seed, parsed.draws)
    else:
        try:
            course_b = simulate_conditions(parsed.scenario_b, params, env)
        except Refusal as refusal:
            raise _second_batch_refusal(refusal) from None
        comparison = uncertainty.compare(parsed.conditions, parsed.scenario_b, params, env, plan, parsed.seed, parsed.draws)
        ensemble = comparison.a
    return Run(
        parsed,
        params,
        timecourse,
        compute_metrics(timecourse),
        env.cardinals,
        no_growth_at(parsed.conditions.temperature_C, env.cardinals),
        sensitivity.analyse(parsed.conditions, params, env),
        plan,
        ensemble,
        course_b,
        comparison,
    )


# ------------------------------------------------------------- formatting


def num(value: float, places: int = 1) -> str:
    return f"{round(value, places) + 0.0:.{places}f}".replace("-", MINUS)


def summary_sentences(r: Run) -> list[str]:
    c, m = r.parsed.conditions, r.metrics
    start = (
        f"With {num(c.initial_sugar_g_L)} g/L of sugar and {num(c.inoculum_g_L, 2)} g/L of yeast at the start, "
        f"at {num(c.temperature_C)} °C for {num(c.duration_h)} h"
    )
    if r.no_growth:
        return [
            f"{start}, the model predicts no growth, because {num(c.temperature_C)} °C is outside the "
            f"{num(r.cardinals.T_min)} to {num(r.cardinals.T_max)} °C range in which it lets yeast grow.",
            f"The yeast you add still uses a little sugar to stay alive, so {num(m.residual_sugar_g_L)} g/L of sugar is left "
            f"at the end and the ethanol reaches {num(m.final_ethanol_g_L)} g/L.",
        ]
    if m.depletion_time_h is not None:
        return [
            f"{start}, the model predicts that the sugar is used up after {num(m.depletion_time_h)} h, "
            f"with {num(m.ethanol_at_harvest_g_L)} g/L of ethanol made by then.",
            f"By the end of the run the ethanol is {num(m.final_ethanol_g_L)} g/L.",
        ]
    return [
        f"{start}, the model predicts that the sugar is not used up: {num(m.residual_sugar_g_L)} g/L is left at the end.",
        f"The ethanol reaches {num(m.final_ethanol_g_L)} g/L by then.",
    ]


def output_rows(r: Run) -> list[dict[str, Any]]:
    """The run's numbers, each with its unit, what it reads as and the
    provenance tags of what it depends on. Outputs follow from the inputs,
    so a tag here says which kinds of input the number rests on."""
    m, tc = r.metrics, r.timecourse
    depletion = (
        {"value": num(m.depletion_time_h), "unit": "h"}
        if m.depletion_time_h is not None
        else {"value": "not reached", "unit": "within the run"}
    )
    return [
        {"label": "Ethanol at the end of the run", "value": num(m.final_ethanol_g_L), "unit": "g/L",
         "tags": ["setting", "paper"],
         "meaning": "The ethanol concentration when the run stops. For a batch that finishes it follows from the sugar you supply and the cited yield."},
        {"label": "Ethanol when the sugar is used up", "value": num(m.ethanol_at_harvest_g_L), "unit": "g/L",
         "tags": ["setting", "paper"],
         "meaning": "What a harvest at the moment of depletion would collect."},
        {"label": f"Time until the sugar is used up (at or below {DEPLETION_THRESHOLD_G_L:g} g/L)", **depletion,
         "tags": ["setting", "paper", "choice"],
         "meaning": "How long the batch takes. The 1 g/L threshold is a definition taken from the team's prototype, not a measurement."},
        {"label": "Ethanol made per gram of sugar used", "value": num(m.yield_g_g, 3), "unit": "g/g",
         "tags": ["paper"],
         "meaning": "Equal to the cited yield, because the model ties ethanol to sugar use. It is an input, not something the model found."},
        {"label": "That yield as a share of the chemical limit", "value": num(m.yield_pct_theoretical), "unit": "%",
         "tags": ["paper"],
         "meaning": f"The limit is {YPS_THEORETICAL_MAX:.3f} g of ethanol per gram of sugar (the Gay-Lussac limit)."},
        {"label": "Ethanol made per hour", "value": num(m.productivity_g_L_h, 2), "unit": "g/L/h",
         "tags": ["setting", "paper", "choice"],
         "meaning": "Ethanol made up to the time the sugar is used up (or the end of the run), divided by that time."},
        {"label": "Sugar left at the end", "value": num(m.residual_sugar_g_L), "unit": "g/L",
         "tags": ["setting", "paper", "choice"],
         "meaning": "More than the threshold means the sugar was not used up in this run."},
        {"label": "Yeast at the end", "value": num(float(tc.biomass[-1])), "unit": "g/L",
         "tags": ["setting", "paper", "choice"],
         "meaning": "Dry weight of yeast per litre, the biomass."},
        {"label": "Glycerol at the end", "value": num(float(tc.glycerol[-1]), 2), "unit": "g/L",
         "tags": ["setting", "paper"],
         "meaning": "A by-product the yeast makes alongside ethanol. Its yield is the least certain cited number."},
    ]


def parameter_rows(r: Run | None) -> list[dict[str, Any]]:
    """Every value the model uses: in words, with its symbol, value, unit, source,
    where in the source it was read, the conditions it was measured under, how far
    it was checked, and a warning where those conditions differ from the model's
    use. A yield the user typed is marked as theirs and carries none of this."""
    kinetics = load_checked_kinetics_config()
    rows = []
    for key, words in PARAMETER_WORDS.items():
        spec = kinetics["parameters"][key]
        value = spec["value"]
        tag = STATUS_TAG[spec["status"]]
        source = spec["source"]
        if spec["source"] == "none":
            source = "No source; the value is zero, which assumes yeast do not die during a batch."
        typed = {"Yps": r.parsed.yield_override, "kd": r.parsed.death_rate_override} if r is not None else {}
        overridden = typed.get(key) is not None
        row: dict[str, Any] = {
            "key": key,
            "label": words,
            "value": f"{value:g}",
            "unit": "no unit (a plain number)" if spec["unit"] == "-" else spec["unit"],
            "source": source,
            "doi": spec.get("doi"),
            "tag": tag,
            "note": spec.get("note", ""),
            "spread": spread_text(spec["uncertainty"], spec["unit"]),
            **record_view(spec),
        }
        if overridden and r is not None:
            row.update(
                value=f"{typed[key]:g}", tag="setting", source="You typed this value.", doi=None, note="",
                spread="", location="", conditions=[], verification_level="", verification_label="", verification_how="",
                mismatch="", warning_label="",
            )
        rows.append(row)
    return rows


def records_summary(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Counts for the sentence above the table of values, computed from the rows
    shown so the sentence cannot drift from the table. The values a user typed
    carry no record and are left out."""
    recorded = [row for row in rows if row["verification_level"]]
    fed_batch = [row for row in recorded if "fed-batch" in dict(row["conditions"])["How it was grown"].lower()]
    levels = {level: sum(1 for row in recorded if row["verification_level"] == level) for level in VERIFICATION_LEVELS}
    return {
        "total": len(recorded),
        "fed_batch": len(fed_batch),
        "full_text": levels["full_text"],
        "abstract_only": levels["abstract_only"],
        "not_reached": levels["not_reached"],
        "no_source": levels["no_source"],
    }


def environment_rows() -> list[dict[str, Any]]:
    env = load_environment_config()["temperature"]
    cards = working_cardinals(load_environment_config())
    source = f"{env['source']}"
    rows = []
    for key, words, value in (
        ("T_min", "Lowest temperature with growth (Tmin)", cards.T_min),
        ("T_opt", "Best temperature for growth (Topt)", cards.T_opt),
        ("T_max", "Highest temperature with growth (Tmax)", cards.T_max),
    ):
        low, high = env[key]["range_across_13_strains_in_table_1"]
        rows.append({
            "key": key, "label": words, "value": f"{value:g}", "unit": "°C",
            "source": source, "doi": env["doi"], "tag": "paper",
            "note": f"Table 1 gives {low:g} to {high:g} °C across the 13 strains; this is CEN.PK113-7D's own fitted value, and the plates covered only 12 to 40 °C. The equation that turns these three temperatures into a growth curve (Rosso et al. 1993, J Theor Biol 162:447-463) was not read.",
            "spread": f"± {env[key]['sd']:g} °C, a standard deviation of the fitted temperature from three independent fits (the table's caption)",
            **record_view(env),
        })
    return rows


def form_view(values: dict[str, str]) -> dict[str, Any]:
    """The form's fields with the values to show in them."""
    return {
        "fields": FIELDS,
        "yield_field": YIELD_FIELD,
        "death_field": DEATH_FIELD,
        "entered": values,
        "depletion_threshold": f"{DEPLETION_THRESHOLD_G_L:g}",
        "cited_yield": f"{load_kinetics_config()['parameters']['Yps']['value']:g}",
        "yield_limit": f"{YPS_THEORETICAL_MAX:.3f}",
        "max_run_hours": f"{MAX_RUN_HOURS:g}",
        "cardinals": working_cardinals(load_environment_config()),
        "spreads": cardinal_spreads(load_environment_config()),
        "swing": f"{sensitivity.SWING:.0%}",
        "b_fields": B_FIELDS,
        "seed_field": SEED_FIELD,
        "draws_field": DRAWS_FIELD,
        "min_draws": uncertainty.MIN_DRAWS,
        "max_draws": uncertainty.MAX_DRAWS,
        "default_seed": uncertainty.DEFAULT_SEED,
        "default_draws": uncertainty.DEFAULT_DRAWS,
    }


# Why each modelling choice exists and what the bounded source search found, in plain words. The value
# is read from the config where it is quoted, so the text cannot disagree with the table of values.
def modelling_choices() -> list[dict[str, Any]]:
    """The four values no source supports, each with what it does, why it is a choice and what was searched."""
    parameters = load_kinetics_config()["parameters"]
    ki = parameters["Ki_S"]["value"]
    texts = {
        "Ki_S": (
            "Sets how strongly a high sugar level slows the yeast down, so the lower it is, the sooner a sugary liquid slows them. A larger value means the yeast cope with more sugar, so at high sugar levels they keep growing faster and the sugar is used up sooner.",
            f"The only paper found that mentions the effect (Thatipamala et al. 1992, abstract) gives a sugar level above which sugar began to slow the yeast, {ki:g} g/L. "
            "The model needs a different quantity, the constant in an equation, so using that level as the constant is the team's choice. No paper we could read gives the constant for this yeast.",
        ),
        "n_x": (
            "Sets the shape of the way ethanol slows growth. With 1, growth falls along a straight line to zero at the ethanol level that stops growth; a bigger number slows growth more at any given ethanol level, and a smaller one slows it less until the ethanol is close to its limit.",
            "The abstract of Ghose and Tyagi (1979) reports a straight line for growth in one other yeast strain (NRRL-Y-132), and Luong (1985) writes the same relation with an exponent for another strain (ATCC 4126) without giving its value in the abstract. "
            "Neither full text could be reached, and no paper found fits it for CEN.PK113-7D, the yeast most of the model's other values come from.",
        ),
        "n_p": (
            "The same kind of shape number, applied to the sugar the yeast use just to stay alive instead of to growth.",
            "The straight line in the abstract of Ghose and Tyagi (1979) is for how fast the yeast make ethanol, which is a different quantity from the sugar used for upkeep, so it does not source this value. The team gave it the same value as nx, on the same basis, which is a choice and not a finding. No paper found gives a value for the upkeep term.",
        ),
        "kd": (
            "Sets how fast yeast die during the batch. Zero means none die, which makes long batches look better than they may be.",
            "Papers found show that yeast do die in some fermentations (wine, paper sludge, very fast fermentations), but none whose text we could read gives a rate for this yeast in a batch.",
        ),
    }
    rows = []
    for key in sensitivity.CHOICES:
        spec = parameters[key]
        what, found = texts[key]
        rows.append({
            "key": key, "label": PARAMETER_WORDS[key], "value": f"{spec['value']:g}",
            "unit": "no unit (a plain number)" if spec["unit"] == "-" else spec["unit"],
            "does": what, "found": found, "tag": "choice",
        })
    return rows


SENSITIVITY_OUTPUTS: list[tuple[str, str, str]] = [
    ("depletion_time_h", f"Time until the sugar is used up ({DEPLETION_THRESHOLD_G_L:g} g/L or less)", "h"),
    ("final_ethanol_g_L", "Ethanol at the end of the run", "g/L"),
    ("final_biomass_g_L", "Yeast at the end of the run", "g/L"),
]


def _outcome_text(outcome: sensitivity.Outcome, field: str) -> str:
    value = getattr(outcome, field)
    return "not reached" if value is None else num(value, 1)


def sensitivity_view(r: Run) -> dict[str, Any]:
    """The one-at-a-time rows, laid out for the page, and a sentence computed from them."""
    s = r.sensitivity
    parameters = load_kinetics_config()["parameters"]
    pct = f"{sensitivity.SWING:.0%}"
    typed_kd = r.parsed.death_rate_override is not None
    table: list[dict[str, Any]] = []
    symbols = {"Ki_S": "Ki,S", "n_x": "nx", "n_p": "np", "kd": "kd"}
    swings: list[tuple[float, str, sensitivity.SensitivityRow]] = []
    for row in s.rows:
        unit = parameters[row.key]["unit"]
        unit = "" if unit == "-" else f" {unit}"
        label = PARAMETER_WORDS[row.key]
        if row.low is None or row.high is None or row.low_value is None or row.high_value is None:
            table.append({"choice": label, "moved": f"{row.reference:g}{unit} has no 20% to move", "tags": ["choice"],
                          "read": "All three results", "base": "nothing to compare", "low": "not computed", "high": "not computed",
                          "unit": "", "reason": row.not_computed_reason})
            continue
        tags = ["setting"] if row.key == "kd" and typed_kd else ["choice"]
        moved = f"{row.reference:g}{unit}, moved to {row.low_value:.4g} and {row.high_value:.4g}{unit} (80% and 120%)"
        for position, (field, name, out_unit) in enumerate(SENSITIVITY_OUTPUTS):
            table.append({"choice": label if position == 0 else f"{symbols[row.key]}, continued", "moved": moved if position == 0 else "",
                          "tags": tags if position == 0 else [], "read": name,
                          "base": _outcome_text(s.baseline, field), "low": _outcome_text(row.low, field),
                          "high": _outcome_text(row.high, field), "unit": out_unit, "reason": ""})
        if row.low.depletion_time_h is not None and row.high.depletion_time_h is not None:
            swings.append((abs(row.high.depletion_time_h - row.low.depletion_time_h), label, row))
    if swings:
        size, label, row = max(swings, key=lambda item: item[0])
        assert row.low is not None and row.high is not None
        lines = [
            f"Of the choices that could be moved, the {label[0].lower() + label[1:]} changes the time until the sugar is used up the most in this run: "
            f"{num(row.low.depletion_time_h or 0.0)} h with it {pct} lower and {num(row.high.depletion_time_h or 0.0)} h with it {pct} higher, "
            f"against {num(s.baseline.depletion_time_h or 0.0)} h as run, a difference of {num(size)} h between those two."
        ]
    else:
        lines = ["In this run the sugar is not used up in the time given, so the time until it is used up cannot be compared. The end values in the table can."]
    kd_row = next(row for row in s.rows if row.key == "kd")
    if kd_row.low is None and r.parsed.death_rate_override is not None:
        lines_kd = f"You entered a death rate of 0, and {pct} of zero is zero, so the death rate row is not computed. Enter a rate above zero to see it."
    else:
        lines_kd = ""
    if lines_kd:
        lines.append(lines_kd)
    elif kd_row.low is None:
        lines.append(f"The yeast death rate is not computed, because it is zero and {pct} of zero is zero. Enter a death rate in the form to see it.")
    else:
        lines.append("The yeast death rate row is moved around the value you entered, so it is labelled as your setting.")
    return {"rows": table, "summary": lines, "ethanol_yield": f"{parameters['Yps']['value']:g}", "yeast_yield": f"{parameters['Yxs']['value']:g}", "pct": pct,
            "low_pct": f"{100 * (1 - sensitivity.SWING):.0f}", "high_pct": f"{100 * (1 + sensitivity.SWING):.0f}", "kd_is_yours": typed_kd}


CARDINAL_WORDS = {
    "T_min": "Lowest temperature with growth (Tmin)",
    "T_opt": "Best temperature for growth (Topt)",
    "T_max": "Highest temperature with growth (Tmax)",
}
KEY_UNITS = {"T_min": "°C", "T_opt": "°C", "T_max": "°C"}

# The standing statement, in full, beside every set of bands. Written once so the page and the tests read the same words.
UNDERSTATE_STATEMENT = (
    "These bands understate the real uncertainty. They vary only the values whose source prints a spread. "
    "Every value with no published spread is held at its single value in every draw, and the list below names them, "
    "so the true range of what could happen is wider than the shaded band."
)


def _range_text(low: float, high: float, places: int = 1) -> str:
    return f"{num(low, places)} to {num(high, places)}"


def _how_drawn(spread: uncertainty.Spread, unit: str) -> str:
    unit_text = "" if unit == "-" else f" {unit}"
    if spread.kind == "normal":
        return f"A normal distribution centred on {spread.mean:g}{unit_text} with a standard deviation of {spread.sd:g}{unit_text}"
    return f"Any value from {spread.low:g} to {spread.high:g}{unit_text}, equally likely"


def uncertainty_view(r: Run) -> dict[str, Any]:
    """The bands' settings, what was drawn and what was held fixed, and the end-of-run ranges."""
    e = r.ensemble
    parameters = load_kinetics_config()["parameters"]
    varied = []
    for spread in r.plan.varied:
        unit = KEY_UNITS.get(spread.key) or parameters[spread.key]["unit"]
        varied.append({
            "label": CARDINAL_WORDS.get(spread.key) or PARAMETER_WORDS[spread.key],
            "how": _how_drawn(spread, unit),
            "unit": "no unit (a plain number)" if unit == "-" else unit,
            "tag": "paper",
        })
    held = []
    for fixed in r.plan.held_fixed:
        spec = parameters[fixed.key]
        typed = fixed.reason == "typed"
        value = {"Yps": r.parsed.yield_override, "kd": r.parsed.death_rate_override}.get(fixed.key) if typed else fixed.value
        held.append({
            "label": PARAMETER_WORDS[fixed.key],
            "value": f"{value:g}",
            "unit": "no unit (a plain number)" if spec["unit"] == "-" else spec["unit"],
            "tag": "setting" if typed else STATUS_TAG[spec["status"]],
            "why": "You typed this value, so the bands do not vary it." if typed else "No spread is published for this value, so it is the same in every draw.",
        })
    as_run = _as_run(r.timecourse)
    ends = []
    for name, label, unit in SENSITIVITY_OUTPUTS:
        low, median, high = uncertainty.summarise(e.metrics[name])
        reached = int(np.count_nonzero(~np.isnan(e.metrics[name])))
        base = as_run[name]
        undefined = reached == 0
        ends.append({
            "label": label, "unit": unit, "tags": ["setting", "paper"],
            "as_run": _fmt(base),
            "low": "not reached" if undefined else num(low), "median": "not reached" if undefined else num(median),
            "high": "not reached" if undefined else num(high),
            "reached": f"{reached} of {len(e.used)}" if name == "depletion_time_h" else f"{len(e.used)} of {len(e.used)}",
        })
    left_out = len(e.refused)
    ks = parameters["Ks"]
    return {
        "seed": e.seed, "requested": e.n_requested, "used": len(e.used), "left_out": left_out,
        "left_out_reason": e.refused[0].reason if e.refused else "",
        "statement": UNDERSTATE_STATEMENT, "held_choices": sum(1 for h in held if h["tag"] == "choice"), "varied": varied, "held": held, "ends": ends,
        "ks_note": (f"The line is drawn with the paper's first value of Ks, {ks['value']:g} g/L, the low end of its reported range; "
                    "the draws spread evenly across the whole range.") if any(v.key == "Ks" for v in r.plan.varied) else "",
        "min_draws": uncertainty.MIN_DRAWS, "max_draws": uncertainty.MAX_DRAWS,
    }


def _as_run(course: TimeCourse) -> dict[str, float | None]:
    """The three numbers the bands and the comparison read, for the batch worked out once with the cited values."""
    metrics = compute_metrics(course)
    return {"depletion_time_h": metrics.depletion_time_h, "final_ethanol_g_L": metrics.final_ethanol_g_L,
            "final_biomass_g_L": float(course.biomass[-1])}


def _fmt(value: float | None) -> str:
    return "not reached" if value is None else num(value)


def _signed(value: float, places: int = 1) -> str:
    text = num(value, places)
    return text if text.startswith(MINUS) or float(text.replace(MINUS, "-")) == 0 else "+" + text


def comparison_view(r: Run) -> dict[str, Any] | None:
    """Batch B against batch A on the same draws: the difference per draw, summarised."""
    c = r.comparison
    if c is None or r.parsed.scenario_b is None or r.course_b is None:
        return None
    a, b = r.parsed.conditions, r.parsed.scenario_b
    as_run_a, as_run_b = _as_run(r.timecourse), _as_run(r.course_b)
    rows = []
    for name, label, unit in SENSITIVITY_OUTPUTS:
        diff = c.difference[name]
        kept = diff[~np.isnan(diff)]
        va, vb = as_run_a[name], as_run_b[name]
        if kept.size == 0:
            rows.append({"label": label, "unit": unit, "a": _fmt(va), "b": _fmt(vb),
                         "middle": "not defined", "range": "not defined", "higher": f"0 of {len(c.used)}", "tags": ["setting", "paper"]})
            continue
        low, median, high = uncertainty.summarise(diff)
        rows.append({
            "label": label, "unit": unit, "a": _fmt(va), "b": _fmt(vb),
            "middle": _signed(median), "range": f"{_signed(low)} to {_signed(high)}",
            "higher": f"{int(np.count_nonzero(kept > 0))} of {kept.size}", "tags": ["setting", "paper"],
        })
    changed = [word for word, x, y in (("temperature", a.temperature_C, b.temperature_C), ("sugar at the start", a.initial_sugar_g_L, b.initial_sugar_g_L),
                                        ("yeast at the start", a.inoculum_g_L, b.inoculum_g_L), ("run length", a.duration_h, b.duration_h)) if x != y]
    ethanol = next(row for row in rows if str(row["label"]).startswith("Ethanol"))
    time_row = next(row for row in rows if str(row["label"]).startswith("Time"))
    if ethanol["middle"] == "not defined":
        lead = "The difference in ethanol could not be worked out."
    else:
        lead = (f"Batch B minus batch A, as predicted: the ethanol at the end differs by {ethanol['middle']} g/L in the middle, "
                f"and by {ethanol['range']} g/L in the middle 90% of the draws ({uncertainty.LOW_PERCENT}th to {uncertainty.HIGH_PERCENT}th percentile of the differences).")
    if time_row["middle"] == "not defined":
        lead += " The sugar was not used up in both batches in any draw, so the difference in the time it takes is not defined."
    else:
        lead += f" The time until the sugar is used up differs by {time_row['middle']} h in the middle, within {time_row['range']} h in the middle 90% of the draws."
    return {
        "lead": lead, "rows": rows, "a": a, "b": b, "changed": changed, "same": not changed,
        "used": len(c.used), "requested": c.n_requested, "left_out": len(c.refused),
    }


def result_view(r: Run) -> dict[str, Any]:
    points = figures.sample_points(r.timecourse)
    bands = figures.sample_bands(r.ensemble)
    return {
        "summary": summary_sentences(r),
        "outputs": output_rows(r),
        "tc": figures.time_course(points, bands),
        "uncertainty": uncertainty_view(r),
        "comparison": comparison_view(r),
        "no_growth": r.no_growth,
        "depleted": r.metrics.depletion_time_h is not None,
        "conditions": r.parsed.conditions,
        "yield_is_yours": r.parsed.yield_override is not None,
        "death_rate_is_yours": r.parsed.death_rate_override is not None,
        "sensitivity": sensitivity_view(r),
    }


# ------------------------------------------------------------- conditions optimizer

OBJECTIVE_WORDS: dict[str, dict[str, str]] = {
    "titre": {"label": "Highest ethanol at the end of the run", "short": "ethanol at the end of the run", "unit": "g/L", "places": "1"},
    "productivity": {"label": "Most ethanol made per hour", "short": "ethanol made per hour", "unit": "g/L/h", "places": "2"},
    "time_to_depletion": {"label": "Shortest time until the sugar is used up", "short": "time until the sugar is used up", "unit": "h", "places": "1"},
}
# (variable, label, unit, field prefix, example for the refusal text)
OPT_VARIABLES = (
    ("temperature_C", "Temperature", "°C", "opt_temperature", "30"),
    ("initial_sugar_g_L", "Sugar at the start", "g/L", "opt_sugar", "100"),
    ("inoculum_g_L", "Yeast at the start", "g/L", "opt_inoculum", "0.1"),
)
FLAT_TITRE_SENTENCE = (
    "In this model the ethanol at the end is the sugar a batch uses times the cited yield, and temperature and yeast only change how fast that happens, "
    "so batches that use up the same sugar finish with the same ethanol."
)
INOCULUM_COST_SENTENCE = "Nothing in this model makes yeast at the start cost anything, so more yeast never counts against a batch, and the search stops at the most it was allowed. This is not a recommendation to use that much."


@dataclass
class OptimizerRun:
    request: optimizer.SearchRequest
    optimum: optimizer.Optimum
    seed: int
    draws: int
    ensemble: uncertainty.Ensemble | None
    best_course: TimeCourse | None


def parse_optimizer(values: dict[str, str]) -> tuple[optimizer.SearchRequest, int, int]:
    """The optimizer form as a search request, or a Refusal naming the field and what to do."""
    objective = values.get("opt_objective", "").strip()
    if objective not in optimizer.OBJECTIVES:
        raise Refusal(["Choose what to optimise: the highest ethanol, the most ethanol per hour, or the shortest time until the sugar is used up."], "opt_objective")
    bounds: dict[str, optimizer.Bounds] = {}
    for var, label, unit, prefix, example in OPT_VARIABLES:
        lows = []
        for end in ("low", "high"):
            key = f"{prefix}_{end}"
            lows.append(_number(values.get(key, ""), key, f"{'lowest' if end == 'low' else 'highest'} {label.lower()} to search", unit, example))
        low, high = lows
        if high <= low:
            raise Refusal([f"The highest {label.lower()} to search must be greater than the lowest, which is {num(low, 2)} {unit}. Enter a larger number, or a smaller lowest value."], f"{prefix}_high")
        if var != "temperature_C" and low <= 0:
            raise Refusal([f"The lowest {label.lower()} to search must be greater than zero, in {unit}. With none of it nothing ferments, so enter an amount above 0 {unit}."], f"{prefix}_low")
        bounds[var] = optimizer.Bounds(low, high)
    hours = _number(values.get("opt_duration_hours", ""), "opt_duration_hours", "run length", "hours", "72")
    if hours <= 0 or hours > MAX_RUN_HOURS:
        raise Refusal([f"The run length must be greater than zero and at most {MAX_RUN_HOURS:g} h, so that one run cannot slow the tool down for everyone else. Enter a length such as 72 h."], "opt_duration_hours")
    raw_limit = values.get("opt_max_residual", "").strip()
    limit = _number(raw_limit, "opt_max_residual", "most sugar you accept left over", "grams per litre", "5") if raw_limit else None
    if limit is not None and limit < 0:
        raise Refusal(["The most sugar you accept left over must be zero or more, in g/L. Enter 0 to accept none, or a number such as 5."], "opt_max_residual")
    seed = _whole(values.get("opt_seed", ""), "opt_seed", "random seed", uncertainty.DEFAULT_SEED)
    draws = _whole(values.get("opt_draws", ""), "opt_draws", "number of draws", uncertainty.DEFAULT_DRAWS)
    try:
        uncertainty.check_request(seed, draws)
    except Refusal as refusal:
        # The shared check names the batch form's fields; this form's are prefixed.
        refusal.field = {"seed": "opt_seed", "draws": "opt_draws"}.get(refusal.field or "", refusal.field)
        raise
    request = optimizer.SearchRequest(
        objective, bounds["temperature_C"], bounds["initial_sugar_g_L"], bounds["inoculum_g_L"], hours, limit
    )
    return request, seed, draws


def run_optimizer(values: dict[str, str]) -> OptimizerRun:
    """Search for the best conditions with as-run simulations, then work out bands for the optimum only."""
    request, seed, draws = parse_optimizer(values)
    env, kinetics, env_config = _environment()
    params = params_from_config(kinetics)
    started = time.monotonic()
    ensemble = course = None
    try:
        optimum = optimizer.optimize(request, params, env, started)
        if optimum.best is not None:
            best = optimum.best.conditions
            plan = uncertainty.plan_from_config(kinetics, env_config)
            ensemble = uncertainty.run_ensemble(best, params, env, plan, seed, draws, deadline=started + optimizer.MAX_SECONDS)
            course = simulate_conditions(best, params, env)
    except TimeoutError:
        raise Refusal(
            [f"This request took longer than the {optimizer.MAX_SECONDS:g} s allowed for the search and the bands together, so it was stopped and no answer is given. "
             "Enter a shorter run length, a narrower range to search or fewer draws."],
            "opt_duration_hours",
        ) from None
    return OptimizerRun(request, optimum, seed, draws, ensemble, course)


def _objective_text(value: float, objective: optimizer.Objective) -> str:
    words = OBJECTIVE_WORDS[objective]
    return num(optimizer.shown_value(value, objective), int(words["places"]))


def optimizer_view(o: OptimizerRun) -> dict[str, Any]:
    """What the optimizer's answer band shows: a ranking, or the reason there is none."""
    answer, objective = o.optimum, o.request.objective
    words = OBJECTIVE_WORDS[objective]
    unit = words["unit"]
    limit = o.request.max_residual_sugar_g_L
    limit_text = "no limit on the sugar left over" if limit is None else f"your limit of at most {num(limit, 1)} g/L of sugar left over"
    view: dict[str, Any] = {
        "objective": words["label"], "short": words["short"], "unit": unit, "limit_text": limit_text,
        "searched": answer.searched, "feasible": answer.feasible_count, "evaluations": answer.evaluations,
        "could_not_run": answer.could_not_run, "spread": f"{100 * answer.relative_spread:.2f}",
        "flat_limit": f"{100 * optimizer.FLAT_TOLERANCE:g}", "outcome": "ranked", "hours": num(o.request.duration_h), "refine_runs": answer.evaluations - answer.searched,
        "threshold": f"{DEPLETION_THRESHOLD_G_L:g}", "is_time": objective == "time_to_depletion",
        "why_flat": FLAT_TITRE_SENTENCE if objective == "titre" else "",
        "ranking": [], "flags": [], "bands": [], "best": None,
    }
    if answer.feasible_count == 0:
        view["outcome"] = "none"
        return view
    if answer.flat:
        view["outcome"] = "flat"
        return view
    assert answer.best is not None and answer.best.value is not None
    top = answer.best.value
    for rank, e in enumerate(answer.ranking, start=1):
        assert e.value is not None
        diff = optimizer.shown_value(e.value, objective) - optimizer.shown_value(top, objective)
        view["ranking"].append({
            "rank": rank, "temperature": num(e.conditions.temperature_C), "sugar": num(e.conditions.initial_sugar_g_L),
            "inoculum": num(e.conditions.inoculum_g_L, 2), "value": _objective_text(e.value, objective),
            "difference": "the best found" if rank == 1 else _signed(diff, int(words["places"])),
            "residual": num(e.metrics.residual_sugar_g_L),
        })
    best = answer.best
    view["best"] = {"temperature": num(best.conditions.temperature_C), "sugar": num(best.conditions.initial_sugar_g_L),
                    "inoculum": num(best.conditions.inoculum_g_L, 2), "value": _objective_text(top, objective)}
    edge = {"temperature_C": ("temperature", "°C", o.request.temperature_C), "initial_sugar_g_L": ("sugar at the start", "g/L", o.request.initial_sugar_g_L),
            "inoculum_g_L": ("yeast at the start", "g/L", o.request.inoculum_g_L)}
    for var in answer.at_bound:
        name, var_unit, bounds = edge[var]
        value = getattr(best.conditions, var)
        side = "highest" if optimizer.fraction_of_range(var, bounds, value) > 0.5 else "lowest"
        text = (f"The best {name} found, {num(value, 2)} {var_unit}, is the {side} value that was searched, so a better one may lie outside the range. "
                "Widen the range to find out.")
        if var == "inoculum_g_L" and side == "highest":
            text += " " + INOCULUM_COST_SENTENCE
        view["flags"].append(text)
    assert o.ensemble is not None and o.best_course is not None
    as_run = _as_run(o.best_course)
    for name, label, out_unit in SENSITIVITY_OUTPUTS:
        low, median, high = uncertainty.summarise(o.ensemble.metrics[name])
        reached = int(np.count_nonzero(~np.isnan(o.ensemble.metrics[name])))
        missing = reached == 0
        view["bands"].append({
            "label": label, "unit": out_unit, "as_run": _fmt(as_run[name]),
            "low": "not reached" if missing else num(low), "median": "not reached" if missing else num(median), "high": "not reached" if missing else num(high),
            "reached": f"{reached} of {len(o.ensemble.used)}",
        })
    view["draws_used"] = len(o.ensemble.used)
    view["draws_requested"] = o.ensemble.n_requested
    view["seed"] = o.seed
    return view


def optimizer_form() -> dict[str, Any]:
    return {
        "objectives": [{"key": k, "label": OBJECTIVE_WORDS[k]["label"]} for k in optimizer.OBJECTIVES],
        "variables": [{"label": label, "unit": unit, "low": f"{prefix}_low", "high": f"{prefix}_high"} for _, label, unit, prefix, _ in OPT_VARIABLES],
        "grid": " by ".join(str(optimizer.GRID_POINTS[v]) for v in optimizer.SEARCH_VARS),
        "max_simulations": optimizer.MAX_SIMULATIONS,
        "max_refine": optimizer.MAX_REFINE_EVALUATIONS,
        "grid_words": f"{optimizer.GRID_POINTS['temperature_C']} temperatures by {optimizer.GRID_POINTS['initial_sugar_g_L']} amounts of sugar by {optimizer.GRID_POINTS['inoculum_g_L']} amounts of yeast",
        "grid_total": optimizer.GRID_POINTS["temperature_C"] * optimizer.GRID_POINTS["initial_sugar_g_L"] * optimizer.GRID_POINTS["inoculum_g_L"],
        "max_seconds": f"{optimizer.MAX_SECONDS:g}",
        "flat_limit": f"{100 * optimizer.FLAT_TOLERANCE:g}",
        "max_run_hours": f"{MAX_RUN_HOURS:g}",
        "default_residual": f"{DEPLETION_THRESHOLD_G_L:g}",
        "min_draws": uncertainty.MIN_DRAWS,
        "max_draws": uncertainty.MAX_DRAWS,
    }
