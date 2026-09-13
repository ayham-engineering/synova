import pytest
from fastapi.testclient import TestClient

from shell.app import app
from tests.conftest import ENGINE2_REFERENCE_DATA_PATHS


@pytest.fixture(autouse=True)
def _reference_data_fixture_paths(monkeypatch: pytest.MonkeyPatch) -> None:
    """The shell mounts Engine 2, so a request through the shell reaches
    Engine 2's reference-data loader and needs the same fixtures."""
    for variable, path in ENGINE2_REFERENCE_DATA_PATHS.items():
        monkeypatch.setenv(variable, path)


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)
