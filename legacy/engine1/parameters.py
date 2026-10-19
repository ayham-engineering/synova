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

from process_context import PROCESS_FRAMING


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

GHOSE_TYAGI_SOURCE_LOCATION = (
    "Final numerical parameter summary (combined growth/production model, "
    "eqs. 8-9), read from the paper's own full text"
)

GHOSE_TYAGI_VERIFIED_NOTE = (
    "VERIFIED: read directly from the paper's own full text (not an "
    "abstract or a citing review) - see "
    "docs/research/engine1-kinetic-parameters-sourcing.md #1. The paper's "
    "actual model (eqs. 8-9) combines substrate inhibition of the Andrews/"
    "Haldane form (S / (Ks + S + S^2/(Ks*omega))) with linear ethanol "
    "inhibition (1 - P/Pcrit), applied separately to growth (mu, mu_max, "
    "Ks, omega, P_crit_growth) and to ethanol production (v, v_max, "
    "Ks_prime, omega_prime, P_crit_production) - richer than the "
    "plain linear-ethanol-only subset this project originally scoped, and "
    "adopted here in full rather than as a simplified subset, since the "
    "substrate-inhibition term is what lets the model represent a stall "
    "before the sugar is used up (the Round 1 stuck-fermentation concern). "
    "This replaces the separate Luedeking-Piret alpha/beta parameters "
    "previously scoped for ethanol production: Ghose-Tyagi's own v/v_max "
    "relation plays that role instead, so alpha/beta are dropped rather "
    "than left as a parallel unused gap."
)

GHOSE_TYAGI_STRAIN_SUBSTRATE_NOTE = (
    "Strain (Saccharomyces cerevisiae NRRL-Y-132) and substrate (bagasse "
    "hydrolysate, a mixed-sugar lignocellulosic hydrolysate) both differ "
    "from this project's own strain (not yet chosen) and substrate "
    f"({PROCESS_FRAMING}) - the same standing strain/substrate-mismatch "
    "caveat already carried by the cardinal-temperature parameters, stated in full in "
    "every run's notes."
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
    "access, PMC3810320 - checked as a Yxs/Yps candidate, does not "
    "report either coefficient; superseded by the verified Ghose-Tyagi "
    "1979 values below)"
)

CARDINAL_TEMPERATURE_NOTE = (
    "Verified from Table 1 of Lip et al. (2020): each of the 13 strains' own "
    "fitted values, each from three independent fits, under a cardinal-"
    "temperature (Rosso-form) model fitted to growth in aerobic "
    "microtiter plates on 7.5 g/L glucose. The retired engine used the "
    "MIDPOINT of the ranges across strains, a modelling choice rather than "
    "a citation. That choice was a mistake of reading: Table 1 does give a "
    "single fitted triple for CEN.PK113-7D, which the replacement Engine 1 "
    "uses (found when the paper was re-read for ticket 06). The model form "
    "itself traces to Rosso, Lobry & Flandrois "
    "(1993, J. Theor. Biol. 162(4):447-463, "
    "https://doi.org/10.1006/jtbi.1993.1099), confirmed to exist but not "
    "independently opened (paywalled) - no numeric value here is attributed "
    "to Rosso 1993 itself. See "
    "docs/research/engine1-kinetic-parameters-sourcing.md #4. "
    "In this retired engine the model (engine1/kinetics.py) uses the "
    "MIDPOINT of the range as its working value. That midpoint is a "
    "stand-in twice over - the middle of a spread across strains - and is "
    "not any one strain's measured cardinal temperature. It is recorded "
    "as a modelling choice rather than written into `value` above, which "
    "stays None."
)

CARDINAL_TEMPERATURE_TOPT_NOTE = CARDINAL_TEMPERATURE_NOTE + (
    " mu_opt across these strains was reported as 0.30-0.46 h^-1."
)

ENGINE1_PARAMETERS: list[KineticParameter] = [
    KineticParameter(
        name="Maximum specific growth rate (at S, P -> favourable)",
        symbol="mu_max",
        status="verified",
        unit="h^-1",
        value=0.4,
        measured_range=None,
        citation=GHOSE_TYAGI_CITATION,
        source_location=GHOSE_TYAGI_SOURCE_LOCATION,
        strain="Saccharomyces cerevisiae NRRL-Y-132",
        substrate="Bagasse hydrolysate",
        note=GHOSE_TYAGI_VERIFIED_NOTE + " " + GHOSE_TYAGI_STRAIN_SUBSTRATE_NOTE,
    ),
    KineticParameter(
        name="Maximum specific ethanol production rate (at S, P -> favourable)",
        symbol="v_max",
        status="verified",
        unit="h^-1",
        value=1.4,
        measured_range=None,
        citation=GHOSE_TYAGI_CITATION,
        source_location=GHOSE_TYAGI_SOURCE_LOCATION,
        strain="Saccharomyces cerevisiae NRRL-Y-132",
        substrate="Bagasse hydrolysate",
        note=GHOSE_TYAGI_VERIFIED_NOTE + " " + GHOSE_TYAGI_STRAIN_SUBSTRATE_NOTE,
    ),
    KineticParameter(
        name="Substrate half-saturation constant for growth",
        symbol="Ks",
        status="verified",
        unit="g/L",
        value=0.476,
        measured_range=None,
        citation=GHOSE_TYAGI_CITATION,
        source_location=GHOSE_TYAGI_SOURCE_LOCATION,
        strain="Saccharomyces cerevisiae NRRL-Y-132",
        substrate="Bagasse hydrolysate",
        note=GHOSE_TYAGI_VERIFIED_NOTE + " " + GHOSE_TYAGI_STRAIN_SUBSTRATE_NOTE,
    ),
    KineticParameter(
        name="Substrate half-saturation constant for ethanol production",
        symbol="Ks_prime",
        status="verified",
        unit="g/L",
        value=0.666,
        measured_range=None,
        citation=GHOSE_TYAGI_CITATION,
        source_location=GHOSE_TYAGI_SOURCE_LOCATION,
        strain="Saccharomyces cerevisiae NRRL-Y-132",
        substrate="Bagasse hydrolysate",
        note=GHOSE_TYAGI_VERIFIED_NOTE + " " + GHOSE_TYAGI_STRAIN_SUBSTRATE_NOTE,
    ),
    KineticParameter(
        name="Substrate inhibition constant for growth",
        symbol="omega",
        status="verified",
        unit="dimensionless",
        value=427.5,
        measured_range=None,
        citation=GHOSE_TYAGI_CITATION,
        source_location=GHOSE_TYAGI_SOURCE_LOCATION,
        strain="Saccharomyces cerevisiae NRRL-Y-132",
        substrate="Bagasse hydrolysate",
        note=GHOSE_TYAGI_VERIFIED_NOTE + " " + GHOSE_TYAGI_STRAIN_SUBSTRATE_NOTE,
    ),
    KineticParameter(
        name="Substrate inhibition constant for ethanol production",
        symbol="omega_prime",
        status="verified",
        unit="dimensionless",
        value=455.0,
        measured_range=None,
        citation=GHOSE_TYAGI_CITATION,
        source_location=GHOSE_TYAGI_SOURCE_LOCATION,
        strain="Saccharomyces cerevisiae NRRL-Y-132",
        substrate="Bagasse hydrolysate",
        note=GHOSE_TYAGI_VERIFIED_NOTE + " " + GHOSE_TYAGI_STRAIN_SUBSTRATE_NOTE,
    ),
    KineticParameter(
        name="Critical ethanol concentration (linear growth inhibition)",
        symbol="P_crit_growth",
        status="verified",
        unit="g/L",
        value=87.0,
        measured_range=None,
        citation=GHOSE_TYAGI_CITATION,
        source_location=GHOSE_TYAGI_SOURCE_LOCATION,
        strain="Saccharomyces cerevisiae NRRL-Y-132",
        substrate="Bagasse hydrolysate",
        note=GHOSE_TYAGI_VERIFIED_NOTE + " " + GHOSE_TYAGI_STRAIN_SUBSTRATE_NOTE,
    ),
    KineticParameter(
        name="Critical ethanol concentration (linear production inhibition)",
        symbol="P_crit_production",
        status="verified",
        unit="g/L",
        value=114.0,
        measured_range=None,
        citation=GHOSE_TYAGI_CITATION,
        source_location=GHOSE_TYAGI_SOURCE_LOCATION,
        strain="Saccharomyces cerevisiae NRRL-Y-132",
        substrate="Bagasse hydrolysate",
        note=GHOSE_TYAGI_VERIFIED_NOTE + " " + GHOSE_TYAGI_STRAIN_SUBSTRATE_NOTE,
    ),
    KineticParameter(
        name="Biomass yield coefficient",
        symbol="Yxs",
        status="verified",
        unit="g biomass / g sugar",
        value=0.09,
        measured_range=None,
        citation=GHOSE_TYAGI_CITATION,
        source_location=GHOSE_TYAGI_SOURCE_LOCATION,
        strain="Saccharomyces cerevisiae NRRL-Y-132",
        substrate="Bagasse hydrolysate",
        note=(
            GHOSE_TYAGI_VERIFIED_NOTE + " " + GHOSE_TYAGI_STRAIN_SUBSTRATE_NOTE
            + " El-Gendy et al. (2013) was checked earlier as a candidate "
            "source for this coefficient and does not report it - see "
            "EL_GENDY_CITATION above and "
            "docs/research/engine1-kinetic-parameters-sourcing.md #3."
        ),
    ),
    KineticParameter(
        name="Ethanol yield coefficient",
        symbol="Yps",
        status="verified",
        unit="g ethanol / g sugar",
        value=0.47,
        measured_range=None,
        citation=GHOSE_TYAGI_CITATION,
        source_location=GHOSE_TYAGI_SOURCE_LOCATION,
        strain="Saccharomyces cerevisiae NRRL-Y-132",
        substrate="Bagasse hydrolysate",
        note=(
            GHOSE_TYAGI_VERIFIED_NOTE + " " + GHOSE_TYAGI_STRAIN_SUBSTRATE_NOTE
            + " El-Gendy et al. (2013) was checked earlier as a candidate "
            "source for this coefficient and does not report it - see "
            "EL_GENDY_CITATION above and "
            "docs/research/engine1-kinetic-parameters-sourcing.md #3."
        ),
    ),
    KineticParameter(
        name="Minimum cardinal temperature for growth",
        symbol="T_min",
        status="verified",
        unit="°C",
        value=None,
        measured_range=(1.0, 8.0),
        citation=CARDINAL_TEMPERATURE_CITATION,
        source_location="Table 1 (the 13 strains' fitted values; the ranges are given in Results 3.1)",
        strain="13 industrial S. cerevisiae strains (incl. ADY5, Ethanol Red, CEN.PK113-7D)",
        substrate="Defined/synthetic medium with 7.5 g/L glucose, aerobic microtiter-plate cultures",
        note=CARDINAL_TEMPERATURE_NOTE,
    ),
    KineticParameter(
        name="Optimum cardinal temperature for growth",
        symbol="T_opt",
        status="verified",
        unit="°C",
        value=None,
        measured_range=(29.0, 35.0),
        citation=CARDINAL_TEMPERATURE_CITATION,
        source_location="Table 1 (the 13 strains' fitted values; the ranges are given in Results 3.1)",
        strain="13 industrial S. cerevisiae strains (incl. ADY5, Ethanol Red, CEN.PK113-7D)",
        substrate="Defined/synthetic medium with 7.5 g/L glucose, aerobic microtiter-plate cultures",
        note=CARDINAL_TEMPERATURE_TOPT_NOTE,
    ),
    KineticParameter(
        name="Maximum cardinal temperature for growth",
        symbol="T_max",
        status="verified",
        unit="°C",
        value=None,
        measured_range=(39.0, 41.0),
        citation=CARDINAL_TEMPERATURE_CITATION,
        source_location="Table 1 (the 13 strains' fitted values; the ranges are given in Results 3.1)",
        strain="13 industrial S. cerevisiae strains (incl. ADY5, Ethanol Red, CEN.PK113-7D)",
        substrate="Defined/synthetic medium with 7.5 g/L glucose, aerobic microtiter-plate cultures",
        note=CARDINAL_TEMPERATURE_NOTE,
    ),
]


@dataclass(frozen=True)
class ValidationTarget:
    """The published date-waste fermentation optimum the optimizer is
    later checked against - a fixed target it cannot drift against.

    This is a target-application check (see
    `process_context.PROCESS_FRAMING`): does the model rank conditions
    sensibly on the substrate SYNOVA is aimed at.

    The informal label "Ahmad 2021" used in prior project conversation
    was explicitly not to be trusted without verification. It has now
    been checked against the paper itself: the paper is real, but on a
    full-text read only three of its five reported conditions are its
    own independent experimental result. `temperature_c`,
    `inoculum_percent` and `duration_range_hours` each come from this
    paper's own Table/Figure. `ph` and `initial_sugar_g_per_100g` appear
    in the paper only inside a citation to Azhar et al. (2017) - Ahmad
    2021 never independently measured or tested either, and this project
    has not read Azhar et al. (2017), so a validation test must not rely
    on these two secondhand values. Each field below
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
        "project has not read Azhar et al. (2017), so pH and initial sugar "
        "concentration "
        "must NOT be attributed to Ahmad 2021 nor used as verified "
        "validation-target values from this citation. A validation test "
        "(issue #18) must be narrowed to the three independently-verified "
        "values only - see `independently_verified_fields()` above. 30 C "
        "sits inside the cited cardinal-temperature Topt range (29-35 C); "
        "that range was measured on growth rate in aerobic microtiter plates, so it does "
        "not make the model valid at 30 C. The check fails "
        "(docs/ENGINEERING_v2.md cycles 19-20). Full citation-chain "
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
