"""T22 — the on-sandbox Boltz-2 driver, exercised hermetically.

`_boltz_sandbox_driver` runs ON the molab sandbox (sent as source, stdlib only),
so it never runs in CI against a real GPU. But it is the module that enforces the
never-fabricate boundary at the point a Boltz co-fold is read, so its raise paths
and its failed-fold recording are covered here with a fake `boltz` executable --
no GPU, no network. A fabricated return in place of any raise turns a test red.
"""

from __future__ import annotations

import glob
import json
import time
from pathlib import Path

import pytest

import chipsim_transport.runners._boltz_sandbox_driver as driver

FEATURES = ["affinity_pred"]


def _fake_boltz(tmp_path: Path, *, fail: bool = False, affinity: dict | None = None) -> str:
    """A stand-in `boltz` executable. Writes Boltz-shaped output under --out_dir,
    or exits non-zero when `fail`."""
    tmp_path.mkdir(parents=True, exist_ok=True)
    path = tmp_path / "boltz"
    if fail:
        path.write_text("#!/bin/sh\necho 'boltz boom' >&2\nexit 1\n", encoding="utf-8")
    else:
        aff = (
            affinity
            if affinity is not None
            else {
                "affinity_pred_value": 2.0,
                "affinity_probability_binary": 0.3,
            }
        )
        # Parse --out_dir, then write one affinity + one confidence json in a
        # nested dir (the driver globs `**/affinity_*.json` recursively).
        script = (
            "#!/bin/sh\n"
            'out=""\n'
            'prev=""\n'
            'for a in "$@"; do\n'
            '  if [ "$prev" = "--out_dir" ]; then out="$a"; fi\n'
            '  prev="$a"\n'
            "done\n"
            'mkdir -p "$out/pred"\n'
            f"cat > \"$out/pred/affinity_x.json\" <<'EOF'\n{json.dumps(aff)}\nEOF\n"
            "cat > \"$out/pred/confidence_x.json\" <<'EOF'\n"
            '{"iptm": 0.8, "complex_plddt": 0.79}\nEOF\n'
        )
        path.write_text(script, encoding="utf-8")
    path.chmod(0o755)
    return str(path)


# ----------------------------------------------- never-fabricate: _extract

ALL_FEATURES = ["affinity_pred", "affinity_probability", "iptm", "complex_plddt"]


def _write_boltz_output(odir: Path, affinity: dict, confidence: dict) -> None:
    pred = odir / "pred"
    pred.mkdir(parents=True)
    (pred / "affinity_x.json").write_text(json.dumps(affinity), encoding="utf-8")
    (pred / "confidence_x.json").write_text(json.dumps(confidence), encoding="utf-8")


def test_extract_returns_all_four_production_scalars(tmp_path: Path) -> None:
    # The real arm requests all four of PER_MEMBER_FEATURES; exercise both the
    # affinity branch AND the confidence branch of _extract hermetically (not only
    # affinity_pred, which the other tests use).
    _write_boltz_output(
        tmp_path / "out",
        {"affinity_pred_value": 2.0, "affinity_probability_binary": 0.3},
        {"iptm": 0.8, "complex_plddt": 0.79},
    )
    out = driver._extract(str(tmp_path / "out"), ALL_FEATURES)
    assert out == {
        "affinity_pred": 2.0,
        "affinity_probability": 0.3,
        "iptm": 0.8,
        "complex_plddt": 0.79,
    }


def test_extract_raises_on_a_missing_scalar(tmp_path: Path) -> None:
    odir = tmp_path / "out" / "pred"
    odir.mkdir(parents=True)
    # affinity json present but WITHOUT the requested key.
    (odir / "affinity_x.json").write_text("{}", encoding="utf-8")
    (odir / "confidence_x.json").write_text("{}", encoding="utf-8")
    with pytest.raises(RuntimeError, match="missing"):
        driver._extract(str(tmp_path / "out"), FEATURES)


def test_extract_raises_on_a_missing_confidence_scalar(tmp_path: Path) -> None:
    # The never-fabricate boundary on the CONFIDENCE branch (iptm/complex_plddt),
    # which only the skipped -m network test otherwise reaches.
    _write_boltz_output(
        tmp_path / "out",
        {"affinity_pred_value": 2.0, "affinity_probability_binary": 0.3},
        {"iptm": 0.8},  # complex_plddt absent
    )
    with pytest.raises(RuntimeError, match="missing"):
        driver._extract(str(tmp_path / "out"), ALL_FEATURES)


def test_extract_raises_on_an_unknown_feature(tmp_path: Path) -> None:
    odir = tmp_path / "out" / "pred"
    odir.mkdir(parents=True)
    (odir / "affinity_x.json").write_text('{"affinity_pred_value": 1.0}', encoding="utf-8")
    (odir / "confidence_x.json").write_text("{}", encoding="utf-8")
    with pytest.raises(RuntimeError, match="no Boltz output mapping"):
        driver._extract(str(tmp_path / "out"), ["not_a_real_feature"])


# ------------------------------------------------------ _yaml_for escaping


def test_yaml_escapes_a_single_quote_in_smiles() -> None:
    # F-LOW: a SMILES containing a single quote must not break the YAML scalar;
    # YAML escapes an embedded single quote by doubling it.
    out = driver._yaml_for("MKV", "C'C")
    assert "smiles: 'C''C'" in out
    # and a normal SMILES is unchanged
    assert "smiles: 'CCO'" in driver._yaml_for("MKV", "CCO")


def test_yaml_quotes_and_escapes_the_protein_sequence() -> None:
    # Security S1: the protein sequence is a scalar too; emit it single-quoted
    # and quote-escaped so it cannot inject YAML structure (defence in depth,
    # symmetric with the SMILES), even though panel sequences are trusted config.
    out = driver._yaml_for("MKV", "CCO")
    assert "sequence: 'MKV'" in out
    injected = driver._yaml_for("MK'V", "CCO")
    assert "sequence: 'MK''V'" in injected


# ------------------------------------------- _cofold failure recording


def test_cofold_raises_and_records_a_failed_fold(tmp_path: Path) -> None:
    raw = tmp_path / "raw"
    raw.mkdir()
    boltz = _fake_boltz(tmp_path, fail=True)
    with pytest.raises(RuntimeError, match="boltz predict exited"):
        driver._cofold(
            cid="CCO",
            smiles="CCO",
            gene="ABCB1",
            seq="MKV",
            features=FEATURES,
            boltz_bin=boltz,
            work=str(tmp_path / "work"),
            cache=str(tmp_path / "cache"),
            raw_dir=str(raw),
        )
    # The failure is recorded (ok:false), never a fabricated number.
    recorded = [json.loads(Path(p).read_text()) for p in glob.glob(str(raw / "*.json"))]
    assert recorded and recorded[0]["ok"] is False
    assert recorded[0]["rc"] != 0


def test_cofold_succeeds_and_caches(tmp_path: Path) -> None:
    raw = tmp_path / "raw"
    raw.mkdir()
    boltz = _fake_boltz(tmp_path)
    feats, peak = driver._cofold(
        cid="CCO",
        smiles="CCO",
        gene="ABCB1",
        seq="MKV",
        features=FEATURES,
        boltz_bin=boltz,
        work=str(tmp_path / "work"),
        cache=str(tmp_path / "cache"),
        raw_dir=str(raw),
    )
    assert feats == {"affinity_pred": 2.0}
    assert peak >= 0  # nvidia-smi is absent here, so peak is 0, never fabricated


# ----------------------------------------- content-addressed cache key


def test_cache_key_is_content_addressed_over_the_fold_inputs(tmp_path: Path) -> None:
    # Two folds with the SAME compound id and gene but a DIFFERENT protein
    # sequence must NOT collide on one cache entry: the key is content-addressed,
    # so a changed input re-folds rather than serving a stale hit.
    raw = tmp_path / "raw"
    raw.mkdir()
    boltz = _fake_boltz(tmp_path)
    common = {
        "cid": "CCO",
        "smiles": "CCO",
        "gene": "ABCB1",
        "features": FEATURES,
        "boltz_bin": boltz,
        "work": str(tmp_path / "work"),
        "cache": str(tmp_path / "cache"),
        "raw_dir": str(raw),
    }
    driver._cofold(seq="MKVAAA", **common)
    driver._cofold(seq="DIFFERENTSEQ", **common)
    assert len(glob.glob(str(raw / "*.json"))) == 2, (
        "different inputs must key to different entries"
    )


def test_cofold_serves_a_cache_hit_without_re_running_boltz(tmp_path: Path) -> None:
    # R8/P5.3 resumability: a second call with identical inputs must return the
    # cached scalars WITHOUT invoking boltz again. Proven by making the second
    # call's boltz a failing script: a cache miss would raise; a hit returns.
    raw = tmp_path / "raw"
    raw.mkdir()
    common = {
        "cid": "CCO",
        "smiles": "CCO",
        "gene": "ABCB1",
        "seq": "MKV",
        "features": FEATURES,
        "work": str(tmp_path / "work"),
        "cache": str(tmp_path / "cache"),
        "raw_dir": str(raw),
    }
    feats1, _ = driver._cofold(boltz_bin=_fake_boltz(tmp_path), **common)
    # Now a boltz that would exit 1 if invoked; the cache hit must not reach it.
    feats2, _ = driver._cofold(boltz_bin=_fake_boltz(tmp_path / "f", fail=True), **common)
    assert feats2 == feats1 == {"affinity_pred": 2.0}


def test_cofold_refolds_on_a_corrupt_cache_entry(tmp_path: Path) -> None:
    # A corrupt raw cache entry must fall through to a real fold, never crash or
    # serve garbage (the except (OSError, ValueError) path).
    raw = tmp_path / "raw"
    raw.mkdir()
    common = {
        "cid": "CCO",
        "smiles": "CCO",
        "gene": "ABCB1",
        "seq": "MKV",
        "features": FEATURES,
        "work": str(tmp_path / "work"),
        "cache": str(tmp_path / "cache"),
        "raw_dir": str(raw),
    }
    driver._cofold(boltz_bin=_fake_boltz(tmp_path), **common)
    # Corrupt the single cache entry, then re-fold with a healthy boltz.
    (cache_file,) = [Path(p) for p in glob.glob(str(raw / "*.json"))]
    cache_file.write_text("{ not json", encoding="utf-8")
    feats, _ = driver._cofold(boltz_bin=_fake_boltz(tmp_path / "g"), **common)
    assert feats == {"affinity_pred": 2.0}


def test_cache_key_includes_the_model_version(tmp_path: Path, monkeypatch) -> None:
    # ML1 (M7): the content-addressed key must fold in the feature-model version,
    # so a Boltz/weights/MSA-source change (a bumped version tag) invalidates
    # cached scalars rather than mixing model versions across a resumed pass.
    raw = tmp_path / "raw"
    raw.mkdir()
    common = {
        "cid": "CCO",
        "smiles": "CCO",
        "gene": "ABCB1",
        "seq": "MKV",
        "features": FEATURES,
        "boltz_bin": _fake_boltz(tmp_path),
        "work": str(tmp_path / "work"),
        "cache": str(tmp_path / "cache"),
        "raw_dir": str(raw),
    }
    monkeypatch.setattr(driver, "FEATURE_MODEL_VERSION", "boltz-A")
    driver._cofold(**common)
    monkeypatch.setattr(driver, "FEATURE_MODEL_VERSION", "boltz-B")
    driver._cofold(**common)
    assert len(glob.glob(str(raw / "*.json"))) == 2, "a model-version change must re-key"


def test_vram_sampler_reports_the_observed_peak(monkeypatch) -> None:
    # T4: make the VRAM coverage non-vacuous. Drive the sampler against a known
    # observed value rather than asserting the always-zero `peak >= 0`.
    monkeypatch.setattr(driver, "_gpu_mem_used_mib", lambda: 12345)
    sampler = driver._VramSampler()
    sampler.start()
    time.sleep(0.6)  # at least one 0.5s sample
    assert sampler.stop() == 12345


# -------------------------------------------- main() failed-fold recording


def test_main_records_a_failed_fold_without_writing_rows(tmp_path: Path) -> None:
    boltz = _fake_boltz(tmp_path, fail=True)
    work = tmp_path / "work"
    work.mkdir()
    job = {
        "work_dir": str(work),
        "boltz_bin": boltz,
        "cache_dir": str(tmp_path / "cache"),
        "hf_home": str(tmp_path / "hf"),
        "features": FEATURES,
        "panel": [{"gene": "ABCB1", "sequence": "MKV"}],
        "ligands": {"CCO": "CCO"},
        "status_path": str(tmp_path / "status.json"),
        "result_path": str(tmp_path / "result.json"),
    }
    job_path = tmp_path / "job.json"
    job_path.write_text(json.dumps(job), encoding="utf-8")

    driver.main(str(job_path))

    status = json.loads((tmp_path / "status.json").read_text())
    result = json.loads((tmp_path / "result.json").read_text())
    assert status["state"] == "failed"
    assert "error" in result
    assert "rows" not in result  # a failed fold writes an error, never fabricated rows


def test_main_success_writes_rows_and_peak(tmp_path: Path) -> None:
    boltz = _fake_boltz(tmp_path)
    work = tmp_path / "work"
    work.mkdir()
    job = {
        "work_dir": str(work),
        "boltz_bin": boltz,
        "cache_dir": str(tmp_path / "cache"),
        "hf_home": str(tmp_path / "hf"),
        "features": FEATURES,
        "panel": [{"gene": "ABCB1", "sequence": "MKV"}],
        "ligands": {"CCO": "CCO"},
        "status_path": str(tmp_path / "status.json"),
        "result_path": str(tmp_path / "result.json"),
    }
    job_path = tmp_path / "job.json"
    job_path.write_text(json.dumps(job), encoding="utf-8")

    driver.main(str(job_path))

    status = json.loads((tmp_path / "status.json").read_text())
    result = json.loads((tmp_path / "result.json").read_text())
    assert status["state"] == "done"
    assert result["rows"]["CCO"] == [2.0]
    assert "peak_vram_mib" in result
