"""Where the fonts and the motion library come from: this origin, pinned."""

from __future__ import annotations

import json
import pathlib
import re

from fastapi.testclient import TestClient

ROOT = pathlib.Path(__file__).resolve().parents[2]


def test_gsap_is_loaded_only_in_presentation_mode(client: TestClient) -> None:
    """Normal pages animate with the Web Animations API; GSAP is vendored and
    loaded only when presenting (DESIGN.md sections 4 and 6)."""
    for page in ("/", "/engine1/", "/engine2/", "/strain-comparison/"):
        body = client.get(page).text
        assert "gsap" not in body.lower()
        assert re.findall(r'<script[^>]*src="([^"]+)"', body)  # the page scripts are there
        presenting = client.get(page + "?present=1").text
        assert '<script src="/static/vendor/gsap.min.js" defer></script>' in presenting
    package = json.loads((ROOT / "package.json").read_text())
    assert set(package["dependencies"]) == {
        "@fontsource-variable/chivo",
        "@fontsource-variable/source-code-pro",
        "gsap",
    }
    assert package["dependencies"]["gsap"] == "3.15.1"
    assert (ROOT / "shell/static/vendor/gsap.min.js").exists()
    for script in (ROOT / "shell/static").glob("*.js"):
        uses_gsap = "gsap" in script.read_text().lower()
        assert not uses_gsap or script.name == "present.js"
        assert ".animate(" in script.read_text() or script.name in {"engine2.js", "profile-hints.js", "terms.js", "present.js", "theme.js"}


def test_every_font_is_pinned_exactly_in_the_lockfile() -> None:
    package = json.loads((ROOT / "package.json").read_text())
    lock = json.loads((ROOT / "package-lock.json").read_text())
    for name, version in package["dependencies"].items():
        assert re.fullmatch(r"\d+\.\d+\.\d+", version), f"{name} must be an exact version"
        assert lock["packages"][f"node_modules/{name}"]["version"] == version


def test_the_two_families_are_declared_and_each_file_is_served(client: TestClient) -> None:
    sheet = client.get("/static/styles.css").text
    for family in ("Chivo", "Source Code Pro"):
        assert f'font-family: "{family}";' in sheet
    for url in re.findall(r'url\("(/static/fonts/[^"]+\.woff2)"\)', sheet):
        assert client.get(url).status_code == 200


def test_every_font_has_its_licence_beside_it() -> None:
    names = {p.name for p in (ROOT / "shell/static/fonts").iterdir()}
    for family in ("Chivo", "SourceCodePro"):
        assert f"{family}-OFL.txt" in names


def test_no_stylesheet_or_page_names_a_retired_face(client: TestClient) -> None:
    sheet = client.get("/static/styles.css").text
    assert "Inter" not in re.sub(r"Intersection", "", sheet)


def test_the_stylesheet_uses_no_pattern_or_gradient() -> None:
    """A single gold rule is the only decoration (DESIGN.md section 2)."""
    sheet = (ROOT / "shell/static/styles.css").read_text()
    assert "gradient" not in re.sub(r"/\*.*?\*/", "", sheet, flags=re.S)
    assert "brick" not in sheet.lower()


def test_the_example_files_are_the_real_test_fixtures_byte_for_byte(client: TestClient) -> None:
    """The two examples offered to visitors are real published data (Schurch et al. 2016,
    doi:10.1261/rna.053959.115), the same files the Engine 2 tests use."""
    from tests.engine2.real_fixtures import COUNTS, DE_SINGLE

    for example in (DE_SINGLE, COUNTS):
        served = client.get(f"/static/examples/{example.name}").content
        assert served == example.read_bytes()
    # Nothing else is offered: a leftover invented example would be served here.
    offered = sorted(p.name for p in (ROOT / "shell/static/examples").iterdir())
    assert offered == sorted([DE_SINGLE.name, COUNTS.name])
