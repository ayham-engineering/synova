"""The two fixed examples are stored, not recomputed (engine1/example_cache.py,
engine2/example_cache.py), heavy libraries load only on the routes that need
them, and the hosted copy says it is limited."""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from engine1 import example_cache as engine1_cache
from engine1 import view
from engine2 import annotation
from engine2 import example_cache as engine2_cache

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def bundled_reference_files(monkeypatch: pytest.MonkeyPatch) -> None:
    """The shell tests point Engine 2 at their own small reference fixtures, and a developer's machine may have the full files in Data/. The stored example is for the bundled subsets, which a fresh clone and the hosted copy read."""
    monkeypatch.setenv(annotation.R64_PATH_ENV, str(annotation.FALLBACK_R64_PATH))
    monkeypatch.setenv(annotation.GAF_PATH_ENV, str(annotation.FALLBACK_GAF_PATH))
    monkeypatch.setenv(annotation.CATALOG_PATH_ENV, str(annotation.FALLBACK_CATALOG_PATH))


def test_the_stored_engine1_example_is_what_a_fresh_run_gives() -> None:
    stored = json.loads(engine1_cache.CACHE_FILE.read_text())
    assert stored == engine1_cache.compute(), "Engine 1's example changed: run scripts/build_example_cache.py"


def test_the_stored_engine2_example_is_what_a_fresh_run_gives(bundled_reference_files: None) -> None:
    stored = json.loads(engine2_cache.CACHE_FILE.read_text())
    result, analysis = engine2_cache.compute()
    assert stored == engine2_cache.as_json(result, analysis), "Engine 2's example changed: run scripts/build_example_cache.py"
    loaded = engine2_cache.load()
    assert loaded == (result, analysis)


def test_the_example_pages_read_the_stored_results_and_compute_nothing(client: TestClient, bundled_reference_files: None, monkeypatch: pytest.MonkeyPatch) -> None:
    def refuse(*args: Any, **kwargs: Any) -> None:
        raise AssertionError("the example was recomputed")

    monkeypatch.setattr(view, "run", refuse)
    monkeypatch.setattr(engine2_cache, "compute", refuse)
    for page in ("/engine1/?present=1", "/engine2/?present=1"):
        response = client.get(page)
        assert response.status_code == 200, page
    assert "g/L" in client.get("/engine1/?present=1").text
    assert "YOR290C" in client.get("/engine2/?present=1").text


def without_counter(page: str) -> str:
    """Pop-up ids (explain-17) count the pop-ups rendered in the process, so they differ between any two requests."""
    return re.sub(r"explain-\d+", "explain-N", page)


def test_a_stored_example_renders_the_same_page_as_a_fresh_run(client: TestClient, bundled_reference_files: None, monkeypatch: pytest.MonkeyPatch) -> None:
    stored1 = client.get("/engine1/?present=1").text
    stored2 = client.get("/engine2/?present=1").text
    monkeypatch.setattr(engine1_cache, "load", lambda: None)
    monkeypatch.setattr(engine2_cache, "load", lambda: None)
    assert without_counter(client.get("/engine1/?present=1").text) == without_counter(stored1)
    assert without_counter(client.get("/engine2/?present=1").text) == without_counter(stored2)


def test_other_reference_files_get_a_fresh_computation_not_the_stored_example() -> None:
    """With the full annotation installed (or any file other than the bundled subsets) the example is annotated from it, so the stored one is not used."""
    assert annotation.r64_path().startswith(str(annotation.FALLBACK_DIR)) is False  # the shell tests' own fixtures are in force
    assert engine2_cache.load() is None


def test_the_app_starts_without_loading_the_heavy_libraries() -> None:
    """pydeseq2 (with scikit-learn, matplotlib and anndata) and scipy are imported inside the routes that use them."""
    code = (
        "import sys, shell.app\n"
        "heavy = [m for m in ('pydeseq2', 'anndata', 'scipy', 'sklearn', 'matplotlib') if m in sys.modules]\n"
        "assert not heavy, heavy\n"
    )
    done = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr


def test_the_hosted_copy_says_it_is_limited_and_a_local_copy_does_not(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("RENDER", raising=False)
    for page in ("/engine1/", "/engine2/"):
        assert "hosted-notice" not in client.get(page).text, page
    monkeypatch.setenv("RENDER", "true")
    for page in ("/engine1/", "/engine2/"):
        body = client.get(page).text
        assert "This hosted copy runs on a small shared computer" in body, page
        assert 'href="https://github.com/ayham-engineering/synova#usage"' in body, page
