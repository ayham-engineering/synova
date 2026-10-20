"""The genes offered as a starting point: this team's RT-qPCR panel and the yeast reference genes of Teste et al. (2009).

The panel is ported from synova-v7, the team's browser prototype (data/config/genes.json), credit iGEM Team Al-Nahrain-IRAQ 2026,
Apache-2.0; its systematic names are the R64 names of the genes, which any lab can check on SGD. The reference genes ALG9, TAF10 and
UBC6 are three of the genes that Teste et al. (2009, BMC Molecular Biology 10:99, doi:10.1186/1471-2199-10-99) report as stable reference genes
for Saccharomyces cerevisiae: the abstract, read on 2026-10-20, says that with the algorithm geNorm "ALG9, TAF10, TFC1 and UBC6 turned out to be genes
whose expression remained stable". Only the abstract was read for this repository. The prototype's panel names ALG9, TAF10 and UBC6 as its reference genes. Nothing here limits
what a lab can enter: every list is a preset, never a rule.
"""

from __future__ import annotations

# (symbol, systematic name on R64, role in the panel)
TEAM_PANEL = (
    ("PDC1", "YLR044C", "ethanol pathway: the main pyruvate decarboxylase"),
    ("ADH1", "YOL086C", "ethanol pathway: the main fermentative alcohol dehydrogenase"),
    ("GPD1", "YDL022W", "glycerol by-product: glycerol synthesis, responds to osmotic stress"),
    ("GPD2", "YOL059W", "glycerol by-product: the second glycerol-3-phosphate dehydrogenase"),
    ("SSK1", "YLR006C", "osmotic signalling (the HOG pathway)"),
    ("HXT1", "YHR094C", "sugar uptake: a low-affinity glucose transporter"),
    ("HXT7", "YDR342C", "sugar uptake: a high-affinity glucose transporter"),
    ("ALD6", "YPL061W", "acetate formation"),
)
TESTE_REFERENCE_GENES = (
    ("ALG9", "YNL219C", "reference gene reported stable by Teste et al. 2009"),
    ("TAF10", "YDR167W", "reference gene reported stable by Teste et al. 2009"),
    ("UBC6", "YER100W", "reference gene reported stable by Teste et al. 2009"),
)
PRESET_NAMES = ("team",)


def preset_genes(name: str) -> tuple[tuple[str, str, str], ...]:
    if name != "team":
        raise KeyError(name)
    return TEAM_PANEL + TESTE_REFERENCE_GENES


def reference_symbols() -> list[str]:
    return [symbol for symbol, _, _ in TESTE_REFERENCE_GENES]
