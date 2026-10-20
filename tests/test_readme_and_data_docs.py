"""The README carries no template text, its fonts match the fonts shipped, and the data docs match what the code pins.

No data is used: the tests read tracked documents and the font folder.
"""

from __future__ import annotations

import pathlib
import re

from tests.engine2.build_fixtures import GAF_GZ_SHA256, GAF_URL, REFERENCE_FILES

ROOT = pathlib.Path(__file__).resolve().parents[1]
README = (ROOT / "README.md").read_text(encoding="utf-8")
DATA = (ROOT / "docs" / "DATA.md").read_text(encoding="utf-8")
DESIGN = (ROOT / "DESIGN.md").read_text(encoding="utf-8")
FONTS = ROOT / "shell" / "static" / "fonts"

TEMPLATE_PHRASES = (
    "If your team competes in the",
    "If your team does not have any software tool",
    "Let people know what your project can do specifically",
    "Provide context and add a link to any reference visitors",
    "State if you are open to contributions",
    "Show your appreciation to those who have contributed",
    "If you prefer different terms",
    "Perhaps there is a script that they should run",
)


def test_the_readme_has_no_template_text() -> None:
    for phrase in TEMPLATE_PHRASES:
        assert phrase not in README, phrase


def test_every_font_family_shipped_is_named_in_the_readme_and_the_design_notes_and_none_other_is() -> None:
    shipped = {
        re.sub(r"-(italic-)?latin.*|-OFL.*", "", path.name)
        for path in FONTS.iterdir()
        if path.suffix in {".woff2", ".txt"}
    }
    names = {"Fraunces": "Fraunces", "IBMPlexSans": "IBM Plex Sans", "SourceSerif4": "Source Serif 4"}
    assert shipped == set(names), shipped
    for family in names.values():
        assert family in README, family
        assert family in DESIGN, family
    assert "**Inter**" not in README, "the README once named Inter, which is not shipped"
    for family in ("Fraunces", "IBMPlexSans", "SourceSerif4"):
        assert (FONTS / f"{family}-OFL.txt").is_file(), f"{family} has no licence file"
    assert "SIL Open Font License" in README


def test_the_data_docs_list_each_engine_2_reference_file_with_the_checksum_the_build_script_pins() -> None:
    section = DATA[DATA.index("## Obtaining Engine 2's data files") : DATA.index("## Data layout")]
    for key in ("r64", "gaf", "catalogue"):
        name, sha = REFERENCE_FILES[key]
        assert name in section and sha in section, name
    assert GAF_GZ_SHA256 in section and GAF_URL in section
    assert "[TODO" not in section and "[TODO" not in README
    assert "published on 2026-10-18 as version 1" in section and "published on 2026-10-18 as version 1" in README


def test_no_zenodo_doi_is_cited_as_resolving() -> None:
    for text in (README, DATA):
        for match in re.finditer(r"10\.5281/zenodo\.\d+", text):
            window = text[max(0, match.start() - 160) : match.end() + 200]
            assert "not published" in window or "not uploaded" in window or "reserved" in window, window
