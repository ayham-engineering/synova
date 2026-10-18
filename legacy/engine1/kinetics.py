"""The Ghose-Tyagi batch fermentation ODE and its cardinal-temperature
scaling of the maximum specific growth rate.

See docs/ARCHITECTURE.md ("The mechanistic yield model") for why this is
Ghose-Tyagi (1979) in full - an Andrews/Haldane substrate-inhibition term
combined with linear ethanol inhibition, applied separately to growth and
to ethanol production - and why only `mu_max` is temperature-dependent,
through a cardinal-temperature (Rosso) relation, while the inhibition
parameters are held constant (a stated limitation, not an oversight).

Every numeric parameter used here is looked up from
`engine1.parameters.ENGINE1_PARAMETERS` - nothing is a literal duplicated
from that module.

One collapse of that data into a working number is a modelling choice,
not a citation, and is stated here rather than left implicit:

- **The cardinal temperatures (T_min, T_opt, T_max) are used as the
  midpoint of each cited range.** The Rosso relation needs a single
  triple; no such triple exists in the cited source. Lip et al. (2020)
  report each cardinal temperature as a *range across 13 industrial
  strains*, and each endpoint of that range is itself already an average
  over three independent experiments - so the midpoint used here is a
  stand-in twice over: the middle of a spread of cross-strain averages.
  It is not any one strain's measured cardinal temperature, and no strain
  has been chosen for this project yet (an open decision, not a gap in
  sourcing - see `engine1.parameters.CARDINAL_TEMPERATURE_NOTE`). This
  choice shifts where on the temperature axis the model places its
  optimum, which is exactly why results are reported as relative
  rankings rather than absolute titers (the standing strain-mismatch
  limitation in `engine1.notes`).
"""

from legacy.engine1.parameters import ENGINE1_PARAMETERS

_BY_SYMBOL = {p.symbol: p for p in ENGINE1_PARAMETERS}

def _value(symbol: str) -> float:
    value = _BY_SYMBOL[symbol].value
    assert value is not None, symbol
    return value


MU_MAX_REF = _value("mu_max")
V_MAX = _value("v_max")
KS = _value("Ks")
KS_PRIME = _value("Ks_prime")
OMEGA = _value("omega")
OMEGA_PRIME = _value("omega_prime")
P_CRIT_GROWTH = _value("P_crit_growth")
P_CRIT_PRODUCTION = _value("P_crit_production")
YXS = _value("Yxs")
YPS = _value("Yps")


def _midpoint(symbol: str) -> float:
    """The midpoint of a parameter's cited measured range - a modelling
    choice, not an additional citation. See this module's docstring for
    what that midpoint does and does not represent."""

    measured_range = _BY_SYMBOL[symbol].measured_range
    assert measured_range is not None
    low, high = measured_range
    return (low + high) / 2.0


T_MIN = _midpoint("T_min")
T_OPT = _midpoint("T_opt")
T_MAX = _midpoint("T_max")


def cardinal_temperature_factor(temperature_c: float) -> float:
    """The Rosso cardinal-temperature (CTMI) scaling factor, normalised to
    1.0 at T_opt and 0.0 at or outside [T_min, T_max]."""

    if temperature_c <= T_MIN or temperature_c >= T_MAX:
        return 0.0

    numerator = (temperature_c - T_MAX) * (temperature_c - T_MIN) ** 2
    denominator = (T_OPT - T_MIN) * (
        (T_OPT - T_MIN) * (temperature_c - T_OPT)
        - (T_OPT - T_MAX) * (T_OPT + T_MIN - 2 * temperature_c)
    )
    return numerator / denominator


def growth_max_rate(temperature_c: float) -> float:
    """mu_max at the given temperature, scaled from the Ghose-Tyagi
    reference value through the cardinal-temperature relation."""

    return MU_MAX_REF * cardinal_temperature_factor(temperature_c)


def _haldane_term(sugar_g_per_l: float, ks: float, omega: float) -> float:
    sugar = max(sugar_g_per_l, 0.0)
    return sugar / (ks + sugar + sugar**2 / (ks * omega))


def _linear_inhibition(ethanol_g_per_l: float, p_crit: float) -> float:
    return max(1.0 - ethanol_g_per_l / p_crit, 0.0)


def specific_growth_rate(
    sugar_g_per_l: float, ethanol_g_per_l: float, mu_max: float
) -> float:
    inhibition = _linear_inhibition(ethanol_g_per_l, P_CRIT_GROWTH)
    return mu_max * _haldane_term(sugar_g_per_l, KS, OMEGA) * inhibition


def specific_production_rate(sugar_g_per_l: float, ethanol_g_per_l: float) -> float:
    inhibition = _linear_inhibition(ethanol_g_per_l, P_CRIT_PRODUCTION)
    return V_MAX * _haldane_term(sugar_g_per_l, KS_PRIME, OMEGA_PRIME) * inhibition


def batch_fermentation_rhs(
    _time_hours: float, state: tuple[float, float, float], temperature_c: float
) -> tuple[float, float, float]:
    """dX/dt, dS/dt, dP/dt for a batch fermentation at a fixed temperature."""

    biomass, sugar, ethanol = state
    mu_max = growth_max_rate(temperature_c)
    mu = specific_growth_rate(sugar, ethanol, mu_max)
    v = specific_production_rate(sugar, ethanol)

    d_biomass = mu * biomass
    d_sugar = -(mu / YXS) * biomass - (v / YPS) * biomass
    d_ethanol = v * biomass

    if sugar <= 0.0 and d_sugar < 0.0:
        # The Haldane term already drives growth and production to zero as
        # sugar depletes, but a stiff solver can still overshoot to a small
        # negative sugar value between steps - clamped here so a run never
        # reports sugar going negative or reviving after depletion.
        d_sugar = 0.0
        d_biomass = 0.0
        d_ethanol = 0.0

    return d_biomass, d_sugar, d_ethanol
