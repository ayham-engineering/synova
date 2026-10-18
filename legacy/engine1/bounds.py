"""The enforced search bounds for Engine 1's three decision variables.

Mirrors `engine1/parameters.py`'s citation discipline: each bound is either
`status="verified"` with the citation it was read from, or `status="gap"`
when no cited range has been found yet - never a plausible-looking number
invented to fill the slot. A grid specification is not validated against
these bounds by this ticket (the optimizer that would enforce them arrives
in a later ticket); they are recorded here so the run's notes can echo what
a search would have been allowed to consider.
"""

from dataclasses import dataclass

from legacy.engine1.parameters import CARDINAL_TEMPERATURE_CITATION, ENGINE1_PARAMETERS

T_MIN = next(p for p in ENGINE1_PARAMETERS if p.symbol == "T_min")
T_MAX = next(p for p in ENGINE1_PARAMETERS if p.symbol == "T_max")
assert T_MIN.measured_range is not None
assert T_MAX.measured_range is not None

AHMAD_2021_CITATION = (
    "Ahmad, A., Naqvi, S.A., Jaskani, M.J., Waseem, M., Ali, E., Khan, "
    "I.A., Manzoor, M.F., Siddeeg, A., Aadil, R.M. (2021). \"Efficient "
    "utilization of date palm waste for the bioethanol production "
    "through Saccharomyces cerevisiae strain.\" Food Science & "
    "Nutrition, 9(4), 2066-2074. https://doi.org/10.1002/fsn3.2175"
)


@dataclass(frozen=True)
class DecisionVariableBounds:
    """The enforced search range for one of the optimizer's three inputs."""

    variable: str
    unit: str
    status: str  # "verified" or "gap"
    low: float | None
    high: float | None
    citation: str
    short_citation: str
    reference_id: str
    note: str


DECISION_VARIABLE_BOUNDS: list[DecisionVariableBounds] = [
    DecisionVariableBounds(
        variable="temperature_c",
        unit="°C",
        status="verified",
        low=T_MIN.measured_range[0],
        high=T_MAX.measured_range[1],
        citation=CARDINAL_TEMPERATURE_CITATION,
        short_citation="Lip et al. 2020, Table 1",
        reference_id="lip-2020",
        note=(
            "Bounded to the full span between the lowest reported minimum "
            "cardinal temperature and the highest reported maximum cardinal "
            "temperature across the 13 industrial strains in Table 1 - the "
            "range over which growth is cited to occur at all. Growth "
            "cannot be modelled outside T_min/T_max, so a search outside "
            "this span would report on a temperature this parameter set "
            "cannot speak to."
        ),
    ),
    DecisionVariableBounds(
        variable="inoculum_percent",
        unit="% (v/v)",
        status="verified",
        low=5.0,
        high=50.0,
        citation=AHMAD_2021_CITATION,
        short_citation="Ahmad et al. 2021, Table 2",
        reference_id="ahmad-2021",
        note=(
            "Bounded to the range Ahmad et al. (2021) themselves tested in "
            "their own inoculum trial (Table 2: 5-50%), the paper's own "
            "result rather than a secondhand Azhar et al. (2017) figure - "
            "see docs/research/engine1-kinetic-parameters-sourcing.md #5."
        ),
    ),
    DecisionVariableBounds(
        variable="initial_sugar_g_per_100g",
        unit="g/100g",
        status="gap",
        low=None,
        high=None,
        citation=AHMAD_2021_CITATION,
        short_citation="Ahmad et al. 2021",
        reference_id="ahmad-2021",
        note=(
            "GAP: Ahmad et al. (2021) report an initial sugar concentration "
            "of 38 g/100g only inside their own citation to Azhar et al. "
            "(2017) - they did not run their own trial over a range of "
            "sugar concentrations, so no cited measurement range exists to "
            "enforce here. Per this project's rule, an unsourced bound is "
            "recorded as an explicit gap rather than filled with a "
            "plausible-looking number. See "
            "docs/research/engine1-kinetic-parameters-sourcing.md #5."
        ),
    ),
]


def bounds_for(variable: str) -> DecisionVariableBounds:
    return next(b for b in DECISION_VARIABLE_BOUNDS if b.variable == variable)
