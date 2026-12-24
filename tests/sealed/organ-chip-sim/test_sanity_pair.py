"""The EnvOpt do-nothing / known-good sanity pair (A&D §6, §A6, §5.2; R2, R4).

EnvOpt's cheapest verifier check, adopted new this revision (D-6): the two output bounds that a
leaky or broken pipeline fails and an honest one cannot, neither of them an agent-written
biological number (§A3).

* **(a) The do-nothing floor**, sealed at the **sandbox seam** (not through the five verbs, P0.1):
  a `sandbox.simulate` run with zero `papp_cm_s` and a dose present scores the floor — zero
  basolateral exposure AND a zero equilibrium fraction (nothing crosses, so the system sits at
  0 % of equilibrium). The floor is the zero-`Papp` case, not a zero-*dose* empty system (which
  the landed `equilibrium_fraction` reports as `1.0`), so P0.1 pins the zero-`Papp` setup.
* **(b) The known-good band**: an in-corpus `log_papp_mean` from the ensemble lies within
  `corpus/units.py`'s `[LOG_PAPP_MIN, LOG_PAPP_MAX]` = `[-10, -2]`. That band is the deliberately
  wide log10-units tripwire, a cited landed constant — never the measured corpus range, which
  would be M7 selection-on-held-out.
"""

from __future__ import annotations

import numpy as np
import pytest

import cs_helpers as H
from chipsim_transport.corpus.units import (
    LOG_PAPP_MAX,
    LOG_PAPP_MIN,
    UnitError,
    assert_log_papp_units,
)
from chipsim_transport.sandbox.transport import simulate
from chipsim_transport.surrogate.ensemble import SurrogateEnsemble

# The measured Caco2_Wang span (A&D M-1). The band must stay strictly wider than this.
MEASURED_LO, MEASURED_HI = -7.76, -3.51


def _floor_trace():
    barrier = H.make_barrier()
    return simulate(
        papp_cm_s=0.0,
        efflux_propensity=0.0,
        barrier=barrier,
        dose_uM=10.0,
        duration_s=100.0,
        dt_s=1.0,
    )


def test_r4_do_nothing_floor_has_a_dose_and_more_than_one_step() -> None:
    """A trace with no mass or no steps would assert nothing — pin the setup P0.1 names."""
    trace = _floor_trace()
    assert trace.c_apical[0] == pytest.approx(10.0)
    assert len(trace.c_basolateral) > 1


def test_r4_do_nothing_floor_gives_zero_basolateral_exposure() -> None:
    """Zero `Papp`: nothing crosses the membrane, so basolateral concentration stays at zero
    throughout."""
    trace = _floor_trace()
    assert all(c == pytest.approx(0.0) for c in trace.c_basolateral)
    assert max(trace.c_basolateral) == pytest.approx(0.0)


def test_r4_do_nothing_floor_gives_a_zero_equilibrium_fraction() -> None:
    """With a dose present but zero `Papp` the system never moves off its start, so it sits at
    0 % of equilibrium — distinct from the zero-*dose* empty system, which reports `1.0`."""
    assert _floor_trace().equilibrium_fraction == pytest.approx(0.0)


def test_r2_known_good_in_corpus_prediction_lies_within_the_log_papp_band() -> None:
    block, records, split = H.ensemble_fixture()
    ens = SurrogateEnsemble.fit(
        block, records, split, model="gbt", seed=0, k=5, subsample=0.8, max_features=0.8
    )
    means = [p.log_papp_mean for p in ens.predict(block, split.train)]
    assert len(means) > 0
    for mean in means:
        assert LOG_PAPP_MIN <= mean <= LOG_PAPP_MAX, f"{mean} is outside the admissible band"
    # The band is the real guard: a prediction cast outside it must be rejected by the same cited
    # landed check the pipeline uses on load.
    assert_log_papp_units(means)


def test_r4_a_prediction_outside_the_band_is_rejected() -> None:
    """The band discriminates: a value above `LOG_PAPP_MAX` (the classic "someone exponentiated
    an already-log column" defect) is refused by the cited landed constant, not quietly reported."""
    with pytest.raises(UnitError):
        assert_log_papp_units([1.0e-6])  # a linear Papp, positive and near zero
    with pytest.raises(UnitError):
        assert_log_papp_units([float(LOG_PAPP_MIN - 1.0)])


def test_r4_the_band_is_the_wide_log_units_tripwire_not_the_measured_range() -> None:
    """§6: the band must stay the deliberately-wide units tripwire and must never be tightened to
    a held-out-derived range (which would be M7 selection-on-held-out)."""
    assert LOG_PAPP_MIN == -10.0
    assert LOG_PAPP_MAX == -2.0
    assert LOG_PAPP_MIN < MEASURED_LO and LOG_PAPP_MAX > MEASURED_HI
