# AG-002 — Foundation Architecture Contracts (D1)

**Status:** Approved for dispatch; completed by Luna as a design-only D1 review (2026-12-04).
**Owner:** Human project owner reviews policy choices and decides whether to authorize later implementation.
**Role:** Quant-AI architecture reviewer and technical writer; work from the Pearleye repository root in read-only engineering mode.
**Depends on:** AG-001 (complete) and [`docs/FOUNDATION_RECONCILIATION.md`](../FOUNDATION_RECONCILIATION.md). This is roadmap stage D1.

## Goal

Produce the foundation architecture decision record: package boundaries for layers L0–L5 inside `src/pearleye/`, data lineage, research-record authority, Stage 0 evidence rules, and the governor policy. This assignment is architecture and documentation only; it does not authorize engineering work.

## Confirmed decisions (settled policy — record them, do not re-open them)

The human owner confirmed all four on 2026-12-04:

1. **Governor release (D1):** kills release only by a declared, logged rule — the time-based K3/K4 rule (K3 resumes entries after 3 months paused; K4 re-enters after 12 months in cash).
2. **Gate reporting (G10):** report all nine rows including the benchmark row (marked nonbinding) AND a separately labeled binding tally. A denominator-guarded concentration row shows as guarded/N/A with the reason, excluded from the binding denominator. Historical tallies are never re-scored.
3. **Authoritative record (G7):** the machine-readable test index, written only by its generator, is canonical. Pearleye's SQLite is a monitoring projection, not the authority.
4. **Promotion boundary (D3):** paper readiness, research admission, sleeve promotion, broker-paper use, and live authorization are five separate approvals — none implies another.

## Source order

Treat these as the controlling sources, in order:

1. Current Pearleye source and current project documentation.
2. The eight-stage method in [`docs/ALGO_DEVELOPMENT_CURRICULUM.md`](../ALGO_DEVELOPMENT_CURRICULUM.md) and [`docs/RD_FOUNDATIONS.md`](../RD_FOUNDATIONS.md). The eight stages control research-stage names and order.
3. [`docs/FOUNDATION_RECONCILIATION.md`](../FOUNDATION_RECONCILIATION.md) and the four confirmed decisions above.
4. The extracted source bundle (paper engine, QV panel, index generator, design docs) as reference for the replay and panel contracts, once extracted. Do not claim integration with it.
5. Archived AG-001 and other Muse handoff materials, as dated context only.

The recovered blueprint is a 707-line design snapshot dated 2026-12-03 (SHA-256 `d3445c2f0f2ca25fffd44f16b4227b10ccac365a3397b12d695096d285908b93`). Keep the six layers as architectural responsibilities where they fit; map the nine operations beneath the eight curriculum stages. No Neon draft exists; review only Pearleye's current code.

## Review scope

Read the relevant source and docs before writing. At minimum inspect:

- `src/pearleye/domain/` — models, enums, `MarketSnapshot`, `TargetAllocation`, research/lifecycle stages.
- `src/pearleye/strategies/` — `BaseStrategy.generate_targets`, built-ins, `StrategyRegistry`.
- `src/pearleye/risk/` — `GraduatedGovernor`, portfolio limits, governor transitions.
- `src/pearleye/execution/` — `BrokerAdapter`, `SimulatedBroker`, planner, execution policy in `config.py`.
- `src/pearleye/orchestrator/` — `PortfolioOrchestrator.run_tick`, tick flow, lifecycle gates.
- `src/pearleye/storage/` — SQLite schema, repository write semantics (upserts).
- `src/pearleye/research/` — `gates.py` (nine checks, binding tally), `rd_pipeline.py` (Stage 0 fields, stage transitions), importers.
- `src/pearleye/api/` and `scripts/` — what the UI exposes and how the app is initialized.
- `docs/FOUNDATION_RECONCILIATION.md` (gap register G0–G10, D1–D3, roadmap D0–D5).

## Work

1. Write the architecture decision record as a new document, [`docs/FOUNDATION_ARCHITECTURE.md`](../FOUNDATION_ARCHITECTURE.md). Do not overwrite the reconciliation.
2. Define L0–L5 package boundaries inside `src/pearleye/` with interfaces and ownership: what each layer owns, what it may import, and what it must never do. No parallel `platform/` tree.
3. Specify the data lineage contract: source adapters, provenance, point-in-time integrity, staleness, and panel manifests (frozen universe references, extractor versions, dropped-name accounting, validation results).
4. Specify the research-record authority chain: canonical append-only record (the generated index) vs the mutable SQLite monitoring projection, and how the two relate. No change to historical records.
5. Specify Stage 0 evidence rules: how dependence-adjusted episodes and tail bounds are evidenced; keyword family screening stays a warning, not a novelty verdict.
6. Specify the governor policy as the confirmed rule: declared, logged, time-based K3/K4 release, with the auditable kill/release workflow (skip, kill, release, reconciliation events).
7. Specify the gate reporting schema per the confirmed G10 ruling: nine per-row outcomes (benchmark row marked nonbinding) plus a separately labeled binding tally; denominator-guarded concentration displayed as guarded/N/A with the reason.
8. Record the promotion separation: five distinct approval records and transitions (paper readiness, research admission, sleeve promotion, broker-paper use, live authorization), each requiring explicit evidence links.
9. Update the gap/decision register in the reconciliation for anything this work newly resolves or newly opens. Do not change historical tallies, verdicts, or grades.
10. Return a concise summary with the decision record, unresolved items, and material limitations.

## Required design topics

- Reuse of the existing `src/pearleye/` package; no parallel `platform/` tree.
- L0 adapter/provenance contract and data-verification artifact; source-specific fetches stay outside signal code.
- L1 frozen universe references and panel manifests.
- L2 pure signal boundary: signal inputs/outputs over a frozen panel and universe; sizing/allocation downstream.
- L3 execution abstraction and the replay contract (reference the paper engine once extracted; do not claim integration or a working replay).
- L4 separation of replay and forward orchestration; data freshness and calendar awareness; the auditable kill/release workflow.
- L5 append-only record vs SQLite projection; run identity (immutable config hash, run IDs, input hashes, seed capture, re-run amendment rules).
- Stage 0 evidence: dependence-adjusted episodes, tail bounds, novelty as verified observation.
- The G10 gate schema and the D2/D3 promotion separation.

## Out of scope

- Any code, database/schema, API, UI, config, or data changes.
- Running unit tests, harnesses, backtests, replays, paper trading, or broker interactions.
- Network access, data downloads, live fetches, or resuming #107 / enabling its watcher.
- Re-scoring, editing, replacing, or importing historical tests, findings, grades, or verdicts.
- Changing governor behavior, sleeve stages, execution mode, live permissions, credentials, or broker routes.
- Dispatching this brief or sending messages to Muse, Neon, or another agent. The human manages Orca handoff.

## Deliverables

1. New `docs/FOUNDATION_ARCHITECTURE.md` with package boundaries, interfaces, data lineage, record authority, Stage 0 evidence rules, governor policy, gate schema, and promotion separation.
2. Gap/decision register updates in `docs/FOUNDATION_RECONCILIATION.md` where this work resolves or opens items.
3. A short return summary listing document paths, unresolved human decisions, and unavailable source material.

## Acceptance criteria

- Every boundary decision names a current Pearleye path and the relevant class/function.
- The four confirmed decisions are recorded as settled policy, not re-opened or re-argued.
- The governor policy is specified as the confirmed time-based K3/K4 rule with an auditable release workflow.
- The gate schema shows nine rows plus a separately labeled binding tally, with the guarded-concentration display defined.
- The record authority chain distinguishes the canonical index from the SQLite projection.
- The roadmap stage D1 exit artifact (the decision record) is complete and reviewable.
- No code or data changes, tests, research runs, network fetches, record changes, or trades occur.

## Return format

Report the new decision record, the principal architectural conclusions, unresolved decisions for the human owner, and any unavailable evidence. State explicitly that no code, tests, backtests, replays, data fetches, or trades were performed. If a claim cannot be supported by this workspace, mark it `unknown` rather than filling the gap from memory.
