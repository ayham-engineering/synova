"""Process profiles and their relevance hints.

Hints are our interpretation, not upstream data, so they live in their
own mapping file (relevance_hints.csv), keyed by profile x condition.
A hint flags a condition; it never hides one.
"""

from __future__ import annotations

import csv
from enum import Enum
from functools import lru_cache
from pathlib import Path

from pydantic import BaseModel, computed_field

HINTS_PATH = Path(__file__).resolve().parent / "relevance_hints.csv"
UNSOURCED = "unsourced"


class Profile(str, Enum):
    sucrose = "sucrose"
    date_flesh = "date_flesh"
    lignocellulosic = "lignocellulosic"
    none = "none"


PROFILE_LABELS = {
    Profile.sucrose: "Sucrose medium, ~300 g/L",
    Profile.date_flesh: "Date flesh (planned extension)",
    Profile.lignocellulosic: "Pretreated lignocellulosic waste (pits/fibres)",
    Profile.none: "No profile",
}

PROFILE_STATUS: dict[Profile, str | None] = {
    Profile.sucrose: "wet-lab process (Tasneem, 2026-10-06)",
    Profile.date_flesh: "planned, untested",
    Profile.lignocellulosic: "literature-based, untested by us",
    Profile.none: None,
}


class Hint(BaseModel):
    hint: str
    rationale: str
    source: str
    status: str

    @computed_field  # type: ignore[prop-decorator]
    @property
    def unsourced(self) -> bool:
        return self.status == UNSOURCED


@lru_cache(maxsize=1)
def _hints() -> dict[Profile, dict[str, Hint]]:
    from strain_comparison.data import all_conditions

    known = {c.id for c in all_conditions()}
    out: dict[Profile, dict[str, Hint]] = {p: {} for p in Profile}
    with HINTS_PATH.open(newline="") as f:
        for row in csv.DictReader(f):
            profile = Profile(row.pop("profile"))
            condition = row.pop("condition")
            if condition not in known:
                raise ValueError(f"{HINTS_PATH.name}: unknown condition {condition}")
            if condition in out[profile]:
                raise ValueError(f"{HINTS_PATH.name}: duplicate {profile.value} x {condition}")
            out[profile][condition] = Hint(**row)
    if out[Profile.none]:
        raise ValueError(f"{HINTS_PATH.name}: the 'none' profile has no hints")
    return out


def hints_for(profile: Profile) -> dict[str, Hint]:
    """Condition ID -> hint, for the conditions this profile flags."""
    return _hints()[profile]
