"""Visual regression and motion behaviour, in a real browser.

The shell's landing, error and each app's entry page are compared with
approved reference images at 1280 and 360 px. A failure writes the actual
and diff images beside the reference.
"""

from __future__ import annotations

import io
import pathlib
import re
from typing import Any

import pytest
from PIL import Image, ImageChops

REFERENCES = pathlib.Path(__file__).parent / "references"

PAGES = {
    "landing": "/",
    "error": "/no-such-address",
    "engine1": "/engine1/",
    "engine2": "/engine2/",
    "strain-comparison": "/strain-comparison/",
}

# A small grid keeps the sweep quick; the refusal reaches below the cited
# temperature range. Both are submitted from the real form.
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
    "engine1-ranking": SMALL_GRID,
    "engine1-refusal": {**SMALL_GRID, "temperature_c_low": "-5"},
}
ENGINE1_PAGES = {"engine1": None, **SUBMISSIONS}


def open_engine1(page: Any, live_server: str, fills: dict[str, str] | None) -> None:
    """The Engine 1 form, optionally filled and submitted. The browser's own
    min/max check would stop an out-of-range value reaching the server, and
    the server's refusal is what is under test, so it is switched off."""
    page.goto(live_server + "/engine1/")
    if fills:
        for name, value in fills.items():
            page.fill(f"[name={name}]", value)
        page.evaluate("document.querySelector('#grid-form').noValidate = true")
        page.click("button[type=submit]")
        page.wait_for_load_state()
WIDTHS = [1280, 360]

# A pixel differs when any channel moves by more than CHANNEL_TOLERANCE;
# the page fails when more than MAX_DIFFERING_FRACTION of pixels differ.
CHANNEL_TOLERANCE = 8
MAX_DIFFERING_FRACTION = 0.001


def screenshot(
    browser: Any,
    url: str,
    width: int,
    reduced_motion: str = "reduce",
    fills: dict[str, str] | None = None,
) -> bytes:
    context = browser.new_context(viewport={"width": width, "height": 800}, reduced_motion=reduced_motion)
    try:
        page = context.new_page()
        if fills is not None:
            open_engine1(page, url.removesuffix("/engine1/"), fills)
        else:
            page.goto(url)
        page.evaluate("document.fonts.ready")
        return page.screenshot(full_page=True)
    finally:
        context.close()


@pytest.mark.parametrize("width", WIDTHS)
@pytest.mark.parametrize("name", [*PAGES, *SUBMISSIONS])
def test_page_matches_its_approved_reference(
    browser: Any, live_server: str, update_references: bool, name: str, width: int
) -> None:
    if name in SUBMISSIONS:
        actual_bytes = screenshot(browser, live_server + "/engine1/", width, fills=SUBMISSIONS[name])
    else:
        actual_bytes = screenshot(browser, live_server + PAGES[name], width)
    reference = REFERENCES / f"{name}-{width}.png"

    if update_references:
        reference.write_bytes(actual_bytes)
        return

    assert reference.exists(), f"no approved reference {reference.name}; run with --update-visual-references"
    actual = Image.open(io.BytesIO(actual_bytes)).convert("RGB")
    expected = Image.open(reference).convert("RGB")
    if actual.size != expected.size:
        actual.save(reference.with_suffix(".actual.png"))
        pytest.fail(f"{reference.name}: size {actual.size} differs from reference {expected.size}")

    difference = ImageChops.difference(actual, expected)
    mask = difference.convert("L").point(lambda v: 255 if v > CHANNEL_TOLERANCE else 0)
    differing = mask.histogram()[255]
    fraction = differing / (actual.width * actual.height)
    if fraction > MAX_DIFFERING_FRACTION:
        actual.save(reference.with_suffix(".actual.png"))
        mask.save(reference.with_suffix(".diff.png"))
        pytest.fail(f"{reference.name}: {fraction:.4%} of pixels differ (allowed {MAX_DIFFERING_FRACTION:.4%})")


def test_no_element_moves_when_reduced_motion_is_requested(browser: Any, live_server: str) -> None:
    context = browser.new_context(reduced_motion="reduce")
    try:
        page = context.new_page()
        for path in PAGES.values():
            page.goto(live_server + path)
            moving = page.evaluate(
                """() => [...document.querySelectorAll('*')].filter(el => {
                    const s = getComputedStyle(el);
                    const secs = v => v.split(',').some(t => parseFloat(t) > 0);
                    return secs(s.transitionDuration) || secs(s.animationDuration);
                }).map(el => el.tagName + (el.id ? '#' + el.id : ''))"""
            )
            assert not moving, f"{path} moves under reduced motion: {moving}"
    finally:
        context.close()


def test_hovering_a_navigation_link_is_not_instantaneous_without_the_preference(
    browser: Any, live_server: str
) -> None:
    context = browser.new_context(reduced_motion="no-preference")
    try:
        page = context.new_page()
        page.goto(live_server + "/")
        duration = page.evaluate(
            "getComputedStyle(document.querySelector('#site-navigation a')).transitionDuration"
        )
        assert max(float(v.strip().rstrip("s")) for v in duration.split(",")) > 0, duration
        before = page.evaluate(
            "getComputedStyle(document.querySelector('#site-navigation a')).borderBottomColor"
        )
        page.hover("#site-navigation a")
        page.wait_for_timeout(600)
        after = page.evaluate(
            "getComputedStyle(document.querySelector('#site-navigation a')).borderBottomColor"
        )
        assert before != after, "hovering a navigation link changed nothing"
    finally:
        context.close()


def test_no_page_scrolls_horizontally_at_360_px(browser: Any, live_server: str) -> None:
    context = browser.new_context(viewport={"width": 360, "height": 800})
    try:
        page = context.new_page()
        for path in PAGES.values():
            page.goto(live_server + path)
            overflow = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
            assert overflow <= 0, f"{path} scrolls horizontally by {overflow}px at 360 px"
    finally:
        context.close()


@pytest.mark.parametrize("name", ENGINE1_PAGES)
def test_the_whole_engine1_notice_is_visible_without_scrolling_at_1280_by_800(
    browser: Any, live_server: str, name: str
) -> None:
    context = browser.new_context(viewport={"width": 1280, "height": 800})
    try:
        page = context.new_page()
        open_engine1(page, live_server, ENGINE1_PAGES[name])
        box = page.locator("#engine1-notice").bounding_box()
        assert box is not None
        assert box["y"] >= 0 and box["y"] + box["height"] <= 800, box
    finally:
        context.close()


TOUCH_TARGETS = "#site-navigation a, button, input:not([type=checkbox]):not([type=radio]), select"


def smallest_target(browser: Any, live_server: str, width: int, path: str) -> float:
    context = browser.new_context(viewport={"width": width, "height": 800})
    try:
        page = context.new_page()
        page.goto(live_server + path)
        return float(
            page.evaluate(
                """selector => Math.min(...[...document.querySelectorAll(selector)]
                    .map(el => el.getBoundingClientRect().height))""",
                TOUCH_TARGETS,
            )
        )
    finally:
        context.close()


@pytest.mark.parametrize("path", ["/engine1/", "/engine2/", "/strain-comparison/"])
def test_controls_are_at_least_44px_tall_at_every_width(
    browser: Any, live_server: str, path: str
) -> None:
    """DESIGN.md section 5: the approved design sets every control at 44px
    or more on desktop as well as on a phone."""
    for width in (360, 480, 1280):
        assert smallest_target(browser, live_server, width, path) >= 44, (path, width)


@pytest.mark.parametrize("name", ENGINE1_PAGES)
def test_labels_and_notices_hold_aa_contrast_on_their_surface(
    browser: Any, live_server: str, name: str
) -> None:
    context = browser.new_context(viewport={"width": 1280, "height": 800})
    try:
        page = context.new_page()
        open_engine1(page, live_server, ENGINE1_PAGES[name])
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


MOTION_HIDDEN = "[data-rise],[data-card],[data-reveal],[data-notice],[data-panel],[data-lane]"


@pytest.mark.parametrize("path", [*PAGES.values()])
def test_reduced_motion_shows_every_element_in_its_final_state_at_once(
    browser: Any, live_server: str, path: str
) -> None:
    context = browser.new_context(reduced_motion="reduce")
    try:
        page = context.new_page()
        page.goto(live_server + path)
        assert page.evaluate("document.documentElement.classList.contains('motion')") is False
        hidden = page.evaluate(
            """sel => [...document.querySelectorAll(sel)]
                .filter(el => getComputedStyle(el).opacity !== '1').map(el => el.tagName)""",
            MOTION_HIDDEN,
        )
        assert not hidden, hidden
    finally:
        context.close()


def test_with_motion_allowed_everything_still_ends_visible(browser: Any, live_server: str) -> None:
    context = browser.new_context(reduced_motion="no-preference")
    try:
        page = context.new_page()
        page.goto(live_server + "/")
        assert page.evaluate("document.documentElement.classList.contains('motion')") is True
        page.wait_for_timeout(4500)
        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        page.wait_for_timeout(2500)
        hidden = page.evaluate(
            """sel => [...document.querySelectorAll(sel)]
                .filter(el => getComputedStyle(el).opacity !== '1').map(el => el.tagName)""",
            MOTION_HIDDEN,
        )
        assert not hidden, hidden
    finally:
        context.close()


def test_the_time_course_readout_only_ever_shows_a_computed_sample_point(
    browser: Any, live_server: str
) -> None:
    context = browser.new_context(viewport={"width": 1280, "height": 900}, reduced_motion="no-preference")
    try:
        page = context.new_page()
        open_engine1(page, live_server, SUBMISSIONS["engine1-ranking"])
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


def test_the_time_course_is_fully_drawn_once_its_animation_has_played(
    browser: Any, live_server: str
) -> None:
    """Guards the draw-in: the clip that reveals the lines must end at its
    full width, or the chart is left blank."""
    context = browser.new_context(viewport={"width": 1280, "height": 900}, reduced_motion="no-preference")
    try:
        page = context.new_page()
        open_engine1(page, live_server, SUBMISSIONS["engine1-ranking"])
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


def test_the_status_column_is_fully_reachable_at_phone_width_and_visible_on_desktop(
    browser: Any, live_server: str
) -> None:
    """The ranking's Status header and its "Stalled" cells: on desktop they
    are in view without scrolling; at 360px they are reached by scrolling the
    table's own wrapper, never clipped, and the page itself never scrolls."""
    for width in (1280, 360):
        context = browser.new_context(viewport={"width": width, "height": 800}, reduced_motion="reduce")
        try:
            page = context.new_page()
            open_engine1(page, live_server, SUBMISSIONS["engine1-ranking"])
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
