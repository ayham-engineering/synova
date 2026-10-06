import pytest
from fastapi.testclient import TestClient

from strain_comparison.app import app


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)
