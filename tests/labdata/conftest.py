"""A test client for the shell, which mounts Lab data and hands it Engine 1's simulation."""

import pytest
from fastapi.testclient import TestClient

from shell.app import app
from tests.conftest import ENGINE2_REFERENCE_DATA_PATHS


@pytest.fixture(autouse=True)
def _reference_data_fixture_paths(monkeypatch: pytest.MonkeyPatch) -> None:
    for variable, path in ENGINE2_REFERENCE_DATA_PATHS.items():
        monkeypatch.setenv(variable, path)


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)
