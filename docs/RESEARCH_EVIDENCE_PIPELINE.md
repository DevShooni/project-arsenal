# Pearleye Research Evidence Pipeline

**Status: design-only D2 contract (2026-12-04).** This document specifies the research evidence and artifact contract for the eight-stage Pearleye curriculum. It is a conceptual design, not a runtime schema or implemented verifier. No historical result is re-scored by this design.

## 1. Authority and settled rules

The researcher-facing sequence is defined by [`ALGO_DEVELOPMENT_CURRICULUM.md`](ALGO_DEVELOPMENT_CURRICULUM.md) and [`RD_FOUNDATIONS.md`](RD_FOUNDATIONS.md). The architecture boundaries and confirmed policy are in [`FOUNDATION_ARCHITECTURE.md`](FOUNDATION_ARCHITECTURE.md). This design adds evidence contracts beneath that sequence; it does not add stages.

The following are binding inputs to D2:

1. The ordered stages are Question, Data, Construction, First Window, Placebo and Fragility, Second Window, Paper, and Admission.
2. The machine-readable test index, written only by its designated generator, is the canonical research record. SQLite is a mutable monitoring projection. Historical records are not overwritten or re-scored.
3. Every Ruler evaluation reports nine rows, the benchmark row is nonbinding, and a separately labeled binding tally is shown. Guarded concentration is `GUARDED / N/A`, with reason, excluded from the binding numerator and denominator.
4. The Stage 0 power floor is sourced in [`RD_FOUNDATIONS.md` §2, Stage 0 row](RD_FOUNDATIONS.md#2-eight-stage-curriculum): 150 effectively independent episodes OR 60 independent monthly carry/options cycles with defined tail bounds. `expected_trades` and keyword-family checks are declarations/screens, not verification.
5. A placebo void supersedes a full binding gate pass only; a failing gate remains failed. A passing candidate requires registered clean placebo results and `F = 0`.
6. Paper readiness, research admission, sleeve promotion, broker-paper use, and live authorization are five separate approvals; none grants another.
7. Governor evidence links to the declared, logged K3/K4 release policy from D1. D2 does not change governor behavior or operational event design.

## 2. Pipeline boundary and artifact graph

A hypothesis moves through exactly the eight ordered curriculum stages. Terminal dispositions (`blocked`, `rejected`, `failed`, `voided`) stop successful advancement; an amendment adds a linked record and never erases the earlier evidence or outcome.

```mermaid
flowchart LR
  Q[0 Question] --> D[1 Data and panel]
  D --> C[2 Frozen construction]
  C --> W1[3 First counted window]
  W1 --> PF[4 Placebo and fragility]
  PF --> W2[5 Untouched second window]
  W2 --> P[6 Paper evidence]
  P --> A[7 Admission decision]
  Q -. terminal .-> T[Blocked / rejected / failed / voided]
  D -. terminal .-> T
  C -. terminal .-> T
  W1 -. terminal .-> T
  PF -. terminal .-> T
  W2 -. terminal .-> T
  P -. terminal .-> T
  A --> I[Canonical test index]
  W1 --> I
  PF --> I
  W2 --> I
  P --> I
  I --> S[SQLite monitoring projection]
```

The graph is evidence lineage, not a prescription for synchronous execution or a runner. Every arrow means the downstream record references the exact upstream record IDs and hashes it used. A stage may have several evidence artifacts, but each pass has one ordered stage history. Review or approval events may occur after a stage artifact is produced; they do not mutate it.

## 3. Identity and lineage contract

### 3.1 Stable identities

| Identity | Meaning | Changes that require a new identity |
|---|---|---|
| `hypothesis_id` | One mechanism/question and falsification claim. | A materially different payer, question, or falsification claim creates a linked new hypothesis. Textual corrections are amendments. |
| `family_id` / `family_version` | One signal template and its predeclared parameter/variant grid. | A changed signal template or grid creates a new family version and a new pass. |
| `pass_id` | One prospective research attempt under one frozen hypothesis, family, identifier profile, preregistration, gate, and protocol set. | Any post-freeze change to signal, universe/profile, costs, execution assumptions, windows, seeds, gates, or protocol creates a new pass. It cannot be folded into the old pass. |
| `preregistration_id` | Immutable construction document, including config and declared windows. | Any substantive post-freeze change creates a new preregistration and pass. Pre-freeze drafts may be versioned as drafts and are not counted runs. |
| `run_id` | One declared evaluation of one stage/window/config/protocol. | New window, gate, protocol, seed set, code, panel, or config means a distinct run ID and, if a frozen pass input changes, a new pass. |
| `attempt_id` | One execution attempt to produce a declared run artifact. | A retry gets a new attempt ID. Only one valid, accepted result can be the counted result for a declared run; attempts and failures remain linked. |
| `artifact_id` | One immutable evidence object, identified by content hash and media/schema metadata. | Any byte or semantic change creates a new artifact ID. Reuse of identical bytes may reference the same artifact with a new lineage edge. |
| `gate_version` | Versioned rule set and binding/nonbinding row definitions. | A gate change creates a new gate version and evaluation record. Historical evaluations are preserved, never silently recalculated. |
| `amendment_id` | Append-only correction or annotation linked to an existing record. | Each correction is a new amendment, with author, time, reason, before/after references and affected IDs. It does not change the referenced record. |

Identifiers are unique within their namespaces, immutable, and never recycled. A hash proves byte identity, not validity, correctness, point-in-time integrity, or approval.

### 3.2 Frozen run manifest

Every counted run manifest references, at minimum:

- hypothesis, family/version, pass, preregistration, stage, and run/attempt IDs;
- canonical config serialization and cryptographic hash (recommended SHA-256), strategy/research code revision, declared identifier profile and universe;
- exact source dataset and L0 verification artifact IDs/hashes; exact L1 panel/universe IDs/hashes and build versions;
- protocol, gate version, benchmark, cost/fill assumptions, window bounds, calendar, and random seeds/seed policy;
- runner/replay implementation identity, execution environment/version, and deterministic settings;
- start/end/observation timestamps, attempt disposition, produced artifact IDs/hashes, and validation results.

The config serialization format, hash algorithm/version, and runner environment are frozen before Stage 3. If determinism cannot be guaranteed, record the nondeterministic dependency and define the accepted repeat policy before counting the run.

### 3.3 Common artifact manifest

Every file, report, structured result, or reviewed attestation linked to a stage has a manifest entry with:

- `artifact_id`/content hash, media type, schema/version, byte size, and human-readable name;
- producer role/tool and version or code revision; creation time; source as-of/effective time where applicable;
- hypothesis/family/pass/stage/run/attempt IDs as applicable;
- parent artifact IDs and input hashes, plus output/child links where known;
- validation status, validator identity/version, validation timestamp, and failure reason;
- fact provenance label (`declared`, `observed`, `computed`, `reviewed`, or `approved`), reviewer/approver identity where applicable, and amendment links.

Manifests may contain non-secret credential references when essential to identify a source route. They must never contain API keys, tokens, passwords, or secret values.

## 4. Evidence and decision status vocabulary

Do not use one `PASS` field for evidence validity, stage completion, a statistical verdict, an approval, and operational state.

| Dimension | Suggested values | Meaning |
|---|---|---|
| Artifact validation | `NOT_CHECKED`, `VALID`, `PARTIAL`, `MISSING`, `INVALID`, `STALE`, `CONFLICT` | Whether the artifact passes its named integrity/schema/freshness/PIT checks. `VALID` does not mean statistically successful. |
| Stage disposition | `NOT_STARTED`, `IN_PROGRESS`, `PASSED`, `FAILED`, `BLOCKED`, `VOIDED` | Outcome of the current stage under its declared exit contract. Amendment is a separate event, not a stage status. |
| Research verdict | Existing vocabulary in `domain/enums.py:Verdict`: `PENDING`, `PASS`, `PASS_FRAGILE`, `FAIL_NULL`, `FAIL_INCONCLUSIVE`, `VOID_PLACEBO`, `BLOCKED` | Statistical or research conclusion under the referenced run, gate, placebo, or admission rule. It is not an operational permission. |
| Approval | `NOT_REQUESTED`, `PENDING`, `APPROVED`, `DENIED`, `REVOKED` | Decision for one of the five approvals, with approver, scope, date, and evidence links. A revocation is a new event; it does not erase the original approval. |
| Operational event | Event type and state transition, such as `SKIP`, `KILL`, `RELEASE`, `RECONCILIATION` | Forward-paper/conductor evidence, linked to the declared K3/K4 policy. D3 will define its operational schema. |

A missing or invalid required artifact is not a pass. An absent measurement is `NOT_EVALUABLE`, not zero. A manual attestation is labeled `reviewed`/`approved` with its human reviewer; it is not represented as a `computed` validation.

## 5. Eight-stage evidence contract

| Stage | Entry condition and required evidence | Exit check and recorded output | Stop/terminal behavior |
|---|---|---|---|
| **0 — Question** | Prospective hypothesis, structural payer, why payment persists, falsification conditions, spawn guardrail, feasible data route, sample unit, and power memo. | Review payer/novelty claim; predeclare episode grouping and dependence method; report raw and effective counts, assumptions and uncertainty. Pass the cited 150-effective-episode OR 60-independent-monthly-cycle floor, with defined tail bounds on the monthly route. Store Stage 0 note and reviewed power/novelty evidence. | No mechanism, falsification, feasible route, or adequate documented power: `BLOCKED` or `REJECTED` with reason. A positive keyword screen may block/escalate review; a no-match never certifies novelty. |
| **1 — Data** | Stage 0 pass; source route and data acceptance rules declared. | L0 source verification log and L1 panel manifest; source/as-of/fetch/extractor metadata, PIT/census/coverage/missingness/freshness/anchor checks, universe membership and dropped-name accounting. No unresolved PIT violations. Validate hashes/schema and links to inputs. | Missing, stale, partial, conflicting, or invalid inputs: `BLOCKED`/`FAILED` as specified by predeclared rule, with `SKIP` for freshness/calendar inability where relevant. No signal or return computation before exit. |
| **2 — Construction** | Valid Stage 1 data/panel evidence and a passable Stage 0 hypothesis. | Frozen preregistration/config with canonical serialization/hash; signal and identifier profile; frozen universe; gate/protocol/benchmark; sizing/execution/cost assumptions; windows, seeds, family grid and amendment rule. Record that the freeze predates any signal/result computation. | An unregistered or post-result change is not a continuation. Amendments affecting the strategy/config/window create a new pass. No counted run until frozen artifact is valid and reviewed. |
| **3 — First Window** | Valid Stage 2 freeze; exact declared first-window input/panel; one authorized counted run ID. | Preserve raw trades/order intents/fills as applicable, equity/cash series, net metrics, drawdown/concentration/temporal and episode diagnostics, nine gate rows, separate binding tally, gate version, and run manifest. Computed rows reference source artifacts and thresholds. | Invalid inputs, missing artifacts or nondeterministic conflict: `BLOCKED`/`NOT_EVALUABLE`. A computed gate failure is a failure under that gate, not rescued by diagnostics. Failed results remain recorded. A duplicate identical submission is idempotent; conflicting output under the same run identity blocks adjudication. |
| **4 — Placebo and Fragility** | Stage 3 result recorded; placebo/fragility design and randomization rules were frozen at Stage 2. | Preserve seed-42 twin, five-seed summary, registered/rebuilt permutation results (RD Foundations specifies at least 200), permutation file/hash, paired/dependence-preserving placebo construction, equity excess-return null where applicable, fragility variants, and `F` count. | Passing candidate requires clean placebo and `F = 0`. A placebo void applies only after a full binding gate pass; on an already failing gate retain placebo as diagnostic evidence without replacing the failure. Missing/corrupt permutation evidence is `NOT_EVALUABLE`/`BLOCKED`. |
| **5 — Second Window** | Clean candidate through Stages 3–4; second window and regime criteria were declared before Stage 3. | Linked second-window preregistration/run with same frozen strategy/config/gate/protocol and a disjoint untouched window. Window-specific source/panel hashes differ and are recorded; strategy specification does not. Store complete run artifacts and verdict. | Overlap, tuning, changed config, or window selected after seeing first-window results invalidates this as an untouched validation; declare a new pass. Failure stays attached to the pass and cannot advance as a successful validation. |
| **6 — Paper** | Passing first window, clean placebo/fragility, passing untouched second window, and separate paper-readiness approval. | Forward evidence under at least two declared protocols: timestamped input and decision logs, positions/orders/fills, costs/slippage reconciliation, skip/kill/release/reconciliation events, and governor-policy references. Separate broker-paper-use approval is needed if an actual broker paper account is used. | Missing/stale inputs or reconciliation breaks are recorded as skips/incidents and cannot be smoothed into performance. Paper readiness is not admission, sleeve promotion, broker-paper approval, or live authorization. Operational details belong to D3. |
| **7 — Admission** | Complete, valid Stage 0–6 evidence; explicit standalone or contributor track and registered book criteria. | Append decision evidence: linked run IDs, gate/placebo/second-window/paper evidence, rationale and reviewer. Contributor track includes correlation before combined-return analysis and registered sign-flip bootstrap; decision is against pre-registered book criteria. Append finding to canonical index. | `PASS`/admission does not itself promote a sleeve or authorize paper/broker/live use. Failure or no decision is explicitly recorded. Corrections are append-only amendments. |

### Stage 0 power evidence details

The Stage 0 evidence artifact distinguishes:

- declared targets (`expected_trades`, expected cycle count) from observed counts;
- raw trades/observations from predeclared episode groups and dependence-adjusted effective episodes;
- the episode key/grouping rule, overlap/shared-risk handling, estimator, assumptions, uncertainty, and reviewer;
- for the monthly carry/options route, why cycles are independent, the registered tail-bound method and assumptions, evidence inputs, and sensitivity to tail events.

The exact estimator, dependence model, conservatism/margin, and tail-bound confidence/acceptance standard are not prescribed by this document. They require a later documented R&D standard approved by the human owner. The cited floor is retained; the design does not assert that `expected_trades >= 150` or `expected_monthly_cycles >= 60` proves it.

## 6. Gate-result record

Each evaluation stores `run_id`, `gate_version`, protocol, calculation timestamp, input artifact IDs, nine row results, and a separate binding tally. A row has `row_id`, label, binding flag, typed outcome, observed value, comparator/threshold, source evidence, and reason. Nonbinding benchmark outcomes are reported but excluded from both tally fields. If concentration's denominator guard is active, its row is `GUARDED / N/A`, includes the exact guard condition/reason, and is excluded from numerator and denominator. The denominator is normally eight and seven with guarded concentration.

| Row | Check | Tally behavior |
|---|---|---|
| 1 | Pooled return greater than zero | Binding |
| 2 | Beats seed-42 random | Binding |
| 3 | Beats benchmark | **Nonbinding**, always reported |
| 4 | Average gross return exceeds registered costs | Binding |
| 5 | Trade count threshold | Binding |
| 6 | Maximum drawdown limit | Binding |
| 7 | Concentration | Binding unless denominator guard makes it `GUARDED / N/A` |
| 8 | Block consistency | Binding |
| 9 | Significance (`t ≥ 2`) | Binding |

The tally has explicit `binding_passed`, `binding_total`, and row inclusion references. Summary verdict is calculated by the registered gate policy and cites the gate version; it is not typed by the dashboard. `NOT_EVALUABLE` or `GUARDED / N/A` must not be represented as a successful check. Historical check booleans/tallies remain historical and are not regenerated under this schema.

**Known interaction to resolve before implementation:** `RDHypothesis` in `domain/models.py` holds declared counts, while `_has_stage0_power` in `research/rd_pipeline.py` checks those declarations. `research/gates.py:evaluate_ruler_v2` sets `underpowered` from raw return count `< 150`; its trade-count gate separately checks `n >= 30`. Thus a properly evidenced 60-independent-monthly-cycle Stage 0 route can coexist with a Stage 3 raw-return `underpowered` flag. Keep these as separate facts and retain the registered gate's result. The human-approved gate standard must specify how this flag is described for the monthly-cycle route; D2 does not silently treat the two counts as equivalent or rewrite historical verdicts.

## 7. Placebo, window, paper, and admission link rules

- Stage 4 children reference the exact Stage 3 `run_id`, config/gate versions, trade source and randomization seed manifest. Any changed placebo construction is a new registered variation/pass, not a replacement permutation file.
- Stage 5 points to a disjoint window declaration fixed before Stage 3, the same preregistration/config hash, and its own window-specific input/panel hashes and run ID. It cannot be labeled independent validation if it overlaps the first window or follows tuning.
- Stage 6 records each protocol distinctly and links fills/cost reconciliation and operational events to the forward input, decision, order, and position snapshots. Stage 6 is evidence, not an execution permission.
- Stage 7 records the decision track and book definition. For contributor admission, the decision references correlation, combined-book results, and sign-flip bootstrap artifacts; a sleeve-only return is not a book-level finding.
- The five approval records are separate from stage dispositions and verdicts. Every approval includes approval type, subject/scope, status, approver, timestamp, rationale, and evidence links. None can be inferred from `ResearchStage` or `LifecycleStage`.

## 8. Failure, duplication, amendment, and recovery rules

1. **Missing:** required reference absent → artifact `MISSING`, stage `BLOCKED` or `NOT_EVALUABLE`; no default value or inferred pass.
2. **Stale:** freshness rule violated → recorded skip/blocked evidence; no forward-fill or signal calculation under stale inputs.
3. **Partial:** incomplete required fields/files → `PARTIAL`; the stage cannot pass until repaired through a new artifact with full lineage.
4. **Invalid/corrupt:** hash, schema, PIT, or validation failure → quarantine/reject the artifact, record validator/version/reason, block dependent outputs.
5. **Conflict:** same immutable identity with different content → fail closed, retain both hashes/attempts, mark conflict, investigate; never choose whichever output is favorable.
6. **Exact duplicate:** same identity and same content hash → idempotent reference to the existing artifact; it is not a second counted observation or a new pass.
7. **Underpowered:** record the raw count, effective count, registered basis, method and result. Stage 0 below-floor stops blocked; Stage 3 follows its exact frozen gate version. Do not turn missing power evidence into a negative or zero observation.
8. **Failed/voided:** preserve the computed row results and verdict. A void does not erase the underlying run; a failing gate stays failed under the settled placebo precedence.
9. **Amendment:** append a correction event with a unique ID, author/reviewer, timestamp, reason, target ID/hash, changed fields, replacement artifact/hash, and impact links. If it changes the strategy or frozen inputs, create a new pass/run; if it corrects metadata or a factual transcription, retain the original and append an amendment. Do not rewrite a prior canonical entry or verdict.
10. **Recovery:** failed canonical write means no successful landing and no SQLite update for that entry. Retain the prepared artifact and error report for review. After canonical success, a failed SQLite projection is recoverable by rebuilding from the latest verified index; mark projection stale until reconciliation succeeds. Never use a projection-only write to repair canonical history.

## 9. Canonical index and SQLite projection

The designated generator is the only writer of canonical test-index output. Its source candidate is `imports/muse_source_bundle/build_tests_index.py`; source is present but was not executed or technically validated here. Canonical index entries reference immutable evidence/run IDs, gate version, current disposition/verdict, and amendment history. A new test is appended. A correction is a new linked amendment; earlier content and verdict remain available. Generator revision and input/source hashes are part of each generated index version.

Canonical write semantics:

- unique new ID and valid lineage → append a new entry;
- exact existing ID plus identical content/hash → idempotent no-op with audit reference;
- existing ID plus changed content → conflict and fail closed; require a new amendment ID linked to the original;
- invalid upstream evidence or duplicate/conflicting IDs → reject the write and preserve diagnostic artifacts outside the canonical index;
- successful generation → verify output hash, unique IDs, append/amend rules and input links, then record index revision/hash before projecting to SQLite.

SQLite tables and `PearleyeRepository` remain a mutable, rebuildable view. Current `upsert_research_test`, `upsert_hypothesis`, and sleeve upserts can update rows on key conflict; `research/importers.py` imports data into this projection. The projection stores the canonical index revision/hash it reflects, its sync time, and any conflict/stale status. If canonical and SQLite historical facts disagree, canonical wins; the discrepancy is reported and the SQLite projection is rebuilt or corrected from the canonical entry. Operational paper logs may remain separate immutable evidence artifacts and are linked from the canonical admission/finding; they do not become a competing research index.

Generator conformance, atomicity, current duplicate-ID behavior, and whether the staged generator preserves prior revisions are **unknown**. This is the intended contract, not a statement that current source implements it.

## 10. Open standards and limits

The following remain for human-owner review before implementation; none changes the seven settled decisions:

1. Approve the effective-episode grouping/estimator, dependence correction, uncertainty/conservatism, and tail-bound methods and acceptance standard.
2. Resolve how the Stage 0 monthly-cycle qualification is displayed alongside the existing Ruler raw-return `underpowered` diagnostic when `n < 150`, without silently changing a gate version or historical verdict.
3. Define asset/source-specific freshness, coverage, anchor/census tolerance, and missingness limits in identifier profiles.
4. Approve exact canonical index amendment/version mechanics, including generator conformance and failure recovery after source review. The staged generator and its behavior remain unvalidated.
5. Specify paper-duration and protocol-specific acceptance thresholds for Stage 6, and name approvers/evidence requirements for the five approval records. These details are distinct from D3's operational conductor design.
6. Review staged replay/QV/index sources for compatibility only as a separately authorized task; their presence does not establish correctness or integration.

The current implementation has a stage tracker with manual attestations (`research/rd_pipeline.py`), a gate evaluator with boolean checks (`research/gates.py`), mutable SQLite upserts (`storage/repository.py`), and API/dashboard state (`api/server.py`, `api/static/`). It does not implement this artifact graph, immutable run registry, independent verifier, canonical writer contract, or all-stage evidence validator. The actual generated index is staged under `imports/muse_source_bundle/record/tests_index.json`; it was not imported or modified in this design task.

D2 is complete as a design artifact once reviewed. D3 still owns the paper/conductor event and operating design; D4 owns any future broker-paper boundary. Neither is authorized by this document.

No code, database/schema, API, UI, config, or data changes were made. No tests, research runs, backtests, replays, placebo jobs, network/data fetches, broker interactions, #107 continuation, or trades were performed.
