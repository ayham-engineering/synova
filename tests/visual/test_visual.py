"""Visual regression, layout geometry, accessibility and motion behaviour, in a real browser.

Six pixel references remain (ui-redesign, 2026-10-20): the landing page at 1280 and 360 px, the opening of
Engine 1 (its notice on the claim band) at both widths, Engine 2 and Strain comparison at 1280 px. They hold the
look. Everything else is checked by geometry and accessibility assertions (tests/visual/geometry.py) on every page,
at 360 and 1280 px, in the light and the dark theme: no sideways overflow, no clipped text, 24 px targets,
visible focus and AA text contrast. A failure of a pixel check writes the actual and diff images beside the reference.
"""

from __future__ import annotations

from typing import Any

import pytest

from tests.visual import geometry
from tests.visual.images import check_against_reference

# The pages every geometry check runs on.
PAGES = {
    "landing": "/",
    "error": "/no-such-address",
    "engine1": "/engine1/",
    "engine2": "/engine2/",
    "strain-comparison": "/strain-comparison/",
    "lab-data": "/lab-data/",
    "lab-genes": "/engine2/lab-genes",
}

# The six pixel references: name, path, the section to capture (None for the whole page), width.
PIXEL_REFERENCES = [
    ("landing", "/", None, 1280),
    ("landing", "/", None, 360),
    ("engine1-hero", "/engine1/", ".page-title", 1280),
    ("engine1-hero", "/engine1/", ".page-title", 360),
    ("engine2", "/engine2/", None, 1280),
    ("strain-comparison", "/strain-comparison/", None, 1280),
]

WIDTHS = [1280, 360]
SCHEMES = ["light", "dark"]


def screenshot(browser: Any, url: str, width: int, selector: str | None) -> bytes:
    context = browser.new_context(viewport={"width": width, "height": 800}, reduced_motion="reduce", color_scheme="light")
    try:
        page = context.new_page()
        page.goto(url)
        page.evaluate("document.fonts.ready")
        if selector is None:
            return page.screenshot(full_page=True)
        box = page.locator(selector).first.bounding_box()
        assert box is not None, f"{selector} is not on the page"
        return page.screenshot(full_page=True, clip={"x": 0, "y": box["y"], "width": width, "height": box["height"]})
    finally:
        context.close()


@pytest.mark.parametrize("name,path,selector,width", PIXEL_REFERENCES, ids=[f"{n}-{w}" for n, _, _, w in PIXEL_REFERENCES])
def test_page_matches_its_approved_reference(
    browser: Any, live_server: str, update_references: bool, name: str, path: str, selector: str | None, width: int
) -> None:
    check_against_reference(name, width, screenshot(browser, live_server + path, width, selector), update_references)


@pytest.fixture
def themed_page(browser: Any, live_server: str, request: pytest.FixtureRequest) -> Any:
    name, width, scheme = request.param
    context = browser.new_context(viewport={"width": width, "height": 900}, reduced_motion="reduce", color_scheme=scheme)
    page = context.new_page()
    page.goto(live_server + PAGES[name])
    page.evaluate("document.fonts.ready")
    yield page
    context.close()


THEMED = [(name, width, scheme) for name in PAGES for width in WIDTHS for scheme in SCHEMES]
THEMED_IDS = [f"{n}-{w}-{s}" for n, w, s in THEMED]


@pytest.mark.parametrize("themed_page", THEMED, ids=THEMED_IDS, indirect=True)
def test_nothing_overflows_the_page_sideways(themed_page: Any) -> None:
    found = geometry.overflow(themed_page)
    assert found["page"] <= 0 and not found["out"], found


@pytest.mark.parametrize("themed_page", THEMED, ids=THEMED_IDS, indirect=True)
def test_no_text_is_clipped_by_its_own_box(themed_page: Any) -> None:
    assert not geometry.clipped(themed_page)


@pytest.mark.parametrize("themed_page", THEMED, ids=THEMED_IDS, indirect=True)
def test_every_control_is_at_least_24px_square(themed_page: Any) -> None:
    assert not geometry.small_targets(themed_page)


@pytest.mark.parametrize("themed_page", THEMED, ids=THEMED_IDS, indirect=True)
def test_every_tab_stop_shows_a_focus_outline_that_holds_3_to_1(themed_page: Any) -> None:
    assert not geometry.unfocused_stops(themed_page)


@pytest.mark.parametrize("themed_page", THEMED, ids=THEMED_IDS, indirect=True)
def test_all_text_holds_aa_contrast_on_its_background(themed_page: Any) -> None:
    assert not geometry.low_contrast_text(themed_page)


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


def test_engine1_inputs_and_predict_button_are_visible_without_scrolling_at_1440_by_900(
    browser: Any, live_server: str
) -> None:
    context = browser.new_context(viewport={"width": 1440, "height": 900})
    try:
        page = context.new_page()
        page.goto(live_server + "/engine1/")
        for selector in ("#temperature_c", "#duration_hours", "#batch-form button[type=submit]"):
            box = page.locator(selector).bounding_box()
            assert box is not None
            assert box["y"] >= 0 and box["y"] + box["height"] <= 900, (selector, box)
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
