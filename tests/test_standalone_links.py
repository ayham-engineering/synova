"""An app run on its own links only to places that exist.

Mounted by the shell, an app's navigation reaches the other two apps. Run
alone it has no shell in front of it, so those links would 404: it shows its
own name instead, with the command that runs the whole tool, and every link
it renders resolves.
"""

from __future__ import annotations

import re
from urllib.parse import urljoin, urlparse

import pytest
from fastapi.testclient import TestClient

from legacy.engine1.app import app as engine1_app
from engine2.app import app as engine2_app
from strain_comparison.app import app as strain_app
from tests.conftest import ENGINE2_FIXTURES_DIR, ENGINE2_REFERENCE_DATA_PATHS

GRID = {
    "temperature_c_low": "25", "temperature_c_high": "35", "temperature_c_step": "5",
    "initial_sugar_g_per_100g_low": "20", "initial_sugar_g_per_100g_high": "40",
    "initial_sugar_g_per_100g_step": "10",
    "inoculum_percent_low": "10", "inoculum_percent_high": "30", "inoculum_percent_step": "10",
    "duration_hours": "72",
}


def assert_every_local_link_resolves(client: TestClient, url: str, html: str) -> int:
    checked = 0
    for href in re.findall(r'<a\b[^>]*\shref="([^"]+)"', html):
        target = urljoin(url, href)
        if urlparse(target).scheme or href.startswith("#") or href.startswith("mailto:"):
            continue  # off-origin (a DOI) or an in-page anchor
        response = client.get(target)
        assert response.status_code != 404, f"{url} links to {href}, which is a 404 standalone"
        checked += 1
    return checked


def assert_stands_alone(html: str, name: str) -> None:
    assert 'id="site-navigation"' in html
    for other in ("/engine1/", "/engine2/", "/strain-comparison/"):
        assert f'href="{other}"' not in html, f"standalone page links to {other}"
    assert name in html.split('id="site-navigation"')[1].split("</nav>")[0]
    assert "uvicorn shell.app:app" in html and "running on its own" in html


def test_engine_1_on_its_own_shows_its_name_and_no_dead_links() -> None:
    client = TestClient(engine1_app)
    pages = {"/": client.get("/").text}
    pages["/ "] = client.post("/", data=GRID).text
    pages["/  "] = client.post("/", data={**GRID, "temperature_c_low": "-5"}).text
    for url, html in pages.items():
        assert_stands_alone(html, "Engine 1")
        assert_every_local_link_resolves(client, url.strip() or "/", html)


def test_engine_2_on_its_own_shows_its_name_and_no_dead_links(monkeypatch: pytest.MonkeyPatch) -> None:
    for variable, path in ENGINE2_REFERENCE_DATA_PATHS.items():
        monkeypatch.setenv(variable, path)
    client = TestClient(engine2_app)
    pre = open(f"{ENGINE2_FIXTURES_DIR}/precomputed_ranked_genes_3x2.csv", "rb").read()
    raw = open(f"{ENGINE2_FIXTURES_DIR}/clean_standard_input_200x6.csv", "rb").read()

    upload = client.post("/uploads/precomputed", files={"file": ("x.csv", pre, "text/csv")}).json()["upload_id"]
    pages = {
        "/": client.get("/").text,
        f"/uploads/{upload}/contrasts": client.get(f"/uploads/{upload}/contrasts").text,
        f"/uploads/{upload}/contrast": client.post(f"/uploads/{upload}/contrast", json={"contrast": "TEST_vs_CTRL"}).text,
        f"/uploads/{upload}/contrast/confirm": client.post(
            f"/uploads/{upload}/contrast/confirm", json={"contrast": "TEST_vs_CTRL", "confirmed": True}
        ).text,
    }
    raw_id = client.post("/uploads/raw-counts", files={"file": ("x.csv", raw, "text/csv")}).json()["upload_id"]
    pages[f"/uploads/{raw_id}/checklist"] = client.get(f"/uploads/{raw_id}/checklist").text
    pages["/uploads/raw-counts"] = client.post(
        "/uploads/raw-counts", files={"file": ("bad.csv", b"Geneid,s1,s2\nG1,1.5,2\n", "text/csv")}
    ).text
    assert "ranked-genes" in pages[f"/uploads/{upload}/contrast/confirm"]
    checked = 0
    for url, html in pages.items():
        assert_stands_alone(html, "Engine 2")
        checked += assert_every_local_link_resolves(client, url, html)
    assert checked > 5


def test_strain_comparison_on_its_own_shows_its_name_and_no_dead_links() -> None:
    client = TestClient(strain_app)
    pages = {"/": client.get("/").text}
    query = "/?phenotype=Yp&condition=HMF_6&condition=NaCl_25"
    pages[query] = client.get(query).text
    assert 'id="comparison-result"' in pages[query]
    for url, html in pages.items():
        assert_stands_alone(html, "Strain comparison")
        assert assert_every_local_link_resolves(client, url, html) >= 0
    assert 'id="csv-link"' in pages[query]
