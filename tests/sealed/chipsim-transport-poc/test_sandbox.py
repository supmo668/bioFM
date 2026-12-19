"""The two-compartment transport sandbox (R4, A&D §5.2, §A3 for the barrier provenance).

The invariants here are the ones §5.2 says a sealed suite can assert without knowing the
implementation: mass conserved, relaxation toward equilibrium, higher Papp equilibrating
sooner, zero Papp meaning no transport. Two of them are written specifically against a
*plausible* wrong implementation rather than a missing one:

- conservation asserted on **concentration** instead of amount. With unequal apical and
  basolateral volumes — which is what a Transwell is — concentration is not conserved, so the
  obvious assertion is wrong in the direction that hides a leak (AM-1);
- an efflux propensity that is accepted and then ignored, which leaves every shape test green
  and makes the efflux head decorative.

The geometry below is fixture geometry, tagged `assumed` with a width, exactly as the contract
requires of a number nobody cited.
"""

from __future__ import annotations

import numpy as np
import pytest

from chipsim_transport.provenance import ProvenanceError, assumed
from chipsim_transport.sandbox.barrier import BarrierParams
from chipsim_transport.sandbox.transport import TransportTrace, simulate

WIDTH = "fixture geometry, +/- 50%"
NUMERIC_FIELDS = ("area_cm2", "volume_apical_ml", "volume_basolateral_ml")


def barrier(*, area=1.12, v_a=0.5, v_b=1.5, drop: str | None = None) -> BarrierParams:
    provenance = {
        name: assumed("sealed-suite fixture", WIDTH) for name in NUMERIC_FIELDS if name != drop
    }
    return BarrierParams(
        area_cm2=area,
        volume_apical_ml=v_a,
        volume_basolateral_ml=v_b,
        provenance=provenance,
    )


def run(papp: float, *, efflux: float = 0.0, duration: float = 2.0e5, dt: float = 50.0, dose: float = 10.0,
        bar: BarrierParams | None = None) -> TransportTrace:
    return simulate(
        papp,
        efflux,
        bar if bar is not None else barrier(),
        dose_uM=dose,
        duration_s=duration,
        dt_s=dt,
    )


# ── Barrier parameters carry provenance (§A3, D-3) ───────────────────────────


@pytest.mark.parametrize("field", NUMERIC_FIELDS)
def test_r4_an_untagged_barrier_parameter_is_refused(field: str) -> None:
    """Every numeric field needs its own entry: geometry is a number somebody must own."""
    with pytest.raises(ProvenanceError):
        barrier(drop=field)


def test_r4_a_fully_tagged_barrier_is_accepted() -> None:
    params = barrier()
    assert set(params.provenance) >= set(NUMERIC_FIELDS)
    assert params.area_cm2 == 1.12


# ── The trace ────────────────────────────────────────────────────────────────


def test_r4_the_trace_is_a_time_course_over_three_aligned_series() -> None:
    trace = run(1.0e-5)
    assert len(trace.times_s) == len(trace.c_apical) == len(trace.c_basolateral)
    assert len(trace.times_s) > 1
    assert trace.times_s[0] == pytest.approx(0.0)
    assert all(b > a for a, b in zip(trace.times_s, trace.times_s[1:]))


def test_r4_the_dose_starts_apical() -> None:
    trace = run(1.0e-5, dose=10.0)
    assert trace.c_apical[0] == pytest.approx(10.0)
    assert trace.c_basolateral[0] == pytest.approx(0.0)


def test_r4_total_amount_is_concentration_times_its_own_volume() -> None:
    """The definition §2 gives: `c_apical*V_a + c_basolateral*V_b` at each step."""
    bar = barrier(v_a=0.5, v_b=1.5)
    trace = run(1.0e-5, bar=bar)
    expected = [
        a * bar.volume_apical_ml + b * bar.volume_basolateral_ml
        for a, b in zip(trace.c_apical, trace.c_basolateral)
    ]
    assert np.allclose(np.asarray(trace.total_amount, dtype=float), np.asarray(expected))


def test_r4_mass_is_conserved_as_amount_across_unequal_compartments() -> None:
    trace = run(1.0e-5, bar=barrier(v_a=0.5, v_b=1.5))
    amounts = np.asarray(trace.total_amount, dtype=float)
    assert np.allclose(amounts, amounts[0], rtol=1e-6)
    trace.assert_mass_conserved()


def test_r4_concentration_is_not_the_conserved_quantity() -> None:
    """With V_a != V_b the sum of concentrations must move. A simulator that holds it
    constant is conserving the wrong thing, and its basolateral curve is wrong with it."""
    trace = run(1.0e-5, bar=barrier(v_a=0.5, v_b=1.5))
    sums = np.asarray(trace.c_apical, dtype=float) + np.asarray(trace.c_basolateral, dtype=float)
    assert not np.allclose(sums, sums[0], rtol=1e-3)


def test_r4_mass_conservation_failure_is_raised_not_ignored() -> None:
    """Hand-built: apical drains and nothing arrives. The assertion must refuse it."""
    bar = barrier(v_a=0.5, v_b=1.5)
    leaking = TransportTrace(
        times_s=(0.0, 1.0, 2.0),
        c_apical=(10.0, 5.0, 1.0),
        c_basolateral=(0.0, 0.0, 0.0),
        barrier=bar,
    )
    with pytest.raises(Exception):
        leaking.assert_mass_conserved()


def test_r4_a_conserving_trace_passes_the_assertion() -> None:
    """The other half: the guard must not refuse everything."""
    bar = barrier(v_a=0.5, v_b=1.5)
    ok = TransportTrace(
        times_s=(0.0, 1.0),
        c_apical=(10.0, 7.0),
        c_basolateral=(0.0, 1.0),
        barrier=bar,
    )
    ok.assert_mass_conserved()


# ── Dynamics ─────────────────────────────────────────────────────────────────


def test_r4_the_system_relaxes_toward_equilibrium() -> None:
    trace = run(1.0e-5)
    gaps = np.abs(
        np.asarray(trace.c_apical, dtype=float) - np.asarray(trace.c_basolateral, dtype=float)
    )
    assert gaps[-1] < gaps[0]
    assert np.all(np.diff(gaps) <= 1e-12), "the gap must never widen: there is no driving term"


def test_r4_transport_runs_apical_to_basolateral() -> None:
    trace = run(1.0e-5)
    assert trace.c_basolateral[-1] > trace.c_basolateral[0]
    assert trace.c_apical[-1] < trace.c_apical[0]
    assert all(c >= -1e-12 for c in trace.c_basolateral)


def test_r4_a_higher_papp_equilibrates_sooner() -> None:
    slow = run(1.0e-6)
    fast = run(1.0e-5)
    assert _steps_to_half_equilibrium(fast) < _steps_to_half_equilibrium(slow)


def test_r4_zero_papp_means_no_transport() -> None:
    trace = run(0.0)
    assert len(trace.c_basolateral) > 1, "a trace with no steps asserts nothing"
    assert all(c == pytest.approx(0.0) for c in trace.c_basolateral)
    assert all(c == pytest.approx(trace.c_apical[0]) for c in trace.c_apical)
    trace.assert_mass_conserved()


def test_r4_the_efflux_propensity_changes_the_time_course() -> None:
    """§5.2 puts `f(efflux)` in both equations. An implementation that accepts the efflux
    head and then ignores it makes the second endpoint decorative — and the LBM-vs-fallback
    delta on that endpoint meaningless."""
    none = run(1.0e-5, efflux=0.0)
    full = run(1.0e-5, efflux=1.0)
    assert none.c_basolateral[-1] != pytest.approx(full.c_basolateral[-1])


def _steps_to_half_equilibrium(trace: TransportTrace) -> int:
    a = np.asarray(trace.c_apical, dtype=float)
    b = np.asarray(trace.c_basolateral, dtype=float)
    gap = np.abs(a - b)
    reached = np.nonzero(gap <= 0.5 * gap[0])[0]
    return int(reached[0]) if reached.size else len(gap) + 1
