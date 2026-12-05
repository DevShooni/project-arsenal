# Pearleye Foundation Architecture Contracts

**Status: design-only decision record, D1 (2026-12-04).** This document defines target architecture contracts against the current Pearleye source. It does not add or change implementation. The recovered Muse source bundle is available under `imports/muse_source_bundle/` as reference material only; no integration or compatibility is claimed.

## 1. Authority and settled decisions

The current Pearleye source is authoritative for what exists. `docs/ALGO_DEVELOPMENT_CURRICULUM.md` and `docs/RD_FOUNDATIONS.md` control the eight researcher-facing stages and their order. `docs/FOUNDATION_RECONCILIATION.md` is the current gap inventory. The 707-line blueprint at `imports/arsenal/design/foundation_design_2026-12-03.md` is a dated design reference, not evidence of current implementation. Its matching source copy is `imports/muse_source_bundle/design/foundation_design.md`.

The following policy choices were confirmed by the human owner on 2026-12-04 and are settled for this architecture:

1. **Governor release:** Kills release only under a declared, logged rule. Use the adopted time-based K3/K4 rule: K3 resumes entries after three months paused; K4 re-enters after twelve months in cash. This record does not change current `GraduatedGovernor` behavior.
2. **Gate reporting:** Show all nine Ruler rows, mark the benchmark row nonbinding, and show a separately labeled binding tally. When the concentration denominator guard applies, show concentration as `GUARDED / N/A` with its reason and exclude it from the binding denominator. Historical tallies are never re-scored.
3. **Research record:** The machine-readable test index, written only by its generator, is canonical. Pearleye SQLite is a mutable monitoring projection, not the authority.
4. **Promotion:** Paper readiness, research admission, sleeve promotion, broker-paper use, and live authorization are five separate approvals. None implies another.

## 2. Package boundaries and dependency direction

The six layers are responsibility boundaries inside the existing `src/pearleye/` tree; they are not a mandate to create a parallel `platform/` package. The dependency direction is downward through stable contracts. Shared types belong in `domain`; higher layers must not reach around a lower layer's public interface.

| Layer | Current Pearleye paths and named interface | Owns / may depend on | Must never do |
|---|---|---|---|
| **L0 — Data** | No L0 package exists yet. `src/pearleye/domain/models.py:MarketSnapshot` is the current normalized input value, not an adapter. Source candidates are staged at `imports/muse_source_bundle/paper_engine/options_data.py` and `hist_options.py`. | Future source adapters, point-in-time normalization, provenance, coverage, freshness, and verification artifacts. May use domain value types and source-specific transport libraries behind adapters. | Contain strategy rules, sizing, portfolio decisions, gate verdicts, or broker order routing. Source fetches must not occur in signal code. |
| **L1 — Universe & Panel** | No universe/panel package exists in `src/pearleye/`. Staged candidate source is `imports/muse_source_bundle/qv_panel/build_qv_panel.py`; panel artifacts are under `imports/muse_source_bundle/qv_panel/data/`. | Frozen membership and identifier profiles; deterministic, versioned panels and manifests. May consume verified L0 artifacts and domain contracts. | Fetch sources directly, silently drop names, use future membership/information, or encode alpha/sizing decisions. |
| **L2 — Signal / Algo** | `src/pearleye/strategies/base.py:BaseStrategy.generate_targets`; `strategies/builtins.py:StrategyRegistry` and built-in sleeves; `domain/models.py:TargetAllocation`. | Pure signal intent over a frozen panel/universe and immutable config. A research signal should return per-instrument signal/desired exposure inputs; sizing and portfolio allocation belong downstream. Current `generate_targets(MarketSnapshot, allocated_capital)` combines signal and allocation, so it is a transitional interface. | Fetch data, read wall-clock/network state, mutate a ledger, submit orders, or choose research verdicts. Repeated evaluation with identical declared inputs/config must be deterministic. |
| **L3 — Execution** | `src/pearleye/execution/broker.py:BrokerAdapter`, `SimulatedBroker`; `execution/planner.py:plan_rebalance_orders`; `domain/models.py:OrderIntent` and `FillRecord`; policy in `config.py:PortfolioPolicy`. | Translate approved portfolio targets into orders, apply execution constraints, return fills/costs, reconcile order/fill state. Deterministic historical replay is a distinct adapter/driver contract; candidate source is staged at `imports/muse_source_bundle/paper_engine/{replay.py,replay_driver.py}`. | Generate alpha, alter frozen research inputs, decide admission, or treat simulation as broker-paper evidence. Replay is not a live broker route. No external broker adapter currently exists in Pearleye. |
| **L4 — Conductor** | `src/pearleye/orchestrator/engine.py:PortfolioOrchestrator.run_tick` and `promote_sleeve`; `risk/governor.py:GraduatedGovernor`; `risk/portfolio_limits.py:combine_and_constrain_targets`. | Schedule or skip evaluations; check data freshness/calendar eligibility; coordinate admitted/approved components; net targets, enforce portfolio limits, apply kill/release policy, and record operational events. Replay orchestration and forward-paper orchestration are separate modes with separate input provenance and state. | Compute signals internally, change a research verdict, bypass L3 risk/execution contracts, infer approval from a stage label, or release a kill outside a declared rule. |
| **L5 — Ledger / Results** | `src/pearleye/research/gates.py:evaluate_ruler_v2`; `research/rd_pipeline.py:validate_stage_transition`; `research/importers.py`; `storage/db.py`; `storage/repository.py:PearleyeRepository`; API in `api/server.py`. Canonical index source/generator is staged at `imports/muse_source_bundle/record/tests_index.json` and `imports/muse_source_bundle/build_tests_index.py`. | Immutable run/evidence references, computed gate result records, append-only canonical index entries/amendments, and a rebuildable SQLite projection for UI/operations. R&D stage names follow `domain/enums.py:ResearchStage`. | Rewrite historical results/verdicts, let UI or SQLite become the authority, manufacture evidence from stage labels, or let a generator silently replace prior canonical records. |

### Cross-layer contracts

- `domain/models.py` is the shared vocabulary for operational and research records; it should not acquire adapters, database access, or policy execution.
- The intended call path is `L0 → L1 → L2 → L4 → L3`, with L5 receiving immutable evidence and operational events from each stage. L4 may call L2 and L3 through their contracts; L2 and L3 do not call L4 or L5.
- `src/pearleye/api/` and `src/pearleye/api/static/` are presentation and command surfaces, not a seventh decision layer. `scripts/run_server.py` composes the current app; `scripts/seed_demo.py` is demo/bootstrap code, not an authoritative research import path.
- Current code does not enforce this full dependency graph. The table is a target contract for later design/implementation review.

## 3. Data lineage and panel contracts

No signal or return computation begins until the Stage 1 data exit has a verifiable data artifact. A downstream artifact must identify its complete upstream lineage by content hash or stable immutable identifier.

### Source artifact and adapter record (L0)

Each source artifact records at minimum:

- source/provider and dataset or endpoint identity;
- retrieval timestamp and source observation/as-of timestamp, kept distinct;
- adapter/extractor name, version, and code revision;
- query/range parameters and source response/file hash;
- schema and units, timezone/calendar, adjustment/settlement conventions;
- row counts, expected census/count, coverage and missingness (including adjudicated reasons), duplicates, and independent anchor checks;
- point-in-time availability rule and any unresolved look-ahead/PIT exceptions;
- freshness threshold, measured age, and pass/fail/skip result for the intended decision time.

A freshness failure blocks evaluation and creates a recorded `skip`; stale observations are not forward-filled into a pass. Source-specific fetch and retry logic stays within L0. No API secret or credential value is copied into research evidence.

### Panel manifest (L1)

A frozen panel manifest links the exact L0 inputs and records:

- panel identifier/version, schema, build code revision and extractor versions;
- observation cutoff and PIT membership rule;
- frozen universe identifier, effective dates, membership source and hash;
- inclusion/exclusion counts and every dropped identifier with a reason (including delisted, unavailable, and invalid observations);
- row counts by identifier/time, missingness/coverage diagnostics and validation outcomes;
- corporate-action, expiry, roll, session/calendar, and unit conventions as applicable;
- output file hashes and links to the Stage 1 verification log.

The signal consumes the declared panel and universe version only. Any change to membership, transformations, identifiers, or data cutoff creates a new panel/config lineage and, if it changes the frozen research setup, a new pass. The staged QV panel and builder are potential references; they have not been audited or adopted.

## 4. Research identity, artifacts, and authority chain

### Immutable pass/run identity (L5 contract)

A counted run has a stable `pass_id` and `run_id`. Its manifest binds the hypothesis/family, identifier profile, preregistration/config hash, strategy code revision, L0 source hashes, L1 panel/universe hashes, protocol/gate version, declared window, costs/fill assumptions, random seeds, and runner/replay version. Output artifact hashes are attached after execution. A run with a different config, source, panel, gate, window, seed policy, or execution model is a distinct declared pass or a formally specified amendment; it never overwrites the previous run.

The intended record has separate records for: hypothesis and frozen specification; data/panel verification; each counted run; per-row gate calculation; placebo/fragility and second-window evidence; paper protocols and operational events; and Stage 7 decision. A verdict references the exact evidence and policy version that produced it. This design does not alter existing historical grades or totals.

### Canonical index and SQLite projection

The machine-readable Arsenal test index is the canonical historical research record. Only its designated generator (`imports/muse_source_bundle/build_tests_index.py` is the staged source candidate) writes canonical index output. New results append a new record; corrections append an amendment linked to the original entry, preserving prior content and verdict. The index and its generator source/revision are versioned together.

Pearleye's `storage/db.py` schema and `storage/repository.py` are currently mutable: `upsert_research_test`, `upsert_hypothesis`, and `upsert_sleeve` update rows on key conflict. `research/importers.py` imports records into that SQLite state; it does not establish authority. SQLite is a queryable dashboard/operations projection and may be rebuilt from canonical records plus current operational state. If projection and canonical index disagree on historical test facts, the index wins; record the projection discrepancy and repair/rebuild the projection without rewriting history.

A future writer must fail closed on duplicate canonical IDs, require explicit amendment linkage for corrections, retain prior versions/hashes, and produce a reconciliation report between canonical entries and the dashboard projection. The extracted generator has not been inspected or run in this assignment, so its conformance to this intended append-only behavior is **unknown**.

## 5. Stage 0 evidence contract

The Stage 0 exit is a prospective power/evidence memo attached to the hypothesis before Stage 1 data work. It contains the structural payer, falsification conditions, spawn guardrail, data feasibility, expected sample unit, and proposed dependence/tail methodology. The curriculum's existing minimum remains **150 effectively independent episodes OR 60 independent monthly carry/options cycles with defined tail bounds**.

The power memo must distinguish raw trades/observations from independent episodes. Before outcomes are inspected, define the episode key and grouping rule, including how overlapping positions, shared entry dates, common underlying risk, repeated signals, and pooled legs are combined. Report raw count, grouped count, dependence-adjusted effective count, estimation method, assumptions, and uncertainty/conservative bound. For a monthly carry/options claim, state what makes monthly cycles independent and supply the registered tail-bound method, assumptions, input history or external structural basis, and sensitivity to tail events. Do not count ticker count or `expected_trades` alone as evidence of power.

A novelty claim is recorded as a testable statement: what this pass changes relative to prior families and what positive result would rule out. `check_closed_family_guardrail` in `research/rd_pipeline.py` is a keyword/family screen only; a match is a warning/blocking screen for the enumerated families, while no match is not proof of novelty. Novelty review must compare the stated mechanism, identifiers, data route, and signal template against the canonical record, with reviewer and cited records. The comparison is an evidenced judgement, not a keyword verdict.

Current `RDHypothesis.expected_trades`, `expected_monthly_cycles`, and `tail_bounds_defined` are proposal fields. `_has_stage0_power` in `rd_pipeline.py` reads those declarations; it does not compute effective sample size or validate tail bounds. Stage transitions remain manually attested. This architecture contract does not invent a new numeric confidence level, minimum effective sample margin, or tail-risk estimator; those require a documented R&D standard amendment before implementation.

## 6. Gate result schema and Stage 3 reporting

The Ruler result must retain **nine per-row outcomes**, with row identifiers and registered gate version, plus a separate binding tally:

1. pooled return greater than zero;
2. beats seed-42 random;
3. beats benchmark — **nonbinding**, still reported;
4. average gross return greater than costs;
5. trade count threshold;
6. maximum drawdown limit;
7. concentration;
8. block consistency;
9. significance (`t ≥ 2`).

Each row should carry `row_id`, display name, outcome/status, measured value, threshold, evidence reference, and reason. Status is one of `PASS`, `FAIL`, `NONBINDING_PASS`, `NONBINDING_FAIL`, `GUARDED_NA`, or `NOT_EVALUABLE` as applicable. The benchmark row is explicitly nonbinding and never enters the binding tally. Under the concentration denominator guard, row 7 is `GUARDED_NA`, includes the exact guard test and reason, and is omitted from both numerator and denominator. The separately labeled tally is `binding_passed / binding_total`; the denominator is normally eight and becomes seven when concentration is guarded. Report all nine rows regardless of tally denominator.

Current `research/gates.py:GateEvaluation` has `checks: Dict[str, bool]`, `binding_passed`, `binding_total`, and `denominator_guard_active`. It already evaluates nine named checks, omits benchmark from the binding tally, and excludes guarded concentration from that tally. However, the boolean concentration value is set `True` under the guard, so the row can look like a pass rather than guarded/N/A; `notes` carries the reason but is not a per-row typed outcome. The target schema above is a design requirement, not a code change. Historical gate rows/tallies remain as recorded; they are not recomputed under this display contract.

## 7. Governor and operational event contract

The controlling release policy is the settled time-based K3/K4 rule stated in §1. Pearleye's current `risk/governor.py:GraduatedGovernor.evaluate` instead recovers from `STAND_DOWN` after `cooldown_ticks` and healthy metric checks, and `config.py:GovernorPolicy` configures those metric thresholds. That behavior is not the confirmed K3/K4 policy and must not be described as if it implements it. No behavior changes are authorized by this record.

A later governor design must represent an explicit rule version and a durable state/event history. At minimum:

- **Skip:** timestamp, scheduled decision, affected sleeve/book, reason (including stale data, calendar closure, unavailable input, or policy hold), and source freshness/reference;
- **Kill:** trigger/rule ID and version, timestamp, measured inputs and their lineage, prior/new state and exposure scale, affected sleeves/positions, and any order/cancellation/reconciliation outcome;
- **Release:** the qualifying K3/K4 clock and qualifying dates, rule version, timestamp, eligibility result, state/scale change, and evidence links; no release by an undeclared metric recovery or silent operator action;
- **Reconciliation:** expected versus actual positions/cash/fills, discrepancies, resolution/owner, and timestamp;
- **Amendment/override:** if a future policy explicitly permits one, actor, reason, authority, expiry, and complete before/after record. No override is implied by the current settled policy.

Event history is append-only and independent of the current-state projection. Exact calendar arithmetic, the start timestamp for each K3/K4 clock, and position treatment during the pause are implementation details that need explicit specification against the historical rule before coding; they do not reopen the chosen time-based policy.

## 8. Five separate approvals and transitions

These are distinct records with separate evidence links, responsible decision, timestamp, scope, and status. A single stage label or UI action cannot stand in for multiple approvals.

| Approval | Question answered | Minimum evidence link | Does not imply |
|---|---|---|---|
| **Paper readiness** | Has the candidate cleared the curriculum conditions to begin Stage 6 forward-paper evidence? | Passing first window, clean registered placebo/fragility, passing untouched second window, frozen protocol(s), and explicit paper plan. | Research admission, sleeve promotion, broker-paper use, or live authorization. |
| **Research admission** | Did Stage 7 classify this candidate as standalone or portfolio-only contributor under its registered book criteria? | Complete Stage 0–7 evidence chain, exact run IDs, book analysis for contributor track, and append-only canonical finding. | Paper readiness or any operational use. |
| **Sleeve promotion** | May a particular Pearleye sleeve enter a specified lifecycle stage? | Sleeve identity/version, matching research finding, scope/weight/limits, governor policy, and human approval record. | Broker-paper or live execution. |
| **Broker-paper use** | May an approved sleeve/book connect to a named broker's paper environment? | Separate environment/account approval, adapter and order-state/reconciliation review, operational controls, and explicit human approval. | Research admission, sleeve promotion beyond approved scope, or live authorization. |
| **Live authorization** | May specified capital be exposed to live orders under a bounded mandate? | Separate explicit human mandate, instrument/account scope, capital/risk limits, live controls and kill route, operational readiness, and approval record. | Any broader strategy or account permission. |

Current `LifecycleStage` includes `PAPER_SHADOW` and `LIVE_ACTIVE`, and `PortfolioOrchestrator.promote_sleeve` checks a verdict/placebo and the `allow_live_trading` flag. Those fields and checks do not encode the five separate approvals. `ExecutionMode` and a boolean config lock are not an authorization ledger. Live trading remains unauthorized; this document changes no config or stage.

## 9. Eight-stage evidence mapping

The curriculum remains the sole researcher-facing sequence. The architecture supplies evidence/contracts beneath it; the historical foundation's nine internal operations do not create a ninth stage.

| Stage | Architectural handoff / exit evidence |
|---|---|
| **0 — Question** | Hypothesis, structural payer, falsification, spawn guardrail, feasibility, dependence-adjusted power and tail memo. |
| **1 — Data** | Verified L0 artifacts, PIT/coverage/freshness checks, L1 panel manifest, zero unresolved PIT violations. |
| **2 — Construction** | Pure L2 signal contract, identifier/universe profile, costs/execution assumptions, frozen config and hash. |
| **3 — First window** | One counted L3 replay/run with immutable run identity, all nine gate rows, binding tally and diagnostics. |
| **4 — Placebo and fragility** | Registered twins/permutations/fragility artifacts and computed disposition; no rescue of failed gates. |
| **5 — Second window** | Independently declared untouched window, same frozen config, linked run and verdict. |
| **6 — Paper** | Forward L4 operation using the approved mode; two protocols, fill/cost evidence, skip/kill/release/reconciliation events. |
| **7 — Admission** | Standalone/contributor record, book-level evidence, one of the five distinct approval records only when separately granted, canonical append-only finding. |

## 10. D1 exit, open implementation questions, and limits

This document is the D1 architecture decision record. D0 source inventory is complete: `imports/muse_source_bundle/` is locally present and manifest-verified. D1 resolves the policy questions in the reconciliation for governor release, gate reporting, research-record authority, and promotion separation. D2 evidence schemas and D3 paper/conductor design remain future design stages; no implementation is authorized here.

Items still requiring definition before implementation (they do not reopen the four settled policy decisions):

- predeclared episode grouping and effective-sample estimator, required conservatism/margin, and approved tail-bound methods/uncertainty standards;
- asset/source-specific freshness thresholds, calendar semantics, anchor/census tolerances, and acceptable missingness by identifier profile;
- canonical index amendment format, duplicate-ID handling, atomic write/version behavior, and reconciliation cadence (the authority is settled; generator conformance is unknown);
- exact date arithmetic and clock start/stop semantics for K3/K4, plus exposure/position treatment during kill and release;
- named approvers and evidence completeness for each of the five approval records;
- compatibility of the staged Muse replay, QV panel, and generator with Pearleye contracts. The files are present under `imports/muse_source_bundle/`, but were not executed or technically validated here.

No code, database/schema, API, UI, config, or data changes were made. No tests, research runs, backtests, replays, network fetches, data fetches, broker interactions, #107 continuation, or trades were performed.
