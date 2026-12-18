"""Engine 2 on a fresh clone: the bundled annotation subsets, and the notice that says so.

A fresh clone has no `Data/` folder, so the three full reference files Engine 2 reads
(`R64.csv`, `sgd.gaf` and the literature catalogue) are absent. Rather than fail the
request, Engine 2 falls back to the small real subsets committed under
`engine2/data/fallback/` and says on every page that it is doing so. An explicit
`ENGINE2_*_PATH` and a file in `Data/` both keep priority over the fallback, so
installing the full files changes nothing else.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from engine2 import annotation


@pytest.fixture
def no_reference_data(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """A fresh clone: no `ENGINE2_*_PATH` set and no `Data/` folder in the working directory."""
    for variable in ("ENGINE2_R64_PATH", "ENGINE2_GAF_PATH", "ENGINE2_CATALOG_PATH"):
        monkeypatch.delenv(variable, raising=False)
    monkeypatch.chdir(tmp_path)


def test_each_path_falls_back_to_the_bundled_subset_when_the_full_file_is_absent(
    no_reference_data: None,
) -> None:
    for resolved in (annotation.r64_path(), annotation.gaf_path(), annotation.catalog_path()):
        assert resolved.startswith(str(annotation.FALLBACK_DIR)), resolved


def test_an_environment_variable_still_wins_over_the_bundled_subset(
    no_reference_data: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("ENGINE2_R64_PATH", "/somewhere/else/R64.csv")
    monkeypatch.setenv("ENGINE2_GAF_PATH", "/somewhere/else/sgd.gaf")
    monkeypatch.setenv("ENGINE2_CATALOG_PATH", "/somewhere/else/catalogue.csv")

    assert annotation.r64_path() == "/somewhere/else/R64.csv"
    assert annotation.gaf_path() == "/somewhere/else/sgd.gaf"
    assert annotation.catalog_path() == "/somewhere/else/catalogue.csv"


def test_an_installed_data_file_still_wins_over_the_bundled_subset(
    no_reference_data: None, tmp_path: Path
) -> None:
    installed = tmp_path / "Data"
    installed.mkdir()
    (installed / "R64.csv").write_text("", encoding="utf-8")
    (installed / "sgd.gaf").write_text("", encoding="utf-8")
    (installed / "literature_gene_catalog (2).csv").write_text("", encoding="utf-8")

    assert annotation.r64_path() == annotation.DEFAULT_R64_PATH
    assert annotation.gaf_path() == annotation.DEFAULT_GAF_PATH
    assert annotation.catalog_path() == annotation.DEFAULT_CATALOG_PATH


def test_the_bundled_subsets_are_byte_for_byte_copies_of_the_test_fixtures() -> None:
    """Nothing at runtime imports from tests/, so the subsets exist twice. A
    change to one copy and not the other would make the fixtures and the
    fallback disagree, and the suite would still pass."""
    from tests.engine2.real_fixtures import CATALOGUE, GAF, R64

    pairs = (
        (R64, annotation.FALLBACK_R64_PATH),
        (GAF, annotation.FALLBACK_GAF_PATH),
        (CATALOGUE, annotation.FALLBACK_CATALOG_PATH),
    )
    for fixture, bundled in pairs:
        assert bundled.read_bytes() == fixture.read_bytes(), bundled.name


def test_the_status_reports_the_fallback_and_how_to_install_the_full_files(
    no_reference_data: None,
) -> None:
    status = annotation.reference_data_status()

    assert status.using_fallback is True
    assert status.notice is not None
    notice = status.notice
    assert "R64.csv" in notice and "sgd.gaf" in notice
    assert "unresolved" in notice
    assert "docs/DATA.md" in notice
    assert "10.5281/zenodo.23533297" in notice


def test_the_status_reports_no_fallback_when_every_full_file_is_installed(
    no_reference_data: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    from tests.engine2.real_fixtures import REFERENCE_DATA_PATHS

    for variable, path in REFERENCE_DATA_PATHS.items():
        monkeypatch.setenv(variable, path)

    status = annotation.reference_data_status()

    assert status.using_fallback is False
    assert status.notice is None


def test_an_environment_variable_naming_a_file_that_is_not_there_still_fails_loudly(
    no_reference_data: None, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """A wrong setting is a mistake to see, not a reason to read a subset instead."""
    missing = tmp_path / "not-here.csv"
    monkeypatch.setenv("ENGINE2_R64_PATH", str(missing))

    with pytest.raises(annotation.ReferenceDataError, match="not-here.csv"):
        annotation.load_r64(annotation.r64_path())
