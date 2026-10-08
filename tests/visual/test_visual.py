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
WIDTHS = [1280, 360]

# A pixel differs when any channel moves by more than CHANNEL_TOLERANCE;
# the page fails when more than MAX_DIFFERING_FRACTION of pixels differ.
CHANNEL_TOLERANCE = 8
MAX_DIFFERING_FRACTION = 0.001


def screenshot(browser: Any, url: str, width: int, reduced_motion: str = "reduce") -> bytes:
    context = browser.new_context(viewport={"width": width, "height": 800}, reduced_motion=reduced_motion)
    try:
        page = context.new_page()
        page.goto(url)
        page.evaluate("document.fonts.ready")
        return page.screenshot(full_page=True)
    finally:
        context.close()


@pytest.mark.parametrize("width", WIDTHS)
@pytest.mark.parametrize("name", PAGES)
def test_page_matches_its_approved_reference(
    browser: Any, live_server: str, update_references: bool, name: str, width: int
) -> None:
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
