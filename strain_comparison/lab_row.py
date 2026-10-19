"""A lab's own growth ratio, handed over by the Lab data app, shown beside the ranked table and never inside it.

Written for this repository by iGEM Team Al-Nahrain-IRAQ 2026 (licensed under Apache-2.0). The numbers arrive in the address (an
explicit, labelled transfer from Lab data, ADR-0011); this module imports no other app. The row is the lab's own measurement, so it
is excluded from the average rank and the robustness number and cannot change the published ranking: nothing in the comparison
reads it.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass

LAB_PARAMS = ("lab_name", "lab_ratio", "lab_reference", "lab_n", "lab_k", "lab_differs")


@dataclass(frozen=True)
class LabRow:
    name: str
    ratio: float
    reference: str
    n: int
    k: int
    differs: bool


def parse(params: Mapping[str, str]) -> LabRow | None:
    """The lab row in an address, None if the address carries none, or a ValueError saying what is wrong with it."""
    given = [p for p in LAB_PARAMS if p in params]
    if not given:
        return None
    missing = [p for p in LAB_PARAMS if p not in params]
    if missing:
        raise ValueError(f"The address carries part of a lab row but not {', '.join(missing)}. Go back to Lab data and use its link again.")
    try:
        ratio = float(params["lab_ratio"])
        n = int(params["lab_n"])
        k = int(params["lab_k"])
    except ValueError:
        raise ValueError("The lab row's ratio or well counts are not numbers. Go back to Lab data and use its link again.") from None
    if not math.isfinite(ratio) or ratio <= 0 or n < 1 or not 0 <= k <= n or params["lab_differs"] not in ("0", "1"):
        raise ValueError("The lab row's numbers are not usable: the ratio must be above zero and the counts must make sense. Go back to Lab data and use its link again.")
    name = params["lab_name"].strip()[:60]
    reference = params["lab_reference"].strip()[:60]
    if not name or not reference:
        raise ValueError("The lab row has no strain name or reference name. Go back to Lab data and use its link again.")
    return LabRow(name, ratio, reference, n, k, params["lab_differs"] == "1")
