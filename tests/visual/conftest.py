"""A real browser against a live shell on a local port.

Visual tests carry the `visual` marker and skip, saying why, when
Playwright's Chromium is not installed (`playwright install chromium`);
browser binaries stay out of the repo. Reference images change only when
the run is given `--update-visual-references`.
"""

from __future__ import annotations

import socket
from pathlib import Path
import threading
import time
from collections.abc import Iterator
from typing import Any

import pytest
import uvicorn

from shell.app import app
from tests.conftest import ENGINE2_REFERENCE_DATA_PATHS


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(
        "--update-visual-references",
        action="store_true",
        default=False,
        help="Regenerate the approved reference images instead of comparing.",
    )


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    for item in items:
        if "tests/visual/" in item.nodeid.replace("\\", "/"):
            item.add_marker(pytest.mark.visual)


@pytest.fixture(scope="session")
def live_server() -> Iterator[str]:
    patch = pytest.MonkeyPatch()
    for variable, path in ENGINE2_REFERENCE_DATA_PATHS.items():
        patch.setenv(variable, path)
    # Lab data's page names the Ensembl reference it found; the committed subset keeps that line the same on every machine.
    patch.setenv("LABDATA_REFERENCE_PATH", str(Path(__file__).resolve().parents[1] / "labdata" / "fixtures" / "ensembl_r64_cds_subset.fa"))
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    deadline = time.monotonic() + 10
    while not server.started:
        assert time.monotonic() < deadline, "the live shell did not start"
        time.sleep(0.05)
    yield f"http://127.0.0.1:{port}"
    server.should_exit = True
    thread.join(timeout=10)
    patch.undo()


@pytest.fixture(scope="session")
def browser() -> Iterator[Any]:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        pytest.skip("visual tests need playwright, which is not installed")
    with sync_playwright() as playwright:
        try:
            launched = playwright.chromium.launch(channel="chromium")
        except Exception as error:
            pytest.skip(f"visual tests need Chromium (`playwright install chromium`): {str(error).splitlines()[0]}")
        yield launched
        launched.close()


@pytest.fixture
def update_references(request: pytest.FixtureRequest) -> bool:
    return bool(request.config.getoption("--update-visual-references"))
