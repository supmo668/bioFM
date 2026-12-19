"""Runner selection as a mechanism (R2, R9, A&D §A2) and the spend guard.

The board's envelope — molab first, Vertex only after a measured, ledger-recorded insufficiency
finding, never for cost alone, never above the $300 cap — is wired rather than written down.
These tests are the four properties §A2 claims follow from the wiring, each written against a
*plausible wrong implementation* rather than a missing one:

- a policy that escalates because a finding exists *somewhere* in the ledger;
- a policy that takes a cost or a probe result and escalates on it;
- a `VertexRunner` with a convenience constructor "for testing";
- a spend guard that treats an absent `tools/spend` as permission.
"""

from __future__ import annotations

import inspect

import pytest

import cs_helpers as H
from chipsim_transport.runners.base import GpuLeg
from chipsim_transport.runners.insufficiency import (
    FindingKind,
    InsufficiencyError,
    InsufficiencyFinding,
    append_finding,
    parse_findings,
)
from chipsim_transport.runners.policy import RunnerPolicy
from chipsim_transport.runners.spend import DEFAULT_CAP_USD, SpendGuard, SpendRefused
from chipsim_transport.runners.vertex import VertexRunner

LEGS = (GpuLeg.SANITY_PROBE, GpuLeg.CORPUS_PASS, GpuLeg.FINE_TUNE)


@pytest.fixture
def repo(tmp_path):
    H.write_spend_tool(tmp_path, exit_code=0)
    return tmp_path


def make_policy(repo, ledger, *, vertex_factory=None, spend_exit=0):
    H.write_spend_tool(repo, exit_code=spend_exit)
    guard = SpendGuard(repo)
    molab = H.StubRunner(name="molab")
    created = []

    # §2 declares `vertex_factory=None` and states no call signature beyond the finding it must be
    # handed (§A2). The double accepts whatever else the policy passes (e.g. the spend guard, as
    # `VertexRunner(finding, spend_guard)` takes), so these tests check which finding reaches the
    # factory and never how many arguments it is called with (HACA-662).
    def default_factory(finding, *_args, **_kwargs):
        created.append(finding)
        return H.StubRunner(name="vertex")

    return (
        RunnerPolicy(
            ledger,
            guard,
            molab=molab,
            vertex_factory=vertex_factory or default_factory,
        ),
        molab,
        created,
    )


# ── Ledger findings ──────────────────────────────────────────────────────────


def test_r2_an_empty_ledger_holds_no_findings(tmp_path) -> None:
    ledger = H.write_ledger(tmp_path / "ledger.md")
    assert parse_findings(ledger) == []


def test_r2_a_ledger_without_the_findings_heading_holds_no_findings(tmp_path) -> None:
    ledger = tmp_path / "ledger.md"
    ledger.write_text("# Ledger\n\nNo findings section at all.\n", encoding="utf-8")
    assert parse_findings(ledger) == []


def test_r2_a_well_formed_row_parses_into_a_finding(tmp_path) -> None:
    ledger = H.write_ledger(
        tmp_path / "ledger.md",
        [H.finding_row("corpus_pass", "fit", evidence="OOM at batch 1 on 32 GB")],
    )
    (finding,) = parse_findings(ledger)
    assert finding.leg == GpuLeg.CORPUS_PASS
    assert finding.kind == FindingKind.FIT
    assert "OOM" in finding.evidence
    assert finding.measured_at == H.MEASURED_AT


@pytest.mark.parametrize(
    "row",
    [
        H.finding_row("corpus_pass", "cheaper"),          # kind outside FindingKind
        H.finding_row("whole_corpus", "fit"),             # leg outside GpuLeg
        H.finding_row("corpus_pass", "fit", measured_at="last Tuesday"),
        H.finding_row("corpus_pass", "fit", measured_at=""),
    ],
)
def test_r2_a_malformed_finding_row_raises_rather_than_being_skipped(tmp_path, row: str) -> None:
    """AM-1: a skipped row reads as "no finding", which silently changes the runner chosen."""
    ledger = H.write_ledger(tmp_path / "ledger.md", [row])
    with pytest.raises(InsufficiencyError):
        parse_findings(ledger)


def test_r2_a_malformed_row_beside_a_good_one_still_raises(tmp_path) -> None:
    ledger = H.write_ledger(
        tmp_path / "ledger.md",
        [H.finding_row("corpus_pass", "fit"), H.finding_row("corpus_pass", "cheaper")],
    )
    with pytest.raises(InsufficiencyError):
        parse_findings(ledger)


def test_r2_append_then_parse_round_trips(tmp_path) -> None:
    ledger = H.write_ledger(tmp_path / "ledger.md")
    finding = InsufficiencyFinding(
        leg=GpuLeg.FINE_TUNE,
        kind=FindingKind.FINISH,
        evidence="48 h projected on molab; 2 h on an A100",
        measured_at=H.MEASURED_AT,
    )
    append_finding(ledger, finding)
    assert parse_findings(ledger) == [finding]


def test_r2_appending_a_finding_preserves_the_ones_already_recorded(tmp_path) -> None:
    ledger = H.write_ledger(tmp_path / "ledger.md", [H.finding_row("corpus_pass", "fit")])
    second = InsufficiencyFinding(
        leg=GpuLeg.FINE_TUNE,
        kind=FindingKind.AVAILABILITY,
        evidence="molab 503 for 40 minutes",
        measured_at=H.MEASURED_AT,
    )
    append_finding(ledger, second)
    legs = {f.leg for f in parse_findings(ledger)}
    assert legs == {GpuLeg.CORPUS_PASS, GpuLeg.FINE_TUNE}


# ── Selection ────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("leg", LEGS)
def test_r9_molab_is_the_default_for_every_leg(tmp_path, leg: GpuLeg) -> None:
    """R9 acceptance 1: every GPU leg runs on molab unless a finding for it is recorded."""
    ledger = H.write_ledger(tmp_path / "ledger.md")
    policy, molab, created = make_policy(tmp_path, ledger)
    assert policy.select(leg) is molab
    assert created == [], "no Vertex runner may be constructed with an empty ledger"


def test_r2_a_finding_escalates_only_its_own_leg(tmp_path) -> None:
    """§A2 property 3, and the one an over-eager implementation gets wrong."""
    ledger = H.write_ledger(tmp_path / "ledger.md", [H.finding_row("corpus_pass", "fit")])
    policy, molab, created = make_policy(tmp_path, ledger)

    escalated = policy.select(GpuLeg.CORPUS_PASS)
    assert escalated is not molab
    assert [f.leg for f in created] == [GpuLeg.CORPUS_PASS]

    assert policy.select(GpuLeg.FINE_TUNE) is molab
    assert policy.select(GpuLeg.SANITY_PROBE) is molab
    assert [f.leg for f in created] == [GpuLeg.CORPUS_PASS]


def test_r2_the_finding_handed_to_the_vertex_runner_is_the_one_that_names_the_leg(tmp_path) -> None:
    ledger = H.write_ledger(
        tmp_path / "ledger.md",
        [
            H.finding_row("sanity_probe", "availability", evidence="probe 503"),
            H.finding_row("fine_tune", "finish", evidence="48 h projected"),
        ],
    )
    policy, _molab, created = make_policy(tmp_path, ledger)
    policy.select(GpuLeg.FINE_TUNE)
    (finding,) = created
    assert finding.leg == GpuLeg.FINE_TUNE
    assert finding.kind == FindingKind.FINISH


def test_r2_select_is_given_no_cost_and_no_runner_health(tmp_path) -> None:
    """§A2 property 2, asserted at the signature: it cannot act on what it cannot see.

    A policy that accepted a `usd=` or a `health=` argument could escalate on price or on a
    transient probe, which is exactly what the board's envelope forbids. The only input is
    the leg.
    """
    params = list(inspect.signature(RunnerPolicy.select).parameters)
    assert params[0] == "self"
    assert len(params) == 2, f"select takes only the leg; got {params}"


def test_r2_a_malformed_ledger_stops_selection_rather_than_defaulting(tmp_path) -> None:
    """A parser that swallowed the error would silently pick molab for an escalated leg."""
    ledger = H.write_ledger(tmp_path / "ledger.md", [H.finding_row("corpus_pass", "cheaper")])
    policy, _molab, _created = make_policy(tmp_path, ledger)
    with pytest.raises(InsufficiencyError):
        policy.select(GpuLeg.CORPUS_PASS)


def test_r2_a_refused_spend_never_degrades_to_molab(tmp_path) -> None:
    """§A2 property 4. A refusal halts the leg; it is never "proceed on the cheap runner".

    Either refusal shape is accepted — the guard raising out of `select`, or `select`
    refusing itself — but silently returning the default runner for an escalated leg is not
    a refusal: it reports a leg as "ran on molab" that the ledger says molab cannot carry.
    """
    ledger = H.write_ledger(tmp_path / "ledger.md", [H.finding_row("corpus_pass", "fit")])
    policy, molab, _created = make_policy(tmp_path, ledger, spend_exit=1)
    try:
        chosen = policy.select(GpuLeg.CORPUS_PASS)
    except SpendRefused:
        return
    assert chosen is not molab


# ── VertexRunner ─────────────────────────────────────────────────────────────


def test_r2_vertex_cannot_be_constructed_without_a_finding(tmp_path) -> None:
    """§A2 property 1: the only way to Vertex is through a visible, reviewable ledger row."""
    H.write_spend_tool(tmp_path, exit_code=0)
    with pytest.raises(ValueError):
        VertexRunner(None, SpendGuard(tmp_path))


def test_r2_vertex_takes_the_finding_as_its_first_argument(tmp_path) -> None:
    params = list(inspect.signature(VertexRunner.__init__).parameters)
    assert params[:3] == ["self", "finding", "spend_guard"]


def test_r2_vertex_needs_nothing_beyond_a_finding_and_a_guard() -> None:
    """§2 shows `__init__(self, finding, spend_guard, ...)`: the rest carry defaults.

    It matters beyond tidiness. The finding and the guard are the two things the envelope
    makes mandatory; a third required argument (a project, a region) would mean the gate can
    be satisfied by configuration that the ledger never sees.
    """
    sig = inspect.signature(VertexRunner.__init__)
    missing = [
        name
        for name, p in list(sig.parameters.items())[3:]
        if p.default is inspect.Parameter.empty
        and p.kind not in (inspect.Parameter.VAR_POSITIONAL, inspect.Parameter.VAR_KEYWORD)
    ]
    assert missing == [], f"these have no default: {missing}"


def test_r2_the_two_runners_name_themselves_molab_and_vertex(tmp_path) -> None:
    """R2 acceptance 6: the runner is molab or Vertex AI, never Modal.

    The name is what the ledger and the report account a leg under, so it is part of the
    contract rather than a label.
    """
    from chipsim_transport.runners.molab import MolabRunner

    assert MolabRunner("http://127.0.0.1:1", "token").name == "molab"

    finding = InsufficiencyFinding(
        leg=GpuLeg.CORPUS_PASS,
        kind=FindingKind.FIT,
        evidence="OOM at batch 1",
        measured_at=H.MEASURED_AT,
    )
    H.write_spend_tool(tmp_path, exit_code=0)
    assert VertexRunner(finding, SpendGuard(tmp_path)).name == "vertex"


# ── SpendGuard ───────────────────────────────────────────────────────────────


def test_r2_the_guard_passes_when_the_tool_exits_zero(tmp_path) -> None:
    H.write_spend_tool(tmp_path, exit_code=0)
    SpendGuard(tmp_path).check(usd=10.0)


def test_r2_a_non_zero_exit_is_a_refusal(tmp_path) -> None:
    H.write_spend_tool(tmp_path, exit_code=1)
    with pytest.raises(SpendRefused):
        SpendGuard(tmp_path).check(usd=10.0)


def test_r2_an_absent_spend_tool_is_a_refusal_not_a_pass(tmp_path) -> None:
    """AM-1: "the guard isn't installed" must never mean "spend freely"."""
    with pytest.raises(SpendRefused):
        SpendGuard(tmp_path).check(usd=10.0)


def test_r2_a_non_executable_spend_tool_is_a_refusal(tmp_path) -> None:
    H.write_spend_tool(tmp_path, exit_code=0, executable=False)
    with pytest.raises(SpendRefused):
        SpendGuard(tmp_path).check(usd=10.0)


def test_r2_the_default_cap_is_the_board_s_three_hundred_dollars(tmp_path) -> None:
    assert DEFAULT_CAP_USD == 300.0
    cap = inspect.signature(SpendGuard.__init__).parameters["cap_usd"]
    assert cap.default == DEFAULT_CAP_USD


def test_r2_the_guard_has_no_proceed_anyway_path() -> None:
    """A `force=`/`allow=`/`dry_run=` escape on the guard is the envelope's one back door."""
    params = set(inspect.signature(SpendGuard.check).parameters)
    assert params == {"self", "usd"}, f"check takes only the amount; got {sorted(params)}"
