"""The Boltz-2 co-fold driver that runs ON the molab sandbox GPU (build-plan T22).

This module is **not imported** by the package at runtime. `MolabRunner._execute`
reads its source and sends it to the sandbox kernel, where it runs under the
sandbox's own Boltz-2 virtualenv (Python 3.12, stdlib only here -- Boltz is
invoked as a subprocess, never imported). Keeping it as a real file rather than
an inline string means it is linted, diffed and reviewed like any other code.

**What it does, and the one thing it must never do.** For each (ligand, panel
member) pair it runs a real Boltz-2 co-fold and extracts four scalars from
Boltz's own output JSON -- affinity_pred_value, affinity_probability_binary
(affinity_*.json) and iptm, complex_plddt (confidence_*.json). It never
fabricates, imputes or defaults a value: a failed fold, a non-zero exit, or a
missing scalar is written to the pair's status and stops that compound, so the
runner reports an honest failure rather than a plausible-looking number. That is
the invariant the whole LBM arm is built to protect (features/lbm.py).

Resumability (A&D S1/S3, build-plan P5.3): every pair's extracted scalars are
written to a per-pair cache file keyed by `sha256(compound_id)__{gene}`. A
re-run skips any pair already cached, so a resumed corpus pass re-issues no GPU
work for a compound/member already folded. The MSA is additionally cached by
Boltz itself (`--cache`), keyed by the protein sequence, so each panel protein's
MSA is generated at most once.

Protocol with the runner:
  * input  : a job JSON file (path passed as argv[1]) -- see `MolabRunner._execute`.
  * output : `result.json` ({"rows": {cid: [floats]}, "peak_vram_mib": int}) on
             success; `status.json` tracks state (running|done|failed) + progress.
  * the runner polls `status.json` and reads `result.json` when state == "done".
"""

from __future__ import annotations

import glob
import hashlib
import json
import os
import shutil
import subprocess
import sys
import threading
import time


def _gpu_mem_used_mib() -> int:
    try:
        r = subprocess.run(
            ["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        return int(r.stdout.strip().split("\n")[0])
    except Exception:  # noqa: BLE001 - VRAM sampling must never crash a fold
        return -1


class _VramSampler(threading.Thread):
    """Samples peak VRAM while a co-fold runs. 0.5 s is fine: a co-fold is minutes.

    The stop flag is `_should_stop`, NOT `_stop`: `threading.Thread._stop` is a
    real internal method `join()` invokes, and shadowing it with a bool makes
    `join()` raise "'bool' object is not callable".
    """

    def __init__(self) -> None:
        super().__init__(daemon=True)
        self._should_stop = False
        self.peak = 0

    def run(self) -> None:
        while not self._should_stop:
            self.peak = max(self.peak, _gpu_mem_used_mib())
            time.sleep(0.5)

    def stop(self) -> int:
        self._should_stop = True
        self.join(timeout=5)
        return self.peak


#: Boltz output JSON key for each requested feature name. The driver refuses any
#: feature it has no mapping for, so a typo in the job spec fails loudly rather
#: than silently dropping a column.
_AFFINITY_KEYS = {
    "affinity_pred": "affinity_pred_value",
    "affinity_probability": "affinity_probability_binary",
}
_CONFIDENCE_KEYS = {
    "iptm": "iptm",
    "complex_plddt": "complex_plddt",
}


def _extract(odir: str, features: list[str]) -> dict[str, float]:
    """Pull the requested scalars out of Boltz's output JSON. Raises if any is absent."""
    affinity: dict = {}
    confidence: dict = {}
    for f in sorted(glob.glob(f"{odir}/**/affinity_*.json", recursive=True)):
        with open(f, encoding="utf-8") as fh:
            affinity = json.load(fh)
        break
    for f in sorted(glob.glob(f"{odir}/**/confidence_*.json", recursive=True)):
        with open(f, encoding="utf-8") as fh:
            confidence = json.load(fh)
        break

    out: dict[str, float] = {}
    for name in features:
        if name in _AFFINITY_KEYS:
            source, key = affinity, _AFFINITY_KEYS[name]
        elif name in _CONFIDENCE_KEYS:
            source, key = confidence, _CONFIDENCE_KEYS[name]
        else:
            raise RuntimeError(
                f"no Boltz output mapping for requested feature {name!r}; "
                f"known: {sorted(_AFFINITY_KEYS) + sorted(_CONFIDENCE_KEYS)}"
            )
        value = source.get(key)
        if value is None:
            raise RuntimeError(
                f"Boltz output is missing {key!r} for feature {name!r} "
                f"(affinity keys={sorted(affinity)}, confidence keys={sorted(confidence)})"
            )
        out[name] = float(value)
    return out


def _yaml_for(seq: str, smiles: str) -> str:
    # Boltz's own input schema (version 1): one protein chain, one ligand, an
    # affinity property on the ligand. The SMILES is single-quoted so characters
    # like '#', '/' and '\\' survive the YAML scalar; an embedded single quote is
    # escaped by doubling it (YAML single-quoted-scalar rule), so a SMILES that
    # contains `'` cannot break out of the scalar.
    smiles_escaped = smiles.replace("'", "''")
    return (
        "version: 1\n"
        "sequences:\n"
        "  - protein:\n"
        "      id: A\n"
        f"      sequence: {seq}\n"
        "  - ligand:\n"
        "      id: B\n"
        f"      smiles: '{smiles_escaped}'\n"
        "properties:\n"
        "  - affinity:\n"
        "      binder: B\n"
    )


def _cofold(
    *,
    cid: str,
    smiles: str,
    gene: str,
    seq: str,
    features: list[str],
    boltz_bin: str,
    work: str,
    cache: str,
    raw_dir: str,
) -> tuple[dict[str, float], int]:
    """Run one real co-fold (or reuse its cached scalars). Returns (features, peak_mib)."""
    # Content-addressed, not id-addressed: the key is over the actual fold inputs
    # (compound id, ligand SMILES and protein sequence), not the compound id
    # alone. Changing any input -- a corrected SMILES, a different panel sequence
    # for the same gene -- changes the key, so a stale cached scalar is
    # unreachable rather than served for the wrong fold. (The gene is already in
    # the filename.) The NUL separators keep the three fields unambiguous.
    key_material = "\x00".join((cid, smiles, seq))
    h = hashlib.sha256(key_material.encode("utf-8")).hexdigest()
    raw_path = os.path.join(raw_dir, f"{h}__{gene}.json")
    if os.path.exists(raw_path):
        try:
            with open(raw_path, encoding="utf-8") as fh:
                cached = json.load(fh)
        except (OSError, ValueError):
            cached = None
        if cached and cached.get("ok") and all(k in cached["features"] for k in features):
            return {k: float(cached["features"][k]) for k in features}, int(cached.get("peak_mib", 0))

    name = f"{h[:12]}__{gene}"
    ydir = os.path.join(work, "inputs", name)
    os.makedirs(ydir, exist_ok=True)
    ypath = os.path.join(ydir, f"{name}.yaml")
    with open(ypath, "w", encoding="utf-8") as fh:
        fh.write(_yaml_for(seq, smiles))

    odir = os.path.join(work, "outputs", name)
    if os.path.exists(odir):
        shutil.rmtree(odir)
    os.makedirs(odir, exist_ok=True)

    sampler = _VramSampler()
    sampler.start()
    t0 = time.time()
    cmd = [
        boltz_bin, "predict", ypath,
        "--use_msa_server",
        "--out_dir", odir,
        "--cache", cache,
        "--accelerator", "gpu",
        "--devices", "1",
        "--output_format", "pdb",
        "--override",
        "--no_kernels",
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    wall = time.time() - t0
    peak = sampler.stop()

    if proc.returncode != 0:
        with open(raw_path, "w", encoding="utf-8") as fh:
            json.dump({"ok": False, "rc": proc.returncode, "wall_s": wall,
                       "stderr_tail": proc.stderr[-2000:]}, fh)
        raise RuntimeError(
            f"boltz predict exited {proc.returncode} for {cid} x {gene}: {proc.stderr[-400:]}"
        )

    feats = _extract(odir, features)  # raises if any scalar is missing
    with open(raw_path, "w", encoding="utf-8") as fh:
        json.dump({"ok": True, "features": feats, "wall_s": wall, "peak_mib": peak}, fh)
    return feats, peak


def main(job_path: str) -> None:
    with open(job_path, encoding="utf-8") as fh:
        job = json.load(fh)
    work = job["work_dir"]
    boltz_bin = job["boltz_bin"]
    cache = job["cache_dir"]
    features = list(job["features"])
    panel = job["panel"]       # [{"gene":..., "sequence":...}]
    ligands = job["ligands"]   # {cid: smiles}
    status_path = job["status_path"]
    result_path = job["result_path"]
    os.environ.setdefault("HF_HOME", job.get("hf_home", os.path.join(work, "hf")))

    raw_dir = os.path.join(work, "raw")
    os.makedirs(raw_dir, exist_ok=True)
    os.makedirs(os.path.join(work, "inputs"), exist_ok=True)
    os.makedirs(os.path.join(work, "outputs"), exist_ok=True)

    total = len(ligands) * len(panel)

    def write_status(state: str, detail: str = "", **extra) -> None:
        tmp = status_path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump({"state": state, "detail": detail, "total_pairs": total, **extra}, fh)
        os.replace(tmp, status_path)

    write_status("running", f"0/{total}", done_pairs=0)
    rows: dict[str, list[float]] = {}
    peak_overall = 0
    done_pairs = 0
    try:
        for cid, smiles in ligands.items():
            row: list[float] = []
            for member in panel:
                feats, peak = _cofold(
                    cid=cid, smiles=smiles, gene=member["gene"], seq=member["sequence"],
                    features=features, boltz_bin=boltz_bin, work=work, cache=cache, raw_dir=raw_dir,
                )
                peak_overall = max(peak_overall, peak)
                row.extend(float(feats[k]) for k in features)
                done_pairs += 1
                write_status("running", f"{done_pairs}/{total}", done_pairs=done_pairs)
            rows[cid] = row
    except Exception as exc:  # noqa: BLE001 - recorded as an honest failure, never a number
        import traceback

        tb = traceback.format_exc()
        write_status("failed", str(exc), done_pairs=done_pairs, traceback=tb[-3000:])
        with open(result_path, "w", encoding="utf-8") as fh:
            json.dump({"error": str(exc), "traceback": tb[-3000:]}, fh)
        return

    with open(result_path, "w", encoding="utf-8") as fh:
        json.dump({"rows": rows, "peak_vram_mib": peak_overall, "total_pairs": total}, fh)
    write_status("done", f"{done_pairs}/{total}", done_pairs=done_pairs, peak_vram_mib=peak_overall)


if __name__ == "__main__":
    main(sys.argv[1])
