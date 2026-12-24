"""P1.3 — env config: provenance, validation, content-addressed digest (A&D §2.2).

The implementer's own unit tests for EnvConfig.build and its digest. They pin
P1.3's Verify line: equal inputs -> equal digest; a change to any field
(anchor_seeds and subsample included) changes it; ensemble_size < 2 and
len(anchor_seeds) < 5 each raise; a bare numeric with no provenance raises.
"""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from chipsim_transport.env.config import EnvConfig
from chipsim_transport.env.outcome import EnvError
from chipsim_transport.provenance import ProvenanceError

MODULE_ROOT = Path(__file__).resolve().parents[1]


def _fake_fetch(accession: str) -> str:
    # A valid-looking protein sequence; the fallback arm never needs the panel,
    # but EnvConfig.build resolves it, so tests inject an offline resolver.
    return "MELEEACDEFGHIKLMNPQRSTVWY"


def _build(**overrides) -> EnvConfig:
    return EnvConfig.build(module_root=MODULE_ROOT, overrides=overrides, fetch=_fake_fetch)


def test_build_loads_the_shipped_config() -> None:
    cfg = _build()
    assert cfg.ensemble_size == 5
    assert len(cfg.anchor_seeds) >= 5
    assert cfg.weave_project == "organ-chip-sim"
    assert 0.0 < cfg.subsample < 1.0
    assert cfg.limitation.strip()


def test_equal_inputs_give_equal_digest() -> None:
    assert _build().config_digest == _build().config_digest


@pytest.mark.parametrize(
    "overrides",
    [
        {"subsample": 0.6},
        {"anchor_seeds": [1, 2, 3, 4, 5]},
        {"seed": 99},
        {"dose_uM": 25.0},
        {"ensemble_size": 7},
        {"dt_s": 2.0},
        {"duration_s": 1200.0},
        {"surrogate_model": "linear"},
    ],
)
def test_any_field_change_changes_the_digest(overrides) -> None:
    assert _build().config_digest != _build(**overrides).config_digest


def test_ensemble_size_below_two_raises() -> None:
    with pytest.raises(EnvError):
        _build(ensemble_size=1)


def test_too_few_anchor_seeds_raises() -> None:
    with pytest.raises(EnvError):
        _build(anchor_seeds=[1, 2, 3])


def test_duplicate_anchor_seeds_raise() -> None:
    with pytest.raises(EnvError):
        _build(anchor_seeds=[1, 1, 2, 3, 4])


def test_key_covers_barrier_and_panel(tmp_path) -> None:
    key = _build().key()
    assert "barrier" in key and "panel" in key
    assert key["panel"]  # non-empty; the shipped panel has members


def test_bare_numeric_without_provenance_raises(tmp_path) -> None:
    configs = tmp_path / "configs"
    configs.mkdir()
    shutil.copy(MODULE_ROOT / "configs" / "barrier.yaml", configs / "barrier.yaml")
    shutil.copy(MODULE_ROOT / "configs" / "panel.yaml", configs / "panel.yaml")
    # env.yaml with dose_uM as a BARE numeric (no {value, provenance} block).
    env_yaml = (MODULE_ROOT / "configs" / "env.yaml").read_text(encoding="utf-8")
    doctored = env_yaml.replace(
        "dose_uM:\n  value: 10.0\n  provenance:\n"
        '    kind: assumed\n'
        '    source: "A&D §2.2 — default apical dose for an episode; a demonstration concentration"\n'
        '    width: "order of magnitude; typical in-vitro Caco-2 doses span ~1-100 uM"',
        "dose_uM: 10.0",
    )
    assert "dose_uM: 10.0\n" in doctored  # the replacement actually happened
    (configs / "env.yaml").write_text(doctored, encoding="utf-8")
    with pytest.raises(ProvenanceError):
        EnvConfig.build(module_root=tmp_path, fetch=_fake_fetch)
