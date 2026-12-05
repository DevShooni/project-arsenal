# AG-004 — Paper and Conductor Design (D3)

**Status:** Approved for dispatch; completed by Luna as a design-only D3 review (2026-12-04).
**Owner:** Human project owner reviews the design and decides whether to authorize later implementation.
**Role:** Quant-AI architecture reviewer and technical writer; work from the Pearleye repository root and edit only the assigned design documents.
**Depends on:** AG-001 reconciliation, the completed D1 contract in [`docs/FOUNDATION_ARCHITECTURE.md`](../FOUNDATION_ARCHITECTURE.md), and the completed D2 contract in [`docs/RESEARCH_EVIDENCE_PIPELINE.md`](../RESEARCH_EVIDENCE_PIPELINE.md). This assignment is roadmap stage D3.

## Goal

Specify the paper-readiness design: simulated/forward separation, data freshness and calendars, operational logging, kill/release and fill/cost reconciliation, with explicit two-protocol evidence and the confirmed governor release rules. This is design work only. It does not authorize implementing a conductor, broker adapter, paper process, or dashboard change.

## Settled decisions to carry in

Record these as binding policy; do not reopen or revise them:

1. **Eight ordered stages:** Question, Data, Construction, First Window, Placebo and Fragility, Second Window, Paper, Admission. The nine foundation operations are responsibilities nested under these stages; do not introduce another stage tracker.
2. **Research record authority:** The machine-readable test index, written only by its designated generator, is canonical. Pearleye SQLite is a mutable monitoring projection. Historical entries, grades, tallies, and verdicts are not silently rewritten or re-scored.
3. **Gate result shape:** Report all nine Ruler rows, mark benchmark as nonbinding, and show a separate binding tally. Under the concentration denominator guard, show `GUARDED / N/A` and the reason, and exclude that row from the binding numerator and denominator.
4. **Stage 0 power floor:** 150 effectively independent episodes OR 60 independent monthly carry/options cycles with defined tail bounds (RD_FOUNDATIONS.md §2). A declared `expected_trades` value or keyword screen is not verification.
5. **Placebo precedence:** A placebo void supersedes a full binding gate pass only; a failing gate remains failed with placebo evidence retained. A passing candidate requires registered clean placebo results and `F = 0`.
6. **Promotion separation:** Paper readiness, research admission, sleeve promotion, broker-paper use, and live authorization remain five distinct approvals. Evidence or approval at one boundary does not grant another.
7. **Governor:** Kills release only by a declared, logged rule — the time-based K3/K4 rule (K3 resumes entries after 3 months paused; K4 re-enters after 12 months in cash).
8. **D2 evidence contracts:** The eight-stage artifact graph, immutable identity and lineage, stage exits, gate-row schema, failure and amendment rules, and the canonical-index/SQLite projection boundary from [`docs/RESEARCH_EVIDENCE_PIPELINE.md`](../RESEARCH_EVIDENCE_PIPELINE.md) are the evidence rules this design builds on.

## Open D2 items this assignment must address

These were left open by D2 and belong to the paper design:

- **Stage 6 duration and approver details:** how long a paper run must last, and who approves paper readiness.
- **Effective-episode and tail-bound methods** as they affect paper evidence (the methods themselves remain a human-approved standard; D3 specifies where they plug in).
- **G11:** how to report the Stage 0 monthly-cycle route alongside the Stage 3 raw-return `underpowered` diagnostic, without conflating a power floor with a gate diagnostic.
- **Data freshness and coverage tolerances** for a forward paper run.
- **Canonical-index amendment and recovery mechanics** as they affect paper logging.

## Source order

Treat these as controlling, in order:

1. Current Pearleye source and current project docs.
2. [`docs/ALGO_DEVELOPMENT_CURRICULUM.md`](../docs/ALGO_DEVELOPMENT_CURRICULUM.md) and [`docs/RD_FOUNDATIONS.md`](../docs/RD_FOUNDATIONS.md) for stage names, sequence, and research standards.
3. [`docs/FOUNDATION_ARCHITECTURE.md`](../docs/FOUNDATION_ARCHITECTURE.md) for D1 boundaries, settled policy, authority, gate shape, and governor policy.
4. [`docs/RESEARCH_EVIDENCE_PIPELINE.md`](../docs/RESEARCH_EVIDENCE_PIPELINE.md) for the D2 evidence contracts.
5. [`docs/FOUNDATION_RECONCILIATION.md`](../docs/FOUNDATION_RECONCILIATION.md) for the current evidence gaps and roadmap.
6. `imports/muse_source_bundle/` and other Muse handoff materials as dated reference only. The bundle is extracted and manifest-verified, but its paper engine, QV panel, and index generator have not been validated for Pearleye or adopted. Do not claim integration. Do not execute its scripts or tests.

## Agent communication rule

Do not dispatch work to another agent or make commitments on the human's behalf. The human approves all dispatches. Leaving notes, return bundles, and commits in the shared repo for the next agent is expected and encouraged. The human manages Orca handoff.

## Review scope

Read the assigned sources before designing. At minimum inspect:

- `src/pearleye/orchestrator/engine.py` — `PortfolioOrchestrator.run_tick`, tick flow, lifecycle gates.
- `src/pearleye/risk/governor.py` — `GraduatedGovernor` and current automatic recovery (to be superseded by the confirmed K3/K4 rule, by design, not by code change here).
- `src/pearleye/execution/broker.py` and `planner.py` — `BrokerAdapter`, `SimulatedBroker`, order planning, fee/slippage accounting.
- `src/pearleye/config.py` — `ExecutionMode`, `allow_live_trading`, execution policy.
- `src/pearleye/research/rd_pipeline.py` — Stage 6 paper tracking and its manual-attestation boundary.
- `src/pearleye/storage/db.py` and `repository.py` — operational records and upsert semantics.
- `src/pearleye/api/server.py` — what the dashboard displays about paper state.
- The staged paper engine (reference only, from the source bundle) for the replay and fill-reconciliation contract. Do not run it.
- `docs/ALGO_DEVELOPMENT_CURRICULUM.md`, `docs/RD_FOUNDATIONS.md`, `docs/FOUNDATION_ARCHITECTURE.md`, `docs/RESEARCH_EVIDENCE_PIPELINE.md`, and `docs/FOUNDATION_RECONCILIATION.md`.

## Work

1. Create [`docs/PAPER_CONDUCTOR_DESIGN.md`](../PAPER_CONDUCTOR_DESIGN.md) as the D3 design artifact. Define concepts and contracts; do not define or modify runtime classes, tables, APIs, or files under `src/`.
2. Specify simulated vs forward separation: what runs in simulation, what runs forward on paper, and what must never be confused between the two. The dashboard displays paper state; it is not evidence verification.
3. Specify data freshness and calendar rules for a forward paper run: staleness limits, market-calendar awareness, and what happens when data is stale or missing (fail-closed behavior).
4. Specify the operational logging schema: tick, order, fill, kill, release, and reconciliation events, each linked to the D2 artifact graph (declared / observed / computed / reviewed / approved).
5. Specify the kill/release workflow as auditable events under the confirmed K3/K4 rule: who or what may kill, what a release requires, and what evidence a release must cite. No silent recovery.
6. Specify the fill/cost reconciliation contract: simulated fills vs paper-engine replay vs broker paper (later), including how fills, slippage, and costs are compared and what discrepancy fails the reconciliation. Reference the staged paper engine only; do not claim integration.
7. Specify the Stage 6 paper-readiness evidence bundle: the artifact set that constitutes readiness, the two-protocol evidence requirement, and the duration and approver details (the open D2 item). Paper readiness is distinct from Stage 7 admission.
8. Distinguish two paper modes in the design: a **candidate paper run** (an admitted strategy, forward, under the full evidence bundle) and a **demo/sandbox paper run** (a plumbing test, clearly labeled as not a candidate, kill switches on, no verdict implications). The design must cover both modes and keep them unmistakable in the record and the display.
9. Specify the live boundary: fail-closed controls that cannot be unlocked by a config toggle alone, and the separate human authorization required for any broker-paper expansion. Live capital remains a separate decision and is not authorized.
10. Update the gap/decision register and D3 roadmap row in `docs/FOUNDATION_RECONCILIATION.md` only for items the D3 design actually resolves or newly identifies. Do not mark D3 implemented. Leave D4 broker-paper design distinct.
11. Return a concise review summary with artifacts changed, unresolved human decisions, evidence limitations, and explicit confirmation that no execution occurred.

## Required design topics

- Simulated vs forward separation, and the dashboard as display rather than evidence.
- Data freshness, coverage tolerances, and market calendars for forward paper.
- Operational logging linked to the D2 artifact graph.
- Kill/release as auditable events under the confirmed K3/K4 rule; no silent graduated recovery.
- Fill/cost reconciliation across simulated fills, replay, and (later) broker paper.
- Stage 6 evidence bundle, two-protocol evidence, duration, and approver.
- Candidate vs demo/sandbox paper modes, kept unmistakable.
- The live boundary: fail-closed, separately authorized, no broker connection in this assignment.
- G11: reporting the monthly-cycle route alongside the Stage 3 diagnostic without conflating them.
- The staged paper engine as reference for the replay contract; its actual behavior remains unverified unless established by direct, non-executing source review.

## Out of scope

- Any code, database/schema, migration, API, UI, config, or data changes.
- Running unit tests, static application checks, harnesses, backtests, replays, placebo jobs, paper trading, or broker interactions.
- Network access, data downloads, live fetches, importing data, or resuming #107 / enabling its watcher.
- Executing the Muse source bundle, its generator, tests, verification scripts, or replay scripts.
- Re-scoring, editing, replacing, importing, or reconciling historical tests/findings/grades/verdicts in the canonical record or SQLite.
- Changing governor behavior, lifecycle stages, execution mode, live permissions, credentials, or broker routes.
- Starting any paper process or broker connection, demo or candidate.
- Dispatching work to another agent or making commitments on the human's behalf. The human approves all dispatches and manages Orca handoff.

## Deliverables

1. New `docs/PAPER_CONDUCTOR_DESIGN.md` with the simulated/forward separation, freshness and calendar rules, operational logging, kill/release workflow, fill/cost reconciliation, Stage 6 bundle, and the live boundary.
2. Targeted updates to `docs/FOUNDATION_RECONCILIATION.md` for newly resolved D3 design questions and remaining implementation gaps; no historical findings are rewritten.
3. A concise return summary listing the design docs, unresolved decisions, unavailable evidence, and actions explicitly not performed.

## Acceptance criteria

- Simulated and forward paper are defined as separate modes with distinct evidence requirements; the dashboard is display, not verification.
- Freshness, calendar, and fail-closed rules are specified for forward paper.
- Kill/release is an auditable event workflow under the confirmed K3/K4 rule; no silent recovery is specified.
- Fill/cost reconciliation is defined across simulated fills and replay, with a failing discrepancy stated.
- The Stage 6 bundle includes two-protocol evidence, duration, and approver; paper readiness and Stage 7 admission remain distinct.
- Candidate and demo/sandbox paper modes are defined and unmistakable in record and display.
- The live boundary is fail-closed and separately authorized; no broker connection is implied.
- G11 is addressed: the monthly-cycle route and the Stage 3 diagnostic are reported without conflation.
- Current code capabilities and Muse source availability are described accurately; unverified behavior is marked unknown.
- D3 roadmap status is described as design complete only after reviewable deliverables exist; no implementation is implied.
- No code or data changes, tests, research runs, network fetches, record changes, broker interactions, or trades occur.

## Return format

Report the new paper/conductor design, any updates to the gap register, unresolved human decisions, and material limitations. State explicitly that no code, tests, backtests, replays, data fetches, broker interactions, or trades were performed. If a claim cannot be supported by this workspace, mark it `unknown` rather than inferring it.
