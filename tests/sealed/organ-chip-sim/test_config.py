"""`EnvConfig` — the pre-registered knobs and the digest replay keys on (A&D §2.2; R5, R7, M8).

`config_digest` is the load-bearing property: R5's exact replay holds only if equal inputs give
one digest and any changed input gives a different one, because the digest is what every
downstream `@stage` checkpoint key is derived from (§8, S1). The validation refusals are the
other half: a one-member ensemble has no spread to report (R2/§5.1), and a <5-seed anchor set
cannot carry the U2 spread M8 requires.
"""

from __future__ import annotations

import pytest

import cs_helpers as H
from chipsim_transport.env.outcome import EnvError

# One distinct value per field, each different from `config_kwargs`' default. R5: changing ANY of
# them must change the digest.
_CHANGED = [
    ("seed", 8),
    ("ensemble_size", 6),
    ("subsample", 0.7),
    ("anchor_seeds", (0, 1, 2, 3, 4, 5)),
    ("dose_uM", 20.0),
    ("duration_s", 7200.0),
    ("dt_s", 0.5),
    ("surrogate_model", "linear"),
    ("limitation", H.LIMITATION + " (edited)"),
    ("weave_project", "chipsim-transport-poc"),
    ("barrier", H.make_barrier({"area_cm2": 2.0, "volume_apical_ml": 0.5, "volume_basolateral_ml": 1.5})),
]


def test_r5_equal_configs_have_equal_config_digest() -> None:
    assert H.make_config().config_digest == H.make_config().config_digest


@pytest.mark.parametrize("field,value", _CHANGED, ids=[f for f, _ in _CHANGED])
def test_r5_a_changed_field_changes_the_config_digest(field: str, value: object) -> None:
    base = H.make_config().config_digest
    changed = H.make_config(**{field: value}).config_digest
    assert changed != base, f"changing {field} did not change the digest"


def test_r5_the_config_digest_is_a_string() -> None:
    assert isinstance(H.make_config().config_digest, str)
    assert H.make_config().config_digest


def test_r5_key_supplies_a_stage_config_view() -> None:
    """§2.2: `key()` is the `@stage` checkpoint config view, so a config change changes every
    downstream key."""
    key = H.make_config().key()
    assert isinstance(key, dict)
    assert key, "the config view may not be empty"


def test_r1_ensemble_size_below_two_is_refused() -> None:
    """§2.2/§5.1: K >= 2, or there is no between-member spread to report as U1."""
    with pytest.raises(EnvError):
        H.make_config(ensemble_size=1)


def test_r1_ensemble_size_of_exactly_two_is_accepted() -> None:
    assert H.make_config(ensemble_size=2).ensemble_size == 2


def test_m8_fewer_than_five_anchor_seeds_is_refused() -> None:
    """M8/§2.2: the anchor seed set is >= 5, because every reported U2 delta carries its spread
    and a spread over fewer than 5 seeds cannot be separated from noise."""
    with pytest.raises(EnvError):
        H.make_config(anchor_seeds=(0, 1, 2, 3))


def test_m8_exactly_five_anchor_seeds_is_accepted() -> None:
    assert len(H.make_config(anchor_seeds=(0, 1, 2, 3, 4)).anchor_seeds) == 5


def test_r2_an_empty_limitation_is_refused() -> None:
    """R2: the intestinal->lung limitation is mandatory; an empty one is refused at the config."""
    with pytest.raises((EnvError, ValueError)):
        H.make_config(limitation="")


def test_r7_the_weave_project_is_carried_on_the_config() -> None:
    """§8: the project is `organ-chip-sim`, not the predecessor default."""
    assert H.make_config().weave_project == "organ-chip-sim"
