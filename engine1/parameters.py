"""Kinetic parameter set behind Engine 1's mechanistic yield model.

Every parameter below is inspectable data, not a literal buried in the
solver, mirroring how Layer 3 holds its GO terms as data with caveats
(engine2/layers.py). A teammate who does not read Python can open this
file and check every number against its citation.

Each `KineticParameter` carries its own citation - not a paper-level
reference, but the specific table/figure, strain and substrate the value
was read from, plus the range over which it was measured (this range is
what later sets the optimizer's hard bounds).

**No value here is fitted, adjusted, or calibrated against this
project's own yield measurements.**

Full sourcing notes, including every source checked and where each
paywall or abstract-only page was hit, are in
docs/research/engine1-kinetic-parameters-sourcing.md. That document is
the record of the search; this file is the data the model would use.

Where a parameter could not be verified against a primary source's full
text (as opposed to its abstract), `value` is `None` and `status` is
`"gap"` - per this project's rule that an unsourced parameter is recorded
as an explicit gap, never filled with a plausible-looking number.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class KineticParameter:
    """One cited number (or one explicit gap) behind the yield model."""

    name: str
    symbol: str
    status: str  # "verified" or "gap"
    unit: str
    value: float | None
    measured_range: tuple[float, float] | None
    citation: str
    source_location: str
    strain: str
    substrate: str
    note: str


GHOSE_TYAGI_CITATION = (
    "Ghose, T.K. and Tyagi, R.D. (1979). \"Rapid ethanol fermentation of "
    "cellulose hydrolysate. II. Product and substrate inhibition and "
    "optimization of fermentor design.\" Biotechnology and Bioengineering, "
    "21(8), 1401-1420. https://doi.org/10.1002/bit.260210808"
)

GHOSE_TYAGI_GAP_NOTE = (
    "GAP: the model form (linear ethanol inhibition, mu = mu_max*(1 - P/Pm)) "
    "and the citation are confirmed real and widely reused, but the fitted "
    "numeric value could not be read from an accessible full-text table. "
    "Wiley (publisher) and the OSTI ETDEWEB mirror both serve abstract only; "
    "an Academia.edu upload returned HTTP 403 (login-gated); an IntechOpen "
    "open-access review cites this paper in its own parameter table but the "
    "specific cell attributed to it could not be confirmed. Needs "
    "institutional journal access or interlibrary loan before this value can "
    "be entered. See docs/research/engine1-kinetic-parameters-sourcing.md #1."
)

LUEDEKING_PIRET_CANDIDATE_CITATION = (
    "Ji, M., Miao, Y., Chen, J.Y., You, Y., Liu, F., Xu, L. (2016). "
    "\"Growth characteristics of freeze-tolerant baker's yeast Saccharomyces "
    "cerevisiae AFY in aerobic batch culture.\" SpringerPlus, 5, 503. "
    "https://doi.org/10.1186/s40064-016-2151-3 (open access, PMC4842200)"
)

LUEDEKING_PIRET_GAP_NOTE = (
    "GAP: no molasses/date-syrup-specific Luedeking-Piret fit with classic, "
    "non-negative alpha (g ethanol/g biomass) and beta (g ethanol/g "
    "biomass/h) was found and verified. One open-access, full-text-verified "
    "candidate exists (Ji et al. 2016, Table 2 / Eq. 4: "
    "mu_E1 = 5.67*mu_C1 - 1.72), but it is fitted on glucose under aerobic "
    "conditions, between two specific-rate terms rather than the classic "
    "growth/non-growth-associated ethanol-production form, and beta is "
    "negative - so it is not a drop-in numeric match and is not entered as "
    "this parameter's value. See "
    "docs/research/engine1-kinetic-parameters-sourcing.md #2."
)

YIELD_GAP_NOTE = (
    "GAP: an open-access molasses fermentation paper was verified "
    "full-text (El-Gendy et al. 2013, PMC3810320, sugarcane molasses, "
    "S. cerevisiae Y-39) but on direct read it reports only ethanol titer "
    "under RSM-optimized conditions, not a biomass or substrate-normalized "
    "yield coefficient. A commonly-repeated figure (Yx/s approx. 0.16-0.495, "
    "Yp/s approx. 0.225-0.3) could not be traced to any specific table this "
    "session could open, and per project rule is not reported as a verified "
    "number. See docs/research/engine1-kinetic-parameters-sourcing.md #3."
)

CARDINAL_TEMPERATURE_CITATION = (
    "Lip, K.Y.F., Garcia-Rios, E., Costa, C.E., Guillamon, J.M., Domingues, "
    "L., Teixeira, J., van Gulik, W.M. (2020). \"Selection and subsequent "
    "physiological characterisation of industrial Saccharomyces cerevisiae "
    "strains during continuous growth at sub- and supra-optimal "
    "temperatures.\" bioRxiv preprint. "
    "https://doi.org/10.1101/2020.01.30.926709 (open access)"
)

EL_GENDY_CITATION = (
    "El-Gendy, N.S., Madian, H.R., Abu Amr, S.S. (2013). \"Design "
    "and Optimization of a Process for Sugarcane Molasses "
    "Fermentation by Saccharomyces cerevisiae Using Response "
    "Surface Methodology.\" International Journal of Microbiology, "
    "2013, 815631. https://doi.org/10.1155/2013/815631 (open "
    "access, PMC3810320 - does not report this coefficient)"
)

CARDINAL_TEMPERATURE_NOTE = (
    "Verified from Table 1 (average values across 13 industrial strains, "
    "three independent experiments each), fitted under a cardinal-"
    "temperature (Rosso-form) model. Reported as a range across strains, "
    "not a single fitted triple for one strain - no strain has been chosen "
    "for this project's model yet, so this is an open decision, not a gap in "
    "sourcing. The model form itself traces to Rosso, Lobry & Flandrois "
    "(1993, J. Theor. Biol. 162(4):447-463, "
    "https://doi.org/10.1006/jtbi.1993.1099), confirmed to exist but not "
    "independently opened (paywalled) - no numeric value here is attributed "
    "to Rosso 1993 itself. See "
    "docs/research/engine1-kinetic-parameters-sourcing.md #4."
)

CARDINAL_TEMPERATURE_TOPT_NOTE = CARDINAL_TEMPERATURE_NOTE + (
    " mu_opt across these strains was reported as 0.30-0.46 h^-1."
)

ENGINE1_PARAMETERS: list[KineticParameter] = [
    KineticParameter(
        name="Maximum specific growth rate",
        symbol="mu_max",
        status="gap",
        unit="h^-1",
        value=None,
        measured_range=None,
        citation=GHOSE_TYAGI_CITATION,
        source_location="GAP - not verifiable from an accessible full-text table",
        strain="Saccharomyces cerevisiae NRRL-Y-132",
        substrate="Cellulose hydrolysate",
        note=GHOSE_TYAGI_GAP_NOTE,
    ),
    KineticParameter(
        name="Half-saturation constant for lumped total sugar",
        symbol="Ks",
        status="gap",
        unit="g/L",
        value=None,
        measured_range=None,
        citation=GHOSE_TYAGI_CITATION,
        source_location="GAP - not verifiable from an accessible full-text table",
        strain="Saccharomyces cerevisiae NRRL-Y-132",
        substrate="Cellulose hydrolysate",
        note=GHOSE_TYAGI_GAP_NOTE,
    ),
    KineticParameter(
        name="Critical ethanol concentration (linear growth inhibition)",
        symbol="P_crit",
        status="gap",
        unit="g/L",
        value=None,
        measured_range=None,
        citation=GHOSE_TYAGI_CITATION,
        source_location="GAP - not verifiable from an accessible full-text table",
        strain="Saccharomyces cerevisiae NRRL-Y-132",
        substrate="Cellulose hydrolysate",
        note=GHOSE_TYAGI_GAP_NOTE,
    ),
    KineticParameter(
        name="Luedeking-Piret growth-associated coefficient",
        symbol="alpha",
        status="gap",
        unit="g ethanol / g biomass",
        value=None,
        measured_range=None,
        citation=LUEDEKING_PIRET_CANDIDATE_CITATION,
        source_location="Table 2 / Eq. 4 (candidate only, wrong substrate/form - not entered)",
        strain="Saccharomyces cerevisiae AFY",
        substrate="Glucose (aerobic batch, not molasses/date syrup)",
        note=LUEDEKING_PIRET_GAP_NOTE,
    ),
    KineticParameter(
        name="Luedeking-Piret non-growth-associated coefficient",
        symbol="beta",
        status="gap",
        unit="g ethanol / (g biomass . h)",
        value=None,
        measured_range=None,
        citation=LUEDEKING_PIRET_CANDIDATE_CITATION,
        source_location="Table 2 / Eq. 4 (candidate only, wrong substrate/form - not entered)",
        strain="Saccharomyces cerevisiae AFY",
        substrate="Glucose (aerobic batch, not molasses/date syrup)",
        note=LUEDEKING_PIRET_GAP_NOTE,
    ),
    KineticParameter(
        name="Biomass yield coefficient",
        symbol="Yxs",
        status="gap",
        unit="g biomass / g sugar",
        value=None,
        measured_range=None,
        citation=EL_GENDY_CITATION,
        source_location="GAP - verified paper does not report this coefficient",
        strain="Saccharomyces cerevisiae Y-39",
        substrate="Sugarcane molasses (18%)",
        note=YIELD_GAP_NOTE,
    ),
    KineticParameter(
        name="Ethanol yield coefficient",
        symbol="Yps",
        status="gap",
        unit="g ethanol / g sugar",
        value=None,
        measured_range=None,
        citation=EL_GENDY_CITATION,
        source_location="GAP - verified paper does not report this coefficient",
        strain="Saccharomyces cerevisiae Y-39",
        substrate="Sugarcane molasses (18%)",
        note=YIELD_GAP_NOTE,
    ),
    KineticParameter(
        name="Minimum cardinal temperature for growth",
        symbol="T_min",
        status="verified",
        unit="degrees C",
        value=None,
        measured_range=(1.0, 8.0),
        citation=CARDINAL_TEMPERATURE_CITATION,
        source_location="Table 1 (average across 13 industrial strains)",
        strain="13 industrial S. cerevisiae strains (incl. ADY5, Ethanol Red, CEN.PK113-7D)",
        substrate="Defined/synthetic medium, continuous (chemostat) culture",
        note=CARDINAL_TEMPERATURE_NOTE,
    ),
    KineticParameter(
        name="Optimum cardinal temperature for growth",
        symbol="T_opt",
        status="verified",
        unit="degrees C",
        value=None,
        measured_range=(29.0, 35.0),
        citation=CARDINAL_TEMPERATURE_CITATION,
        source_location="Table 1 (average across 13 industrial strains)",
        strain="13 industrial S. cerevisiae strains (incl. ADY5, Ethanol Red, CEN.PK113-7D)",
        substrate="Defined/synthetic medium, continuous (chemostat) culture",
        note=CARDINAL_TEMPERATURE_TOPT_NOTE,
    ),
    KineticParameter(
        name="Maximum cardinal temperature for growth",
        symbol="T_max",
        status="verified",
        unit="degrees C",
        value=None,
        measured_range=(39.0, 41.0),
        citation=CARDINAL_TEMPERATURE_CITATION,
        source_location="Table 1 (average across 13 industrial strains)",
        strain="13 industrial S. cerevisiae strains (incl. ADY5, Ethanol Red, CEN.PK113-7D)",
        substrate="Defined/synthetic medium, continuous (chemostat) culture",
        note=CARDINAL_TEMPERATURE_NOTE,
    ),
]


@dataclass(frozen=True)
class ValidationTarget:
    """The published date-waste fermentation optimum the optimizer is
    later checked against - a fixed target it cannot drift against.

    The informal label "Ahmad 2021" used in prior project conversation
    was explicitly not to be trusted without verification. It has now
    been checked against the paper itself: the paper is real, but on a
    full-text read only three of its five reported conditions are its
    own independent experimental result. `temperature_c`,
    `inoculum_percent` and `duration_range_hours` each come from this
    paper's own Table/Figure. `ph` and `initial_sugar_g_per_100g` appear
    in the paper only inside a citation to Azhar et al. (2017) - Ahmad
    2021 never independently measured or tested either. This project's
    own domain notes already flag the Azhar 2017 review as internally
    contradictory and not to be trusted on its own, so a validation test
    must not rely on these two secondhand values. Each field below
    carries its own `independently_verified` flag for exactly this
    reason - see `docs/SOURCES.md` for the full citation-chain record.
    """

    citation: str
    doi: str
    open_access_url: str
    temperature_c: float
    temperature_independently_verified: bool
    ph: tuple[float, float]
    ph_independently_verified: bool
    duration_hours: float
    duration_range_hours: tuple[float, float]
    duration_independently_verified: bool
    initial_sugar_g_per_100g: float
    initial_sugar_independently_verified: bool
    inoculum_percent: float
    inoculum_independently_verified: bool
    reported_ethanol_yield_percent_v_v: float
    note: str

    def independently_verified_fields(self) -> set[str]:
        """The subset of this target usable in a validation test without
        inheriting an unverified secondhand citation."""
        flags = {
            "temperature_c": self.temperature_independently_verified,
            "ph": self.ph_independently_verified,
            "duration_range_hours": self.duration_independently_verified,
            "initial_sugar_g_per_100g": self.initial_sugar_independently_verified,
            "inoculum_percent": self.inoculum_independently_verified,
        }
        return {field for field, verified in flags.items() if verified}


DATE_WASTE_VALIDATION_TARGET = ValidationTarget(
    citation=(
        "Ahmad, A., Naqvi, S.A., Jaskani, M.J., Waseem, M., Ali, E., Khan, "
        "I.A., Manzoor, M.F., Siddeeg, A., Aadil, R.M. (2021). \"Efficient "
        "utilization of date palm waste for the bioethanol production "
        "through Saccharomyces cerevisiae strain.\" Food Science & "
        "Nutrition, 9(4), 2066-2074."
    ),
    doi="10.1002/fsn3.2175",
    open_access_url="https://pmc.ncbi.nlm.nih.gov/articles/PMC8020936/",
    temperature_c=30.0,
    temperature_independently_verified=True,
    ph=(4.0, 4.5),
    ph_independently_verified=False,
    duration_hours=72.0,
    duration_range_hours=(36.0, 72.0),
    duration_independently_verified=True,
    initial_sugar_g_per_100g=38.0,
    initial_sugar_independently_verified=False,
    inoculum_percent=25.0,
    inoculum_independently_verified=True,
    reported_ethanol_yield_percent_v_v=15.0,
    note=(
        "The paper itself (Ahmad et al. 2021) is real and correctly "
        "labeled - verified by direct full-text read at PMC8020936 (open "
        "access, Food Science & Nutrition is a Wiley open-access journal). "
        "BUT a second full-text pass found that only three of its five "
        "reported conditions are this paper's own independent result: "
        "30 C is the authors' own temperature trial (their Table/Figure 1, "
        "'the ethanol yield was maximum at 30C'); 25% inoculum is the "
        "authors' own inoculum trial (Table 2, 5-50% tested, '25% "
        "inoculum was observed as an appropriate concentration'); the "
        "36-72 h active window is the authors' own observation ('no "
        "consumption after 72 hr'). pH 4-4.5 and the 38 g/100g sugar "
        "figure appear ONLY inside the paper's own citation to Azhar et "
        "al. (2017) ('Appropriate temperature (30C), pH (4.5), "
        "fermentation time (36-72 hr) ... sugar concentration (38 g/100 "
        "g), and inoculum size (25%) resulted in maximum ethanol yield') "
        "- Ahmad et al. never independently measured or tested either "
        "value themselves; their own method fixed pH at 4 by adding "
        "sulfuric acid rather than testing it as a variable. This "
        "project's own sourcing notes already flag the Azhar 2017 review "
        "as internally contradictory, so pH and initial sugar concentration "
        "must NOT be attributed to Ahmad 2021 nor used as verified "
        "validation-target values from this citation. A validation test "
        "(issue #18) must be narrowed to the three independently-verified "
        "values only - see `independently_verified_fields()` above. 30 C "
        "sits inside the cardinal-temperature Topt range verified above "
        "(29-35 C), so this target is inside the range where the "
        "temperature relation is entitled to speak. Full citation-chain "
        "record in docs/SOURCES.md; sourcing notes in "
        "docs/research/engine1-kinetic-parameters-sourcing.md #5."
    ),
)


def gaps() -> list[KineticParameter]:
    """The parameters still needing a primary-source value."""
    return [p for p in ENGINE1_PARAMETERS if p.status == "gap"]


def verified() -> list[KineticParameter]:
    """The parameters with a citation-backed value or range in hand."""
    return [p for p in ENGINE1_PARAMETERS if p.status == "verified"]
