"""Raw counts run pydeseq2 on one worker process (`n_cpus=1`), because by default
it starts one per CPU it sees, which a small shared host cannot hold. The result
must be exactly what it was with several workers."""

from __future__ import annotations

import warnings
from pathlib import Path
from typing import Any

import pydeseq2.dds
import pydeseq2.ds
import pytest

from engine2.raw_counts import parse_clean_standard_input, run_raw_counts_deseq2
from engine2.schemas import SampleRole

EXAMPLE = Path(__file__).resolve().parents[2] / "shell" / "static" / "examples" / "schurch2016_counts_wt_vs_snf2_200genes.csv"


def _example() -> tuple[Any, dict[str, SampleRole]]:
    counts = parse_clean_standard_input(EXAMPLE.read_bytes())
    roles = {sample: SampleRole.REFERENCE if sample.startswith("WT") else SampleRole.TEST for sample in counts.columns}
    return counts, roles


def _forcing_workers(monkeypatch: pytest.MonkeyPatch, workers: int | None, seen: list[Any]) -> None:
    """Run both pydeseq2 classes with `workers` (None leaves the code's own choice), recording what each was given."""

    def wrap(cls: type) -> type:
        class Spy(cls):
            def __init__(self, *args: Any, **kwargs: Any) -> None:
                seen.append(kwargs.get("n_cpus"))
                if workers is not None:
                    kwargs["n_cpus"] = workers
                super().__init__(*args, **kwargs)

        return Spy

    monkeypatch.setattr(pydeseq2.dds, "DeseqDataSet", wrap(pydeseq2.dds.DeseqDataSet))
    monkeypatch.setattr(pydeseq2.ds, "DeseqStats", wrap(pydeseq2.ds.DeseqStats))


def test_raw_counts_use_one_worker_and_give_the_result_that_several_workers_give(monkeypatch: pytest.MonkeyPatch) -> None:
    counts, roles = _example()
    warnings.simplefilter("ignore")

    asked: list[Any] = []
    _forcing_workers(monkeypatch, None, asked)
    one_worker = run_raw_counts_deseq2(counts, roles)
    assert asked == [1, 1], "both pydeseq2 calls must ask for one worker"

    _forcing_workers(monkeypatch, 4, [])
    four_workers = run_raw_counts_deseq2(counts, roles)

    assert one_worker.model_dump_json() == four_workers.model_dump_json()
