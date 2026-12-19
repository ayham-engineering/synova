"""The shell's HTTP surface.

Every assertion here is phrased in what a visitor can observe - rendered
content, stable element IDs, and the bytes of the stylesheets and fonts
the shell actually serves. No test names a template, a macro, a CSS class
or a rendering function (spec: "Testing Decisions"), so layer two is free
to rewrite the entire presentation without touching this file.
"""

from __future__ import annotations

import pathlib
import re

from fastapi.testclient import TestClient

import pandas as pd

from strain_comparison.data import TABLE_PATH
from strain_comparison.schemas import DOI_URL as STRAIN_COMPARISON_DOI_URL

SHELL_PAGES = ["/", "/no-such-address"]

# Every page the shell serves at this point, its own and the engines' own
# entry pages reached through the mounts. The off-origin and no-script
# rules hold for all of them, not just the shell's own.
ALL_PAGES = SHELL_PAGES + ["/engine1/", "/engine2/", "/strain-comparison/"]


def stylesheet_hrefs(page_html: str) -> list[str]:
    return re.findall(r'<link[^>]+rel="stylesheet"[^>]+href="([^"]+)"', page_html)


def with_custom_properties_resolved(sheet: str) -> str:
    """A stylesheet as the browser computes it: every var() reference
    replaced by the value it was declared with. Lets these tests assert on
    the settings a reader actually gets without caring whether a value is
    written inline or reached through a token."""
    declarations = dict(re.findall(r"(--[\w-]+)\s*:\s*([^;}]+)", sheet))
    resolved = sheet
    for _ in range(5):
        before = resolved
        resolved = re.sub(
            r"var\(\s*(--[\w-]+)\s*\)",
            lambda m: declarations.get(m.group(1), m.group(0)).strip(),
            resolved,
        )
        if resolved == before:
            break
    return resolved


def served_stylesheets(client: TestClient) -> dict[str, str]:
    """Every stylesheet the shell serves, fetched over HTTP the way a
    browser would find them: from the pages that link to them."""
    sheets: dict[str, str] = {}
    for page in SHELL_PAGES:
        for href in stylesheet_hrefs(client.get(page).text):
            response = client.get(href)
            assert response.status_code == 200, f"{href} is linked but not served"
            sheets[href] = response.text
    assert sheets, "no stylesheet is served by the shell"
    return sheets


# The landing page


def test_landing_page_names_both_engines_with_a_sentence_each(client: TestClient) -> None:
    body = client.get("/").text

    assert "Engine 1" in body
    assert "Engine 2" in body
    for engine_id in ("engine1-summary", "engine2-summary"):
        summary = re.search(rf'id="{engine_id}"[^>]*>(.*?)</p>', body, re.DOTALL)
        assert summary is not None, f"no summary sentence for {engine_id}"
        words = re.sub(r"<[^>]+>", " ", summary.group(1)).split()  # a term inside the sentence is markup inside the paragraph
        assert len(words) >= 8, f"{engine_id} summary is not a sentence"


def test_landing_page_states_measured_versus_predicted(client: TestClient) -> None:
    body = client.get("/").text.lower()

    assert "measured" in body
    assert "predicted" in body


def test_landing_page_labels_each_engine_with_the_evidence_it_reports(
    client: TestClient,
) -> None:
    """The distinction is taught before a reader reaches any result, and it
    is attached to each engine rather than stated loose in the prose."""
    body = client.get("/").text

    engine2_label = re.search(r'id="engine2-evidence-label"[^>]*>([^<]*)<', body)
    engine1_label = re.search(r'id="engine1-evidence-label"[^>]*>([^<]*)<', body)
    assert engine2_label is not None and "measured" in engine2_label.group(1).lower()
    assert engine1_label is not None and "predicted" in engine1_label.group(1).lower()


# Navigation and the mounted engines


def test_navigation_is_present_on_every_shell_page(client: TestClient) -> None:
    for page in SHELL_PAGES:
        body = client.get(page).text
        assert 'id="site-navigation"' in body, f"{page} carries no navigation"


def test_navigation_reaches_both_engines(client: TestClient) -> None:
    body = client.get("/").text
    navigation = re.search(r'id="site-navigation".*?</nav>', body, re.DOTALL)
    assert navigation is not None
    hrefs = re.findall(r'href="([^"]+)"', navigation.group(0))

    engine1_links = [href for href in hrefs if href.startswith("/engine1")]
    engine2_links = [href for href in hrefs if href.startswith("/engine2")]
    assert engine1_links, "navigation does not reach Engine 1"
    assert engine2_links, "navigation does not reach Engine 2"

    for href in engine1_links + engine2_links:
        assert client.get(href).status_code == 200, f"navigation link {href} leads nowhere"


def test_both_engines_answer_through_the_shell(client: TestClient) -> None:
    assert client.get("/engine1/health").json() == {"status": "ok"}
    assert client.get("/engine2/health").json() == {"status": "ok"}


def test_each_engine_remains_runnable_standalone() -> None:
    """ADR-0005's guarantee: mounting is composition, so each engine still
    serves its own routes on its own application object.

    This and the import check below are the two deliberate exceptions to
    driving everything through the shell's HTTP surface: what they assert
    is that the engines are *not* reachable only through the shell, which
    by definition cannot be observed from the shell's surface.
    """
    from engine1.app import app as engine1_app
    from engine2.app import app as engine2_app

    assert TestClient(engine1_app).get("/health").json() == {"status": "ok"}
    assert TestClient(engine2_app).get("/health").json() == {"status": "ok"}


def test_neither_engine_imports_the_other_or_the_shell() -> None:
    repo_root = pathlib.Path(__file__).resolve().parents[2]
    forbidden = {"engine1": ("engine2", "shell"), "engine2": ("engine1", "shell")}

    for package, banned_packages in forbidden.items():
        for source_file in (repo_root / package).rglob("*.py"):
            source = source_file.read_text()
            for banned in banned_packages:
                assert not re.search(rf"^\s*(import|from)\s+{banned}\b", source, re.MULTILINE), (
                    f"{source_file.relative_to(repo_root)} imports {banned}"
                )


def test_unknown_address_returns_a_branded_page_with_navigation(client: TestClient) -> None:
    response = client.get("/no-such-address")

    assert response.status_code == 404
    assert 'id="site-navigation"' in response.text
    assert 'id="site-brand"' in response.text
    assert "text/html" in response.headers["content-type"]


# Branding: palette, fonts, reading settings


def test_no_page_requests_a_third_party_resource(client: TestClient) -> None:
    """Self-hosted under all circumstances: no CDN, no font service, no
    analytics - the tool works with no network at all. One off-origin
    hrefs are allowed, links the visitor may follow but no page loads:
    Strain comparison's citation link to the paper's DOI, the team wiki, and (on the hosted copy only) the README's run instructions."""
    for page in ALL_PAGES:
        body = client.get(page).text.replace(f'href="{STRAIN_COMPARISON_DOI_URL}"', "")
        body = body.replace('href="https://2026.igem.wiki/al-nahrain-iraq/"', "")
        body = body.replace('href="https://github.com/ayham-engineering/synova#usage"', "")
        assert not re.search(r'(href|src)="https?://', body), f"{page} reaches off-origin"
    for href, sheet in served_stylesheets(client).items():
        assert not re.search(r"url\(\s*['\"]?https?://", sheet), f"{href} reaches off-origin"


def test_the_palette_is_declared_once_and_no_component_hard_codes_a_colour(
    client: TestClient,
) -> None:
    """A revision from the wiki team is a change to one block rather than a
    repaint, so colour values exist only in the palette declaration."""
    for href, sheet in served_stylesheets(client).items():
        palette = re.search(r":root\s*\{.*?\}", sheet, re.DOTALL)
        assert palette is not None, f"{href} declares no palette block"
        rest = sheet.replace(palette.group(0), "")
        stray = re.findall(r"#[0-9a-fA-F]{3,8}\b|\b(?:rgba?|hsla?|color-mix)\(", rest)
        assert not stray, f"{href} hard-codes colour values outside the palette: {stray}"


def test_semantic_aliases_are_layered_on_the_wiki_palette(client: TestClient) -> None:
    """Component styles read in terms of meaning, not hue: every colour a
    rule uses is a custom property, and the aliases resolve to declared ones."""
    for href, sheet in served_stylesheets(client).items():
        declared = set(re.findall(r"(--[\w-]+)\s*:", sheet))
        used = set(re.findall(r"var\(\s*(--[\w-]+)", sheet))
        missing = used - declared
        assert not missing, f"{href} uses undeclared custom properties: {sorted(missing)}"


def test_both_fonts_are_served_self_hosted_as_subsetted_woff2(client: TestClient) -> None:
    for href, sheet in served_stylesheets(client).items():
        font_urls = re.findall(r"url\(\s*['\"]?([^'\")]+\.woff2)", sheet)
        assert len(font_urls) >= 2, f"{href} serves fewer than two font files"
        for url in font_urls:
            response = client.get(url)
            assert response.status_code == 200, f"{url} is declared but not served"
            assert response.content[:4] == b"wOF2", f"{url} is not woff2"
            assert len(response.content) < 400_000, f"{url} is not subsetted"


def test_each_font_is_declared_with_a_real_fallback_stack(client: TestClient) -> None:
    for href, sheet in served_stylesheets(client).items():
        families = re.findall(
            r"font-family\s*:\s*([^;}]+)", with_custom_properties_resolved(sheet)
        )
        stacks = [family for family in families if "," in family]
        assert len(stacks) >= 2, f"{href} declares no fallback stacks"
        for stack in stacks:
            last = stack.split(",")[-1].strip().strip("'\"")
            assert last in {"sans-serif", "serif", "monospace", "system-ui"}, (
                f"{href} ends a stack with {last!r} rather than a generic family"
            )


def test_reading_settings_match_the_design_notes(client: TestClient) -> None:
    """18px body, 1.4 line-height, 65ch prose measure (DESIGN.md section 2)."""
    sheets = "".join(
        with_custom_properties_resolved(sheet) for sheet in served_stylesheets(client).values()
    )

    assert re.search(r"font-size\s*:\s*18px", sheets)
    assert re.search(r"line-height\s*:\s*1\.4\b", sheets)
    assert re.search(r"max-width\s*:\s*65ch", sheets)


def test_prose_and_lead_measures_are_applied_to_rendered_content(client: TestClient) -> None:
    body = client.get("/").text

    assert 'id="page-lead"' in body
    assert 'id="page-prose"' in body


# The layering guarantee


def without_reduced_motion_blocks(sheet: str) -> str:
    """The sheet with every `@media (prefers-reduced-motion: no-preference)`
    block removed, braces matched, so what remains is what a reader who
    asked for reduced motion receives."""
    query = re.compile(r"@media\s*\(\s*prefers-reduced-motion\s*:\s*no-preference\s*\)\s*\{")
    while match := query.search(sheet):
        depth, index = 1, match.end()
        while depth:
            depth += {"{": 1, "}": -1}.get(sheet[index], 0)
            index += 1
        sheet = sheet[: match.start()] + sheet[index:]
    return sheet


def test_motion_is_confined_to_the_reduced_motion_query(client: TestClient) -> None:
    """Layer two is open for motion only, and only for a reader who has not
    asked for reduced motion (DESIGN.md section 4). Replaces layer one's
    no-motion assertion: anything that moves outside the
    prefers-reduced-motion: no-preference query fails here."""
    motion = re.compile(
        r"\b(transition|animation|@keyframes|will-change|(?:-\w+-)?(?<!text-)transform"
        r"|translate|rotate|scale|offset-path|view-timeline|scroll-timeline)\b"
    )

    for href, sheet in served_stylesheets(client).items():
        without_comments = re.sub(r"/\*.*?\*/", "", sheet, flags=re.DOTALL)
        found = motion.findall(without_reduced_motion_blocks(without_comments))
        assert not found, f"{href} declares motion outside the reduced-motion query: {sorted(set(found))}"

    # An inline style attribute cannot carry a media query, so any motion
    # in one would reach a reader who asked for none.
    for page in ALL_PAGES:
        for inline in re.findall(r'style="([^"]*)"', client.get(page).text):
            assert not motion.search(inline), f"{page} declares motion inline: {inline}"


def test_the_shell_serves_only_its_own_scripts(client: TestClient) -> None:
    """Amended for the motion layer (DESIGN.md section 4): the page
    scripts are served from this origin's /static/. Inline scripts,
    off-origin scripts and event-handler attributes remain forbidden on
    every page."""
    for page in ALL_PAGES:
        body = client.get(page).text
        for tag in re.findall(r"<script\b[^>]*>", body, flags=re.IGNORECASE):
            assert re.search(r'\bsrc="/static/[^"]+\.js"', tag), f"{page} carries {tag}"
        assert not re.search(r"<script\b[^>]*>\s*[^<\s]", body, flags=re.IGNORECASE), f"{page} has an inline script"
        assert not re.search(r"\son[a-z]+=\"", body), f"{page} has an event-handler attribute"


def relative_luminance(hex_colour: str) -> float:
    digits = hex_colour.lstrip("#")
    channels = [int(digits[i : i + 2], 16) / 255 for i in (0, 2, 4)]
    linear = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast_ratio(foreground: str, background: str) -> float:
    lighter, darker = sorted(
        (relative_luminance(foreground), relative_luminance(background)), reverse=True
    )
    return (lighter + 0.05) / (darker + 0.05)


def palette_themes(sheet: str) -> dict[str, dict[str, str]]:
    """The palette as each reader receives it: light and dark (the two halves of
    every light-dark() pair in the :root block) and each again with the
    prefers-contrast: more overrides applied. Values are #rrggbb strings;
    translucent tints are left out, since they are never a text colour."""
    root = re.search(r":root\s*\{(.*?)\}", sheet, re.DOTALL)
    assert root is not None, "no :root palette block"
    declared = dict(re.findall(r"(--[\w-]+)\s*:\s*([^;]+);", root.group(1)))
    contrast = re.search(r"@media\s*\(prefers-contrast:\s*more\)\s*\{\s*:root\s*\{(.*?)\}", sheet, re.DOTALL)
    overrides = dict(re.findall(r"(--[\w-]+)\s*:\s*([^;]+);", contrast.group(1))) if contrast else {}

    def resolve(tokens: dict[str, str], side: int) -> dict[str, str]:
        out: dict[str, str] = {}
        for name in tokens:
            value, seen = tokens[name].strip(), 0
            while (m := re.fullmatch(r"var\(\s*(--[\w-]+)\s*\)", value)) and seen < 10:
                value, seen = tokens.get(m.group(1), value).strip(), seen + 1
            pair = re.fullmatch(r"light-dark\(\s*(#[0-9a-fA-F]{6})\s*,\s*(#[0-9a-fA-F]{6})\s*\)", value)
            if pair:
                out[name] = pair.group(side + 1)
            elif re.fullmatch(r"#[0-9a-fA-F]{6}", value):
                out[name] = value
        return out

    return {
        "light": resolve(declared, 0),
        "dark": resolve(declared, 1),
        "light, high contrast": resolve({**declared, **overrides}, 0),
        "dark, high contrast": resolve({**declared, **overrides}, 1),
    }


def test_every_text_and_surface_pairing_meets_wcag_aa(client: TestClient) -> None:
    """The wiki team chose the palette; what is checked here is our own pairing
    of its colours into roles, in both themes and in both high-contrast
    variants, which is the part this repo decides and could get wrong. Rewritten
    for the ui-redesign: the palette now holds two themes in light-dark() pairs,
    which the earlier one-theme parser could not read."""
    text_roles = ["--page-text", "--page-text-secondary", "--heading-text", "--link-text",
                  "--evidence-predicted", "--evidence-measured"]
    surface_roles = ["--page-background", "--well"]
    on_their_band = [
        ("--band-project-text", "--band-project"),
        ("--band-claim-text", "--band-claim"),
        ("--band-claim-emphasis", "--band-claim"),
        ("--flag-text", "--flag-surface"),
        ("--action-text", "--action-surface"),
        ("--action-text", "--action-surface-hover"),
        ("--action-text", "--measured-action-surface"),
        ("--ramp-ink-light", "--ramp-0"), ("--ramp-ink-light", "--ramp-1"), ("--ramp-ink-light", "--ramp-2"),
        ("--ramp-ink-dark", "--ramp-3"), ("--ramp-ink-dark", "--ramp-4"),
    ]
    for href, sheet in served_stylesheets(client).items():
        for theme, colours in palette_themes(sheet).items():
            pairs = [(t, s) for t in text_roles for s in surface_roles] + on_their_band
            for text_role, surface_role in pairs:
                assert text_role in colours, f"{href} ({theme}) declares no {text_role}"
                assert surface_role in colours, f"{href} ({theme}) declares no {surface_role}"
                ratio = contrast_ratio(colours[text_role], colours[surface_role])
                assert ratio >= 4.5, (
                    f"{href} ({theme}): {text_role} on {surface_role} is {ratio:.2f}:1, below WCAG AA"
                )


def test_strain_comparison_is_mounted_navigable_and_on_the_landing_page(client: TestClient):
    assert client.get("/strain-comparison/health").json() == {"status": "ok"}
    for page in ("/", "/strain-comparison/"):
        assert 'href="/strain-comparison/"' in client.get(page).text


def test_disclosure_panel_is_present_whenever_strain_results_render(client: TestClient):
    response = client.get("/strain-comparison/?phenotype=CDW&condition=HMF_6")
    assert 'id="comparison-table"' in response.text
    assert 'id="disclosure-panel"' in response.text
    assert "measured — Trivellin et al. 2023" in response.text


def test_landing_strain_comparison_numbers_match_the_committed_table(
    client: TestClient,
) -> None:
    """The blurb's counts are checked against the data itself, so they
    cannot drift from what the tool actually compares."""
    table = pd.read_csv(TABLE_PATH)
    html = client.get("/").text
    blurb = re.search(r'id="strain-comparison-summary">(.*?)</p>', html, flags=re.S)
    assert blurb
    text = blurb.group(1)
    assert f"{table['strain'].nunique()} " in text
    assert f"{table['condition'].nunique()} conditions" in text
    numbers = {int(n) for n in re.findall(r"\b\d+\b", text)}
    assert numbers == {table["strain"].nunique(), table["condition"].nunique()}


# Shared chrome (#45)


def test_each_app_marks_its_own_navigation_link_as_current_and_other_pages_mark_none(
    client: TestClient,
) -> None:
    expected = {
        "/engine1/": "/engine1/",
        "/engine2/": "/engine2/",
        "/strain-comparison/": "/strain-comparison/",
        "/": None,
        "/no-such-address": None,
    }
    for page, current in expected.items():
        html = client.get(page).text
        marked = re.findall(r'<a href="([^"]+)" aria-current="page"', html)
        assert marked == ([current] if current else []), page


def test_footer_credits_the_team_and_leaves_measured_and_predicted_to_the_landing_page(client: TestClient) -> None:
    """Measured against predicted is explained once, on the landing page; the
    footer carries only the team credit."""
    footer = re.search(r'<footer id="site-footer"[^>]*>(.*?)</footer>', client.get("/").text, re.S)
    assert footer
    text = footer.group(1).replace("&nbsp;", " ").replace("&#8209;", "-")
    assert "iGEM Team Al-Nahrain-IRAQ 2026" in text
    assert "predicted" not in text.lower()


def test_disclosure_components_have_no_close_control_or_collapsed_state() -> None:
    from jinja2 import Environment, FileSystemLoader, StrictUndefined

    env = Environment(loader=FileSystemLoader(str(pathlib.Path(__file__).parents[2] / "templates")), undefined=StrictUndefined)
    source = (
        '{% from "_components.html" import disclosure_panel, engine_notice %}'
        '{% call disclosure_panel("p", "Limits") %}<p>x</p>{% endcall %}'
        '{% call engine_notice("n", "Read first") %}<p>y</p>{% endcall %}'
    )
    html = env.from_string(source).render()
    assert 'id="p"' in html and 'id="n"' in html
    assert not re.search(r"<details|<button|hidden|aria-expanded|close", html, re.I)


def test_motion_check_fails_on_motion_added_outside_the_query(client: TestClient) -> None:
    """Mutation check: the confinement rule must bite, so a sheet with a
    transition outside the query is flagged while one inside is not."""
    motion = re.compile(r"\btransition\b")
    query = "@media (prefers-reduced-motion: no-preference) { a { transition: color 1s; } }"
    assert not motion.findall(without_reduced_motion_blocks(query))
    assert motion.findall(without_reduced_motion_blocks(query + " b { transition: color 1s; }"))


def test_shell_and_engine1_templates_fail_loudly_on_a_missing_variable() -> None:
    from jinja2 import StrictUndefined

    from engine1.app import templates as engine1_templates
    from shell.app import templates as shell_templates

    assert shell_templates.env.undefined is StrictUndefined
    assert engine1_templates.env.undefined is StrictUndefined
