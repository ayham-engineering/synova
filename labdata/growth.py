"""Growth curves: a documented CSV template, the growth ratio computed the way Trivellin et al. computed theirs, and the protocol check.

Written for this repository by iGEM Team Al-Nahrain-IRAQ 2026 (licensed under Apache-2.0). This module imports no engine and no other
app. The maximum specific growth rate (µmax) is `labdata.umax.fit_umax`, a smoothing spline on the log-transformed signal with the
no-growth rule of Trivellin, Rugbjerg and Olsson (2023): see ADR-0010.

What a lab supplies: a strain and a reference strain grown together on one plate, the plate's protocol, and the signal of each well
over time. With no blank, µmax is computed Trivellin's way (nothing subtracted). With a blank, it is computed twice, without and with
the blank's mean subtracted at each time, both are returned and labelled, and the value placed beside the Trivellin table is the
no-subtraction one. The growth ratio is the lab strain's mean µmax over the reference strain's, each over the wells that grew.
A ratio between two strains grown together under one protocol is internally consistent even when that protocol differs from
Trivellin's, which is why it is reported; the raw µmax values of such a plate are not comparable with Trivellin's.
"""

from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass

import numpy as np

from labdata.umax import CurveRefused, fit_umax

# Trivellin, Rugbjerg and Olsson (2023), Life Sci Alliance 7(1):e202302215, Materials and Methods and their analysis script (MIT):
# Delft medium, 96-well microtiter plates, 30 °C, an Enzyscreen Growth Profiler 960, the green value as the signal, no blank
# subtraction, and a smoothing spline with parameter 0.7 on the log signal. Compared with a lab's own record, field by field.
TRIVELLIN_PROTOCOL = {
    "medium": "delft",
    "plate_format": "96",
    "temperature_c": "30",
    "instrument": "growth profiler",
    "signal_type": "green value",
    "blank_correction": "none",
    "growth_rate_method": "spline",
}
PROTOCOL_LABELS = {
    "medium": "medium", "plate_format": "plate format", "temperature_c": "temperature", "instrument": "instrument",
    "signal_type": "signal type", "blank_correction": "blank correction", "growth_rate_method": "growth-rate method",
}
TRIVELLIN_PROTOCOL_WORDS = {
    "medium": "chemically defined Delft medium",
    "plate_format": "96-well microtiter plates",
    "temperature_c": "30 °C",
    "instrument": "an Enzyscreen Growth Profiler 960",
    "signal_type": "the green value",
    "blank_correction": "no blank subtraction",
    "growth_rate_method": "a smoothing spline on the logarithm of the signal",
}
REFERENCE_NAMES = {"cenpk1137d"}  # CEN.PK113-7D in any punctuation or case, and nothing else

META_FIELDS = (
    ("strain", "The strain you are measuring", "text"),
    ("reference_strain", "The strain grown on the same plate beside it, to divide by (CEN.PK113-7D if you want the ratio to reach Engine 1)", "text"),
    ("medium", "The growth medium (for example Delft medium with 20 g/L glucose)", "text"),
    ("plate_format", "The number of wells on the plate (for example 96)", "number"),
    ("temperature_c", "The temperature setting", "°C"),
    ("instrument", "The instrument that read the plate (for example Growth Profiler 960)", "text"),
    ("signal_type", "What the instrument reports (for example green value, or optical density at 600 nm)", "text"),
    ("blank_correction", "Whether you already subtracted an empty-medium reading from the readings in this file: none, or subtracted", "text"),
    ("growth_rate_method", "How you work out growth rates yourself, for the record (for example smoothing spline, or the slope of log optical density); this page always uses the Trivellin et al. method", "text"),
)
MAX_POINTS = 1000
MAX_WELLS = 96


class GrowthTemplateError(Exception):
    """An uploaded file that does not follow the template. The message is a full sentence saying what to fix."""


@dataclass(frozen=True)
class GrowthRun:
    meta: dict[str, str]
    times_h: tuple[float, ...]
    lab: dict[str, tuple[float, ...]]
    reference: dict[str, tuple[float, ...]]
    blank: dict[str, tuple[float, ...]]


@dataclass(frozen=True)
class WellFit:
    well: str
    mu_max: float | None  # 1/h; 0.0 for a well flagged no growth; None where the curve could not be fitted
    no_growth: bool
    refused: str  # why the curve could not be fitted, or ""
    r_squared: float | None


@dataclass(frozen=True)
class GroupResult:
    wells: tuple[WellFit, ...]

    @property
    def n(self) -> int:
        return len(self.wells)

    @property
    def k_no_growth(self) -> int:
        return sum(1 for w in self.wells if w.no_growth)

    @property
    def grew(self) -> tuple[WellFit, ...]:
        return tuple(w for w in self.wells if not w.no_growth and w.mu_max is not None)

    @property
    def mean_mu_max(self) -> float | None:
        grew = self.grew
        return float(np.mean([w.mu_max for w in grew if w.mu_max is not None])) if grew else None


@dataclass(frozen=True)
class RatioOutcome:
    """µmax of the lab strain and the reference, and their ratio, for one way of handling the blank."""

    label: str
    lab: GroupResult
    reference: GroupResult
    ratio: float | None
    reason: str  # why there is no ratio, or ""


def template_text() -> str:
    lines = ["# Growth curve template. Replace each value after the colon; lines starting with # are read, not skipped."]
    for key, meaning, unit in META_FIELDS:
        lines.append(f"# {key}:   ({meaning}; {unit}; required)")
    lines.append("time_h,lab_1,lab_2,lab_3,reference_1,reference_2,reference_3,blank_1")
    lines.append("# Columns: time_h is hours since the start. lab_N and reference_N are the signal of each well of the strain and the reference; add as many as you have. blank_N (optional) is an empty-medium well. Delete this line and the example column names you do not use.")
    return "\n".join(lines) + "\n"


def _number(text: str, where: str) -> float:
    try:
        value = float(text)
    except ValueError:
        value = float("nan")
    if not np.isfinite(value):
        raise GrowthTemplateError(f"{where} must be a number, but it reads \"{text}\". Replace it with a number such as 0.5.")
    return value


def parse(text: str) -> GrowthRun:
    meta: dict[str, str] = {}
    table_lines: list[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith("#"):
            body = stripped[1:].strip()
            if ":" in body and not body.lower().startswith("columns"):
                key, value = body.split(":", 1)
                value = value.strip()
                meta[key.strip()] = "" if value.startswith("(") else value
            continue
        table_lines.append(line)
    for key, meaning, _ in META_FIELDS:
        if not meta.get(key):
            raise GrowthTemplateError(f"The line \"# {key}:\" is missing or empty. Add it in words or numbers ({meaning.lower()}), because whether your protocol matches Trivellin et al.'s depends on it.")
    if not table_lines:
        raise GrowthTemplateError("The file has no table of measurements. Add a header line starting time_h,lab_1,... and one line per time.")
    reader = csv.reader(io.StringIO("\n".join(table_lines)))
    header = [h.strip() for h in next(reader)]
    if "time_h" not in header:
        raise GrowthTemplateError("The table needs a column called time_h, the time of each reading in hours. Add it to the header line.")
    groups: dict[str, list[str]] = {"lab": [], "reference": [], "blank": []}
    for name in header:
        if name == "time_h":
            continue
        match = re.fullmatch(r"(lab|reference|blank)_\d+", name)
        if not match:
            raise GrowthTemplateError(f"The column \"{name}\" is not in the template. Name each well column lab_1, lab_2 and so on, reference_1 and so on, or blank_1; or remove it.")
        groups[match.group(1)].append(name)
    if groups["blank"] and _norm(meta["blank_correction"]) not in ("none", "no", "nosubtraction", "noblank"):
        raise GrowthTemplateError("You supplied blank wells but wrote that a blank was already subtracted from the readings. Subtracting it again would remove it twice: put the readings before subtraction in the file and write none for blank_correction, or remove the blank columns.")
    if len(groups["lab"]) < 1 or len(groups["reference"]) < 1:
        raise GrowthTemplateError("The table needs at least one lab_N column and one reference_N column, because a growth ratio is the strain's rate divided by the reference's.")
    if len(header) - 1 > MAX_WELLS:
        raise GrowthTemplateError(f"The table has {len(header) - 1} well columns, and at most {MAX_WELLS} are accepted. Remove wells you do not need.")
    times: list[float] = []
    values: dict[str, list[float]] = {name: [] for g in groups.values() for name in g}
    for row_number, row in enumerate(reader, start=2):
        if not any(c.strip() for c in row):
            continue
        if len(row) != len(header):
            raise GrowthTemplateError(f"Table row {row_number} has {len(row)} cells but the header has {len(header)}. Make every row as long as the header.")
        cells = dict(zip(header, (c.strip() for c in row)))
        times.append(_number(cells["time_h"], f"Table row {row_number}, time_h"))
        for name in values:
            if not cells[name]:
                raise GrowthTemplateError(f"Table row {row_number} has an empty {name}. Every well needs a reading at every time; remove the column if it was not measured.")
            values[name].append(_number(cells[name], f"Table row {row_number}, {name}"))
    if len(times) < 4:
        raise GrowthTemplateError("The table needs at least four readings, because a growth rate cannot be fitted to fewer.")
    if len(times) > MAX_POINTS:
        raise GrowthTemplateError(f"The table has {len(times)} readings, and at most {MAX_POINTS} are accepted. Remove readings or split the run.")
    if any(b <= a for a, b in zip(times, times[1:])):
        raise GrowthTemplateError("The times in time_h must increase from one row to the next. Sort the rows by time and remove repeated times.")
    pick = lambda names: {n: tuple(values[n]) for n in names}  # noqa: E731
    return GrowthRun(meta, tuple(times), pick(groups["lab"]), pick(groups["reference"]), pick(groups["blank"]))


def _fit_well(times: tuple[float, ...], name: str, signal: np.ndarray) -> WellFit:
    try:
        fit = fit_umax(np.array(times), signal)
    except CurveRefused as refused:
        return WellFit(name, None, False, str(refused), None)
    return WellFit(name, fit.reported_mu_max, fit.no_growth, "", fit.r_squared)


def _group(times: tuple[float, ...], wells: dict[str, tuple[float, ...]], subtract: np.ndarray | None) -> GroupResult:
    fits = []
    for name, signal in wells.items():
        y = np.array(signal)
        if subtract is not None:
            y = y - subtract
        fits.append(_fit_well(times, name, y))
    return GroupResult(tuple(fits))


def _outcome(label: str, lab: GroupResult, reference: GroupResult) -> RatioOutcome:
    if lab.mean_mu_max is None:
        return RatioOutcome(label, lab, reference, None, "None of the strain's wells grew (or could be fitted), so there is no growth rate to divide.")
    if reference.mean_mu_max is None or reference.mean_mu_max == 0:
        return RatioOutcome(label, lab, reference, None, "None of the reference wells grew (or could be fitted), so there is nothing to divide by.")
    return RatioOutcome(label, lab, reference, lab.mean_mu_max / reference.mean_mu_max, "")


def compute(run: GrowthRun) -> list[RatioOutcome]:
    """One outcome without blank subtraction (Trivellin's way) and, if a blank was supplied, a second with the blank's mean subtracted."""
    outcomes = [_outcome("No blank subtracted (computed as Trivellin et al. computed theirs)", _group(run.times_h, run.lab, None), _group(run.times_h, run.reference, None))]
    if run.blank:
        mean_blank = np.mean([np.array(v) for v in run.blank.values()], axis=0)
        outcomes.append(
            _outcome("Blank subtracted (your blank wells' mean taken off at each time)", _group(run.times_h, run.lab, mean_blank), _group(run.times_h, run.reference, mean_blank))
        )
    return outcomes


def _norm(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", text.lower())


def protocol_differences(meta: dict[str, str]) -> list[str]:
    """How the lab's recorded protocol differs from Trivellin et al.'s, in words; empty only if every recorded field matches."""
    differences = []
    for key, expected in TRIVELLIN_PROTOCOL.items():
        recorded = meta.get(key, "")
        if key == "medium":
            same = expected in _norm(recorded)
        elif key in ("plate_format", "temperature_c"):
            numbers = re.findall(r"\d+(?:\.\d+)?", recorded)
            same = bool(numbers) and float(numbers[0]) == float(expected)
        elif key == "growth_rate_method":
            same = "spline" in _norm(recorded)
        elif key == "blank_correction":
            same = _norm(recorded) in ("none", "no", "nosubtraction", "noblank")
        else:
            same = _norm(expected) in _norm(recorded)
        if not same:
            differences.append(f"{PROTOCOL_LABELS[key]}: you recorded \"{recorded}\", Trivellin et al. used {TRIVELLIN_PROTOCOL_WORDS[key]}")
    return differences


def reference_is_cenpk(meta: dict[str, str]) -> bool:
    """The ratio may feed Engine 1 only when the reference strain is CEN.PK113-7D, the strain the model is built on."""
    return _norm(meta.get("reference_strain", "")) in REFERENCE_NAMES
