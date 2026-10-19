import csv
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from strain_comparison.app import app
from strain_comparison.profiles import HINTS_PATH


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


@pytest.fixture
def real_hints_with_one_defect(tmp_path: Path):
    """A copy of the project's real relevance-hints file in which exactly one field of one real row
    is changed, written to a temporary file.

    The real file (strain_comparison/relevance_hints.csv) holds only sourced hints, so a test that
    needs an unsourced one, or a hint with an invalid status, can only get it by changing a real row.
    Each test names the one change it makes, so the data is real data with one named defect and
    nothing in it is invented.
    """

    def build(condition: str, **changed_field: str) -> Path:
        assert len(changed_field) == 1, "a defect fixture changes exactly one field"
        with HINTS_PATH.open(newline="", encoding="utf-8") as handle:
            reader = csv.DictReader(handle)
            assert reader.fieldnames is not None
            header = list(reader.fieldnames)
            rows = list(reader)
        target = next(r for r in rows if r["condition"] == condition)
        ((field, value),) = changed_field.items()
        assert target[field] != value
        target[field] = value
        path = tmp_path / "hints.csv"
        with path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=header, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        return path

    return build
