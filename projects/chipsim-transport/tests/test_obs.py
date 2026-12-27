"""T6 — tracing (R7) and checkpointing (R8)."""

from __future__ import annotations

from pathlib import Path

import pytest

from chipsim_transport.obs.checkpoint import (
    CheckpointError,
    CheckpointKey,
    CheckpointStore,
    digest,
)
from chipsim_transport.obs.stage import StageContext, stage
from chipsim_transport.obs.weave import (
    DEFAULT_ENTITY,
    TracingConfig,
    TracingError,
    init_tracing,
    reset_tracing_for_tests,
)


@pytest.fixture(autouse=True)
def _clean_tracing_latch():
    reset_tracing_for_tests()
    yield
    reset_tracing_for_tests()


@pytest.fixture
def store(tmp_path: Path) -> CheckpointStore:
    return CheckpointStore(tmp_path / "ckpt")


# ------------------------------------------------------------ R8 checkpoints


def test_digest_is_stable_across_equal_payloads() -> None:
    # Two structurally equal configs must give one key, or the cache misses and
    # the run re-pays.
    assert digest({"a": 1, "b": [2, 3]}) == digest({"b": [2, 3], "a": 1})


def test_digest_changes_with_content() -> None:
    assert digest({"a": 1}) != digest({"a": 2})


def test_unserialisable_payload_is_refused() -> None:
    with pytest.raises(CheckpointError, match="not serialisable"):
        digest({"f": object()})


def test_key_changes_with_config() -> None:
    a = CheckpointKey.build("s", config={"seed": 1}, inputs=[1])
    b = CheckpointKey.build("s", config={"seed": 2}, inputs=[1])
    assert a.value != b.value


def test_key_changes_with_inputs() -> None:
    a = CheckpointKey.build("s", config={"seed": 1}, inputs=[1])
    b = CheckpointKey.build("s", config={"seed": 1}, inputs=[2])
    assert a.value != b.value


def test_roundtrip(store: CheckpointStore) -> None:
    key = CheckpointKey.build("s", config={}, inputs=[1])
    assert not store.has(key)
    store.put(key, {"n": 5})
    assert store.has(key)
    assert store.get(key) == {"n": 5}


def test_corrupt_checkpoint_raises_rather_than_reading_as_absent(
    store: CheckpointStore,
) -> None:
    # A corrupt file must not look like "no checkpoint": that would silently
    # re-run and re-spend while hiding a storage fault.
    key = CheckpointKey.build("s", config={}, inputs=[1])
    store.put(key, {"n": 5})
    path = store.root / "s" / f"{key.value}.json"
    path.write_text("{ not json", encoding="utf-8")
    with pytest.raises(CheckpointError, match="could not be read"):
        store.get(key)


def test_checkpoints_can_be_disabled_explicitly(store: CheckpointStore, monkeypatch) -> None:
    monkeypatch.setenv("CHIPSIM_CHECKPOINTS", "off")
    key = CheckpointKey.build("s", config={}, inputs=[1])
    store.put(key, {"n": 5})
    assert not store.has(key)


# ----------------------------------------------------------------- R7 Weave


def test_entity_is_the_measured_one() -> None:
    assert DEFAULT_ENTITY == "wildcard-ml"
    assert TracingConfig().target == "wildcard-ml/chipsim-transport-poc"


def test_tracing_disabled_returns_none() -> None:
    assert init_tracing(TracingConfig(enabled=False)) is None


def test_missing_credential_fails_loud(monkeypatch) -> None:
    # R7: never silently drop traces.
    monkeypatch.delenv("WANDB_API_KEY", raising=False)
    with pytest.raises(TracingError, match="WANDB_API_KEY"):
        init_tracing(TracingConfig(enabled=True))


def test_unreachable_backend_fails_loud(monkeypatch) -> None:
    monkeypatch.setenv("WANDB_API_KEY", "x" * 8)

    # weave is the optional `obs` extra; skip (not error) when it is absent,
    # so the suite runs without --all-extras instead of collecting an
    # ImportError here.
    weave = pytest.importorskip("weave")

    def boom(_target: str) -> None:
        raise RuntimeError("backend refused")

    monkeypatch.setattr(weave, "init", boom)
    with pytest.raises(TracingError, match="Refusing to run"):
        init_tracing(TracingConfig(enabled=True))


def test_tracing_defaults_to_on_when_unset(monkeypatch) -> None:
    # The safe default for an observability requirement is on-and-loud.
    monkeypatch.delenv("CHIPSIM_TRACING", raising=False)
    assert TracingConfig.from_env().enabled is True


def test_tracing_off_is_explicit(monkeypatch) -> None:
    monkeypatch.setenv("CHIPSIM_TRACING", "off")
    assert TracingConfig.from_env().enabled is False


# ----------------------------------------------------------------- @stage


def test_stage_without_context_runs_plainly() -> None:
    @stage("plain")
    def double(x: int) -> int:
        return x * 2

    assert double(4) == 8


def test_stage_resumes_from_checkpoint(store: CheckpointStore) -> None:
    calls: list[int] = []

    @stage("counted")
    def work(x: int, *, config: dict | None = None) -> int:
        calls.append(x)
        return x * 2

    ctx = StageContext(store, trace=False)
    assert work(3, config={"a": 1}, ctx=ctx) == 6
    assert work(3, config={"a": 1}, ctx=ctx) == 6
    # Second call served from the checkpoint: the body ran once.
    assert calls == [3]


def test_changed_config_reruns_the_stage(store: CheckpointStore) -> None:
    calls: list[int] = []

    @stage("cfg")
    def work(x: int, *, config: dict | None = None) -> int:
        calls.append(x)
        return x

    ctx = StageContext(store, trace=False)
    work(1, config={"seed": 1}, ctx=ctx)
    work(1, config={"seed": 2}, ctx=ctx)
    # A stale hit must be unreachable, not merely unlikely.
    assert len(calls) == 2


def test_changed_input_reruns_the_stage(store: CheckpointStore) -> None:
    calls: list[int] = []

    @stage("inp")
    def work(x: int, *, config: dict | None = None) -> int:
        calls.append(x)
        return x

    ctx = StageContext(store, trace=False)
    work(1, config={}, ctx=ctx)
    work(2, config={}, ctx=ctx)
    assert len(calls) == 2


def test_serialise_without_deserialise_is_refused() -> None:
    # Otherwise a cache hit returns a dict where a cache miss returns an object.
    with pytest.raises(ValueError, match="must be given together"):

        @stage("bad", serialise=list)
        def f() -> list:
            return []


def test_stage_takes_config_from_the_bound_instance(store: CheckpointStore) -> None:
    """F-STAGE: a `@stage` method's checkpoint key must be a function of the
    instance's config (via `.config.key()`), not of the instance's identity.

    Before the fix, a verb method ran with `config=None` (no `config` kwarg) and
    `self` entered the input fingerprint via its default repr (a memory address),
    so (a) the config never reached the key — two different configs collided —
    and (b) a fresh instance with an EQUAL config never resumed from the
    checkpoint, re-paying every GPU leg. Both are fatal to P5.3's resumable,
    traced corpus pass.
    """
    calls: list[tuple[int, int]] = []

    class _Cfg:
        def __init__(self, seed: int) -> None:
            self.seed = seed

        def key(self) -> dict:
            return {"seed": self.seed}

    class _Env:
        def __init__(self, seed: int) -> None:
            self.config = _Cfg(seed)

        @stage("env.like")
        def work(self, *, x: int) -> int:
            calls.append((id(self), x))
            return x * 10

    ctx = StageContext(store, trace=False)

    e1 = _Env(seed=1)
    assert e1.work(x=5, ctx=ctx) == 50
    # A DIFFERENT instance with an EQUAL config resumes from the checkpoint —
    # the key must not depend on the instance's identity.
    e1_again = _Env(seed=1)
    assert e1_again.work(x=5, ctx=ctx) == 50
    assert len(calls) == 1, "equal config must resume, not re-run"

    # A different config must re-run (the config is in the key).
    e2 = _Env(seed=2)
    assert e2.work(x=5, ctx=ctx) == 50
    assert len(calls) == 2, "a config change must make the stale hit unreachable"


def test_stage_checkpoint_false_traces_but_never_checkpoints(store: CheckpointStore) -> None:
    """F-STAGE: a stateful verb (`reset`/`step`/`score`) must trace (R7) but
    never checkpoint (R8).

    The content key is a function of (config, declared inputs) only; it cannot
    see the mutable per-episode state those verbs read, so a checkpoint would
    serve a STALE snapshot for a different episode that happens to share the
    config and declared inputs. `checkpoint=False` keeps the trace and drops the
    checkpoint, so the verb recomputes every call.
    """
    calls: list[int] = []

    @stage("env.like", checkpoint=False)
    def work(x: int, *, config: dict | None = None) -> int:
        calls.append(x)
        return x * 2

    ctx = StageContext(store, trace=False)
    assert work(3, config={"a": 1}, ctx=ctx) == 6
    assert work(3, config={"a": 1}, ctx=ctx) == 6
    # Same config + inputs, yet it RAN TWICE: no stale checkpoint hit.
    assert calls == [3, 3]
    # And nothing was written to the store.
    assert not list(store.root.rglob("*.json"))
    # The flag is introspectable, so a test can assert which stages are exempt.
    assert work.checkpoints is False  # ty: ignore[missing-attribute]


def test_stage_checkpoint_false_still_traces(monkeypatch, store: CheckpointStore) -> None:
    """F-STAGE, the R7 half: a `checkpoint=False` stage must still initialise
    tracing when a context asks for it.

    `ensure_tracing()` runs before the `checkpoint=False` short-circuit, so the
    stateful verbs still trace (R7). If a refactor moved it after the short-
    circuit, the verbs would silently stop tracing — this test goes red then.
    """
    import chipsim_transport.obs.stage as stage_mod

    calls: list[int] = []
    monkeypatch.setattr(stage_mod, "init_tracing", lambda *a, **k: calls.append(1))

    @stage("env.like", checkpoint=False)
    def work(x: int, *, config: dict | None = None) -> int:
        return x * 2

    ctx = StageContext(store, trace=True)
    assert work(3, config={"a": 1}, ctx=ctx) == 6
    assert calls == [1], "a checkpoint=False stage must still initialise tracing (R7)"
    assert not list(store.root.rglob("*.json")), "but it must not checkpoint"


def test_stage_roundtrips_a_custom_type(store: CheckpointStore) -> None:
    class Box:
        def __init__(self, n: int) -> None:
            self.n = n

        def __eq__(self, other: object) -> bool:
            return isinstance(other, Box) and other.n == self.n

    @stage("boxed", serialise=lambda b: {"n": b.n}, deserialise=lambda d: Box(d["n"]))
    def make(n: int, *, config: dict | None = None) -> Box:
        return Box(n)

    ctx = StageContext(store, trace=False)
    first = make(2, config={}, ctx=ctx)
    second = make(2, config={}, ctx=ctx)
    # The cache hit must come back as a Box, not as the dict it was stored as.
    assert isinstance(second, Box)
    assert first == second
