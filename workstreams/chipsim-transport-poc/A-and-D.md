# A&D — chipsim-transport-poc: Architecture & Design

Built from the **board-approved PVR** (`PVR.md`, approval log row 6, interaction `fa9fb0c1`,
2026-12-18T23:09Z). Every section answers to R1–R9 and to the envelope the board fixed; nothing
here renegotiates that envelope. Scope is closed under approvals row 211.

**Status:** drafted by the Worktree Agent at `/design`, HACA-648. Plan-valid against R1–R9 (the
coverage table in §0.3 is the check). Where this document *decides* a PVR open question it says so
and shows the measurement behind the decision.

---

## §0 — What this document settles

### 0.1 Measurements taken before designing (not assumptions)

`/design` opened by measuring the things the PVR left open, because three of them change the
design. All of these were run in this session against the live sources.

| # | Question (PVR "Open questions") | Measured result | Consequence for the design |
|---|---|---|---|
| M-1 | Units / log-transform of the `Caco2_Wang` target | `ADME(name='Caco2_Wang')` → **910 rows**, columns `Drug_ID, Drug, Y`, `Y` range **−7.76 … −3.51** | The target is **already log10(Papp / cm·s⁻¹)**. No log transform is applied by us; applying one would be the unit defect §A3 guards. Recorded `derived` with this range as its evidence. |
| M-2 | Does the efflux set load, and under what name? | `ADME(name='Pgp')` **fails** on PyTDC 0.4.x; the name is **`pgp_broccatelli`** → **1218 rows**, `Y ∈ {0,1}`, positive fraction **0.534** | The corpus loader names `pgp_broccatelli`. The class balance is near-even, so ROC-AUC is a sound metric and no resampling is needed. |
| M-3 | Is a Bemis–Murcko scaffold split feasible on this corpus? | All 2128 SMILES parse (**0 unparsable**); **450** distinct scaffolds in Caco2_Wang, **682** in Pgp; largest scaffold classes `c1ccccc1` (47 / 66). Taken on **rdkit 2023.09.6** (see M-6) | A scaffold split is feasible and non-degenerate. The largest scaffold is ~5% of a set, so no single scaffold can dominate a fold. These counts belong to the pinned rdkit; changing that pin invalidates them. |
| M-4 | Is the stored molab pair usable? | Authenticated `GET` → **HTTP 410 `sandbox terminated`** (host resolves; 401 unauthenticated, 410 authenticated) | The GPU leg cannot run until the board refreshes `/dev/molab`. Reported on HACA-648. **Not** treated as insufficiency finding (c) — see §A2.4. Drives the runner abstraction and the build order in §12. |
| M-5 | Is `wildcard-ml` resolvable, and what is it? | W&B `viewer` → `{"username":"3m-m","entity":"wildcard-ml"}` | The PVR's flagged assumption is **confirmed by measurement**: `wildcard-ml` is the bound account's W&B **entity**. Weave project = `wildcard-ml/chipsim-transport-poc` (§8). |
| M-6 | Does the chem/ML stack build on this arch (aarch64)? | `scikit-learn 1.10.0` clean. **PyTDC 1.x fails** (`tiledbsoma`→`tiledb 0.29.1`, no aarch64 wheel). `PyTDC==0.4.17` works but needs **`setuptools<81`** (84 removed `pkg_resources`, which `tdc/metadata.py` imports at module scope) **and caps rdkit at `<2024.3.1`** — installing it silently downgraded rdkit 2026.09.3 → **2023.09.6** | Three load-bearing pins, each with its reason in `pyproject.toml`. **Correction to this row as first written:** it claimed rdkit 2026.09.3, which was true only before PyTDC was added; the downgrade is what M-3 and the whole split actually run on. Measured, then re-measured — the second reading is the one that governs. |

M-1, M-2 and M-5 close three PVR open questions by measurement. The two that remain open
(per-compound Boltz-2 GPU cost; machine type if a leg escalates) are **deliberately** deferred to
experiment item 1, exactly as the PVR directs — they cannot be answered without a live GPU.

### 0.2 Modelling decisions this A&D makes (PVR delegated them to `/design`)

- **D-1 — What Boltz-2 output is the "occupancy/affinity" feature.** §4.2. A fixed
  **transporter panel** anchored on P-glycoprotein (ABCB1); per compound, per panel member, the
  predicted binding affinity plus the model's own confidence scalars. Chosen because it makes the
  LBM arm *mechanistically about transport* rather than a generic embedding, and because the Pgp
  efflux task is literally the ABCB1 task — the panel and the label are about the same protein.
- **D-2 — The surrogate class.** §5.1. Gradient-boosted trees as the primary with ridge/logistic
  as the linear control, both over a fixed shared interface. Justified on n≈900–1200 with ~10²
  features: this is the regime where boosted trees beat an MLP and where an MLP would mostly
  measure our tuning effort, not the arms' information content.
- **D-3 — The sandbox's physics.** §5.2. A two-compartment apical→basolateral Transwell model
  integrated over the surrogate's Papp, with the efflux head modulating the flux. All biology
  enters through the surrogate or through provenance-tagged barrier parameters; no constant in the
  sandbox is an agent-written biological number.
- **D-4 — The pre-registered null bar.** §6.3. Fixed **before** any scored trial and hash-stamped.

### 0.3 Requirement coverage (the plan-validity check)

| Req | Where it is designed | How it is proven |
|---|---|---|
| R1 corpus + scaffold split, cited, no agent-written number | §3, §A3 | sealed: provenance on every record; scaffold-disjointness assertion; `no_agent_number` guard |
| R2 Boltz-2 arm, molab-first, Vertex on recorded finding, ≤$300, cache | §4.2, §7, §A2 | sealed: policy refuses Vertex with no ledger finding; cache-hit test; spend guard test |
| R3 RDKit fallback arm, CPU, no spend | §4.1 | sealed: both arms cover the same corpus/split; fallback issues no network/GPU call |
| R4 surrogate + time-evolving sandbox + 5-compound sanity case | §5 | sealed: sanity case end-to-end; sandbox monotonicity/conservation invariants |
| R5 leakage-free delta, ≥5 seeds + spread, pre-registered null bar | §6, §A5 | sealed: M6/M7/M8 invariants; harness refuses a 1-seed delta |
| R6 publishable evidence, transfer gap stated, null acceptable | §9, §10 | sealed: report must contain the limitation section; null path renders |
| R7 Weave traces → `wildcard-ml`, fail loud | §8.1 | sealed: unreachable backend ⇒ raises, never silently drops |
| R8 save-progression checkpoints, resume without re-spending | §8.2 | sealed: resume skips completed steps; no paid call for a cached compound |
| R9 molab marimo notebook is the default runner + owner-followable | §7, §9 | sealed: policy default is molab; notebook executes top-to-bottom |

---

## Part I — Architecture (Spec)

### §A1 · The spine: one checkpointed, traced DAG

Six stages, each a pure function of its inputs plus a checkpoint, run in order:

```
 ingest ──► split ──► features ──► surrogate ──► sandbox ──► eval ──► report
 (R1)       (R1)      (R2,R3)      (R4)          (R4)        (R5)     (R6)
   │          │          │            │             │          │
   └──────────┴──────────┴────────────┴─────────────┴──────────┘
         every stage: Weave-traced (R7) + checkpointed (R8)
```

The DAG shape is the thing that makes R7 and R8 cheap and *not retrofitted* (the board asked for
checkpoints "from the first run, not retrofitted"). A stage declares its inputs, its output type
and a **content-addressed key**; the runner wraps every stage with the same trace-and-checkpoint
decorator. There is no stage that writes a checkpoint by hand, so there is no stage that can forget
to.

**Why content-addressed and not step-numbered.** A step number resumes the wrong work the moment a
config changes; a key over `(stage, code version, config, input digest)` resumes only what is
genuinely unchanged. This is also what makes R8's "does not re-issue a paid call for a compound
already cached" true by construction rather than by discipline: the Boltz-2 cache key is the
compound, so a resumed run cannot re-pay for it.

### §A2 · Runner selection is a mechanism, not a policy anyone follows

This is the architectural heart of the board's envelope. The envelope says: molab first, Vertex only
after a *measured, ledger-recorded* insufficiency finding. A rule written in prose is a rule an
implementer can forget under deadline. So it is wired instead:

```
RunnerPolicy.select(leg) -> Runner
  1. read ledger.md, parse insufficiency findings
  2. if no finding for `leg`      -> MolabRunner          (always; the default)
  3. if finding exists for `leg`  -> VertexRunner, but only after SpendGuard.check()
  4. VertexRunner.__init__ itself asserts a finding was passed in
```

**Four properties that follow, and are each a sealed test:**

1. **Vertex is unreachable without a ledger row.** `VertexRunner` cannot be constructed without an
   `InsufficiencyFinding`, and findings are only parsed from `ledger.md`. An implementer who wants
   to "just try Vertex" has to write a ledger row — which is exactly the visible, reviewable act the
   board asked for.
2. **Cost is not an input to `select`.** The envelope says cost alone is never a reason to escalate,
   so the policy is not given a cost. It cannot act on what it cannot see.
3. **The finding names the leg.** A finding for the full-corpus pass does not authorise escalating
   fine-tuning. Escalation is per-leg, as the PVR says.
4. **The spend guard halts and asks.** `SpendGuard` shells `tools/spend check --cap 300`; a refusal
   raises and the leg stops. It never degrades to "proceed anyway".

#### §A2.4 — Why the terminated sandbox (M-4) is *not* finding (c)

Finding (c) is "the runner is down or the quota is refused". The measured state is a **stale
credential pointing at a retired sandbox**, which the PVR explicitly anticipated and assigned to the
board to refresh ("if it is stale, the board refreshes it in Infisical and the build picks it up
with no change here"). Reading a credential refresh as a runner outage would convert a free fix into
a billed escalation — spending money to avoid asking for a token. That is outside the envelope, so
the build does not do it, writes no ledger row, and creates no Vertex job. It is reported on
HACA-648 and the decision is the board's. The design absorbs the delay instead: §12 orders the work
so that everything except the LBM arm completes without a GPU.

### §A3 · The integrity spine — and the one new failure mode this POC creates

The project's standing constraints (no agent-written biological number; `cited`/`derived`/`assumed`
on every filled row; no DrugBank record content, ruling #120) are inherited unchanged. Two things
need saying because this workstream creates a hazard the earlier ones did not.

**The hazard: synthetic features.** The GPU leg is blocked (M-4), and the sealed suite must test the
LBM arm before Boltz-2 can run. The obvious move — have the LBM arm return plausible-looking numbers
when the GPU is absent — would be a coding agent writing biological numbers that flow into a reported
scientific delta. That is the precise failure the standing constraint exists to prevent, and it
would be invisible: the numbers would be the right shape and the report would render.

**The mechanism.** Every feature block carries an immutable `synthetic: bool`:

- Test fixtures may set `synthetic=True` freely — tests need data.
- `EvalHarness.score()` **raises** on any block with `synthetic=True`.
- The report writer **raises** on a synthetic block.
- The LBM arm, with no runner available, returns `FeatureBlock(status=UNAVAILABLE)` — it never
  fabricates. An unavailable arm makes the run report "LBM arm not run", which is an honest,
  publishable state; a fabricated arm makes it report a lie.

So synthetic data can reach a test and can never reach a result. This is §A3's whole job.

**Panel sequences are fetched, never typed.** The Boltz-2 panel (D-1) needs protein sequences. No
sequence is written into this repository from the agent's memory. The panel config names gene
symbols; the resolver fetches from UniProt at build time and records accession + retrieval date +
checksum as `cited` provenance. A fetch failure is an error, never a fallback to a remembered
sequence.

### §A4 · Observability and resumability are one decorator

R7 (trace) and R8 (checkpoint) wrap the same seam (§A1), so they are one concern in the code:
`@stage(name=...)`. Fail-loud is the rule for both — a run that cannot trace stops, because a
silent-drop makes the owner's live view (R9) quietly wrong, and a wrong live view is worse than none.

### §A5 · The ml lens (M6–M8) as executable invariants

M1–M5 are RL-policy checks and do not apply (this is supervised). M6–M8 do, and each becomes an
assertion the eval harness runs on *itself* before it will emit a number:

- **M6 normalization** — the scaler is fit inside the training fold only. The harness holds the
  held-out rows behind a type that has no `fit` path: `Scaler.fit(train)` returns a
  `FittedScaler`, and only a `FittedScaler` can `transform` held-out rows. Fitting on held-out is
  not a mistake you can make quietly; it does not type-check and the sealed test asserts it.
- **M7 leakage** — scaffold disjointness asserted at split time *and* re-asserted at score time
  (a split can be correct and then be corrupted by a later join). The Boltz-2 cache key is the
  compound, never the fold, so the cache cannot carry information across the split. Model selection
  reads the validation fold; the harness refuses a selection call that touches held-out.
- **M8 seeds** — `score()` takes a sequence of seeds and **raises if fewer than 5**. There is no
  single-seed code path to fall into. Every emitted delta carries mean and spread.

---

## Part II — Construction (Design)

### §1 · Repository layout

Per the repo's housekeeping rule, each module under `projects/` owns its `pyproject.toml` and
`uv.lock`; there is no root project. This workstream adds one module.

```
projects/chipsim-transport/
  pyproject.toml            # pins: rdkit, PyTDC==0.4.17, setuptools<81  (M-6)
  uv.lock
  chipsim_transport/
    __init__.py
    provenance.py           # Provenance{cited,derived,assumed}; the no-agent-number guard (§A3)
    corpus/
      ingest.py             # TDC loaders -> CompoundRecord, per-source provenance   (R1)
      scaffold.py           # Bemis-Murcko scaffold assignment                        (R1)
      split.py              # scaffold-disjoint train/val/held-out                    (R1,M7)
    features/
      base.py               # FeatureArm protocol, FeatureBlock, ArmStatus            (R2,R3)
      fallback.py           # RDKit descriptor arm (CPU, no spend)                    (R3)
      lbm.py                # Boltz-2 arm over a Runner; UNAVAILABLE, never faked     (R2)
      panel.py              # transporter panel; UniProt fetch + provenance           (D-1)
      cache.py              # content-addressed per-compound feature cache            (R8)
    runners/
      base.py               # Runner protocol, GpuLeg
      policy.py             # RunnerPolicy.select  (§A2)
      insufficiency.py      # InsufficiencyFinding; ledger parse/append
      molab.py              # molab marimo sandbox runner (DEFAULT)                   (R9)
      vertex.py             # Vertex AI custom job (escalation only)                  (R2)
      spend.py              # SpendGuard -> tools/spend check --cap 300
    surrogate/
      model.py              # FeatureBlock -> regression + efflux heads               (R4)
      scaler.py             # Scaler/FittedScaler split-safe types                    (M6)
      train.py
    sandbox/
      transport.py          # two-compartment time-evolving transport sandbox         (R4)
      barrier.py            # BarrierParams, each with provenance                     (D-3)
    eval/
      harness.py            # EvalHarness.score: >=5 seeds, refuses synthetic         (R5,M8)
      leakage.py            # M7 assertions
      nullbar.py            # pre-registered null bar, hash-stamped                   (R5)
    obs/
      weave.py              # Weave init -> wildcard-ml/chipsim-transport-poc         (R7)
      checkpoint.py         # content-addressed save-progression checkpoints          (R8)
      stage.py              # @stage decorator = trace + checkpoint                   (§A4)
    report.py               # results + the mandatory limitations section             (R6)
    cli.py                  # chipsim-transport <stage>
  configs/
    panel.yaml              # gene symbols only; sequences fetched, never written
    barrier.yaml            # Transwell geometry, each value provenance-tagged
    nullbar.yaml            # pre-registered, written before the first scored trial
  notebooks/
    chipsim_transport_poc.py   # marimo, the owner-followable surface                 (R9)
  tests/                    # the implementer's own unit tests (NOT the sealed suite)
tests/sealed/chipsim-transport-poc/   # repo root; test-author only (agency.yaml sealed_dir)
```

Note the sealed suite sits at the **repository root** under `tests/sealed/<workstream>/`, matching
the `tests.sealed_dir` convention (CONA-171) that `tools/git-push` and the test-seal hook enforce —
not under the module, which is the mistake HACA-525 recorded.

### §2 · The interface contract (what test-author writes against)

Sealed-referee TDD requires that the challenge suite be written from **this section alone**, with no
sight of the implementation. So this section is normative and complete; a change to it is a change
to the referee's target and is reviewed as such.

```python
# provenance.py
class Kind(StrEnum): CITED = "cited"; DERIVED = "derived"; ASSUMED = "assumed"

@dataclass(frozen=True)
class Provenance:
    kind: Kind
    source: str                 # DOI / URL / dataset name; required for cited|derived
    quote: str | None = None    # verbatim; required for cited|derived, forbidden for assumed
    width: str | None = None    # stated uncertainty; required for assumed
    retrieved: date | None = None
    def validate(self) -> None: ...   # raises ProvenanceError

# corpus/ingest.py
@dataclass(frozen=True)
class CompoundRecord:
    compound_id: str            # TDC Drug_ID
    smiles: str                 # TDC Drug
    source: str                 # "Caco2_Wang" | "pgp_broccatelli"
    target: float               # Y, as the source gives it (NO transform applied) (M-1)
    task: str                   # "permeability" | "efflux"
    provenance: Provenance      # cited -> the TDC source
    scaffold: str | None = None # filled by corpus.scaffold

def load_corpus(sources: Sequence[str], cache_dir: Path) -> list[CompoundRecord]: ...

# corpus/split.py
@dataclass(frozen=True)
class Split:
    train: tuple[str, ...]; val: tuple[str, ...]; held_out: tuple[str, ...]  # compound_ids
    def assert_scaffold_disjoint(self, records) -> None: ...   # raises LeakageError

def scaffold_split(records, *, held_out_frac: float, val_frac: float, seed: int) -> Split: ...

# features/base.py
class ArmStatus(StrEnum): OK = "ok"; UNAVAILABLE = "unavailable"

@dataclass(frozen=True)
class FeatureBlock:
    arm: str                       # "fallback" | "lbm"
    compound_ids: tuple[str, ...]
    matrix: NDArray               # (n_compounds, n_features)
    feature_names: tuple[str, ...]
    status: ArmStatus = ArmStatus.OK
    synthetic: bool = False        # test fixtures only; blocks scoring (§A3)
    reason: str | None = None      # why UNAVAILABLE

class FeatureArm(Protocol):
    name: str
    def featurize(self, records: Sequence[CompoundRecord]) -> FeatureBlock: ...

# runners/base.py
class GpuLeg(StrEnum):
    SANITY_PROBE = "sanity_probe"; CORPUS_PASS = "corpus_pass"; FINE_TUNE = "fine_tune"

class Runner(Protocol):
    name: str
    def probe(self) -> RunnerHealth: ...                  # liveness, VRAM, no side effects
    def run(self, job: GpuJob) -> GpuResult: ...

# runners/insufficiency.py
class FindingKind(StrEnum): FIT = "fit"; FINISH = "finish"; AVAILABILITY = "availability"

@dataclass(frozen=True)
class InsufficiencyFinding:
    leg: GpuLeg; kind: FindingKind; evidence: str; measured_at: datetime

def parse_findings(ledger: Path) -> list[InsufficiencyFinding]: ...
def append_finding(ledger: Path, f: InsufficiencyFinding) -> None: ...

# runners/policy.py
class RunnerPolicy:
    def __init__(self, ledger: Path, spend_guard: SpendGuard) -> None: ...
    def select(self, leg: GpuLeg) -> Runner: ...   # molab unless a finding for `leg` exists

# surrogate/scaler.py   (M6 — fitting on held-out must not type-check)
class Scaler:
    def fit(self, train: NDArray) -> FittedScaler: ...
class FittedScaler:
    def transform(self, x: NDArray) -> NDArray: ...   # no .fit on this type

# eval/harness.py
@dataclass(frozen=True)
class ArmScore:
    arm: str; metric: str; per_seed: tuple[float, ...]
    @property
    def mean(self) -> float: ...
    @property
    def spread(self) -> float: ...     # SD across seeds

@dataclass(frozen=True)
class Delta:
    metric: str; lbm: ArmScore; fallback: ArmScore
    value: float; spread: float; null_bar: NullBar; verdict: str  # "positive"|"null"|"negative"

class EvalHarness:
    MIN_SEEDS: int = 5
    def score(self, blocks, records, split, *, seeds: Sequence[int]) -> Delta: ...
        # raises SeedError  if len(seeds) < MIN_SEEDS            (M8)
        # raises SyntheticDataError if any block.synthetic        (§A3)
        # raises LeakageError on scaffold overlap                 (M7)

# sandbox/transport.py
@dataclass(frozen=True)
class BarrierParams:
    area_cm2: float; volume_apical_ml: float; volume_basolateral_ml: float
    provenance: Mapping[str, Provenance]      # one per numeric field

@dataclass(frozen=True)
class TransportTrace:
    times_s: tuple[float, ...]
    c_apical: tuple[float, ...]; c_basolateral: tuple[float, ...]
    def assert_mass_conserved(self, tol: float) -> None: ...

def simulate(papp_cm_s: float, efflux_propensity: float, barrier: BarrierParams,
             *, dose_uM: float, duration_s: float, dt_s: float) -> TransportTrace: ...
```

### §3 · Corpus and split (R1)

`load_corpus` calls the TDC loaders (`Caco2_Wang`, `pgp_broccatelli` — M-2), tagging every record
`cited` to its TDC source with the dataset DOI and retrieval date. **No value is transformed on
ingest** (M-1): `Y` is carried as the source gives it, and the unit sanity assertion (PVR first-five
item 3) is a test over the loaded range, not a correction applied to it.

The split is computed over the **union** of both sets, so a scaffold that appears in both tasks lands
on one side only — a scaffold leaking across tasks would otherwise leak across the split the moment
the two tasks share a backbone. Fractions and the seed are config; disjointness is asserted at split
time and again at score time (§A5/M7).

### §4 · The two arms

#### §4.1 Fallback arm (R3) — RDKit descriptors, CPU, no spend

A fixed, named descriptor list (MolWt, MolLogP, TPSA, HBD, HBA, rotatable bonds, ring count,
FractionCSP3, heavy atoms, aromatic rings, LabuteASA, …) computed from SMILES. Deterministic, no
network, no GPU, no spend. It is the honest baseline, so it gets no tuning the LBM arm does not also
get — the delta must measure the arms, not the attention paid to them.

#### §4.2 LBM arm (R2, decision D-1) — Boltz-2 over a transporter panel

For each compound, Boltz-2 co-folds the ligand against each member of a fixed transporter panel
anchored on **P-glycoprotein (ABCB1)**, and the feature vector is the predicted binding affinity plus
the model's confidence scalars, concatenated across the panel.

**Why this and not a generic embedding.** The efflux label *is* the ABCB1 label, so an affinity
feature against ABCB1 is the mechanistically right quantity rather than a proxy, and it gives the
null result interpretive teeth: if Boltz-2 affinity against the very transporter the label describes
adds nothing over MolLogP and TPSA, that is a sharp, publishable statement about LBM transfer to
transport endpoints — which is what R6 wants from a null.

Sequences are fetched with provenance, never written (§A3). Features are cached per compound
(`cache.py`), so the corpus pass is one-shot and the ≤20 surrogate trials are free of GPU cost — the
shrink the PVR's experiment item 2 names. With no runner available (M-4) the arm returns
`UNAVAILABLE`; it never fabricates.

### §5 · Surrogate and sandbox (R4)

#### §5.1 Surrogate (D-2)

Two heads over a shared feature block: regression → log10 Papp; binary classification → efflux.
Gradient-boosted trees primary, ridge/logistic as the linear control. Hyperparameters are selected
on the **validation** fold only; the held-out fold is touched exactly once, by `score()`.

#### §5.2 Sandbox (D-3)

A two-compartment Transwell model — apical and basolateral volumes separated by a membrane of area
`A` — integrated forward in time:

```
dC_b/dt = (Papp · A / V_b) · (C_a − C_b) · f(efflux)
dC_a/dt = −(Papp · A / V_a) · (C_a − C_b) · f(efflux)
```

`Papp` and the efflux propensity come **from the trained surrogate**; the geometry comes from
`configs/barrier.yaml`, every field provenance-tagged. This is what makes it a *simulation sandbox
over a learned surrogate* (the board's framing A) rather than a regression score with a plot: a drug
and a barrier go in, a time course comes out. Invariants the sealed suite can assert without knowing
the implementation: mass is conserved to tolerance; the system relaxes toward equilibrium; higher
Papp reaches equilibrium sooner; zero Papp means no transport.

### §6 · Evaluation (R5)

#### §6.1 Metrics
Permeability: RMSE and Spearman ρ on held-out log10 Papp. Efflux: ROC-AUC.

#### §6.2 Seeds
≥5 seeds, mean and SD reported; `MIN_SEEDS=5` is enforced in the type, not the docs (M8).

#### §6.3 The pre-registered null bar (D-4)

Written to `configs/nullbar.yaml` and hash-stamped **before the first scored trial**, so it cannot be
chosen after seeing the delta:

> The LBM arm is declared to beat the fallback only if the mean held-out improvement exceeds
> **2× the pooled across-seed SD** and has the right sign (ΔRMSE ≤ −2·SD_pooled; Δρ ≥ +2·SD_pooled;
> ΔAUC ≥ +2·SD_pooled). A delta inside that band is reported as **null**, not as a trend.

The harness reads the bar from the hash-stamped file and refuses to score if the file changed after
stamping. "We will pre-register it" is a promise; a hash check is a mechanism.

### §7 · Runners and spend (R2, R9)

`MolabRunner` is the default for all three legs (`SANITY_PROBE`, `CORPUS_PASS`, `FINE_TUNE`), driving
the marimo sandbox at `MOLAB_M8_URL` with `MOLAB_M8_TOKEN` (Infisical `/dev/molab`; values never
written to a tracked file). `probe()` distinguishes *terminated* (410, the M-4 state → a credential
problem, reported, not a finding) from *down* (5xx/timeout → candidate finding (c)) — these are
different conditions and conflating them is what would cause an unjustified escalation.

`VertexRunner` requires an `InsufficiencyFinding` to construct and a `SpendGuard` pass to run.
`SpendGuard` shells `tools/spend check --cap 300`; non-zero exit raises and halts.

### §8 · Weave and checkpoints

#### §8.1 Weave (R7)
`weave.init("wildcard-ml/chipsim-transport-poc")` (entity confirmed by M-5). Every `@stage` is a
traced op. No backend ⇒ raise at startup; traces are never silently dropped, and no credential value
or biological number is written to a tracked file.

#### §8.2 Checkpoints (R8)
Content-addressed under `.checkpoints/<stage>/<key>.json` (git-ignored). Resume skips any stage whose
key is present; the Boltz-2 cache is keyed by compound, so a resumed run never re-issues a paid call
for a compound already featurized.

### §9 · The marimo notebook (R9)

`notebooks/chipsim_transport_poc.py` is a real marimo notebook and the **owner-followable surface**:
it walks ingest → split → both arms → surrogate → sandbox → delta, showing intermediate tables and
figures, with the sandbox time course as an interactive cell (pick a compound, move the barrier
parameters, watch the curve). It imports the same library the CLI does — it is a view, never a second
implementation, so it cannot drift into showing something the pipeline does not do. It is kept
runnable end to end from the first iteration (the board asked for exactly this, not an afterthought).

### §10 · Report (R6)

`report.py` renders results with a **mandatory** limitations section; the renderer raises if it is
absent. It states the intestinal-source / lung-target gap explicitly, makes no lung or clinical
claim, and frames a null as a method-validation contribution. Any unratified finding is labelled
unratified in place (standing constraint; lung approvals rows 104/110).

### §11 · Risk register

| # | Risk | Likelihood | Mitigation |
|---|---|---|---|
| K-1 | molab stays terminated, GPU leg never runs | **high now** (M-4) | Build order §12 keeps every non-GPU requirement deliverable; LBM arm reports UNAVAILABLE honestly; escalation decision is the board's |
| K-2 | Boltz-2 per-compound cost makes the corpus pass infeasible on 32 GB | medium | Experiment item 1 measures it on 5 compounds **before** any full pass; cache-once shrink; a measured fit/finish failure is a legitimate finding |
| K-3 | Surrogate under-fits ~900 rows | medium | Boosted trees + linear control; the fallback arm is the honest floor; a weak absolute model still supports a valid *delta* |
| K-4 | Null result read as failure | medium | R6 framing designed in from the start; null bar pre-registered so a null is a *result*, not an absence |
| K-5 | Boltz-2 panel choice drives the delta | medium | Panel fixed in config before scoring; the panel is part of the pre-registration, not tuned against held-out |
| K-6 | PyTDC/tiledb or setuptools drift breaks the build | medium | Pins + the M-6 comment in `pyproject.toml`; CI is the record |

### §12 · Build order (feeds the ordered plan)

Ordered so that the GPU blocker (M-4) stalls as little as possible, and so the cheap pipeline is
known-good before any spend — the PVR's "difficulty order: fallback arm first" made concrete.

- **Phase 1 — Spine and corpus (no GPU).** Module skeleton + pins; provenance; ingest; scaffold;
  split; `@stage`, Weave, checkpoints. Unit/log sanity assertion (first-five item 3). M6/M7
  assertions (first-five item 5).
- **Phase 2 — Fallback arm, surrogate, sandbox, eval (no GPU).** R3, R4, R5 end to end, including
  the 5-compound sanity case on the fallback arm and the pre-registered null bar. At the end of this
  phase the POC runs and reports — with the LBM arm honestly `UNAVAILABLE`.
- **Phase 3 — Runner layer and the LBM arm (no GPU to build, GPU to run).** Policy, findings, spend
  guard, molab + Vertex runners, Boltz-2 arm, cache, panel fetch. Fully testable without a GPU
  because the runner is an interface.
- **Phase 4 — The marimo notebook (R9) and the report (R6).** Kept runnable from Phase 2 onward,
  finished here.
- **Phase 5 — Execution, once molab is refreshed.** Experiment item 1 (measure the loop on 5
  compounds), item 2 (project the corpus pass), then the corpus pass and the scored trials, with
  ledger rows per experiment.

Phases 1–4 are the branch's deliverable and need no GPU and no spend. Phase 5 is gated on the board
refreshing `/dev/molab` (M-4) and is where the trial budget (20, trip-wire 40) is actually consumed.

---

## Amendments

*(none yet — a correction to this document is a new entry here, never a silent edit)*
