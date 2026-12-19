"""Engine 2 run on its own still serves what its pages load.

The pages reference /static for the stylesheet, the page scripts and the
example files. Mounted in the shell those come from the shell; run alone
the engine serves them itself, so the example button and the whole upload
flow work without the shell.
"""

import re

from fastapi.testclient import TestClient

from engine2.app import app
from tests.engine2.real_fixtures import COUNTS, DE_SINGLE, SINGLE_CONTRAST

# The two example files are real published data (Schurch et al. 2016, doi:10.1261/rna.053959.115),
# the same files the rest of the Engine 2 suite uses; see fixtures/PROVENANCE.json.
EXAMPLES = (DE_SINGLE, COUNTS)


def test_the_standalone_engine_serves_everything_its_own_pages_load():
    client = TestClient(app)
    page = client.get("/").text
    loaded = re.findall(r'(?:href|src)="(/static/[^"?]+)(?:\?[^"]*)?"', page)
    assert "/static/styles.css" in loaded and "/static/engine2.js" in loaded
    for path in loaded:
        assert client.get(path).status_code == 200, path
    assert client.get("/static/fonts/Chivo-latin.woff2").status_code == 200


def test_the_example_files_are_served_by_the_standalone_engine_byte_for_byte():
    client = TestClient(app)
    for example in EXAMPLES:
        response = client.get(f"/static/examples/{example.name}")
        assert response.status_code == 200
        assert response.content == example.read_bytes()


def test_an_example_served_standalone_is_accepted_by_the_upload_endpoint(monkeypatch):
    from tests.conftest import ENGINE2_REFERENCE_DATA_PATHS

    for variable, path in ENGINE2_REFERENCE_DATA_PATHS.items():
        monkeypatch.setenv(variable, path)
    client = TestClient(app)
    example = client.get(f"/static/examples/{DE_SINGLE.name}").content
    response = client.post("/uploads/precomputed", files={"file": ("example.csv", example, "text/csv")})
    assert response.status_code == 201
    assert response.json()["contrasts"] == [SINGLE_CONTRAST]
