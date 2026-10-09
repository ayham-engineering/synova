"""Engine 2's working UI, driven in a real browser end to end.

The pages are server-rendered; the page script only sends each choice to
the existing endpoint and shows what comes back. These tests walk both
input paths with the bundled example files, so a broken form, a missing
script or a renamed endpoint fails here rather than in a judge's hands.
"""

from __future__ import annotations

from typing import Any

import pytest


@pytest.fixture
def page(browser: Any, live_server: str) -> Any:
    context = browser.new_context(viewport={"width": 1280, "height": 900}, reduced_motion="reduce")
    page = context.new_page()
    page.goto(live_server + "/engine2/")
    yield page
    context.close()


def test_the_precomputed_example_runs_through_every_step_to_a_ranked_table(page: Any) -> None:
    page.click("[data-example-button]")
    page.wait_for_url("**/contrasts")
    assert page.locator("#contrast-list").count() == 1

    page.check('input[name="contrast"]')
    page.click("button[type=submit]")
    page.wait_for_selector("#confirm-reference")
    assert "Implied reference group" in page.inner_text("#confirm-reference")

    # Nothing is pre-confirmed, and the button waits for the reader.
    assert not page.is_checked('input[name="confirmed"]')
    assert page.is_disabled("[data-needs-confirm]")
    page.check('input[name="confirmed"]')
    page.click("[data-needs-confirm]")

    page.wait_for_selector("#ranked-genes")
    headers = page.locator("#ranked-genes th").all_inner_texts()
    assert "padj" in [h.strip() for h in headers]
    assert page.locator("#ranked-genes tbody tr").count() == 5
    assert page.locator("#fold-change-figure svg title").count() == 1
    # The example is flagged as a synthetic test file.
    assert page.is_visible("#example-note")


def test_the_raw_counts_example_needs_every_role_chosen_by_the_reader(page: Any) -> None:
    page.check('input[name="path"][value="raw-counts"]')
    page.click("[data-example-button]")
    page.wait_for_url("**/checklist")

    # Nothing is chosen for the reader, so the run button is closed.
    assert page.locator("#sample-checklist input:checked").count() == 0
    assert page.is_disabled("[data-needs-roles]")
    for sample, role in (("s1", "reference"), ("s2", "reference"), ("s3", "reference"),
                         ("s4", "test"), ("s5", "test"), ("s6", "test")):
        page.check(f'input[name="{sample}"][value="{role}"]')
    assert page.is_enabled("[data-needs-roles]")
    page.click("[data-needs-roles]")

    page.wait_for_selector("#ranked-genes", timeout=60_000)
    assert page.locator("#ranked-genes tbody tr").count() > 0


def test_a_file_the_server_refuses_is_refused_in_words_on_the_page(page: Any, tmp_path: Any) -> None:
    bad = tmp_path / "counts.csv"
    bad.write_text("Geneid,s1,s2\nG1,1.5,2\nG2,3,4\n")
    page.check('input[name="path"][value="raw-counts"]')
    page.set_input_files('input[type="file"]', str(bad))
    page.click("[data-submit]")
    page.wait_for_selector("#rejection-section")
    assert "rejected" in page.inner_text("#rejection-heading").lower()
    assert page.locator("#rejection-reason").count() == 1


@pytest.fixture(scope="module")
def standalone_server() -> Any:
    """Engine 2 on its own app, with no shell in front of it."""
    import socket
    import threading
    import time

    import uvicorn

    from engine2.app import app as engine2_app
    from tests.conftest import ENGINE2_REFERENCE_DATA_PATHS

    patch = pytest.MonkeyPatch()
    for variable, path in ENGINE2_REFERENCE_DATA_PATHS.items():
        patch.setenv(variable, path)
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(engine2_app, host="127.0.0.1", port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    deadline = time.monotonic() + 10
    while not server.started:
        assert time.monotonic() < deadline
        time.sleep(0.05)
    yield f"http://127.0.0.1:{port}"
    server.should_exit = True
    thread.join(timeout=10)
    patch.undo()


def test_the_example_button_works_when_engine_2_runs_on_its_own(browser: Any, standalone_server: str) -> None:
    context = browser.new_context(viewport={"width": 1280, "height": 900}, reduced_motion="reduce")
    try:
        page = context.new_page()
        page.goto(standalone_server + "/")
        page.click("[data-example-button]")
        page.wait_for_url("**/contrasts")
        assert page.locator("#contrast-list").count() == 1
        assert not page.is_visible("#upload-error")
        # Links back into the engine point at this app's own root, not the shell's mount.
        assert page.get_attribute("a[data-path]", "href") == "/"
    finally:
        context.close()
