"""Strain comparison run on its own serves what its pages load."""

import re

from fastapi.testclient import TestClient

from strain_comparison.app import app


def test_the_standalone_app_serves_everything_its_own_pages_load():
    client = TestClient(app)
    page = client.get("/").text
    loaded = re.findall(r'(?:href|src)="(/static/[^"?]+)(?:\?[^"]*)?"', page)
    assert "/static/styles.css" in loaded and "/static/motion.js" in loaded
    for path in loaded:
        assert client.get(path).status_code == 200, path
    sheet = client.get("/static/styles.css").text
    for font in re.findall(r'url\("(/static/fonts/[^"]+)"\)', sheet):
        assert client.get(font).status_code == 200, font
