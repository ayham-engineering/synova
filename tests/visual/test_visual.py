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


@pytest.mark.parametrize("path", ["/engine1/", "/strain-comparison/"])
def test_controls_are_at_least_44px_tall_at_phone_width_and_unchanged_on_desktop(
    browser: Any, live_server: str, path: str
) -> None:
    assert smallest_target(browser, live_server, 360, path) >= 44
    assert smallest_target(browser, live_server, 480, path) >= 44
    assert smallest_target(browser, live_server, 1280, path) < 44


@pytest.mark.parametrize("name", ENGINE1_PAGES)
def test_status_label_text_holds_aa_contrast_on_its_surface(
    browser: Any, live_server: str, name: str
) -> None:
    context = browser.new_context(viewport={"width": 1280, "height": 800})
    try:
        page = context.new_page()
        open_engine1(page, live_server, ENGINE1_PAGES[name])
        ratios = page.evaluate(
            """() => {
              const rgb = c => c.match(/[\\d.]+/g).map(Number);
              const lum = ([r, g, b]) => {
                const f = v => (v /= 255) <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4;
                return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b);
              };
              const surface = el => {
                for (let n = el; n; n = n.parentElement) {
                  const c = getComputedStyle(n).backgroundColor;
                  if (!/rgba\\(.*, 0\\)|transparent/.test(c)) return rgb(c);
                }
                return [255, 255, 255];
              };
              return [...document.querySelectorAll('.status-label')].map(el => {
                const a = lum(rgb(getComputedStyle(el).color)), b = lum(surface(el));
                return (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
              });
            }"""
        )
        assert ratios and min(ratios) >= 4.5, ratios
    finally:
        context.close()
