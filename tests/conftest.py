import pytest
from fastapi.testclient import TestClient

from engine2.app import app


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)
