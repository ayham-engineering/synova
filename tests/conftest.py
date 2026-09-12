import os

import pytest
from fastapi.testclient import TestClient

from engine2.app import app

FIXTURES_DIR = os.path.join(os.path.dirname(__file__), "fixtures")
R64_FIXTURE_PATH = os.path.join(FIXTURES_DIR, "r64_annotation.csv")
GAF_FIXTURE_PATH = os.path.join(FIXTURES_DIR, "sgd_annotation.gaf")
CATALOG_FIXTURE_PATH = os.path.join(FIXTURES_DIR, "literature_catalog.csv")


@pytest.fixture(autouse=True)
def _reference_data_fixture_paths(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ENGINE2_R64_PATH", R64_FIXTURE_PATH)
    monkeypatch.setenv("ENGINE2_GAF_PATH", GAF_FIXTURE_PATH)
    monkeypatch.setenv("ENGINE2_CATALOG_PATH", CATALOG_FIXTURE_PATH)


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)
