"""R6 — the molab 32 GB GPU runner. The default for every leg.

The session URL and token are **owner-supplied at runtime** as `MOLAB_M8_URL`
and `MOLAB_M8_TOKEN` (approval row 3): a molab session is a session-like
credential, never stored in a vault, and a stale session is **renewed by the
owner**, not refreshed from a secrets store. **No credential value is ever
written to a tracked file, a log line, an exception message or a report.**
`probe()` and `run()` quote HTTP status codes and the sandbox host, never the
token.

**The probe's classification is the whole point of this module.** Measured
2026-12-18 against the stored pair:

    GET https://<sandbox>.sb.molab.run/        -> 401   (unauthenticated)
    GET  ... Authorization: Bearer <token>     -> 410   "sandbox terminated"

410 means *the sandbox behind our URL has been retired*. It is not evidence that
molab cannot carry a leg -- it is evidence that our pointer is stale. Reading it
as an availability finding would convert a free credential refresh into a billed
Vertex escalation, which is outside the board's envelope.

So:

    410           -> TERMINATED    (credential problem; report it, do not escalate)
    401 / 403     -> UNAUTHORISED  (credential problem; same)
    5xx / timeout -> DOWN          (the only state that can justify a finding)
    200           -> READY

Only `DOWN` sets `justifies_finding` (see `runners.base`).
"""

from __future__ import annotations

import json
import math
import os
import time
from typing import TYPE_CHECKING

from chipsim_transport.runners.base import (
    GpuResult,
    RunnerError,
    RunnerHealth,
    RunnerState,
)

if TYPE_CHECKING:
    from chipsim_transport.runners.base import GpuJob

#: The sandbox's advertised VRAM. Named in the board directive and the PVR.
MOLAB_VRAM_GB = 32.0

DEFAULT_TIMEOUT_S = 30.0

#: Where Boltz-2 is provisioned on the sandbox (build-plan P5, the setup script
#: `airdlc/context/chipsim-transport-poc/evidence/boltz_sanity_setup_env.sh`
#: adapted to this workstream's own directory, CTO ruling 1e7e28a3). The runner
#: drives this venv; it does not install it. Overridable for a differently
#: provisioned sandbox via the environment, so the path is not baked into logic.
DEFAULT_SANDBOX_WORKDIR = "/marimo/cona306_lbm"
DEFAULT_SANDBOX_PYTHON = "/marimo/cona306_lbm/venv/bin/python"

#: A GPU co-fold is minutes and a job is many of them, so the execution deadline
#: and poll cadence are deliberately coarse and separate from the probe timeout.
DEFAULT_EXEC_TIMEOUT_S = 6 * 60 * 60.0
DEFAULT_POLL_INTERVAL_S = 15.0


class MolabRunner:
    """Drives the molab marimo sandbox. Implements `Runner`."""

    name = "molab"

    def __init__(
        self,
        url: str | None = None,
        token: str | None = None,
        *,
        timeout_s: float = DEFAULT_TIMEOUT_S,
        sandbox_workdir: str | None = None,
        sandbox_python: str | None = None,
        exec_timeout_s: float = DEFAULT_EXEC_TIMEOUT_S,
        poll_interval_s: float = DEFAULT_POLL_INTERVAL_S,
    ) -> None:
        # Only None falls back to the environment. An explicitly passed ""
        # means "unconfigured" and must NOT silently pick up ambient
        # credentials -- otherwise a caller trying to construct an
        # unconfigured runner (a test, a dry run) quietly gets the real
        # sandbox and makes a real network call.
        resolved_url = os.environ.get("MOLAB_M8_URL", "") if url is None else url
        resolved_token = os.environ.get("MOLAB_M8_TOKEN", "") if token is None else token
        self.url = resolved_url.rstrip("/")
        self._token = resolved_token
        self.timeout_s = timeout_s
        # Where Boltz-2 lives on the sandbox. The environment wins over the
        # default so a differently provisioned sandbox needs no code change.
        self.sandbox_workdir = (
            sandbox_workdir
            if sandbox_workdir is not None
            else os.environ.get("MOLAB_SANDBOX_WORKDIR", DEFAULT_SANDBOX_WORKDIR)
        ).rstrip("/")
        self.sandbox_python = (
            sandbox_python
            if sandbox_python is not None
            else os.environ.get("MOLAB_SANDBOX_PYTHON", DEFAULT_SANDBOX_PYTHON)
        )
        self.exec_timeout_s = exec_timeout_s
        self.poll_interval_s = poll_interval_s

    @property
    def configured(self) -> bool:
        return bool(self.url and self._token)

    @property
    def host(self) -> str:
        """The sandbox host, safe to log. Never includes the token.

        Uses `urlparse().hostname`, not `.netloc`: `netloc` keeps any `user:pass@`
        userinfo and the port, so a URL that embedded a credential could leak it
        through an otherwise "host-only" log or error string. `hostname` is the
        bare host (F-NETLOC).
        """
        from urllib.parse import urlparse

        return urlparse(self.url).hostname or "<unset>"

    def probe(self) -> RunnerHealth:
        """Classify the runner's state. No side effects, no spend."""
        if not self.configured:
            return RunnerHealth(
                state=RunnerState.UNAUTHORISED,
                detail=(
                    "MOLAB_M8_URL / MOLAB_M8_TOKEN are not both set; they are "
                    "owner-supplied at runtime (a session credential, not a vault "
                    "secret). A missing credential is not an availability finding"
                ),
            )

        from urllib.parse import urlparse

        import requests

        # Classification is scheme-blind (R6: read the HTTP status and map it,
        # regardless of scheme — a liveness check must not short-circuit on a
        # non-https URL). The *token* is not scheme-blind (N-3 / CWE-319):
        # `run()` calls probe() before the execution-path `_require_https()`
        # guard, so attaching the bearer header over cleartext would leak the
        # owner's session token on this first request. Over a non-https URL we
        # probe UNAUTHENTICATED and still classify by status; the 401/403/410
        # "renew your session" signal comes from the server and needs no token.
        headers = (
            {"Authorization": f"Bearer {self._token}"}
            if urlparse(self.url).scheme == "https"
            else {}
        )

        try:
            response = requests.get(
                f"{self.url}/",
                headers=headers,
                timeout=self.timeout_s,
            )
        except requests.Timeout:
            return RunnerHealth(
                state=RunnerState.DOWN,
                detail=f"timeout after {self.timeout_s}s contacting {self.host}",
            )
        except requests.RequestException as exc:
            # A transport-level failure is indistinguishable from an outage
            # from here, so it is classified DOWN -- the conservative direction
            # for availability, but note it still requires a human to write the
            # finding before anything escalates.
            return RunnerHealth(
                state=RunnerState.DOWN,
                detail=f"transport error contacting {self.host}: {type(exc).__name__}",
            )

        return self._classify(response.status_code)

    def _classify(self, status: int) -> RunnerHealth:
        if status == 410:
            return RunnerHealth(
                state=RunnerState.TERMINATED,
                detail=(
                    f"HTTP 410 sandbox terminated at {self.host}. The owner-supplied "
                    "session points at a retired sandbox: a CREDENTIAL problem the "
                    "owner fixes by supplying a renewed session token (approval row "
                    "3), not evidence that molab cannot carry this leg. Do not "
                    "escalate on this"
                ),
            )
        if status in (401, 403):
            return RunnerHealth(
                state=RunnerState.UNAUTHORISED,
                detail=(
                    f"HTTP {status} at {self.host}: the token was refused. A "
                    "credential problem, not an availability finding"
                ),
            )
        if status >= 500:
            return RunnerHealth(
                state=RunnerState.DOWN,
                detail=(
                    f"HTTP {status} at {self.host}: the sandbox should be live and is "
                    "not. This is the one state that can support an availability "
                    "finding -- and it still has to be written to the ledger first"
                ),
            )
        if 200 <= status < 300:
            return RunnerHealth(
                state=RunnerState.READY,
                detail=f"HTTP {status} at {self.host}",
                vram_gb=MOLAB_VRAM_GB,
            )
        return RunnerHealth(
            state=RunnerState.DOWN,
            detail=f"unexpected HTTP {status} at {self.host}",
        )

    def run(self, job: GpuJob) -> GpuResult:
        """Execute a GPU job on the sandbox.

        Raises:
            RunnerError: the runner is not usable. The message carries the
                probe's classification so the caller can tell a credential
                problem from an outage without re-probing.
        """
        health = self.probe()
        if not health.usable:
            raise RunnerError(
                f"molab is not usable for leg {job.leg.value!r}: "
                f"[{health.state.value}] {health.detail}"
            )

        started = time.monotonic()
        rows, peak_vram_gb = self._execute(job)
        return GpuResult(
            leg=job.leg,
            rows=rows,
            seconds=time.monotonic() - started,
            usd=0.0,  # molab is the no-spend path; that is why it is the default
            peak_vram_gb=peak_vram_gb,
        )

    def _execute(self, job: GpuJob) -> tuple[dict[str, tuple[float, ...]], float | None]:
        """Run the job's co-folds on the live sandbox and return real feature rows.

        Developed against the live sandbox (A&D M-4, build-plan T22). For each
        (ligand, panel member) in the payload it drives a real Boltz-2 co-fold on
        the sandbox GPU through the marimo kernel API and extracts the model's own
        output scalars. It **never** fabricates, imputes or defaults a value: a
        failed fold, a non-zero exit or a missing scalar raises `RunnerError`, so
        the LBM arm reports an honest failure rather than an invented number
        (features/lbm.py). Per-pair results are cached on the sandbox, so a
        resumed pass re-issues no GPU work for a compound/member already folded.

        Returns a `(rows, peak_vram_gb)` pair: the feature rows and the measured
        peak VRAM in GiB (the FIT number), or `None` when the sandbox could not
        measure it (an unmeasured peak is unknown, never a fabricated 0).

        Raises:
            RunnerError: the sandbox refused the work, a co-fold failed, the job
                timed out, or the result was malformed.
        """
        panel = job.payload.get("panel")
        ligands = job.payload.get("ligands")
        features = list(job.payload.get("features") or ())
        if not panel or not ligands or not features:
            raise RunnerError(
                f"molab job for leg {job.leg.value!r} needs a non-empty 'panel', "
                "'ligands' and 'features' in its payload"
            )

        import uuid

        run_id = uuid.uuid4().hex[:12]
        work = self.sandbox_workdir
        job_dir = f"{work}/jobs/{run_id}"
        try:
            panel_spec = [{"gene": m["gene"], "sequence": m["sequence"]} for m in panel]
        except (KeyError, TypeError) as exc:
            # A panel member missing 'gene'/'sequence' (or not a mapping) is a
            # malformed job: surface the runner's typed error, not a bare
            # KeyError, matching this method's documented contract.
            raise RunnerError(
                f"molab job for leg {job.leg.value!r} has a malformed panel member "
                f"({type(exc).__name__}: {exc}); each member needs 'gene' and 'sequence'"
            ) from exc
        job_spec = {
            "work_dir": work,
            "boltz_bin": f"{self.sandbox_python.rsplit('/', 1)[0]}/boltz",
            "cache_dir": f"{work}/boltz_cache",
            "hf_home": f"{work}/hf",
            "features": features,
            "panel": panel_spec,
            "ligands": dict(ligands),
            "status_path": f"{job_dir}/status.json",
            "result_path": f"{job_dir}/result.json",
        }

        self._launch_boltz_driver(job_dir, job_spec)
        result = self._poll_boltz_driver(job_dir)

        rows_obj = result.get("rows", {})
        if not isinstance(rows_obj, dict):
            # A non-dict `rows` would raise AttributeError on `.items()`; surface
            # it as the runner's typed failure, not a bare coercion error.
            raise RunnerError(
                f"molab returned a malformed result for leg {job.leg.value!r}: "
                f"'rows' is {type(rows_obj).__name__}, not an object of feature rows"
            )
        rows: dict[str, tuple[float, ...]] = {}
        for cid, row in rows_obj.items():
            try:
                values = tuple(float(x) for x in row)
            except (TypeError, ValueError) as exc:
                # A malformed cell (non-numeric, or a row that is not iterable)
                # is the runner's own typed failure, not a bare coercion error
                # leaking out: wrap it so the caller sees a RunnerError.
                raise RunnerError(
                    f"molab returned a malformed feature row for {cid!r} "
                    f"({type(exc).__name__}: {exc}); refusing to coerce it into a number"
                ) from exc
            if not all(math.isfinite(x) for x in values):
                raise RunnerError(
                    f"molab returned a non-finite feature in the row for {cid!r}; "
                    "refusing to pass an invented or NaN number to the LBM arm"
                )
            rows[cid] = values
        if not rows:
            raise RunnerError(
                f"molab produced no feature rows for leg {job.leg.value!r} "
                f"(expected {len(ligands)} compound(s))"
            )

        # F-PEAKVRAM: the driver measures peak VRAM in MiB (the FIT number). Carry
        # it through the typed contract as GiB. An absent or non-positive value
        # (nvidia-smi unavailable, -1) is unknown, not zero -- never a fabricated
        # 0 GiB fit -- so it maps to None.
        peak_mib = result.get("peak_vram_mib")
        peak_vram_gb: float | None = None
        if isinstance(peak_mib, (int, float)) and peak_mib > 0:
            peak_vram_gb = float(peak_mib) / 1024.0
        return rows, peak_vram_gb

    # -- the marimo-kernel execution route (build-plan T22) -------------------
    #
    # The sandbox is a marimo server; code runs in a throwaway scratchpad
    # namespace through POST /api/kernel/execute (SSE), which does NOT touch the
    # owner's open notebook. The session id comes from GET /api/sessions.

    def _require_https(self) -> None:
        """Refuse to put the bearer token on the wire over cleartext.

        The R6 contract has `probe()` classify by HTTP status regardless of scheme
        (it is the liveness check, and a session URL is always owner-supplied as
        https). `probe()` keeps the token off a cleartext wire by attaching the
        bearer header only over https (N-3); these are the heavy token-sending
        call sites that run the actual co-folds (session list, kernel execute),
        where a cleartext URL would stream the bearer token across many requests.
        Here the guard RAISES rather than silently dropping the header: the caller
        asked to execute, and executing against a cleartext endpoint is a
        misconfiguration to surface, not to proceed past (F-SCHEME).
        """
        from urllib.parse import urlparse

        scheme = urlparse(self.url).scheme
        if scheme != "https":
            raise RunnerError(
                f"refusing to send the session token to {self.host}: URL scheme is "
                f"{scheme or '<none>'!r}, not https"
            )

    def _sandbox_session_id(self) -> str:
        import requests

        self._require_https()
        try:
            resp = requests.get(
                f"{self.url}/api/sessions",
                headers={"Authorization": f"Bearer {self._token}"},
                timeout=self.timeout_s,
            )
        except requests.RequestException as exc:
            # Wrap the transport error the way probe() does: host + exception type
            # only, never the raw requests message (which can embed the full URL,
            # bypassing the F-NETLOC host-only redaction).
            raise RunnerError(
                f"transport error listing marimo sessions at {self.host}: {type(exc).__name__}"
            ) from exc
        if resp.status_code != 200:
            raise RunnerError(
                f"could not list marimo sessions at {self.host}: HTTP {resp.status_code}"
            )
        data = resp.json()
        if not isinstance(data, dict) or not data:
            raise RunnerError(f"no active marimo session on the sandbox at {self.host}")
        return next(iter(data.keys()))

    def _sandbox_execute(self, code: str, *, timeout: float) -> tuple[bool, str, str]:
        """Run `code` in the sandbox scratchpad. Returns (success, stdout, stderr).

        Raises RunnerError if the kernel ends the stream without a result -- a
        silent stream end must never read as a successful empty run.
        """
        import requests

        self._require_https()
        session_id = self._sandbox_session_id()
        stdout: list[str] = []
        stderr: list[str] = []
        success: bool | None = None
        done = False
        try:
            with requests.post(
                f"{self.url}/api/kernel/execute",
                headers={
                    "Authorization": f"Bearer {self._token}",
                    "Content-Type": "application/json",
                    "Marimo-Session-Id": session_id,
                },
                json={"code": code},
                stream=True,
                timeout=timeout,
            ) as resp:
                if resp.status_code != 200:
                    raise RunnerError(
                        f"sandbox kernel execute refused at {self.host}: HTTP {resp.status_code}"
                    )
                event: str | None = None
                for raw in resp.iter_lines(decode_unicode=True):
                    if raw is None:
                        continue
                    # decode_unicode=True yields str, but the stub is str | bytes.
                    line = (raw if isinstance(raw, str) else raw.decode("utf-8", "replace")).rstrip(
                        "\r"
                    )
                    if line.startswith("event:"):
                        event = line[len("event:") :].strip()
                    elif line.startswith("data:"):
                        payload = line[len("data:") :].strip()
                        try:
                            obj = json.loads(payload)
                        except ValueError:
                            obj = {"data": payload}
                        if event == "stdout":
                            stdout.append(str(obj.get("data", "")))
                        elif event == "stderr":
                            stderr.append(str(obj.get("data", "")))
                        elif event == "done":
                            success = bool(obj.get("success", True))
                            done = True
                            break
        except requests.RequestException as exc:
            # Same redaction as probe()/_sandbox_session_id: host + exception type
            # only, never the raw requests message (F-NETLOC). RunnerError raised
            # inside is a RuntimeError, not a RequestException, so it propagates.
            raise RunnerError(
                f"transport error on the sandbox kernel at {self.host}: {type(exc).__name__}"
            ) from exc
        if not done:
            raise RunnerError(
                f"sandbox kernel at {self.host} ended the stream with no result; "
                "the code did not complete"
            )
        return bool(success), "".join(stdout), "".join(stderr)

    def _driver_source(self) -> str:
        from pathlib import Path

        return Path(__file__).with_name("_boltz_sandbox_driver.py").read_text(encoding="utf-8")

    def _launch_boltz_driver(self, job_dir: str, job_spec: dict) -> None:
        """Write the driver + job spec to the sandbox and launch it detached."""
        spec_json = json.dumps(job_spec)
        launcher = (
            "import os, subprocess\n"
            f"job_dir = {job_dir!r}\n"
            "os.makedirs(job_dir, exist_ok=True)\n"
            "open(os.path.join(job_dir, 'driver.py'), 'w', encoding='utf-8')"
            f".write({self._driver_source()!r})\n"
            "open(os.path.join(job_dir, 'job.json'), 'w', encoding='utf-8')"
            f".write({spec_json!r})\n"
            f"p = subprocess.Popen([{self.sandbox_python!r}, os.path.join(job_dir, 'driver.py'), "
            "os.path.join(job_dir, 'job.json')], "
            "stdout=open(os.path.join(job_dir, 'driver.log'), 'w'), "
            "stderr=subprocess.STDOUT, start_new_session=True)\n"
            "print('LAUNCHED', p.pid)\n"
        )
        ok, out, err = self._sandbox_execute(launcher, timeout=self.timeout_s)
        if not ok or "LAUNCHED" not in out:
            raise RunnerError(
                f"could not launch the Boltz driver on the sandbox at {self.host}: "
                f"{err.strip() or out.strip() or 'no output'}"
            )

    def _poll_boltz_driver(self, job_dir: str) -> dict:
        """Poll the driver's status until done/failed/deadline; return the result JSON."""
        reader = (
            "import os, json\n"
            f"sp = {job_dir + '/status.json'!r}\n"
            f"rp = {job_dir + '/result.json'!r}\n"
            "s = json.load(open(sp)) if os.path.exists(sp) else {'state': 'pending'}\n"
            "r = json.load(open(rp)) if os.path.exists(rp) else None\n"
            "print(json.dumps({'status': s, 'result': r}))\n"
        )
        deadline = time.monotonic() + self.exec_timeout_s
        last_detail = ""
        while True:
            ok, out, _err = self._sandbox_execute(reader, timeout=self.timeout_s)
            if ok and out.strip():
                try:
                    payload = json.loads(out.strip().splitlines()[-1])
                except ValueError:
                    payload = {}
                status = payload.get("status") or {}
                last_detail = status.get("detail", last_detail)
                state = status.get("state")
                if state == "done":
                    result = payload.get("result")
                    if not isinstance(result, dict) or "rows" not in result:
                        raise RunnerError(
                            f"the Boltz driver reported done but wrote no rows ({self.host})"
                        )
                    return result
                if state == "failed":
                    result = payload.get("result") or {}
                    raise RunnerError(
                        f"a Boltz co-fold failed on the sandbox ({self.host}): "
                        f"{result.get('error') or status.get('detail') or 'unknown failure'}"
                    )
            if time.monotonic() > deadline:
                raise RunnerError(
                    f"the Boltz job did not finish within {self.exec_timeout_s:.0f}s on "
                    f"{self.host} (last progress: {last_detail or 'none'}). Not escalating: "
                    "a slow run is not a runner-availability finding"
                )
            time.sleep(self.poll_interval_s)
