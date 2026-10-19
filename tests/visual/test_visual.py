"""Visual regression and motion behaviour, in a real browser.

The shell's landing, error and each app's entry page are compared with
approved reference images at 1280 and 360 px. A failure writes the actual
and diff images beside the reference.
"""

from __future__ import annotations

from typing import Any

import pytest

from tests.visual.images import check_against_reference

PAGES = {
    "landing": "/",
    "error": "/no-such-address",
    "engine2": "/engine2/",
    "strain-comparison": "/strain-comparison/",
    "lab-data": "/lab-data/",
}

# Engine 1's page is very tall, and a whole-page reference of it weighs megabytes in git for every change. It is compared
# by defined sections instead: name, CSS selector, and the most height (px) of the section to compare, or None for all.
ENGINE1_SECTIONS = [
    ("hero", ".hero-split", None),
    ("form", "section[aria-labelledby='form-heading']", None),
    ("optimizer", "#optimizer", 1500),
    ("choices", "#modelling-choices", 1500),
    ("values", "#values-used", 1500),
    ("validation", "#engine-validation", None),
    ("datewaste", "#date-waste-check", None),
    ("limits", "#cannot-tell", None),
    ("strain", "#strain-condition", None),
]

WIDTHS = [1280, 360]

def screenshot(browser: Any, url: str, width: int, reduced_motion: str = "reduce") -> bytes:
    context = browser.new_context(viewport={"width": width, "height": 800}, reduced_motion=reduced_motion)
    try:
        page = context.new_page()
        page.goto(url)
        page.evaluate("document.fonts.ready")
        return page.screenshot(full_page=True)
    finally:
        context.close()


def section_screenshot(browser: Any, url: str, width: int, selector: str, max_height: int | None) -> bytes:
    context = browser.new_context(viewport={"width": width, "height": 800}, reduced_motion="reduce")
    try:
        page = context.new_page()
        page.goto(url)
        page.evaluate("document.fonts.ready")
        box = page.locator(selector).first.bounding_box()
        assert box is not None, f"{selector} is not on the page"
        clip = {"x": 0, "y": box["y"], "width": width, "height": min(box["height"], max_height) if max_height else box["height"]}
        return page.screenshot(full_page=True, clip=clip)
    finally:
        context.close()


@pytest.mark.parametrize("width", WIDTHS)
@pytest.mark.parametrize("section,selector,max_height", ENGINE1_SECTIONS)
def test_engine1_sections_match_their_approved_references(
    browser: Any, live_server: str, update_references: bool, section: str, selector: str, max_height: int | None, width: int
) -> None:
    actual_bytes = section_screenshot(browser, live_server + "/engine1/", width, selector, max_height)
    check_against_reference(f"engine1-{section}", width, actual_bytes, update_references)


@pytest.mark.parametrize("width", WIDTHS)
@pytest.mark.parametrize("name", PAGES)
def test_page_matches_its_approved_reference(
    browser: Any, live_server: str, update_references: bool, name: str, width: int
) -> None:
    actual_bytes = screenshot(browser, live_server + PAGES[name], width)
    check_against_reference(name, width, actual_bytes, update_references)


@pytest.mark.parametrize("width", [360, 480, 1280])
def test_every_opened_parameter_detail_fits_inside_its_table_region_at_every_width(browser: Any, live_server: str, width: int) -> None:
    context = browser.new_context(viewport={"width": width, "height": 800}, reduced_motion="reduce")
    try:
        page = context.new_page()
        page.goto(live_server + "/engine1/")
        page.evaluate("document.querySelectorAll('.param-detail').forEach(d => d.open = true)")
        overflow = page.evaluate(
            """() => {
                const view = document.documentElement.clientWidth;
                const region = document.querySelector('#values-used .results-table-scroll').getBoundingClientRect();
                const wide = [...document.querySelectorAll('.param-detail-body, .param-detail-body *, .param-warning')]
                    .filter(el => el.getBoundingClientRect().right > Math.min(view, region.right) + 1)
                    .map(el => el.tagName + '.' + el.className);
                return {page: document.documentElement.scrollWidth - view, wide};
            }"""
        )
        assert overflow["page"] <= 0, overflow
        assert not overflow["wide"][:5], overflow
    finally:
        context.close()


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


def test_the_whole_engine1_notice_is_visible_without_scrolling_at_1280_by_800(
    browser: Any, live_server: str
) -> None:
    context = browser.new_context(viewport={"width": 1280, "height": 800})
    try:
        page = context.new_page()
        page.goto(live_server + "/engine1/")
        box = page.locator("#engine1-notice").bounding_box()
        assert box is not None
        assert box["y"] >= 0 and box["y"] + box["height"] <= 800, box
    finally:
        context.close()


# `button.term` is excluded: it is a defined word inside a sentence, the inline
# case WCAG 2.5.8 exempts, and a 44px line box would break the prose. Every
# other button, including the evidence labels and provenance tags, is held to 44px.
TOUCH_TARGETS = "#site-navigation a, button:not(.term), input:not([type=checkbox]):not([type=radio]), select"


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


def test_labels_and_notices_hold_aa_contrast_on_their_surface(
    browser: Any, live_server: str
) -> None:
    context = browser.new_context(viewport={"width": 1280, "height": 800})
    try:
        page = context.new_page()
        page.goto(live_server + "/engine1/")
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
