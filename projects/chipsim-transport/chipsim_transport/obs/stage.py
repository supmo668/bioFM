"""A&D §A4 — one decorator that makes a step traced (R7) and resumable (R8).

R7 and R8 wrap the same seam, so they are one concern in the code. The payoff is
that there is no stage which writes a checkpoint by hand, and therefore no stage
that can forget to -- which is what "checkpointed from the first run, not
retrofitted" actually requires in practice.

Usage::

    @stage("features.fallback")
    def featurize(records, *, config): ...

The wrapped function must be a pure function of its declared inputs. If it reads
hidden state, the content-addressed key will not see that state change and a
stale result will be served -- the one way to misuse this.
"""

from __future__ import annotations

import functools
import logging
from typing import TYPE_CHECKING, Any, TypeVar

from chipsim_transport.obs.checkpoint import CheckpointKey, CheckpointStore
from chipsim_transport.obs.weave import init_tracing

if TYPE_CHECKING:
    from collections.abc import Callable

log = logging.getLogger(__name__)

T = TypeVar("T")


class StageContext:
    """Per-run wiring handed to the decorated stages."""

    def __init__(
        self,
        store: CheckpointStore,
        *,
        trace: bool = True,
    ) -> None:
        self.store = store
        self.trace = trace
        self._traced = False

    def ensure_tracing(self) -> None:
        """Initialise tracing once per run. Raises if it is required and fails."""
        if self.trace and not self._traced:
            init_tracing()
            self._traced = True


def stage(
    name: str,
    *,
    serialise: Callable[[Any], Any] | None = None,
    deserialise: Callable[[Any], Any] | None = None,
    checkpoint: bool = True,
) -> Callable[[Callable[..., T]], Callable[..., T]]:
    """Make a function a traced, checkpointed pipeline stage.

    The decorated function takes an optional `ctx: StageContext` keyword. With no
    context it runs plainly -- so a stage stays directly callable and unit-
    testable without a store or a backend.

    Args:
        name: stage name; part of the checkpoint key and the trace.
        serialise: convert the result to something JSON-serialisable.
        deserialise: rebuild the result from that form on a cache hit. Required
            whenever `serialise` is given: a checkpoint that cannot be rebuilt
            into the real type would hand the next stage a dict where it
            expected an object, which fails far from the cause.
        checkpoint: when False, the stage is TRACED (R7) but never checkpointed
            (R8). This is for a STATEFUL stage -- the five-verb env's
            `reset`/`step`/`score` -- whose result depends on mutable per-episode
            state the content key cannot see. Checkpointing such a stage would
            serve a stale snapshot for a different episode that shares the config
            and declared inputs (and `reset` additionally sets instance state a
            cache hit would skip), so those verbs trace but recompute every call
            (F-STAGE).
    """
    if (serialise is None) != (deserialise is None):
        raise ValueError(
            f"stage {name!r}: serialise and deserialise must be given together, "
            "or a cache hit returns a different type than a cache miss"
        )
    if not checkpoint and serialise is not None:
        raise ValueError(
            f"stage {name!r}: serialise/deserialise are meaningless with "
            "checkpoint=False -- an uncheckpointed stage has nothing to (de)serialise"
        )

    def decorate(fn: Callable[..., T]) -> Callable[..., T]:
        @functools.wraps(fn)
        def wrapper(*args: Any, ctx: StageContext | None = None, **kwargs: Any) -> T:
            if ctx is None:
                return fn(*args, **kwargs)

            ctx.ensure_tracing()

            # A stateful stage traces but never checkpoints: recompute every call
            # so a stale snapshot can never be served (F-STAGE).
            if not checkpoint:
                return fn(*args, **kwargs)

            # Resolve the config that keys the checkpoint. An explicit `config=`
            # kwarg wins (a free-function stage, e.g. the pipeline ingest/split/
            # features stages). Otherwise, for a CHECKPOINTED BOUND METHOD stage,
            # the config lives on the instance (`self.config`, A&D §2.2/§2.3): take
            # it from there, and drop the instance itself from the input
            # fingerprint. Its default repr embeds a memory address, which would
            # make every run's key unique (defeating resumption) and leave the
            # config out of the key entirely (F-STAGE). (The env verbs reset/step/
            # score are `checkpoint=False` and returned above, so they never reach
            # here — they are stateful and must not checkpoint.)
            config = kwargs.get("config")
            fingerprint_args = args
            if config is None and args and hasattr(args[0], "config"):
                config = args[0].config
                fingerprint_args = args[1:]

            key = CheckpointKey.build(
                name,
                config=_reduce(config),
                inputs=_fingerprint(fingerprint_args, kwargs),
            )

            if ctx.store.has(key):
                log.info("stage %s: resuming from checkpoint %s", name, key.value)
                cached = ctx.store.get(key)
                return deserialise(cached) if deserialise else cached

            result = fn(*args, **kwargs)
            ctx.store.put(key, serialise(result) if serialise else result)
            return result

        # Marks this callable as a checkpointed stage. Introspectable so a
        # test can assert which functions are stages -- `evaluate` must NOT be
        # one, because a cached verdict is a stale scientific conclusion.
        wrapper.stage_name = name  # ty: ignore[missing-attribute]
        # Introspectable so a test can assert which stages are exempt from
        # checkpointing (the stateful verbs), not only which are stages.
        wrapper.checkpoints = checkpoint  # ty: ignore[missing-attribute]
        return wrapper

    return decorate


def _reduce(obj: Any) -> Any:
    """Reduce one object to a stable, serialisable value.

    An object that declares its own key view (`.key`) supplies it. That is how
    a config object gets into the checkpoint key: the alternative -- hashing
    the object itself -- fails on any field that is not JSON-serialisable, and
    hashing its repr would embed a memory address.
    """
    if isinstance(obj, (str, int, float, bool, type(None))):
        return obj
    if isinstance(obj, (list, tuple)):
        return [_reduce(o) for o in obj]
    if isinstance(obj, dict):
        return {str(k): _reduce(v) for k, v in sorted(obj.items(), key=lambda kv: str(kv[0]))}
    for attr in ("key", "compound_id", "value"):
        if hasattr(obj, attr):
            view = getattr(obj, attr)
            # `EnvConfig.key()` is the declared checkpoint config view (A&D §2.2):
            # a zero-arg method, so call it. (`compound_id`/`value` are plain
            # attributes.) Without this the bound method would fall through to
            # `repr`, embedding a memory address and hiding the config.
            if attr == "key" and callable(view):
                view = view()
            return _reduce(view)
    return repr(obj)


def _fingerprint(args: tuple[Any, ...], kwargs: dict[str, Any]) -> Any:
    """Reduce a call's inputs to something hashable and stable.

    Objects that declare their own identity (a `compound_id`, a `.value`) are
    reduced to it; everything else falls back to `repr`. The fallback is the
    risky half -- a repr that embeds a memory address would make every key
    unique and defeat resumption -- so the dataclasses this pipeline passes
    around are all frozen with value-based reprs.
    """

    return {"args": _reduce(list(args)), "kwargs": _reduce(kwargs)}
