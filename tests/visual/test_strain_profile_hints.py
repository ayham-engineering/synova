"""Strain comparison's profile hints in a real browser, with and without
JavaScript: with it they follow the selector at once; without it the page
still renders them, for the profile in the URL, after Compare."""

from __future__ import annotations

from typing import Any

import pytest

from strain_comparison.profiles import Profile, hints_for
from tests.visual.test_standalone_apps import serve


@pytest.fixture(scope="module")
def strain_alone():
    from strain_comparison.app import app

    yield from serve(app)


def shown_hints(page: Any) -> dict[str, str]:
    return page.evaluate(
        """() => Object.fromEntries([...document.querySelectorAll('[data-hint-for]')]
            .filter(e => !e.hidden).map(e => [e.dataset.hintFor, e.textContent]))"""
    )


def test_with_javascript_hints_follow_the_selector_without_compare(browser: Any, strain_alone: str) -> None:
    context = browser.new_context(reduced_motion="reduce")
    try:
        page = context.new_page()
        page.goto(strain_alone + "/")
        assert shown_hints(page) == {}
        assert "No profile chosen" in page.inner_text("#profile-hints")

        page.select_option("#profile", "lignocellulosic")  # no Compare
        shown = shown_hints(page)
        assert set(shown) == set(hints_for(Profile.lignocellulosic))
        assert all(t.endswith("(sourced)") for t in shown.values())
        summary = page.inner_text("#profile-hints")
        assert "16 hints (16 sourced)" in summary
        assert "Compare" not in summary  # the wording that is false once hints are live
        assert page.is_visible("#profile-notes")

        page.select_option("#profile", "none")
        assert shown_hints(page) == {}
        assert not page.is_visible("#profile-notes")
        assert not page.is_visible("#profile-status")
    finally:
        context.close()


def test_the_page_data_and_selector_hold_only_the_two_profiles(browser: Any, strain_alone: str) -> None:
    context = browser.new_context(reduced_motion="reduce")
    try:
        page = context.new_page()
        page.goto(strain_alone + "/")
        keys = page.evaluate("Object.keys(JSON.parse(document.getElementById('comparison-form').dataset.profiles))")
        assert sorted(keys) == ["lignocellulosic", "none"]
        options = page.evaluate("[...document.querySelectorAll('#profile option')].map(o => o.value)")
        assert sorted(options) == ["lignocellulosic", "none"]
        page.goto(strain_alone + "/?profile=sucrose")
        assert page.is_visible("#profile-notice")
        assert page.input_value("#profile") == "none"
    finally:
        context.close()


def test_with_javascript_page_loaded_on_a_profile_says_hints_are_live(browser: Any, strain_alone: str) -> None:
    context = browser.new_context(reduced_motion="reduce")
    try:
        page = context.new_page()
        page.goto(strain_alone + "/?profile=lignocellulosic")
        assert len(shown_hints(page)) == 16
        assert "Compare" not in page.inner_text("#profile-hints")
    finally:
        context.close()


def test_without_javascript_hints_need_compare_and_say_so(browser: Any, strain_alone: str) -> None:
    context = browser.new_context(java_script_enabled=False)
    try:
        page = context.new_page()
        page.goto(strain_alone + "/?profile=lignocellulosic")
        slots = page.locator("[data-hint-for]:not([hidden])")
        assert slots.count() == 16
        assert slots.first.inner_text().endswith("(sourced)")
        assert "only after you press Compare strains" in page.inner_text("#profile-hints")

        # Changing the selector does nothing without the script: nothing is stale or invented.
        page.select_option("#profile", "none")
        assert page.locator("[data-hint-for]:not([hidden])").count() == 16

        page.click("button[type=submit]")  # Compare: a plain GET, the server renders the new profile
        page.wait_for_load_state()
        assert page.locator("[data-hint-for]:not([hidden])").count() == 0
    finally:
        context.close()
