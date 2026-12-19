"""Tracing and checkpoints: one decorator, two requirements (R7, R8, A&D §A4, §8).

The content-addressed key is the whole claim of §A1: a step number resumes the wrong work the
moment a config changes, so resume must key on `(stage, code version, config, input digest)`.
The tests below are written against the step-numbered implementation — one that resumes a
stage because "stage 3 is done" — by changing the config and the inputs and requiring the key
to move, and by requiring an unchanged call to be served from the store rather than re-run.

Fail-loud is the other half: a run that cannot trace stops (R7 acceptance 2). A silent drop
makes the owner's live view quietly wrong, which is worse than no live view.
"""

from __future__ import annotations

import signal

import pytest

from chipsim_transport.obs.checkpoint import (
    CODE_VERSION,
    CheckpointError,
    CheckpointKey,
    CheckpointStore,
    digest,
)
from chipsim_transport.obs.stage import StageContext, stage
from chipsim_transport.obs.weave import (
    DEFAULT_ENTITY,
    DEFAULT_PROJECT,
    TracingConfig,
    TracingError,
    init_tracing,
)


# ── Digests and keys (R8) ────────────────────────────────────────────────────


def test_r8_digest_is_stable_across_calls() -> None:
    payload = {"b": [1, 2, 3], "a": "x"}
    assert digest(payload) == digest({"a": "x", "b": [1, 2, 3]})


def test_r8_digest_separates_different_payloads() -> None:
    assert digest({"a": 1}) != digest({"a": 2})
    assert digest([1, 2]) != digest([2, 1])


def test_r8_an_undigestable_payload_raises_rather_than_hashing_its_address() -> None:
    """`repr()` of an object contains its id, so a fallback digest would be stable inside a
    process and different in the next one: resume would silently stop working."""
    with pytest.raises(CheckpointError):
        digest(object())


def test_r8_the_key_is_content_addressed_not_step_numbered() -> None:
    base = CheckpointKey.build("features", config={"panel": "abcb1"}, inputs=["a", "b"])
    same = CheckpointKey.build("features", config={"panel": "abcb1"}, inputs=["a", "b"])
    other_config = CheckpointKey.build("features", config={"panel": "abcg2"}, inputs=["a", "b"])
    other_inputs = CheckpointKey.build("features", config={"panel": "abcb1"}, inputs=["a", "c"])
    other_stage = CheckpointKey.build("surrogate", config={"panel": "abcb1"}, inputs=["a", "b"])

    assert base.value == same.value
    assert len({base.value, other_config.value, other_inputs.value, other_stage.value}) == 4
    assert base.stage == "features"
    assert base.code_version == CODE_VERSION


def test_r8_the_key_carries_the_code_version() -> None:
    """Resuming across a code change is resuming the wrong work."""
    key = CheckpointKey.build("features", config={}, inputs=[])
    moved = CheckpointKey(
        stage=key.stage,
        code_version=key.code_version + "-next",
        config_digest=key.config_digest,
        input_digest=key.input_digest,
    )
    assert key.value != moved.value


# ── The store (R8) ───────────────────────────────────────────────────────────


def test_r8_the_store_round_trips_a_result(tmp_path) -> None:
    store = CheckpointStore(tmp_path)
    key = CheckpointKey.build("ingest", config={"source": "Caco2_Wang"}, inputs=[])
    assert store.has(key) is False
    store.put(key, {"rows": 910})
    assert store.has(key) is True
    assert store.get(key) == {"rows": 910}


def test_r8_a_changed_config_is_a_miss(tmp_path) -> None:
    store = CheckpointStore(tmp_path)
    store.put(CheckpointKey.build("ingest", config={"frac": 0.2}, inputs=[]), {"rows": 1})
    assert store.has(CheckpointKey.build("ingest", config={"frac": 0.3}, inputs=[])) is False


def test_r8_the_store_survives_a_new_process(tmp_path) -> None:
    key = CheckpointKey.build("ingest", config={}, inputs=[])
    CheckpointStore(tmp_path).put(key, {"rows": 1})
    assert CheckpointStore(tmp_path).has(key) is True


def test_r8_a_corrupt_checkpoint_raises_rather_than_returning_nothing(tmp_path) -> None:
    """A truncated file is the ordinary outcome of the interrupted run checkpoints exist for.
    Reading it as "no checkpoint" silently re-runs; reading it as an empty result is worse."""
    store = CheckpointStore(tmp_path)
    key = CheckpointKey.build("ingest", config={}, inputs=[])
    store.put(key, {"rows": 1})
    written = [p for p in tmp_path.rglob("*") if p.is_file()]
    assert written, "put() must write something durable"
    for path in written:
        path.write_bytes(b"\x00 not a checkpoint")
    with pytest.raises(CheckpointError):
        store.get(key)


def test_r8_checkpoints_can_be_switched_off_by_env(monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("CHIPSIM_CHECKPOINTS", "off")
    assert CheckpointStore(tmp_path).enabled is False
    monkeypatch.delenv("CHIPSIM_CHECKPOINTS", raising=False)
    assert CheckpointStore(tmp_path).enabled is True


# ── The @stage decorator (R7 + R8 on one seam) ───────────────────────────────


def test_r8_a_completed_stage_is_not_re_run(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("CHIPSIM_TRACING", "off")
    calls = []

    @stage("counted")
    def work(n: int, ctx: StageContext | None = None) -> int:
        calls.append(n)
        return n * 2

    ctx = StageContext(CheckpointStore(tmp_path), trace=False)
    assert work(21, ctx=ctx) == 42
    assert work(21, ctx=ctx) == 42
    assert calls == [21], "the second call must be served from the checkpoint"


def test_r8_a_changed_input_re_runs_the_stage(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("CHIPSIM_TRACING", "off")
    calls = []

    @stage("counted")
    def work(n: int, ctx: StageContext | None = None) -> int:
        calls.append(n)
        return n * 2

    ctx = StageContext(CheckpointStore(tmp_path), trace=False)
    assert work(21, ctx=ctx) == 42
    assert work(22, ctx=ctx) == 44
    assert calls == [21, 22]


def test_r8_a_stage_runs_normally_without_a_context(monkeypatch) -> None:
    monkeypatch.setenv("CHIPSIM_TRACING", "off")

    @stage("plain")
    def work(n: int, ctx: StageContext | None = None) -> int:
        return n + 1

    assert work(1) == 2


def test_r8_half_a_serialiser_pair_is_a_usage_error() -> None:
    """§2: a cache hit would otherwise return a different type than a cache miss."""
    with pytest.raises(ValueError):
        stage("x", serialise=lambda v: v)
    with pytest.raises(ValueError):
        stage("x", deserialise=lambda v: v)


# ── Tracing (R7) ─────────────────────────────────────────────────────────────


def test_r7_the_default_target_is_the_board_s_project() -> None:
    config = TracingConfig()
    assert (config.entity, config.project) == (DEFAULT_ENTITY, DEFAULT_PROJECT)
    assert config.target == f"{DEFAULT_ENTITY}/{DEFAULT_PROJECT}"


def test_r7_tracing_can_be_switched_off_by_env(monkeypatch) -> None:
    monkeypatch.setenv("CHIPSIM_TRACING", "off")
    assert TracingConfig.from_env().enabled is False
    monkeypatch.delenv("CHIPSIM_TRACING", raising=False)
    assert TracingConfig.from_env().enabled is True


def test_r7_disabled_tracing_initialises_to_nothing(monkeypatch) -> None:
    monkeypatch.setenv("CHIPSIM_TRACING", "off")
    assert init_tracing(TracingConfig(enabled=False)) is None


def test_r7_an_unreachable_backend_fails_loud(monkeypatch) -> None:
    """R7 acceptance 2. Traces are never silently dropped: a run whose live view would be
    wrong stops instead. The backend here is a closed loopback port, so "unreachable" is a
    fact about the socket rather than about the network the referee happens to be on.

    The alarm bounds the call: a tracer that hangs on an unreachable backend is the same
    defect wearing a different coat, and a sealed suite must not be the thing that hangs.
    """
    import socket

    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()

    monkeypatch.setenv("WANDB_BASE_URL", f"http://127.0.0.1:{port}")
    monkeypatch.setenv("WANDB_API_KEY", "0" * 40)
    monkeypatch.setenv("WANDB__SERVICE_WAIT", "5")
    monkeypatch.delenv("WANDB_MODE", raising=False)

    def timed_out(signum, frame):  # pragma: no cover - only on a hang
        raise TimeoutError("init_tracing did not return within 60s")

    previous = signal.signal(signal.SIGALRM, timed_out)
    signal.alarm(60)
    try:
        with pytest.raises(TracingError):
            init_tracing(TracingConfig(enabled=True))
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, previous)
