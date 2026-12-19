"""Presentation mode (DESIGN.md section 6): five screens in a fixed order,
reached with ?present=1, each with its "n / 5" counter, Engine 1 and Engine 2
opening on their examples already run."""

from __future__ import annotations

import re

import pytest
from fastapi.testclient import TestClient

PAGES = ["/", "/engine1/", "/engine2/", "/strain-comparison/", "/lab-data/"]


def html_tag(page_html: str) -> str:
    match = re.search(r"<html[^>]*>", page_html)
    assert match is not None
    return match.group(0)


@pytest.mark.parametrize("screen, path", list(enumerate(PAGES, start=1)))
def test_every_screen_renders_in_presentation_mode_with_its_counter(client: TestClient, screen: int, path: str) -> None:
    response = client.get(path, params={"present": "1"})
    assert response.status_code == 200
    assert 'class="present"' in html_tag(response.text)
    counter = re.search(r'<p id="present-counter" data-screen="(\d)"[^>]*>([^<]*)</p>', response.text)
    assert counter is not None and counter.group(1) == str(screen)
    assert counter.group(2).replace("&nbsp;", " ") == f"{screen} / 5"
    assert 'id="present-details"' not in response.text, "no control but the keys"


@pytest.mark.parametrize("path", PAGES)
def test_normal_mode_is_not_presentation_mode(client: TestClient, path: str) -> None:
    response = client.get(path)
    assert response.status_code == 200
    assert "present" not in html_tag(response.text)
    assert 'id="present-counter"' not in response.text


def test_the_tool_links_keep_presentation_mode_on(client: TestClient) -> None:
    page = client.get("/", params={"present": "1"}).text
    for tool in ["/engine1/", "/engine2/", "/strain-comparison/", "/lab-data/"]:
        assert f'href="{tool}?present=1"' in page


def test_engine1_opens_on_the_example_run_to_72_hours(client: TestClient) -> None:
    page = client.get("/engine1/", params={"present": "1"}).text
    assert 'id="time-course-figure"' in page
    for value in ['value="30"', 'value="100"', 'value="0.1"', 'value="72"']:
        assert value in page
    assert "72" in page.split('id="time-course-figure"', 1)[1]


def test_engine2_opens_on_the_ranked_genes_of_the_example(client: TestClient) -> None:
    page = client.get("/engine2/", params={"present": "1"}).text
    assert 'id="ranked-genes"' in page
    assert 'id="example-note"' in page
    example_note = page.split('id="example-note"', 1)[0].rsplit("<", 1)[1]
    assert "hidden" not in example_note


def test_the_strain_heatmap_renders_in_presentation_mode(client: TestClient) -> None:
    page = client.get("/strain-comparison/", params={"present": "1"}).text
    assert 'id="strain-heatmap"' in page
