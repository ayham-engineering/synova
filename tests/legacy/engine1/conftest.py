import pytest
from fastapi.testclient import TestClient

from legacy.engine1.app import app

VALID_GRID_SPECIFICATION = {
    "temperature_c": {"low": 25.0, "high": 35.0, "step": 5.0},
    "initial_sugar_g_per_100g": {"low": 20.0, "high": 40.0, "step": 10.0},
    "inoculum_percent": {"low": 10.0, "high": 30.0, "step": 10.0},
    "duration_hours": 72.0,
}


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)
