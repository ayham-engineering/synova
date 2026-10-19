"""The shared evidence vocabulary, through an HTTP response.

A test-only app renders every result label, every provenance tag and one
defined term with the same macros and Jinja globals the real pages use, so the
three labels and four tags are checked over HTTP even though the Engine 1 page
shows only some of them. The wording lives in components.py and docs/CONTEXT.md.
"""

from __future__ import annotations

import html
import re
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from fastapi.testclient import TestClient
from jinja2 import DictLoader, StrictUndefined

import components
from components import PROVENANCE_TAGS, RESULT_LABELS, glossary

ROOT = Path(__file__).resolve().parents[2]

PAGE = """{% from "_components.html" import evidence_label, provenance_tag, term %}
<main>
{% for kind in labels %}<p class="row-label">{{ evidence_label(kind) }}</p>{% endfor %}
{% for kind in tags %}<p class="row-tag">{{ provenance_tag(kind) }}</p>{% endfor %}
<p class="row-term">{{ term("Gay-Lussac limit") }}</p>
</main>"""


@pytest.fixture(scope="module")
def page() -> str:
    templates = Jinja2Templates(directory=str(ROOT / "templates"))
    templates.env.loader = DictLoader({
        "page.html": PAGE,
        "_components.html": (ROOT / "templates" / "_components.html").read_text(encoding="utf-8"),
    })
    templates.env.undefined = StrictUndefined
    components.install(templates)
    app = FastAPI()

    @app.get("/", response_class=HTMLResponse)
    def index() -> HTMLResponse:
        return HTMLResponse(templates.get_template("page.html").render(labels=list(RESULT_LABELS), tags=list(PROVENANCE_TAGS)))

    return TestClient(app).get("/").text


def _explanation_after(page: str, visible_text: str) -> str:
    match = re.search(
        r">\s*" + re.escape(visible_text) + r"\s*</button>\s*<span role=\"tooltip\" id=\"(explain-\d+)\" class=\"explain-body\">(.*?)</span>",
        page,
        re.S,
    )
    assert match, f"no explanation follows {visible_text!r}"
    return match.group(2)


def test_the_three_result_labels_each_show_their_words_and_a_one_line_explanation(page: str) -> None:
    assert [v["text"] for v in RESULT_LABELS.values()] == ["Measured, published", "Measured, your lab", "Predicted"]
    for info in RESULT_LABELS.values():
        assert html.unescape(_explanation_after(page, info["text"])) == info["explanation"]


def test_the_four_provenance_tags_each_show_their_words_and_a_one_line_explanation(page: str) -> None:
    assert [v["text"] for v in PROVENANCE_TAGS.values()] == ["From a paper", "Your setting", "From your data", "Modelling choice"]
    for info in PROVENANCE_TAGS.values():
        body = _explanation_after(page, info["text"])
        assert body.strip() and "\n" not in body.strip()


def test_every_explanation_is_a_button_target_that_keyboard_and_screen_readers_can_reach(page: str) -> None:
    triggers = re.findall(r'<button type="button" class="explain-trigger [^"]*" aria-describedby="(explain-\d+)"', page)
    bodies = re.findall(r'role="tooltip" id="(explain-\d+)"', page)
    assert len(triggers) == 3 + 4 + 1
    assert triggers == bodies


def test_a_term_is_explained_by_its_entry_in_the_glossary(page: str) -> None:
    body = _explanation_after(page, "Gay-Lussac limit")
    assert glossary()["Gay-Lussac limit"].split(" ")[0:6] == body.split(" ")[0:6]
