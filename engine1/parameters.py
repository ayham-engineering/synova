"""Kinetic parameters, the config that holds them, and the guards that refuse.

Ported from synova-v7, the team's browser prototype (packages/core/src/types.ts
and params.ts). Copyright iGEM Team Al-Nahrain-IRAQ 2026, licensed under
Apache-2.0 like the rest of this repository.

The values live in data/kinetics.json, each with its source. This module
reads them and checks that a parameter set describes a fermentation that
could happen. A parameter set that does not is refused with a reason and
is never adjusted to fit (nothing here clips, rescales or rounds).
"""

from __future__ import annotations

import json
from dataclasses import dataclass, fields
from pathlib import Path
from typing import Any

DATA = Path(__file__).resolve().parent / "data"

# Molecular weights in g/mol, and the stoichiometric limits derived from them.
MW_GLUCOSE = 180.156
MW_ETHANOL = 46.068
MW_GLYCEROL = 92.094
MW_CO2 = 44.009
# g CO2 per g ethanol, from C6H12O6 -> 2 C2H5OH + 2 CO2.
CO2_PER_ETHANOL = MW_CO2 / MW_ETHANOL
# Gay-Lussac theoretical maximum ethanol yield, g per g sugar (0.5114).
YPS_THEORETICAL_MAX = 2 * MW_ETHANOL / MW_GLUCOSE

# Within this much, a yield at the limit is not counted as over it. It only
# absorbs floating-point noise from arithmetic on the limit itself.
_EPS = 1e-9


class Refusal(ValueError):
    """The model declined to run. `reasons` are full sentences saying what
    was wrong and what to do; `field` names the input they concern, if one."""

    def __init__(self, reasons: list[str], field: str | None = None) -> None:
        super().__init__(" ".join(reasons))
        self.reasons = reasons
        self.field = field


@dataclass(frozen=True)
class KineticParams:
    """Plain numeric parameter set used by the solver. Units are in the
    config (data/kinetics.json) beside each value."""

    mu_max: float
    Ks: float
    Ki_S: float
    Pmax_x: float
    n_x: float
    m_s: float
    Pmax_p: float
    n_p: float
    Yxs: float
    Yps: float
    Ygs: float
    kd: float


PARAM_KEYS = tuple(f.name for f in fields(KineticParams))

# Each of these appears in a denominator or an exponent where zero is undefined.
POSITIVE = ("Ks", "Ki_S", "Pmax_x", "Pmax_p", "Yxs", "Yps", "n_x", "n_p")


def load_kinetics_config() -> dict[str, Any]:
    config: dict[str, Any] = json.loads((DATA / "kinetics.json").read_text(encoding="utf-8"))
    return config


def load_environment_config() -> dict[str, Any]:
    config: dict[str, Any] = json.loads((DATA / "environment.json").read_text(encoding="utf-8"))
    return config


# What each parameter record must hold (ticket 05): the conditions the value was
# measured under, where in the source it was read, and how far it was checked.
CONDITION_FIELDS = ("strain", "aeration", "culture_mode", "medium", "pH", "temperature")
# Verification levels, from the most to the least that was done, with how the page words them.
VERIFICATION_LEVELS = {
    "full_text": "Full text read",
    "abstract_only": "Abstract only",
    "not_reached": "Source not reached",
    "no_source": "No source",
}


def record_problems(key: str, spec: dict[str, Any]) -> list[str]:
    """Why a parameter record is incomplete, as sentences. Empty when it is complete."""
    problems: list[str] = []
    for field in ("value", "unit", "status", "uncertainty", "source", "location", "measured", "verification", "mismatch"):
        if field not in spec:
            problems.append(f"{key}: the record has no '{field}'.")
    if problems:
        return problems
    if not str(spec["location"]).strip():
        problems.append(f"{key}: the record does not say where in the source the value was read.")
    measured = spec["measured"]
    for field in CONDITION_FIELDS:
        if not str(measured.get(field, "")).strip():
            problems.append(f"{key}: the measurement condition '{field}' is empty. Write what the source says, or that it does not state it.")
    verification = spec["verification"]
    if verification.get("level") not in VERIFICATION_LEVELS:
        problems.append(f"{key}: the verification level {verification.get('level')!r} is not one of {', '.join(VERIFICATION_LEVELS)}.")
    for field in ("how", "checked"):
        if not str(verification.get(field, "")).strip():
            problems.append(f"{key}: the verification has no '{field}'.")
    mismatch = spec["mismatch"]
    if mismatch is not None and not str(mismatch).strip():
        problems.append(f"{key}: the mismatch note is empty. Use null when the conditions do not differ from the model's use.")
    return problems


def load_checked_kinetics_config() -> dict[str, Any]:
    """The kinetics config, refused if any parameter record is incomplete."""
    config = load_kinetics_config()
    problems = [p for key, spec in config["parameters"].items() for p in record_problems(key, spec)]
    if problems:
        raise ValueError("The parameter records are incomplete. " + " ".join(problems))
    return config


def params_from_config(config: dict[str, Any]) -> KineticParams:
    missing = [k for k in PARAM_KEYS if k not in config["parameters"]]
    if missing:
        raise KeyError(f"kinetics config is missing parameter {', '.join(missing)}")
    return KineticParams(**{k: float(config["parameters"][k]["value"]) for k in PARAM_KEYS})


def assigned_mass_fraction(p: KineticParams) -> float:
    """Grams of biomass, ethanol, glycerol and fermentative CO2 accounted for
    per gram of sugar spent on growth. Above 1 the parameters would make more
    product than the sugar can supply."""
    return p.Yxs + p.Yps + p.Ygs + p.Yps * CO2_PER_ETHANOL


def check_guards(p: KineticParams) -> list[str]:
    """Why this parameter set cannot be simulated, as full sentences. Empty
    when it can. Every problem is listed, not only the first."""
    problems: list[str] = []
    for key in POSITIVE:
        value = getattr(p, key)
        if not value > 0:
            problems.append(f"The value for {key} is {value:g}, but it must be greater than zero. Enter a positive value.")
    # mu_max is a multiplier, never a divisor, so zero is safe and meaningful:
    # the temperature model returns zero growth outside its range, which is a
    # prediction and not an error.
    if p.mu_max < 0 or p.m_s < 0 or p.kd < 0 or p.Ygs < 0:
        problems.append("The growth rate, maintenance, death rate and glycerol yield must each be zero or more. Enter a value of zero or above.")
    if p.Yps > YPS_THEORETICAL_MAX + _EPS:
        problems.append(
            f"An ethanol yield of {p.Yps:.4f} g per g of sugar is more than chemistry allows. "
            f"Each sugar molecule can make at most two ethanol molecules, a limit of {YPS_THEORETICAL_MAX:.4f} g per g "
            "(the Gay-Lussac limit). Enter a yield at or below it."
        )
    assigned = assigned_mass_fraction(p)
    if assigned > 1 + _EPS:
        problems.append(
            f"Yeast, ethanol, glycerol and the carbon dioxide made with the ethanol would add up to {assigned:.4f} g "
            "for every 1 g of sugar, which is more than the sugar supplies. Lower the ethanol yield, or check the "
            "other yields."
        )
    return problems


def validate_params(p: KineticParams) -> None:
    """Refuse a parameter set that cannot describe a fermentation."""
    problems = check_guards(p)
    if problems:
        raise Refusal(problems)
