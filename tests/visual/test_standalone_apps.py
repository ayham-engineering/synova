"""Engine 1, the retired engine and Strain comparison driven in a real
browser with no shell in front of them: each app on its own application
object, loading its own stylesheet and scripts."""

from __future__ import annotations

import socket
import threading
import time
from collections.abc import Iterator
from typing import Any

import pytest
import uvicorn



def serve(app: Any) -> Iterator[str]:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    deadline = time.monotonic() + 10
    while not server.started:
        assert time.monotonic() < deadline
        time.sleep(0.05)
    yield f"http://127.0.0.1:{port}"
    server.should_exit = True
    thread.join(timeout=10)


@pytest.fixture(scope="module")
def engine1_alone() -> Iterator[str]:
    from engine1.app import app

    yield from serve(app)


@pytest.fixture(scope="module")
def retired_engine1_alone() -> Iterator[str]:
    from legacy.engine1.app import app

    yield from serve(app)


@pytest.fixture(scope="module")
def strain_alone() -> Iterator[str]:
    from strain_comparison.app import app

    yield from serve(app)


def test_engine_1_on_its_own_loads_its_page_styled_and_without_failed_requests(
    browser: Any, engine1_alone: str
) -> None:
    context = browser.new_context(viewport={"width": 1280, "height": 900}, reduced_motion="reduce")
    try:
        page = context.new_page()
        failed: list[str] = []
        page.on("response", lambda r: failed.append(r.url) if r.status >= 400 else None)
        page.goto(engine1_alone + "/")
        assert page.evaluate("getComputedStyle(document.body).backgroundColor") == "rgb(248, 250, 249)"
        assert page.is_visible("#engine1-validation-note") and page.locator("form#batch-form").count() == 1
        assert not failed, failed
    finally:
        context.close()


def test_the_retired_engine_on_its_own_runs_the_default_grid_to_a_ranking(
    browser: Any, retired_engine1_alone: str
) -> None:
    context = browser.new_context(viewport={"width": 1280, "height": 900}, reduced_motion="reduce")
    try:
        page = context.new_page()
        failed: list[str] = []
        page.on("response", lambda r: failed.append(r.url) if r.status >= 400 else None)
        page.goto(retired_engine1_alone + "/")
        # Styled by its own stylesheet, not the browser default.
        assert page.evaluate("getComputedStyle(document.body).backgroundColor") == "rgb(248, 250, 249)"
        page.click("button[type=submit]")
        # The default grid is the whole cited range: 9 x 5 x 9 conditions.
        page.wait_for_selector("#condition-ranking tbody tr td", timeout=240_000)
        assert page.locator("#condition-ranking tbody tr").count() == 9 * 5 * 9
        assert page.locator("#time-course-figure").count() == 1
        assert not failed, failed
    finally:
        context.close()


def test_strain_comparison_on_its_own_loads_the_heatmap(browser: Any, strain_alone: str) -> None:
    context = browser.new_context(viewport={"width": 1280, "height": 900}, reduced_motion="reduce")
    try:
        page = context.new_page()
        failed: list[str] = []
        page.on("response", lambda r: failed.append(r.url) if r.status >= 400 else None)
        page.goto(strain_alone + "/")
        assert page.evaluate("getComputedStyle(document.body).backgroundColor") == "rgb(248, 250, 249)"
        assert page.locator("#hm-panel-Yp .hc").count() == 24 * 29
        assert page.is_visible("#hm-panel-Yp")
        page.check("#hm-tab-lag", force=True)
        assert page.is_visible("#hm-panel-lag") and not page.is_visible("#hm-panel-Yp")
        assert not failed, failed
    finally:
        context.close()


def test_an_explanation_opens_on_hover_tap_and_keyboard_and_closes_on_escape(
    browser: Any, engine1_alone: str
) -> None:
    context = browser.new_context(viewport={"width": 1280, "height": 900}, reduced_motion="reduce", has_touch=True)
    try:
        page = context.new_page()
        page.goto(engine1_alone + "/")
        trigger = page.locator("#engine1-evidence-label")
        body = trigger.locator("xpath=following-sibling::*[contains(@class,'explain-body')]")

        assert not body.is_visible()
        trigger.hover()
        assert body.is_visible()
        page.mouse.move(0, 0)
        assert not body.is_visible()

        page.keyboard.press("Tab")  # nothing yet open
        trigger.focus()
        assert body.is_visible()
        page.keyboard.press("Escape")
        assert not body.is_visible()

        page.mouse.move(0, 0)
        trigger.blur()
        trigger.tap()
        assert body.is_visible()
        page.keyboard.press("Escape")
        assert not body.is_visible()
    finally:
        context.close()
