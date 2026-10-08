"""The CSV export: built per request, never written to disk.

Header rows come first, each a "# key" cell followed by its values, so a
reader can skip down to the row whose first cell is "strain". Then the
table, one row per strain. No number is left without its caveat: each
cell's mean, SD and n sit beside its status and flags as text, the
average rank beside "(k of N)", and R beside its replicate count or its
undefined reason. Numbers are written exactly as the JSON carries them.
"""

from __future__ import annotations

import csv
import io

from strain_comparison.data import upstream_commit, yp_not_reported
from strain_comparison.profiles import PROFILES
from strain_comparison.schemas import (
    CITATION,
    DOI,
    DOI_URL,
    EVIDENCE_LABEL,
    LAG_GREW_ONLY_NOTE,
    NO_DATA_LABELS,
    NO_GROWTH_LABELS,
    NO_RESULT_LABEL,
    PHENOTYPE_LABELS,
    REPLICATES_LABEL,
    ROBUSTNESS_DEFINITION,
    ROBUSTNESS_DIRECTION,
    ROBUSTNESS_MODE,
    ROBUSTNESS_NOT_RANKED,
    ROBUSTNESS_PAPER_NOTE,
    SINGLE_REPLICATE_LABEL,
    SORT_NOTE,
    WEAK_SD_NOTE,
    YP_ETHANOL_NO_DATA,
    Cell,
    CellFlag,
    CellStatus,
    ComparisonResult,
    Condition,
    Phenotype,
    RobustnessEntry,
    format_number,
)

UPSTREAM_REPO = "https://github.com/cectri/Robustness_Trade-offs"
TABLE_START = "strain"
AVG_RANK_BASIS = "({k} of {n})"
HINT_FIELDS = ("condition id", "condition", "hint", "status", "source", "rationale", "shown as")

GAP_VALUES = (
    "hexose_equivalent_g_per_l",
    "ratio",
    "ethanol_max_g_per_l",
    "osmolarity_osmol_per_l",
    "osmolarity_hydrolysed_osmol_per_l",
    "nacl_reference_osmol_per_l",
)
GAP_STATEMENTS = (
    "basis",
    "sugar_clause",
    "ethanol_clause",
    "osmolarity_clause",
    "temperature_clause",
    "note",
)


def _num(value: float | int | None) -> str:
    if value is None:
        return ""
    return str(value) if isinstance(value, int) else format_number(value)


def _status_text(status: CellStatus, *, sorted_on: bool) -> str:
    """The page's wording: under a single-condition sort a cell without a
    mean also says where the strain went."""
    if status is CellStatus.NO_GROWTH:
        return NO_GROWTH_LABELS[sorted_on]
    if status is CellStatus.NO_DATA:
        return NO_DATA_LABELS[sorted_on]
    return status.value


def _flags(cell: Cell, condition: Condition, phenotype: Phenotype) -> str:
    flags = []
    if cell.status is CellStatus.NO_DATA and yp_not_reported(phenotype, condition):
        flags.append(YP_ETHANOL_NO_DATA)
    if cell.status is CellStatus.OK and phenotype is Phenotype.lag:
        flags.append(LAG_GREW_ONLY_NOTE)
    if CellFlag.SINGLE_REPLICATE in cell.flags:
        flags.append(SINGLE_REPLICATE_LABEL)
    if CellFlag.WEAK_SD in cell.flags:
        flags.append(WEAK_SD_NOTE)
    if CellFlag.SOME_NO_GROWTH in cell.flags:
        flags.append(f"{cell.n_no_growth} replicate(s) no growth")
    return "; ".join(flags)


def _robustness_note(entry: RobustnessEntry, yp_ethanol_note: str | None) -> str:
    note = entry.undefined_text or REPLICATES_LABEL.format(k=entry.k, n=entry.n_replicates)
    return f"{note} {yp_ethanol_note}" if yp_ethanol_note else note


def _header_rows(result: ComparisonResult) -> list[list[str]]:
    profile = PROFILES[result.profile]
    rows: list[list[str]] = [
        ["# citation", CITATION],
        ["# doi", DOI, DOI_URL],
        ["# evidence", EVIDENCE_LABEL],
        ["# upstream_repo", UPSTREAM_REPO],
        ["# upstream_commit", upstream_commit()],
        ["# phenotype", result.phenotype.value, PHENOTYPE_LABELS[result.phenotype], result.direction.value],
    ]
    rows += [["# condition", c.id, c.condition_label] for c in result.conditions]
    rows.append(["# sorted_by", result.sorted_by or "average rank over the selected conditions"])
    sorted_condition = next((c for c in result.conditions if c.id == result.sorted_by), None)
    if sorted_condition is not None:
        rows.append(["# sort_note", SORT_NOTE.format(condition=sorted_condition.condition_label)])
    rows += [
        ["# profile", result.profile.value, profile.label],
        ["# profile_status", result.profile_status or "none (no profile selected; no hints)"],
    ]
    rows += [["# profile_note", n.note, n.source] for n in result.profile_notes]
    gaps = result.gaps
    if gaps is not None:
        if gaps.sugar_type is not None and gaps.sugar_g_per_l is not None:
            rows.append(["# sugar_type", gaps.sugar_type.value])
            rows.append(["# sugar_g_per_l", _num(gaps.sugar_g_per_l)])
        if gaps.process_temperature_c is not None:
            rows.append(["# process_temperature_c", _num(gaps.process_temperature_c)])
        rows += [
            ["# gap_value", name, _num(getattr(gaps, name))]
            for name in GAP_VALUES
            if getattr(gaps, name) is not None
        ]
        rows += [
            ["# gap_statement", name, getattr(gaps, name)]
            for name in GAP_STATEMENTS
            if getattr(gaps, name) is not None
        ]
    info = result.robustness
    rows.append(["# robustness_definition", ROBUSTNESS_DEFINITION])
    rows.append(["# robustness_sign", ROBUSTNESS_DIRECTION])
    rows.append(["# robustness_ranking", ROBUSTNESS_NOT_RANKED])
    rows.append(["# robustness_mode", ROBUSTNESS_MODE])
    if info.enabled:
        rows.append(["# robustness_label", info.label or ""])
        rows.append(["# robustness_paper_note", ROBUSTNESS_PAPER_NOTE])
    else:
        rows.append(["# robustness_disabled", info.disabled_message or ""])
    if info.yp_ethanol_note:
        rows.append(["# robustness_yp_ethanol_note", info.yp_ethanol_note])
    rows += [["# dataset_limit", limit] for limit in result.dataset_limits]
    rows.append(["# hint_fields", *HINT_FIELDS])
    for c in result.conditions:
        hint = result.hints.get(c.id)
        rows.append(
            ["# hint", c.id, c.condition_label, "none"]
            if hint is None
            else [
                "# hint",
                c.id,
                c.condition_label,
                hint.hint,
                hint.status.value,
                hint.source,
                hint.rationale,
                hint.unsourced_label or "",
            ]
        )
    rows.append(["# table", f"starts at the row whose first cell is \"{TABLE_START}\""])
    return rows


def _table_rows(result: ComparisonResult) -> list[list[str]]:
    with_average = result.n_conditions > 1
    header = [TABLE_START, "strain category"]
    for c in result.conditions:
        header += [f"{c.id} {part}" for part in ("mean", "sd", "n", "status", "flags")]
    if with_average:
        header += ["avg rank", "avg rank basis"]
    if result.robustness.enabled:
        header += ["robustness r", "robustness note"]
    rows = [header]
    for s in result.strains:
        row = [s.strain, s.strain_category]
        for c in result.conditions:
            cell = s.cells[c.id]
            row += [
                _num(cell.mean),
                _num(cell.sd),
                _num(cell.n),
                _status_text(cell.status, sorted_on=c.id == result.sorted_by),
                _flags(cell, c, result.phenotype),
            ]
        if with_average:
            row += [
                _num(s.avg_rank),
                AVG_RANK_BASIS.format(k=s.n_ranked, n=result.n_conditions)
                if s.avg_rank is not None
                else NO_RESULT_LABEL.format(n=result.n_conditions),
            ]
        if result.robustness.enabled:
            if s.robustness is None:
                # An invariant: robustness() answers for every strain. A
                # missing entry must stop the export, not shorten a row.
                raise RuntimeError(f"R is enabled but {s.strain} has no R entry")
            row += [
                _num(s.robustness.r),
                _robustness_note(s.robustness, result.robustness.yp_ethanol_note),
            ]
        rows.append(row)
    return rows


def export_csv(result: ComparisonResult) -> str:
    """The comparison as CSV text: header rows, then the table."""
    out = io.StringIO(newline="")
    writer = csv.writer(out)
    writer.writerows(_header_rows(result))
    writer.writerows(_table_rows(result))
    return out.getvalue()
