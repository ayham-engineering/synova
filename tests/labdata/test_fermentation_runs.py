"""Lab data: fermentation-run template, validation and comparison, at their own seam and through the HTTP routes.

Data: tests/engine1/fixtures/vanaalst2023_ime324_batch.csv, the real measured numbers of two independent duplicate anaerobic batch
cultures of IME324 on 20 g/L glucose from van Aalst et al. (2023), doi:10.1186/s13068-023-02329-9, Additional file 3 (CC BY 4.0;
see PROVENANCE.json beside it). Ticket 11 committed that fixture after its pre-registration and ran its validation; it is reused here
only after that. Its tabulated numbers needed no digitising. Units are converted from mM to g/L with the molar masses the
validation test uses (glucose 180.16, ethanol 46.07, glycerol 92.09 g/mol); that conversion is the only change, and it is
done in this file.

The comparison's own arithmetic is tested by treating the real second replicate as the "model" and the real first replicate as the
lab's run, so no invented numbers are needed. The HTTP tests use the first replicate as the uploaded run and check the model column
against Engine 1's own simulation of the same conditions.
"""

from __future__ import annotations

import csv
import pathlib
import re

import pytest
from fastapi.testclient import TestClient

from labdata import runs

ROOT = pathlib.Path(__file__).resolve().parents[2]
FIXTURE = ROOT / "tests" / "engine1" / "fixtures" / "vanaalst2023_ime324_batch.csv"
GLUCOSE, ETHANOL, GLYCEROL = 180.16 / 1000, 46.07 / 1000, 92.09 / 1000


def _replicate(name: str) -> list[dict[str, float]]:
    with FIXTURE.open(encoding="utf-8") as handle:
        return [{k: float(v) for k, v in row.items() if k != "replicate"} for row in csv.DictReader(handle) if row["replicate"] == name]


def _template(name: str, offset: bool = True, drop: str | None = None) -> str:
    rows = _replicate(name)
    first = rows[0]
    lines = [
        "# temperature_c: 30",
        f"# initial_sugar_g_per_l: {first['glucose_mM'] * GLUCOSE:.4f}",
        f"# initial_biomass_g_per_l: {first['dry_weight_g_per_l']:.5f}",
    ]
    if offset:
        lines.append(f"# initial_ethanol_g_per_l: {first['ethanol_corrected_mM'] * ETHANOL:.4f}")
    lines += [
        "# strain: IME324",
        "# medium: synthetic medium with ergosterol and Tween 80",
        "# aeration: anaerobic",
        "# culture_mode: batch",
        "# ph: 5",
        "# biomass_method: optical density converted to dry weight",
        "# sugar_method: HPLC",
        "# ethanol_method: HPLC, corrected for evaporation",
        "time_h,biomass_g_per_l,sugar_g_per_l,ethanol_g_per_l,glycerol_g_per_l",
    ]
    for r in rows:
        lines.append(f"{r['time_h']:.4f},{r['dry_weight_g_per_l']:.5f},{r['glucose_mM'] * GLUCOSE:.4f},{r['ethanol_corrected_mM'] * ETHANOL:.4f},{r['glycerol_mM'] * GLYCEROL:.4f}")
    text = "\n".join(lines) + "\n"
    return text.replace(drop, "") if drop else text


# ------------------------------------------------------------ the comparison, at its own seam


def _course_from_replicate(name: str) -> dict[str, list[float]]:
    rows = _replicate(name)
    return {
        "time_h": [r["time_h"] for r in rows],
        "biomass_g_per_l": [r["dry_weight_g_per_l"] for r in rows],
        "sugar_g_per_l": [r["glucose_mM"] * GLUCOSE for r in rows],
        "ethanol_g_per_l": [r["ethanol_corrected_mM"] * ETHANOL for r in rows],
        "glycerol_g_per_l": [r["glycerol_mM"] * GLYCEROL for r in rows],
    }


def test_the_error_at_each_time_point_is_model_minus_measured_in_each_variable() -> None:
    run = runs.parse(_template("R1", offset=False))
    other = _course_from_replicate("R2")
    seen: list[tuple[float, float, float, float]] = []

    def simulator(temperature: float, sugar: float, biomass: float, hours: float) -> dict[str, list[float]]:
        seen.append((temperature, sugar, biomass, hours))
        return other

    comparison = runs.compare(run, simulator)
    assert len(seen) == 1, "called once"
    temperature, sugar_start, biomass_start, hours = seen[0]
    assert (temperature, hours) == (30.0, 13.25)
    assert sugar_start == pytest.approx(_replicate("R1")[0]["glucose_mM"] * GLUCOSE, abs=1e-3)
    assert biomass_start == pytest.approx(_replicate("R1")[0]["dry_weight_g_per_l"], abs=1e-4)
    sugar = next(v for v in comparison.variables if v.variable == "sugar_g_per_l")
    r1 = _replicate("R1")
    assert [p.time_h for p in sugar.points] == pytest.approx([r["time_h"] for r in r1], abs=1e-4)
    for p, row in zip(sugar.points, r1):
        measured = row["glucose_mM"] * GLUCOSE
        model = runs.interpolate(other["time_h"], other["sugar_g_per_l"], row["time_h"])
        assert p.measured == pytest.approx(measured, abs=1e-3)
        assert p.model == pytest.approx(model, abs=1e-3)
        assert p.error == pytest.approx(p.model - p.measured)
        assert p.relative_error == pytest.approx(p.error / p.measured)
    assert sugar.mean_absolute_error == pytest.approx(sum(abs(p.error) for p in sugar.points) / len(sugar.points))


def test_the_initial_ethanol_is_taken_off_the_measured_ethanol_and_never_added_to_the_model() -> None:
    run = runs.parse(_template("R1"))
    other = _course_from_replicate("R2")
    comparison = runs.compare(run, lambda *_: other)
    ethanol = next(v for v in comparison.variables if v.variable == "ethanol_g_per_l")
    first = _replicate("R1")[0]
    offset = first["ethanol_corrected_mM"] * ETHANOL
    assert comparison.ethanol_offset == pytest.approx(offset, abs=1e-3)
    assert ethanol.points[0].measured == pytest.approx(0.0, abs=1e-3)
    assert ethanol.points[-1].measured == pytest.approx(_replicate("R1")[-1]["ethanol_corrected_mM"] * ETHANOL - offset, abs=1e-3)


# ------------------------------------------------------------ the template, with full-sentence errors


def test_the_blank_template_documents_every_line_and_the_table_header() -> None:
    text = runs.template_text()
    for key, *_ in runs.CONDITION_FIELDS + runs.METHOD_FIELDS:
        assert f"# {key}:" in text
    assert text.rstrip().endswith("time_h,biomass_g_per_l,sugar_g_per_l,ethanol_g_per_l,glycerol_g_per_l")
    with pytest.raises(runs.TemplateError):
        runs.parse(text)  # an unfilled template is refused, not guessed


@pytest.mark.parametrize(
    "mutate, expected",
    [
        (lambda t: t.replace("# temperature_c: 30\n", ""), 'The line "# temperature_c:" is missing or empty'),
        (lambda t: t.replace("# strain: IME324\n", ""), 'The line "# strain:" is missing or empty'),
        (lambda t: t.replace("# temperature_c: 30", "# temperature_c: warm"), 'must be a number in °C, but it reads "warm"'),
        (lambda t: t.replace("time_h,biomass", "hours,biomass"), "The table needs a column called time_h"),
        (lambda t: t.replace(",glycerol_g_per_l", ",mystery"), 'The column "mystery" is not in the template'),
        (lambda t: t.replace("0.0000,", "-1.0000,", 1), "Table row 2" if False else "times"),
    ],
)
def test_a_file_that_breaks_the_template_is_refused_with_a_sentence_saying_what_to_fix(mutate, expected: str) -> None:
    text = mutate(_template("R1"))
    with pytest.raises(runs.TemplateError) as refused:
        runs.parse(text)
    message = str(refused.value)
    if expected == "times":
        assert "first time" in message or "increase" in message
    else:
        assert expected in message
    assert message.endswith(".")


def test_times_must_increase() -> None:
    lines = _template("R1").splitlines()
    swapped = [l for l in lines]
    data = [i for i, l in enumerate(lines) if re.match(r"^\d", l)]
    swapped[data[2]], swapped[data[3]] = lines[data[3]], lines[data[2]]
    with pytest.raises(runs.TemplateError, match="must increase"):
        runs.parse("\n".join(swapped) + "\n")


# ------------------------------------------------------------ through the HTTP routes


def _upload(client: TestClient, text: str, path: str = "/lab-data/fermentation-run"):
    return client.post(path, files={"file": ("run.csv", text.encode("utf-8"), "text/csv")})


def _text(html: str) -> str:
    plain = re.sub(r"<[^>]+>", " ", html)
    for entity, char in (("&nbsp;", " "), ("&rsquo;", "’"), ("&amp;", "&"), ("&#39;", "'"), ("&#34;", '"'), ("&ldquo;", "“"), ("&rdquo;", "”")):
        plain = plain.replace(entity, char)
    return re.sub(r"\s+", " ", plain)


def test_the_page_offers_the_template_and_states_it_only_compares(client: TestClient) -> None:
    page = client.get("/lab-data/")
    text = _text(page.text)
    assert page.status_code == 200
    assert "Measured, your lab" in text
    assert "does not adjust the model to fit your data" in text
    assert "Calibration done properly needs a plan written down before anyone looks at the data" in text and "future work" in text
    download = client.get("/lab-data/fermentation-run-template.csv")
    assert download.status_code == 200 and "attachment" in download.headers["content-disposition"]
    assert download.text == runs.template_text()


def test_an_uploaded_run_is_shown_beside_the_simulation_with_the_error_at_each_time(client: TestClient) -> None:
    from engine1.bridge import simulate_course

    response = _upload(client, _template("R1"))
    text = _text(response.text)

    assert response.status_code == 200
    assert "Your run beside the simulation" in text
    assert "Measured, your lab (g/L)" in text and "Predicted by the model (g/L)" in text and "Model minus measured (g/L)" in text
    for key in ("biomass_g_per_l", "sugar_g_per_l", "ethanol_g_per_l", "glycerol_g_per_l"):
        assert f'id="compare-{key}-table"' in response.text
    first = _replicate("R1")[0]
    course = simulate_course(30.0, round(first["glucose_mM"] * GLUCOSE, 4), round(first["dry_weight_g_per_l"], 5), 13.25)
    last_model = runs.interpolate(course["time_h"], course["sugar_g_per_l"], 13.25)
    assert f"{last_model:.2f}".replace("-", "−") in text
    assert "taken off every measured ethanol value" in text
    assert "Nothing was fitted" in text and "failed its one comparison" in text
    assert "What this means" in text and "What it cannot tell you" in text


def test_a_broken_file_comes_back_as_the_page_with_a_full_sentence_and_status_400(client: TestClient) -> None:
    response = _upload(client, _template("R1").replace("# temperature_c: 30\n", ""))
    assert response.status_code == 400
    assert "temperature_c:" in _text(response.text) and "is missing or empty" in _text(response.text)
    assert "nothing was changed to make it fit" in _text(response.text)


def test_a_file_that_is_not_utf8_text_is_refused_in_words(client: TestClient) -> None:
    response = client.post("/lab-data/fermentation-run", files={"file": ("run.csv", b"\xff\xfe\x00bad", "text/csv")})
    assert response.status_code == 400 and "UTF-8" in _text(response.text)


def test_run_on_its_own_the_app_says_the_simulation_is_not_available(monkeypatch: pytest.MonkeyPatch) -> None:
    from labdata.app import app as standalone

    # The shell attaches Engine 1's simulation to this same app object when it is imported; on its own the app has none.
    monkeypatch.setattr(standalone.state, "simulate", None)
    client = TestClient(standalone)
    response = _upload(client, _template("R1"), path="/fermentation-run")
    text = _text(response.text)
    assert response.status_code == 200 and "this app is running on its own" in text.lower() and "no simulation" in text.lower()


def test_lab_data_imports_no_engine_and_no_other_app() -> None:
    for path in (ROOT / "labdata").rglob("*.py"):
        source = path.read_text(encoding="utf-8")
        for banned in ("engine1", "engine2", "strain_comparison", "shell", "legacy"):
            assert not re.search(rf"^\s*(import|from)\s+{banned}\b", source, re.MULTILINE), f"{path.name} imports {banned}"
