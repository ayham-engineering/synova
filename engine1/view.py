"""What Engine 1's page shows, laid out from the model's results.

Pure presentation plus input parsing. The numbers shown are the model's own
outputs and the cited config values; this module formats them, words them and
attaches the provenance tags that say where each came from. Nothing here
clips or corrects an input: a value the model cannot use is refused with a
reason beside its field.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace
from typing import Any

from engine1 import figures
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
YIELD_FIELD = {"key": "ethanol_yield_g_per_g", "label": "Ethanol yield on sugar", "unit": "g/g"}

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
    "n_p": "How sharply ethanol slows production (np)",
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
    return Parsed(Conditions(temperature, sugar, yeast, hours), override)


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


def run(values: dict[str, str]) -> Run:
    """Parse, simulate and summarise. Raises Refusal, with the field the
    reasons concern, if anything cannot be run."""
    parsed = parse(values)
    env, kinetics, _ = _environment()
    params = params_from_config(kinetics)
    if parsed.yield_override is not None:
        params = replace(params, Yps=parsed.yield_override)
    try:
        timecourse = simulate_conditions(parsed.conditions, params, env)
    except Refusal as refusal:
        # The simulate seam names the condition it refused; the page names the field.
        refusal.field = FIELD_OF_CONDITION.get(refusal.field or "", refusal.field)
        if refusal.field is None and parsed.yield_override is not None:
            # With only the yield changed, a stoichiometry refusal is about it.
            refusal.field = YIELD_FIELD["key"]
        raise
    return Run(
        parsed,
        params,
        timecourse,
        compute_metrics(timecourse),
        env.cardinals,
        no_growth_at(parsed.conditions.temperature_C, env.cardinals),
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
        overridden = key == "Yps" and r is not None and r.parsed.yield_override is not None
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
                value=f"{r.parsed.yield_override:g}", tag="setting", source="You typed this value.", doi=None, note="",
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
        "entered": values,
        "depletion_threshold": f"{DEPLETION_THRESHOLD_G_L:g}",
        "cited_yield": f"{load_kinetics_config()['parameters']['Yps']['value']:g}",
        "yield_limit": f"{YPS_THEORETICAL_MAX:.3f}",
        "max_run_hours": f"{MAX_RUN_HOURS:g}",
        "cardinals": working_cardinals(load_environment_config()),
        "spreads": cardinal_spreads(load_environment_config()),
    }


def result_view(r: Run) -> dict[str, Any]:
    points = figures.sample_points(r.timecourse)
    return {
        "summary": summary_sentences(r),
        "outputs": output_rows(r),
        "tc": figures.time_course(points),
        "no_growth": r.no_growth,
        "depleted": r.metrics.depletion_time_h is not None,
        "conditions": r.parsed.conditions,
        "yield_is_yours": r.parsed.yield_override is not None,
    }
