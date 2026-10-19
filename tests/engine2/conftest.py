import pytest
from fastapi.testclient import TestClient

from engine2.app import app
from tests.engine2.real_fixtures import REFERENCE_DATA_PATHS


@pytest.fixture(autouse=True)
def _reference_data_fixture_paths(monkeypatch: pytest.MonkeyPatch) -> None:
    for variable, path in REFERENCE_DATA_PATHS.items():
        monkeypatch.setenv(variable, path)


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)
