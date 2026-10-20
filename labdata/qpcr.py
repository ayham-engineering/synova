"""RT-qPCR from raw Ct: fold changes by three published methods, the quality checks, and the controls.

Written for this repository by iGEM Team Al-Nahrain-IRAQ 2026 (licensed under Apache-2.0). This module imports no engine and no other
app. Every formula is the cited paper's own, and each is tested against what the paper prints where the paper can be read in full.

* 2^-ΔΔCt, Livak and Schmittgen (2001), Methods 25:402-408, doi:10.1006/meth.2001.1262: fold = 2^-(ΔCt,sample - ΔCt,calibrator),
  ΔCt = Ct(target) - Ct(reference gene). The method takes each cycle to double the product (100% efficiency). That paper is behind a
  paywall and its text could not be read in full, so its worked example is NOT reconstructed here and no quotation from it is made; the
  formula is the standard statement of the method, and it is checked against Pfaffl's published equation with both efficiencies set to 2,
  which Pfaffl's model reduces to.
* The efficiency-corrected ratio, Pfaffl (2001), Nucleic Acids Research 29(9):e45, Equation 1, read in full text: R = (E_target)^ΔCP_target
  / (E_ref)^ΔCP_ref, with ΔCP the crossing point of the control minus that of the sample, so with the calibrator as the control,
  ΔCt = Ct(calibrator) - Ct(sample). Tested on the paper's own Table 3 (E = 2.09 and 1.99, ΔCP = +5.283 and -0.256, R = 58.625).
* Normalisation to several reference genes, Vandesompele et al. (2002), Genome Biology 3(7):research0034, read in full text: "we propose
  to use the geometric mean instead of the arithmetic mean" for the normalisation factor of the control genes; the gene-stability measure
  M is "the average pairwise variation of a particular gene with all other control genes", where the pairwise variation is "the standard
  deviation of the logarithmically transformed expression ratios"; and V(n/n+1) is that variation between the normalisation factors of
  the n and n+1 best genes, defined by the paper for 3 <= n <= 9. The paper's worked data (a raw-values file) could not be downloaded, so
  its Table 3 rankings are not reproduced; the definitions are tested on constructed cases whose answer follows from the definition.

Uncertainty is reported only where a cited paper gives a method. Pfaffl's Table 1 reports the variation of the crossing point as a
coefficient of variation (its note: "The calculation of test precision and test variability is based on the CP variation from the CP mean value."),
so that is reported per sample and gene; Vandesompele's M and V are reported for the reference genes. No paper read gives an error formula for a fold change itself, so none
is shown.

Quality flags use only a threshold a lab enters itself (no cited source gives one), and stay off, with a statement, until it does. A
reference gene missing from a sample, and a no-RT or no-template control that gave any Ct at all, need no threshold and always flag.
Nothing here changes a prediction.

Template: `# key: value` lines (`efficiency_GENE`, `systematic_id_GENE`), then a table with columns sample_type, sample, gene, replicate,
ct. sample_type is sample, no_rt or no_template (MIQE, Bustin et al. 2009, asks for both controls). A control that gave no signal leaves
ct empty or writes undetermined.
"""

from __future__ import annotations

import csv
import io
import math
import re
import statistics
from dataclasses import dataclass, field
from itertools import combinations

SAMPLE_TYPES = ("sample", "no_rt", "no_template")
MAX_ROWS = 20000
EFFICIENCY_RANGE = (1.0, 2.5)  # amplification factor per cycle; 2 is a doubling. Pfaffl's own values reach 2.16.
UNDETERMINED = {"", "undetermined", "undet", "na", "n/a", "none", "nan"}


class QpcrError(Exception):
    """A file or setting that cannot be used. The message is a full sentence saying what to fix."""


@dataclass(frozen=True)
class Run:
    rows: tuple[tuple[str, str, str, int, float | None], ...]  # sample_type, sample, gene, replicate, ct
    efficiencies: dict[str, float]
    systematic_ids: dict[str, str]

    def samples(self) -> list[str]:
        seen: dict[str, None] = {}
        for kind, sample, *_ in self.rows:
            if kind == "sample":
                seen.setdefault(sample)
        return list(seen)

    def genes(self) -> list[str]:
        seen: dict[str, None] = {}
        for _, _, gene, *_ in self.rows:
            seen.setdefault(gene)
        return list(seen)


def template_text(preset_genes: tuple[tuple[str, str, str], ...] = ()) -> str:
    lines = [
        "# RT-qPCR template. Lines starting with # are read, not skipped. Everything is optional except the table.",
        "# efficiency_GENE: the amplification factor of that primer pair per cycle (2 means the product doubles each cycle, 100%). Leave out if not measured.",
        "# systematic_id_GENE: the gene's systematic name on the R64 genome (for example YLR044C), used to join to Engine 2.",
    ]
    for symbol, systematic, _ in preset_genes:
        lines.append(f"# systematic_id_{symbol}: {systematic}")
    lines += [
        "# sample_type is sample, no_rt (a reaction with no reverse transcriptase) or no_template (a reaction with water in place of cDNA); give one of each per gene (MIQE).",
        "# ct is the cycle at which the signal crossed the threshold. Leave it empty, or write undetermined, where a control gave no signal.",
        "sample_type,sample,gene,replicate,ct",
    ]
    return "\n".join(lines) + "\n"


def _ct(text: str, where: str, controls: bool) -> float | None:
    if text.strip().lower() in UNDETERMINED:
        if controls:
            return None
        raise QpcrError(f"{where} has no Ct. A sample reaction needs its Ct; if it did not amplify, remove the row or give a number.")
    try:
        value = float(text)
    except ValueError:
        value = math.nan
    if not math.isfinite(value) or value <= 0 or value > 60:
        raise QpcrError(f"{where} must be a Ct between 0 and 60 cycles, but it reads \"{text}\". Replace it with the number your instrument reports.")
    return value


def parse(text: str) -> Run:
    efficiencies: dict[str, float] = {}
    ids: dict[str, str] = {}
    table_lines: list[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith("#"):
            body = stripped[1:].strip()
            match = re.match(r"(efficiency|systematic_id)_([^:\s]+)\s*:\s*(.*)", body)
            if not match:
                continue
            kind, gene, value = match.groups()
            if value.startswith("(") or not value.strip():
                continue
            if kind == "efficiency":
                try:
                    e = float(value)
                except ValueError:
                    e = math.nan
                if not math.isfinite(e) or not EFFICIENCY_RANGE[0] < e <= EFFICIENCY_RANGE[1]:
                    raise QpcrError(f"The line \"# efficiency_{gene}:\" must be an amplification factor above {EFFICIENCY_RANGE[0]:g} and at most {EFFICIENCY_RANGE[1]:g} (2 means a doubling each cycle, 100%), but it reads \"{value}\". Enter a number such as 1.95.")
                efficiencies[gene] = e
            else:
                if not re.fullmatch(r"Y[A-P][LR]\d{3}[WC](-[A-Z])?|Q\d{4}|R\d{4}[WC]", value.strip()):
                    raise QpcrError(f"The line \"# systematic_id_{gene}:\" must be a systematic name on the R64 genome such as YLR044C, but it reads \"{value}\". Correct it, or delete the line.")
                ids[gene] = value.strip()
            continue
        table_lines.append(line)
    if not table_lines:
        raise QpcrError("The file has no table of Ct values. Add a header line sample_type,sample,gene,replicate,ct and one line per reaction.")
    reader = csv.reader(io.StringIO("\n".join(table_lines)))
    header = [h.strip() for h in next(reader)]
    needed = ("sample_type", "sample", "gene", "replicate", "ct")
    for name in needed:
        if name not in header:
            raise QpcrError(f"The table needs a column called {name}. Add it to the header line; the columns are {', '.join(needed)}.")
    extra = [h for h in header if h not in needed]
    if extra:
        raise QpcrError(f"The column \"{extra[0]}\" is not in the template. The columns are {', '.join(needed)}; remove or rename it.")
    rows: list[tuple[str, str, str, int, float | None]] = []
    for number, row in enumerate(reader, start=2):
        if not any(c.strip() for c in row):
            continue
        if len(row) != len(header):
            raise QpcrError(f"Table row {number} has {len(row)} cells but the header has {len(header)}. Make every row as long as the header.")
        cells = dict(zip(header, (c.strip() for c in row)))
        kind = cells["sample_type"].lower()
        if kind not in SAMPLE_TYPES:
            raise QpcrError(f"Table row {number} has sample_type \"{cells['sample_type']}\". Use sample, no_rt or no_template.")
        if not cells["sample"] or not cells["gene"]:
            raise QpcrError(f"Table row {number} has no sample or no gene name. Every reaction needs both.")
        try:
            replicate = int(cells["replicate"])
        except ValueError:
            raise QpcrError(f"Table row {number} has replicate \"{cells['replicate']}\", which is not a whole number. Number the technical replicates 1, 2, 3.") from None
        rows.append((kind, cells["sample"], cells["gene"], replicate, _ct(cells["ct"], f"Table row {number}", kind != "sample")))
        if len(rows) > MAX_ROWS:
            raise QpcrError(f"The table has more than {MAX_ROWS} rows. Split the experiment into several files.")
    if not any(r[0] == "sample" for r in rows):
        raise QpcrError("The table has no sample reactions. Add rows with sample_type sample for your samples.")
    return Run(tuple(rows), efficiencies, ids)


# ------------------------------------------------------------------ the three published calculations


def delta_delta_ct_fold(ct_target_sample: float, ct_ref_sample: float, ct_target_calibrator: float, ct_ref_calibrator: float) -> float:
    """2^-ΔΔCt, Livak and Schmittgen 2001, with a doubling each cycle."""
    ddct = (ct_target_sample - ct_ref_sample) - (ct_target_calibrator - ct_ref_calibrator)
    return 2.0 ** (-ddct)


def pfaffl_ratio(e_target: float, e_ref: float, d_ct_target: float, d_ct_ref: float) -> float:
    """Pfaffl 2001, Equation 1: R = E_target^ΔCP_target / E_ref^ΔCP_ref, ΔCP = Ct(control) - Ct(sample)."""
    return (e_target ** d_ct_target) / (e_ref ** d_ct_ref)


def geometric_mean(values: list[float]) -> float:
    """Vandesompele et al. 2002: the geometric mean, not the arithmetic mean, of the control genes' relative quantities."""
    if not values or any(v <= 0 for v in values):
        raise ValueError("a geometric mean needs positive values")
    return math.exp(sum(math.log(v) for v in values) / len(values))


def relative_quantity(efficiency: float, ct_calibrator: float, ct_sample: float) -> float:
    """The quantity in a sample relative to the calibrator: E^(Ct(calibrator) - Ct(sample))."""
    return efficiency ** (ct_calibrator - ct_sample)


def gene_stability_m(quantities: dict[str, list[float]]) -> dict[str, float]:
    """M of each gene: the mean over the other genes of the sample standard deviation of log2(Q_gene / Q_other) across samples."""
    names = list(quantities)
    if len(names) < 2:
        raise ValueError("M needs at least two genes")
    samples = len(quantities[names[0]])
    if samples < 3:
        raise ValueError("M needs at least three samples")
    pair: dict[tuple[str, str], float] = {}
    for a, b in combinations(names, 2):
        logs = [math.log2(x / y) for x, y in zip(quantities[a], quantities[b])]
        pair[(a, b)] = pair[(b, a)] = statistics.stdev(logs)
    return {a: sum(pair[(a, b)] for b in names if b != a) / (len(names) - 1) for a in names}


def stability_order(quantities: dict[str, list[float]]) -> list[str]:
    """Genes from most to least stable by stepwise exclusion of the highest M, as the paper describes; the last two cannot be ranked."""
    remaining = dict(quantities)
    excluded: list[str] = []
    while len(remaining) > 2:
        m = gene_stability_m(remaining)
        worst = max(m, key=lambda g: m[g])
        excluded.append(worst)
        del remaining[worst]
    return list(remaining) + excluded[::-1]


def pairwise_variation_v(quantities: dict[str, list[float]], order: list[str], n: int) -> float:
    """V(n/n+1): the sample standard deviation across samples of log2(NF_n / NF_n+1), NF the geometric mean of the n best genes."""
    if not 3 <= n < len(order):
        raise ValueError("V(n/n+1) is defined by the paper for n from 3 and needs n+1 genes")
    samples = len(quantities[order[0]])
    ratios = []
    for i in range(samples):
        nf_n = geometric_mean([quantities[g][i] for g in order[:n]])
        nf_n1 = geometric_mean([quantities[g][i] for g in order[: n + 1]])
        ratios.append(math.log2(nf_n / nf_n1))
    return statistics.stdev(ratios)


# ------------------------------------------------------------------ the analysis of a run


@dataclass(frozen=True)
class Settings:
    reference_genes: tuple[str, ...]
    calibrator: str
    max_replicate_sd: float | None = None
    max_ct: float | None = None
    min_control_gap: float | None = None


@dataclass(frozen=True)
class Cell:
    mean: float
    sd: float | None
    cv_percent: float | None
    n: int


@dataclass(frozen=True)
class Fold:
    gene: str
    sample: str
    ddct: float | None
    pfaffl: float | None
    pfaffl_reason: str
    normalised: float | None
    normalised_reason: str


@dataclass(frozen=True)
class Flag:
    kind: str
    where: str
    message: str


@dataclass(frozen=True)
class Analysis:
    settings: Settings
    cells: dict[tuple[str, str], Cell]
    folds: tuple[Fold, ...]
    flags: tuple[Flag, ...]
    controls: tuple[tuple[str, str, str, list[float | None]], ...]  # gene, kind, sample, cts
    stability: dict[str, float]
    stability_order: list[str]
    v_values: dict[int, float]
    stability_reason: str
    off: list[str] = field(default_factory=list)
    assumed_efficiency: list[str] = field(default_factory=list)


def _cells(run: Run) -> dict[tuple[str, str], Cell]:
    grouped: dict[tuple[str, str], list[float]] = {}
    for kind, sample, gene, _, ct in run.rows:
        if kind == "sample" and ct is not None:
            grouped.setdefault((sample, gene), []).append(ct)
    out = {}
    for key, values in grouped.items():
        mean = sum(values) / len(values)
        sd = statistics.stdev(values) if len(values) > 1 else None
        out[key] = Cell(mean, sd, None if sd is None else 100 * sd / mean, len(values))
    return out


def analyse(run: Run, settings: Settings) -> Analysis:
    if not settings.reference_genes:
        raise QpcrError("Choose at least one reference gene: a gene that does not change between your samples, which the others are compared against.")
    genes = run.genes()
    for gene in settings.reference_genes:
        if gene not in genes:
            raise QpcrError(f"The reference gene {gene} is not in your table. Check its spelling against the gene column, or choose a gene that is.")
    samples = run.samples()
    if settings.calibrator not in samples:
        raise QpcrError(f"The calibrator sample \"{settings.calibrator}\" is not among your samples ({', '.join(samples)}). Choose the sample every other sample is compared with.")
    cells = _cells(run)
    refs = list(settings.reference_genes)
    targets = [g for g in genes if g not in refs]
    flags: list[Flag] = []
    off: list[str] = []
    assumed: list[str] = []

    def eff(gene: str) -> float:
        if gene in run.efficiencies:
            return run.efficiencies[gene]
        if gene not in assumed:
            assumed.append(gene)
        return 2.0

    # missing reference genes and calibrator data
    usable_samples = []
    for s in samples:
        missing = [r for r in refs if (s, r) not in cells]
        if missing:
            flags.append(Flag("missing_reference", s, f"Sample {s} has no Ct for the reference gene {', '.join(missing)}, so it cannot be normalised. Repeat the reaction or leave the sample out."))
        else:
            usable_samples.append(s)

    # thresholds the lab set
    if settings.max_replicate_sd is None:
        off.append("The replicate-spread flag is off: no cited source gives a limit, so enter one if you want it.")
    else:
        for (s, g), cell in sorted(cells.items()):
            if cell.sd is not None and cell.sd > settings.max_replicate_sd:
                flags.append(Flag("replicate_spread", f"{s} / {g}", f"The replicates of {g} in {s} differ by a standard deviation of {cell.sd:.2f} cycles, above your limit of {settings.max_replicate_sd:g}. Check the pipetting or repeat the reaction."))
    if settings.max_ct is None:
        off.append("The high-Ct flag is off: no cited source gives a limit, so enter one if you want it.")
    else:
        for (s, g), cell in sorted(cells.items()):
            if cell.mean > settings.max_ct:
                flags.append(Flag("high_ct", f"{s} / {g}", f"The mean Ct of {g} in {s} is {cell.mean:.2f}, above your limit of {settings.max_ct:g}, so the signal may be too low to trust."))

    # controls
    control_rows: dict[tuple[str, str, str], list[float | None]] = {}
    for kind, sample, gene, _, ct in run.rows:
        if kind != "sample":
            control_rows.setdefault((gene, kind, sample), []).append(ct)
    controls = tuple((g, k, s, v) for (g, k, s), v in sorted(control_rows.items()))
    for gene in genes:
        for kind, label in (("no_rt", "no-RT"), ("no_template", "no-template")):
            if not any(g == gene and k == kind for g, k, _, _ in controls):
                flags.append(Flag("control_missing", gene, f"No {label} control was given for {gene}, so contamination was not checked for it. MIQE asks for one; add it to the table."))
    for gene, kind, sample, cts in controls:
        label = "no-RT" if kind == "no_rt" else "no-template"
        amplified = [c for c in cts if c is not None]
        if amplified:
            flags.append(Flag("control_amplified", f"{gene} / {label}", f"The {label} control for {gene} gave a Ct of {min(amplified):.2f}. A control that amplifies means the result may be contaminated or may include genomic DNA. Repeat the control, and check your reagents and RNA treatment before trusting {gene}."))
            if settings.min_control_gap is not None:
                sample_cts = [c.mean for (s, g), c in cells.items() if g == gene]
                if sample_cts and min(sample_cts) - min(amplified) < settings.min_control_gap:
                    flags.append(Flag("control_close", f"{gene} / {label}", f"The {label} control for {gene} came within {min(sample_cts) - min(amplified):.2f} cycles of your samples, under your limit of {settings.min_control_gap:g}, so the signal may be mostly background."))
    if settings.min_control_gap is None:
        off.append("The control-gap flag is off: no cited source gives a limit. A control that amplifies at all is still flagged above.")

    # fold changes
    folds: list[Fold] = []
    cal = settings.calibrator
    r1 = refs[0]
    for gene in targets:
        for s in samples:
            if s == cal:
                continue
            if (s, gene) not in cells or (cal, gene) not in cells:
                continue
            ddct = pf = norm = None
            pf_reason = norm_reason = ""
            if all((x, r1) in cells for x in (s, cal)):
                ddct = delta_delta_ct_fold(cells[(s, gene)].mean, cells[(s, r1)].mean, cells[(cal, gene)].mean, cells[(cal, r1)].mean)
                if gene in run.efficiencies and r1 in run.efficiencies:
                    pf = pfaffl_ratio(
                        run.efficiencies[gene], run.efficiencies[r1],
                        cells[(cal, gene)].mean - cells[(s, gene)].mean, cells[(cal, r1)].mean - cells[(s, r1)].mean,
                    )
                else:
                    lacking = [g for g in (gene, r1) if g not in run.efficiencies]
                    pf_reason = f"Not computed: it needs a measured efficiency for {' and '.join(lacking)}."
            else:
                pf_reason = "Not computed: a reference gene Ct is missing for this sample or the calibrator."
            if s in usable_samples and cal in usable_samples:
                nf = geometric_mean([relative_quantity(eff(r), cells[(cal, r)].mean, cells[(s, r)].mean) for r in refs])
                q = relative_quantity(eff(gene), cells[(cal, gene)].mean, cells[(s, gene)].mean)
                norm = q / nf
            else:
                norm_reason = "Not computed: a reference gene Ct is missing for this sample or the calibrator."
            folds.append(Fold(gene, s, ddct, pf, pf_reason, norm, norm_reason))

    # the reference genes' stability, from the paper's definitions
    stability: dict[str, float] = {}
    order: list[str] = []
    v_values: dict[int, float] = {}
    reason = ""
    if len(refs) < 2:
        reason = "Gene stability (M) needs at least two reference genes."
    elif len(usable_samples) < 3:
        reason = "Gene stability (M) needs at least three samples with every reference gene."
    else:
        quant = {r: [relative_quantity(eff(r), cells[(cal, r)].mean, cells[(s, r)].mean) for s in usable_samples] for r in refs}
        stability = gene_stability_m(quant)
        order = stability_order(quant)
        if len(refs) >= 4:
            v_values = {n: pairwise_variation_v(quant, order, n) for n in range(3, len(refs))}
        else:
            reason = "V(n/n+1), which says whether another reference gene is worth adding, is defined by the paper from three genes up and needs a fourth to compare with, so it is not shown for " + f"{len(refs)} reference genes."
    return Analysis(settings, cells, tuple(folds), tuple(flags), controls, stability, order, v_values, reason, off, assumed)
