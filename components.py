"""The shared evidence vocabulary and glossary used by every page's components.

Three result labels say what kind of evidence a result is. Four provenance
tags say where one number came from. Terms are explained from the project
glossary, docs/CONTEXT.md, so a definition has one owner and the page cannot
drift from it. The templates call these through Jinja globals installed by
`install` (see templates/_components.html); this module imports nothing from
any app or from the shell, so ADR-0005 holds.
"""

from __future__ import annotations

import itertools
import re
from functools import lru_cache
from pathlib import Path
from typing import Any, TypedDict

from markupsafe import Markup

from typography import typeset_keeping_identifiers

CONTEXT = Path(__file__).resolve().parent / "docs" / "CONTEXT.md"


class Vocabulary(TypedDict):
    text: str
    css: str
    explanation: str


# What kind of evidence a result is. Gold diamond = predicted, pale-blue
# square = measured (DESIGN.md section 3). The two measured labels share a
# mark and differ in their words, because the difference is who measured.
RESULT_LABELS: dict[str, Vocabulary] = {
    "measured_published": {
        "text": "Measured, published",
        "css": "evidence-measured",
        "explanation": "Someone measured this in an experiment and published it, so it is evidence about that experiment, which may differ from yours.",
    },
    "measured_lab": {
        "text": "Measured, your lab",
        "css": "evidence-measured",
        "explanation": "This was computed from data your own lab measured and uploaded, so it is evidence about your experiment and no one else's.",
    },
    "predicted": {
        "text": "Predicted",
        "css": "evidence-predicted",
        "explanation": "A model worked this out; nobody measured it, so it is only as good as the model and its inputs.",
    },
}

# Where one input number came from.
PROVENANCE_TAGS: dict[str, Vocabulary] = {
    "paper": {
        "text": "From a paper",
        "css": "tag-paper",
        "explanation": "This number is read from a published source that is cited beside it, measured under that paper's conditions.",
    },
    "setting": {
        "text": "Your setting",
        "css": "tag-setting",
        "explanation": "You typed this number in, so it describes the situation you chose and nothing a source has checked.",
    },
    "data": {
        "text": "From your data",
        "css": "tag-data",
        "explanation": "This number was computed from a file you uploaded, so it is only as good as that file.",
    },
    "choice": {
        "text": "Modelling choice",
        "css": "tag-choice",
        "explanation": "The model needs a value here and no source gives one, so the team picked it; treat it as an assumption.",
    },
}


def result_label(kind: str) -> Vocabulary:
    return RESULT_LABELS[kind]


def provenance_tag(kind: str) -> Vocabulary:
    return PROVENANCE_TAGS[kind]


@lru_cache(maxsize=1)
def glossary() -> dict[str, str]:
    """Term -> its definition: the first paragraph of the term's entry in
    docs/CONTEXT.md, with the markdown marks removed and the `_Avoid_` line
    left out."""
    text = CONTEXT.read_text(encoding="utf-8")
    entries: dict[str, str] = {}
    for match in re.finditer(r"^\*\*([^*\n]+)\*\*\n(.+?)(?:\n\n|\Z)", text, re.M | re.S):
        body = [line for line in match.group(2).split("\n") if not line.startswith("_Avoid_")]
        definition = " ".join(body)
        definition = re.sub(r"\[\[([^\]]+)\]\]", r"\1", definition)
        definition = definition.replace("**", "")
        definition = re.sub(r"(?<![\w])_([^_]+)_(?![\w])", r"\1", definition)
        entries[match.group(1)] = re.sub(r"\s+", " ", definition).strip()
    return entries


def term_definition(term: str) -> Markup:
    """The glossary definition of `term`. An unknown term is a bug in the
    page and fails loudly, as a missing template variable does."""
    try:
        return typeset_keeping_identifiers(glossary()[term])
    except KeyError:
        raise KeyError(f"'{term}' is not defined in docs/CONTEXT.md") from None


def install(templates: Any) -> None:
    """Make the vocabulary available to a Jinja environment."""
    ids = itertools.count(1)
    templates.env.globals.update(
        result_label=result_label,
        provenance_tag_info=provenance_tag,
        term_definition=term_definition,
        # An id for one explanation, unique within the page it is rendered on.
        explain_id=lambda: f"explain-{next(ids)}",
    )
