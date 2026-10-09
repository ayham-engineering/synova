"""Process profiles and their relevance hints.

Hints are our interpretation, not upstream data, so they live in their
own mapping file (relevance_hints.csv), keyed by profile x condition.
A hint flags a condition; it never hides one.
"""

from __future__ import annotations

import csv
import re
from enum import Enum
from functools import lru_cache
from pathlib import Path

from pydantic import BaseModel, computed_field

HINTS_PATH = Path(__file__).resolve().parent / "relevance_hints.csv"
NOTES_PATH = Path(__file__).resolve().parent / "profile_notes.csv"


class Profile(str, Enum):
    sucrose = "sucrose"
    date_flesh = "date_flesh"
    lignocellulosic = "lignocellulosic"
    none = "none"


class ProfileInfo(BaseModel):
    label: str
    status: str | None  # None for the "none" profile


PROFILES: dict[Profile, ProfileInfo] = {
    Profile.sucrose: ProfileInfo(label="Sucrose medium", status="wet-lab process (Tasneem, 2026-10-06)"),
    Profile.date_flesh: ProfileInfo(label="Date flesh (planned extension)", status="planned, untested"),
    Profile.lignocellulosic: ProfileInfo(
        label="Pretreated lignocellulosic waste (pits/fibres)",
        status="literature-based, untested by us",
    ),
    Profile.none: ProfileInfo(label="No profile", status=None),
}


class HintStatus(str, Enum):
    interpretation = "interpretation"  # our reasoning, not sourced to a paper
    sourced = "sourced"  # the cited paper's own text or tables were read in this session and support the hint
    unsourced = "unsourced"  # not verified by us; the source column may still hold Trivellin's Table S1 reference


class Hint(BaseModel):
    hint: str
    rationale: str
    source: str
    status: HintStatus

    @computed_field  # type: ignore[prop-decorator]
    @property
    def unsourced(self) -> bool:
        return self.status is HintStatus.unsourced

    @computed_field  # type: ignore[prop-decorator]
    @property
    def unsourced_label(self) -> str | None:
        """What to show beside an unsourced hint; None for any other status."""
        if not self.unsourced:
            return None
        cited = _TABLE_S1_REFERENCE.search(self.source) if "Table S1" in self.source else None
        if cited is None:
            return "unsourced"
        return f"unsourced; Trivellin cites {cited.group(1)}, not verified by us"


# The reference string Table S1 gives is the last parenthesised group of the source.
_TABLE_S1_REFERENCE = re.compile(r"\(([^()]*\d{4}[^()]*)\)\s*$")


class ProfileNote(BaseModel):
    note: str
    source: str


@lru_cache(maxsize=1)
def _hints() -> dict[Profile, dict[str, Hint]]:
    out: dict[Profile, dict[str, Hint]] = {p: {} for p in Profile}
    with HINTS_PATH.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            profile = Profile(row.pop("profile"))
            condition = row.pop("condition")
            if condition in out[profile]:
                raise ValueError(f"{HINTS_PATH.name}: duplicate {profile.value} x {condition}")
            out[profile][condition] = Hint.model_validate(row)
    if out[Profile.none]:
        raise ValueError(f"{HINTS_PATH.name}: the 'none' profile has no hints")
    return out


def hints_for(profile: Profile) -> dict[str, Hint]:
    """Condition ID -> hint, for the conditions this profile flags."""
    return _hints()[profile]


@lru_cache(maxsize=1)
def _notes() -> dict[Profile, list[ProfileNote]]:
    out: dict[Profile, list[ProfileNote]] = {p: [] for p in Profile}
    with NOTES_PATH.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            out[Profile(row.pop("profile"))].append(ProfileNote.model_validate(row))
    if out[Profile.none]:
        raise ValueError(f"{NOTES_PATH.name}: the 'none' profile has no notes")
    return out


def notes_for(profile: Profile) -> list[ProfileNote]:
    """Profile-level notes, each with its source."""
    return _notes()[profile]


HINTS_WHEN = (
    "Hints appear beside the condition checkboxes below, and only after you press "
    "Compare strains; changing the profile alone does not update them."
)
HINTS_WHEN_LIVE = "Hints appear beside the condition checkboxes below as soon as you pick a profile."

HINT_STATUS_LABELS = {
    HintStatus.sourced: "sourced",
    HintStatus.interpretation: "our interpretation",
}


def hint_label(hint: Hint) -> str:
    """The evidence label shown on every hint: what kind of claim it is."""
    if hint.unsourced:
        assert hint.unsourced_label is not None
        return hint.unsourced_label
    return HINT_STATUS_LABELS[hint.status]


def hint_summary(profile: Profile, *, live: bool = False) -> str:
    """Words for the selector: how many hints this profile has, of what kind, and when they show.

    `live` is the wording once the page's script updates hints as the profile changes;
    without it, hints show only after the form is submitted."""
    when = HINTS_WHEN_LIVE if live else HINTS_WHEN
    if profile is Profile.none:
        tail = "Choose a profile to see hints." if live else "Choose a profile, then press Compare strains."
        return f"No profile chosen, so no hints. {tail}"
    hints = hints_for(profile).values()
    if not any(h.status is HintStatus.sourced for h in hints):
        counts = _count_by_status(hints)
        lead = "No sourced hints for this profile yet"
        if counts:
            lead += f"; {len(hints)} hints in all ({counts})"
        return f"{lead}. {when}"
    return f"{len(hints)} hints ({_count_by_status(hints)}). {when}"


def _count_by_status(hints) -> str:
    labels = {
        HintStatus.sourced: "sourced",
        HintStatus.interpretation: "our interpretation, not sourced to a paper",
        HintStatus.unsourced: "unsourced",
    }
    n = {s: sum(h.status is s for h in hints) for s in HintStatus}
    return ", ".join(f"{n[s]} {labels[s]}" for s in HintStatus if n[s])
