"""The shareable URL: a view is its query string, so there is no server state.

`view_query` writes it; `query_problem` is the check every route makes on
an incoming one, so that nothing in a URL is silently ignored.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable
from urllib.parse import urlencode

from strain_comparison.profiles import Profile
from strain_comparison.schemas import Phenotype, ProcessInput, format_number

SINGLE_PARAMS = (
    "phenotype",
    "sugar_type",
    "sugar_g_per_l",
    "process_temperature_c",
    "profile",
)
CONDITION_PARAM = "condition"
KNOWN_PARAMS = (*SINGLE_PARAMS, CONDITION_PARAM)


def view_query(
    phenotype: Phenotype,
    condition_ids: list[str],
    profile: Profile,
    process: ProcessInput,
) -> str:
    """The query string that reproduces this view; the default profile and
    inputs that were not given are left out."""
    pairs = [("phenotype", phenotype.value)]
    pairs += [(CONDITION_PARAM, c) for c in condition_ids]
    if profile is not Profile.none:
        pairs.append(("profile", profile.value))
    if process.sugar_type is not None and process.sugar_g_per_l is not None:
        pairs.append(("sugar_type", process.sugar_type.value))
        pairs.append(("sugar_g_per_l", format_number(process.sugar_g_per_l)))
    if process.process_temperature_c is not None:
        pairs.append(("process_temperature_c", format_number(process.process_temperature_c)))
    return urlencode(pairs)


def query_problem(items: Iterable[tuple[str, str]]) -> str | None:
    """Why a query string cannot be read as one view, or None. Unknown
    names, a single-valued name given twice, and a condition given twice
    would each otherwise be dropped without a word."""
    items = list(items)
    counts = Counter(name for name, _ in items)
    unknown = sorted(set(counts) - set(KNOWN_PARAMS))
    if unknown:
        return f"Unknown query parameter(s): {', '.join(unknown)}."
    repeated = [name for name in SINGLE_PARAMS if counts[name] > 1]
    if repeated:
        return f"Query parameter(s) given more than once: {', '.join(repeated)}."
    conditions = Counter(value for name, value in items if name == CONDITION_PARAM)
    twice = [c for c, n in conditions.items() if n > 1]
    if twice:
        return f"Condition(s) given more than once: {', '.join(twice)}."
    return None
