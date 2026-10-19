"""Engine validation against an independent anaerobic batch time course, at the simulate seam.

Pre-registered in docs/ENGINEERING_v2.md (cycle 22, "Pre-registration, step 11"), committed before this file existed.
Source: van Aalst, Jansen, Mans and Pronk (2023), Biotechnol Biofuels Bioprod, doi:10.1186/s13068-023-02329-9,
Additional file 3 (CC BY 4.0): two independent duplicate anaerobic batch bioreactor cultures of the reference strain
IME324 (CEN.PK lineage) on 20 g/L glucose, 30 °C, pH 5. Fixture: fixtures/vanaalst2023_ime324_batch.csv, the authors'
numbers unchanged. The paper supplies no model parameter.

Pass only if all three hold: (1) ethanol made by 13.25 h within ±10% of measured; (2) time to sugar at or below 1 g/L
within ±20% of measured (1 g/L is a definition from the prototype); (3) the measured ethanol and the measured
depletion time both inside the model's 5th to 95th percentile band (seed 2026, 100 draws). The ethanol criterion tests
the cited ethanol yield against this paper; the depletion criterion tests the dynamics. The band understates the true
uncertainty. Biomass, sugar, ethanol and glycerol trajectories are reported by `compare_trajectories` and are not
criteria. No parameter, rule or tolerance is changed because of a result.
"""

from __future__ import annotations

import csv
import json
import pathlib
import pytest
from dataclasses import dataclass

import numpy as np

from engine1 import uncertainty
from engine1.parameters import load_environment_config, load_kinetics_config, params_from_config
from engine1.simulate import Conditions, Environment, compute_metrics, simulate_conditions
from engine1.environment import working_cardinals

FIXTURE = pathlib.Path(__file__).parent / "fixtures" / "vanaalst2023_ime324_batch.csv"
GLUCOSE_G_PER_MOL = 180.16
ETHANOL_G_PER_MOL = 46.07
DEPLETION_G_PER_L = 1.0
LAST_SHARED_TIME_H = 13.25
# The first attempt, with a run of exactly 13.25 h, found that the model had not used up the sugar by then and so had no
# depletion time. The run is therefore 72 h (the page's default length) and the ethanol is read from it at 13.25 h; this reading of
# the pre-registered rule was made after that first attempt and before any model value was compared with a measured one.
RUN_HOURS = 72.0
TEMPERATURE_C = 30.0
ETHANOL_TOLERANCE = 0.10
DEPLETION_TOLERANCE = 0.20
SEED = 2026
DRAWS = 100


def _rows() -> dict[str, list[dict[str, float]]]:
    reps: dict[str, list[dict[str, float]]] = {}
    with FIXTURE.open(encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            reps.setdefault(row["replicate"], []).append({k: float(v) for k, v in row.items() if k != "replicate"})
    return reps


def _depletion_time(rows: list[dict[str, float]]) -> float:
    """First time glucose is at or below 1 g/L, by straight-line interpolation between the two samples around it."""
    target_mM = DEPLETION_G_PER_L / GLUCOSE_G_PER_MOL * 1000
    for a, b in zip(rows, rows[1:]):
        if a["glucose_mM"] > target_mM >= b["glucose_mM"]:
            f = (a["glucose_mM"] - target_mM) / (a["glucose_mM"] - b["glucose_mM"])
            return a["time_h"] + f * (b["time_h"] - a["time_h"])
    raise AssertionError("glucose never reached 1 g/L")


@dataclass(frozen=True)
class Measured:
    initial_sugar_g_L: float
    initial_biomass_g_L: float
    ethanol_made_g_L: float
    depletion_time_h: float


def measured() -> Measured:
    reps = _rows()
    first = [r[0] for r in reps.values()]
    last = [next(x for x in r if x["time_h"] == LAST_SHARED_TIME_H) for r in reps.values()]
    return Measured(
        initial_sugar_g_L=float(np.mean([f["glucose_mM"] for f in first])) * GLUCOSE_G_PER_MOL / 1000,
        initial_biomass_g_L=float(np.mean([f["dry_weight_g_per_l"] for f in first])),
        ethanol_made_g_L=float(np.mean([(l["ethanol_corrected_mM"] - f["ethanol_corrected_mM"]) for f, l in zip(first, last)])) * ETHANOL_G_PER_MOL / 1000,
        depletion_time_h=float(np.mean([_depletion_time(r) for r in reps.values()])),
    )


@dataclass(frozen=True)
class Outcome:
    model_ethanol_g_L: float
    model_depletion_h: float
    ethanol_band: tuple[float, float]
    depletion_band: tuple[float, float]


def model_outcome(m: Measured) -> Outcome:
    kinetics = load_kinetics_config()
    env_config = load_environment_config()
    env = Environment(working_cardinals(env_config), float(kinetics["parameters"]["mu_max"]["reference_temperature_C"]))
    params = params_from_config(kinetics)
    conditions = Conditions(TEMPERATURE_C, m.initial_sugar_g_L, m.initial_biomass_g_L, RUN_HOURS)
    course = simulate_conditions(conditions, params, env)
    metrics = compute_metrics(course)
    assert metrics.depletion_time_h is not None, "the model did not deplete the sugar in the run"
    plan = uncertainty.plan_from_config(kinetics, env_config)
    ensemble = uncertainty.run_ensemble(conditions, params, env, plan, SEED, DRAWS)
    low, _, high = ensemble.band("ethanol")
    depletions = ensemble.metrics["depletion_time_h"]
    depletions = depletions[~np.isnan(depletions)]
    return Outcome(
        float(np.interp(LAST_SHARED_TIME_H, course.t, course.ethanol)),
        metrics.depletion_time_h,
        (float(np.interp(LAST_SHARED_TIME_H, ensemble.t, low)), float(np.interp(LAST_SHARED_TIME_H, ensemble.t, high))),
        (float(np.percentile(depletions, 5)), float(np.percentile(depletions, 95))),
    )


def compare_trajectories() -> dict[str, list[tuple[float, float, float]]]:
    """For each replicate and variable, (time, measured, model) at every sample: reported, never a criterion."""
    m = measured()
    kinetics = load_kinetics_config()
    env_config = load_environment_config()
    env = Environment(working_cardinals(env_config), float(kinetics["parameters"]["mu_max"]["reference_temperature_C"]))
    course = simulate_conditions(Conditions(TEMPERATURE_C, m.initial_sugar_g_L, m.initial_biomass_g_L, RUN_HOURS), params_from_config(kinetics), env)
    out: dict[str, list[tuple[float, float, float]]] = {}
    for name, rows in _rows().items():
        for variable, column, scale, curve in (
            ("biomass_g_L", "dry_weight_g_per_l", 1.0, course.biomass),
            ("sugar_g_L", "glucose_mM", GLUCOSE_G_PER_MOL / 1000, course.sugar),
            ("ethanol_made_g_L", "ethanol_corrected_mM", ETHANOL_G_PER_MOL / 1000, course.ethanol),
            ("glycerol_g_L", "glycerol_mM", 92.09 / 1000, course.glycerol),
        ):
            base = rows[0][column] if variable == "ethanol_made_g_L" else 0.0
            out[f"{name} {variable}"] = [
                (r["time_h"], (r[column] - base) * scale, float(np.interp(r["time_h"], course.t, curve))) for r in rows
            ]
    return out


def record() -> dict[str, object]:
    """The recorded result the Engine 1 page shows (engine1/engine_validation.json)."""
    m = measured()
    o = model_outcome(m)
    carry_over = float(np.mean([r[0]["ethanol_corrected_mM"] for r in _rows().values()])) * ETHANOL_G_PER_MOL / 1000
    ethanol_error = o.model_ethanol_g_L / m.ethanol_made_g_L - 1
    depletion_error = o.model_depletion_h / m.depletion_time_h - 1
    checks = {
        "ethanol_within_10_percent": abs(ethanol_error) <= ETHANOL_TOLERANCE,
        "depletion_within_20_percent": abs(depletion_error) <= DEPLETION_TOLERANCE,
        "measured_ethanol_in_band": o.ethanol_band[0] <= m.ethanol_made_g_L <= o.ethanol_band[1],
        "measured_depletion_in_band": o.depletion_band[0] <= m.depletion_time_h <= o.depletion_band[1],
    }
    trajectories = {
        key: [{"time_h": round(t, 3), "measured": round(a, 3), "model": round(b, 3)} for t, a, b in points]
        for key, points in compare_trajectories().items()
    }
    return {
        "source": "van Aalst et al. 2023, doi:10.1186/s13068-023-02329-9, Additional file 3 (CC BY 4.0), reference strain IME324, anaerobic batch, 20 g/L glucose, 30 °C, pH 5",
        "inputs": {"temperature_c": TEMPERATURE_C, "initial_sugar_g_per_l": round(m.initial_sugar_g_L, 3), "initial_biomass_g_per_l": round(m.initial_biomass_g_L, 4), "read_ethanol_at_h": LAST_SHARED_TIME_H, "carry_over_ethanol_g_per_l": round(carry_over, 2)},
        "measured": {"ethanol_made_g_per_l": round(m.ethanol_made_g_L, 2), "depletion_time_h": round(m.depletion_time_h, 2)},
        "model": {"ethanol_made_g_per_l": round(o.model_ethanol_g_L, 2), "depletion_time_h": round(o.model_depletion_h, 2), "ethanol_band": [round(x, 2) for x in o.ethanol_band], "depletion_band": [round(x, 2) for x in o.depletion_band]},
        "errors": {"ethanol_percent": round(100 * ethanol_error, 1), "depletion_percent": round(100 * depletion_error, 1)},
        "checks": checks,
        "passed": all(checks.values()),
        "trajectories": trajectories,
    }


RECORDED = pathlib.Path(__file__).resolve().parents[2] / "engine1" / "engine_validation.json"


def test_the_recorded_validation_result_matches_a_fresh_run() -> None:
    """The Engine 1 page reads engine1/engine_validation.json; this keeps it equal to the comparison."""
    assert json.loads(RECORDED.read_text("utf-8")) == json.loads(json.dumps(record()))


@pytest.mark.xfail(
    strict=True,
    reason=(
        "Pre-registered engine validation (cycle 22, step 11) failed: the model's ethanol and depletion time are far from "
        "the measured values. A finding, recorded in ENGINEERING_v2.md; no parameter, rule or tolerance is changed."
    ),
)
def test_engine_validation_against_the_independent_anaerobic_batch() -> None:
    m = measured()
    o = model_outcome(m)
    ethanol_error = o.model_ethanol_g_L / m.ethanol_made_g_L - 1
    depletion_error = o.model_depletion_h / m.depletion_time_h - 1
    report = (
        f"measured: ethanol made {m.ethanol_made_g_L:.2f} g/L, depletion {m.depletion_time_h:.2f} h "
        f"(start: sugar {m.initial_sugar_g_L:.2f} g/L, yeast {m.initial_biomass_g_L:.4f} g/L); "
        f"model: ethanol {o.model_ethanol_g_L:.2f} g/L ({ethanol_error:+.1%}), depletion {o.model_depletion_h:.2f} h ({depletion_error:+.1%}); "
        f"ethanol band {o.ethanol_band[0]:.2f}-{o.ethanol_band[1]:.2f}, depletion band {o.depletion_band[0]:.2f}-{o.depletion_band[1]:.2f}"
    )
    print(report)
    assert abs(ethanol_error) <= ETHANOL_TOLERANCE, report
    assert abs(depletion_error) <= DEPLETION_TOLERANCE, report
    assert o.ethanol_band[0] <= m.ethanol_made_g_L <= o.ethanol_band[1], report
    assert o.depletion_band[0] <= m.depletion_time_h <= o.depletion_band[1], report


if __name__ == "__main__":
    RECORDED.write_text(json.dumps(record(), indent=1) + "\n", encoding="utf-8")
