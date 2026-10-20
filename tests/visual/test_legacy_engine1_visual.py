"""The retired Engine 1 page, driven in a real browser.

The shell no longer serves the retired engine, but its code and tests are kept
(legacy/). These are the visual and motion checks that belonged to its form,
ranking and time-course page. They serve the retired app through a stand-in
mount (tests/legacy/mounting.py) that behaves like the shell's. Its layout is
checked by geometry and accessibility assertions (tests/visual/geometry.py), not
by pixel references.

These tests check the retired page's presentation only. They say nothing
about the replacement engine.
"""

from __future__ import annotations

import socket
import threading
import time
from collections.abc import Iterator
from typing import Any

import pytest
import uvicorn

from tests.legacy.mounting import legacy_engine1_mounted_like_the_shell
from tests.visual import geometry

SMALL_GRID = {
    "temperature_c_low": "25",
    "temperature_c_high": "35",
    "temperature_c_step": "5",
    "initial_sugar_g_per_100g_low": "20",
    "initial_sugar_g_per_100g_high": "40",
    "initial_sugar_g_per_100g_step": "10",
    "inoculum_percent_low": "10",
    "inoculum_percent_high": "30",
    "inoculum_percent_step": "10",
}
SUBMISSIONS = {
    "legacy-engine1-ranking": SMALL_GRID,
    "legacy-engine1-refusal": {**SMALL_GRID, "temperature_c_low": "-5"},
}
RETIRED_PAGES = {"legacy-engine1": None, **SUBMISSIONS}
WIDTHS = [1280, 360]


@pytest.fixture(scope="module")
def retired_server() -> Iterator[str]:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    config = uvicorn.Config(
        legacy_engine1_mounted_like_the_shell(), host="127.0.0.1", port=port, log_level="warning"
    )
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    deadline = time.monotonic() + 10
    while not server.started:
        assert time.monotonic() < deadline, "the stand-in mount did not start"
        time.sleep(0.05)
    yield f"http://127.0.0.1:{port}"
    server.should_exit = True
    thread.join(timeout=10)


def open_retired_page(page: Any, server: str, fills: dict[str, str] | None) -> None:
    """The retired form, optionally filled and submitted. The browser's own
    min/max check would stop an out-of-range value reaching the server, and
    the server's refusal is what is under test, so it is switched off."""
    page.goto(server + "/engine1/")
    if fills:
        for name, value in fills.items():
            page.fill(f"[name={name}]", value)
        page.evaluate("document.querySelector('#grid-form').noValidate = true")
        page.click("button[type=submit]")
        page.wait_for_load_state()


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("width", WIDTHS)
@pytest.mark.parametrize("name", RETIRED_PAGES)
def test_the_retired_page_lays_out_without_overflow_clipping_or_small_targets(
    browser: Any, retired_server: str, name: str, width: int, scheme: str
) -> None:
    """The retired page in the shell's current stylesheet. Its pixel references were dropped in the ui-redesign
    (2026-10-20); the geometry and accessibility checks below take their place."""
    context = browser.new_context(viewport={"width": width, "height": 800}, reduced_motion="reduce", color_scheme=scheme)
    try:
        page = context.new_page()
        open_retired_page(page, retired_server, RETIRED_PAGES[name])
        found = geometry.overflow(page)
        assert found["page"] <= 0 and not found["out"], found
        assert not geometry.clipped(page)
        assert not geometry.small_targets(page)
        assert not geometry.low_contrast_text(page)
    finally:
        context.close()


@pytest.mark.parametrize("name", RETIRED_PAGES)
def test_the_whole_retired_notice_is_visible_without_scrolling_at_1280_by_800(
    browser: Any, retired_server: str, name: str
) -> None:
    context = browser.new_context(viewport={"width": 1280, "height": 800})
    try:
        page = context.new_page()
        open_retired_page(page, retired_server, RETIRED_PAGES[name])
        box = page.locator("#engine1-notice").bounding_box()
        assert box is not None
        assert box["y"] >= 0 and box["y"] + box["height"] <= 800, box
    finally:
        context.close()


@pytest.mark.parametrize("name", RETIRED_PAGES)
def test_the_retired_labels_and_notices_hold_aa_contrast_on_their_surface(
    browser: Any, retired_server: str, name: str
) -> None:
    context = browser.new_context(viewport={"width": 1280, "height": 800})
    try:
        page = context.new_page()
        open_retired_page(page, retired_server, RETIRED_PAGES[name])
        ratios = page.evaluate(
            """() => {
              const parse = c => { const m = c.match(/[\\d.]+/g).map(Number); return m.length === 3 ? [...m, 1] : m; };
              const lum = ([r, g, b]) => {
                const f = v => (v /= 255) <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4;
                return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b);
              };
              // The surface a text sits on: every ancestor background,
              // composited from the page down.
              const surface = el => {
                const stack = [];
                for (let n = el; n; n = n.parentElement) stack.push(parse(getComputedStyle(n).backgroundColor));
                let base = [255, 255, 255];
                for (const [r, g, b, a] of stack.reverse()) base = [r * a + base[0] * (1 - a), g * a + base[1] * (1 - a), b * a + base[2] * (1 - a)];
                return base;
              };
              const sel = '.status-label, .evidence-label, .field-error, .refusal-summary, .engine-notice p, .engine-notice dd';
              return [...document.querySelectorAll(sel)].map(el => {
                const a = lum(parse(getComputedStyle(el).color).slice(0, 3)), b = lum(surface(el));
                return (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
              });
            }"""
        )
        assert ratios and min(ratios) >= 4.5, ratios
    finally:
        context.close()


def test_the_retired_time_course_readout_only_ever_shows_a_computed_sample_point(
    browser: Any, retired_server: str
) -> None:
    context = browser.new_context(viewport={"width": 1280, "height": 900}, reduced_motion="no-preference")
    try:
        page = context.new_page()
        open_retired_page(page, retired_server, SUBMISSIONS["legacy-engine1-ranking"])
        sample_times = page.evaluate(
            "[...document.querySelectorAll('#time-course-table tbody tr td:first-child')].map(td => td.textContent.trim())"
        )
        page.locator("#time-course-figure").scroll_into_view_if_needed()
        seen = set()
        for _ in range(30):
            seen.add(page.inner_text("[data-r='time']").strip())
            page.wait_for_timeout(200)
        assert seen and seen <= set(sample_times), seen - set(sample_times)
        # When the animation has finished the readout rests on the last sample.
        page.wait_for_timeout(6000)
        assert page.inner_text("[data-r='time']").strip() == sample_times[-1]
    finally:
        context.close()


def test_the_retired_time_course_is_fully_drawn_once_its_animation_has_played(
    browser: Any, retired_server: str
) -> None:
    """Guards the draw-in: the clip that reveals the lines must end at its
    full width, or the chart is left blank."""
    context = browser.new_context(viewport={"width": 1280, "height": 900}, reduced_motion="no-preference")
    try:
        page = context.new_page()
        open_retired_page(page, retired_server, SUBMISSIONS["legacy-engine1-ranking"])
        page.locator("#time-course-figure").scroll_into_view_if_needed()
        page.wait_for_timeout(7500)
        widths = page.evaluate(
            """() => { const c = document.querySelector('[data-clip]');
                       return [parseFloat(getComputedStyle(c).width), parseFloat(c.dataset.width)]; }"""
        )
        assert widths[0] > 0 and abs(widths[0] - widths[1]) < 2, widths
        assert page.evaluate("getComputedStyle(document.querySelector('.end-label')).opacity") == "1"
    finally:
        context.close()


def test_the_retired_status_column_is_fully_reachable_at_phone_width_and_visible_on_desktop(
    browser: Any, retired_server: str
) -> None:
    """The ranking's Status header and its "Stalled" cells: on desktop they
    are in view without scrolling; at 360px they are reached by scrolling the
    table's own wrapper, never clipped, and the page itself never scrolls."""
    for width in (1280, 360):
        context = browser.new_context(viewport={"width": width, "height": 800}, reduced_motion="reduce")
        try:
            page = context.new_page()
            open_retired_page(page, retired_server, SUBMISSIONS["legacy-engine1-ranking"])
            wrapper = page.locator("#ranking-section .results-table-scroll")
            header = page.locator("#condition-ranking th[data-column-key='status']")
            stalled = page.locator("#condition-ranking td[data-column-key='status']", has_text="Stalled").first
            assert stalled.count() == 1 and header.count() == 1
            wrapper.scroll_into_view_if_needed()

            if width == 1280:
                assert wrapper.evaluate("el => el.scrollWidth <= el.clientWidth"), "the table fits its column"

            # Where the table is wider than its wrapper, a reader must be able
            # to scroll the wrapper (mouse, touch or keyboard), not just have
            # a script scroll it for them.
            reachable = wrapper.evaluate(
                """el => el.scrollWidth <= el.clientWidth ||
                    (['auto', 'scroll'].includes(getComputedStyle(el).overflowX) && el.tabIndex === 0)"""
            )
            assert reachable, f"the table wrapper cannot be scrolled by a reader at {width}px"

            for target in (header, stalled):
                target.scroll_into_view_if_needed()
                inside = page.evaluate(
                    """([wrapper, target]) => {
                        const w = document.querySelector(wrapper).getBoundingClientRect();
                        const t = target.getBoundingClientRect();
                        return t.left >= w.left - 1 && t.right <= w.right + 1 && t.right <= window.innerWidth + 1;
                    }""",
                    ["#ranking-section .results-table-scroll", target.element_handle()],
                )
                assert inside, f"a Status cell is clipped at {width}px"
            assert page.evaluate("document.documentElement.scrollWidth - window.innerWidth") <= 0
        finally:
            context.close()
