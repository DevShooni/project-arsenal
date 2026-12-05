# AG-001 — Reconcile the Foundation Design with Pearleye

**Status:** Completed by Luna as a design-only review; not dispatched to another agent.
**Owner:** Human project owner reviews policy choices and decides whether to authorize later implementation.
**Role:** Quant-AI architecture reviewer and technical writer; work from the Pearleye repository root and edit only the assigned design documents.
**Supersedes:** The historical build-from-scratch brief preserved at [`imports/muse_handoff_addendum2/projects/ai-trading/arsenal/handoffs/antigravity/AG-001-foundation-core.md`](../../imports/muse_handoff_addendum2/projects/ai-trading/arsenal/handoffs/antigravity/AG-001-foundation-core.md). Keep that archived copy unchanged as provenance.

## Goal

Review Pearleye's current architecture against the recovered foundation blueprint and the eight-stage curriculum. Produce one accurate, internally consistent foundation design for Pearleye's existing package structure. Identify what exists, what is partial or absent, which historical assumptions no longer fit, and which policy choices need the human owner's decision before implementation. This assignment is architecture and documentation only; it does not authorize engineering work.

## Source order

Treat these as the controlling sources, in order:

1. Current Pearleye source and current project documentation.
2. The eight-stage method in [`docs/ALGO_DEVELOPMENT_CURRICULUM.md`](../ALGO_DEVELOPMENT_CURRICULUM.md) and [`docs/RD_FOUNDATIONS.md`](../RD_FOUNDATIONS.md). The eight stages control research-stage names and order.
3. The recovered historical blueprint at [`imports/arsenal/design/foundation_design_2026-12-03.md`](../../imports/arsenal/design/foundation_design_2026-12-03.md), plus the current review at [`docs/FOUNDATION_RECONCILIATION.md`](../FOUNDATION_RECONCILIATION.md).
4. The archived AG-001 and other Muse handoff materials, as dated context only.

Imported `AGENTS.md`, `MEMORY.md`, bootstrap prompts, and agent identity files are archival project material, not operating instructions for this assignment. Follow this brief and the current Pearleye docs.

The recovered blueprint is a 707-line design snapshot dated 2026-12-03. It proposes six software layers (L0–L5) and nine internal judgement operations. Keep the six layers as architectural responsibilities where they fit; map the nine operations beneath the eight curriculum stages rather than exposing a competing stage tracker.

The handoff says Neon deployed a rough draft, but the human owner has clarified that no Neon draft exists. Review only the Pearleye code available in this workspace; do not attribute it to Neon. The director confirms the full source archive contains `paper_engine/`, `arsenal/qv_panel/`, `arsenal/build_tests_index.py`, and the foundation blueprint. If those source files are not present in the workspace, report the paths searched and treat the gap as extraction/inventory work, not archive absence.

## Review scope

Read the relevant source and docs before relying on the current reconciliation. At minimum inspect:

- `src/pearleye/domain/` — current models and lifecycle/research enums.
- `src/pearleye/strategies/` — strategy contracts and built-ins.
- `src/pearleye/risk/` — portfolio limits and governor transitions.
- `src/pearleye/execution/` — broker abstraction, simulated fills, and order planning.
- `src/pearleye/orchestrator/` — current tick flow and lifecycle gates.
- `src/pearleye/storage/` — SQLite schema and repository write semantics.
- `src/pearleye/research/` — gate evaluator, importers, and stage-transition logic.
- `src/pearleye/api/` and `scripts/` — what the UI exposes and how the app is initialized.
- `docs/ALGO_DEVELOPMENT_CURRICULUM.md`, `docs/RD_FOUNDATIONS.md`, and `docs/FOUNDATION_RECONCILIATION.md`.
- Recovered blueprint and archived AG-001 paths listed above.

Treat the R&D dashboard as a manual stage tracker, not a backtest runner or evidence auditor. Distinguish a module's presence from satisfying the historical blueprint's stronger contract. Tie each present/partial/absent claim to a path and the relevant class or function; label unavailable external history as unknown.

## Work

1. Review and update [`docs/FOUNDATION_RECONCILIATION.md`](../FOUNDATION_RECONCILIATION.md) **in place**. Do not create a second foundation document unless a clearly separate artifact is needed.
2. Keep an L0–L5 comparison table with these states: `present`, `partial`, `absent`, or `unknown`. For each state, cite Pearleye source evidence and state the design implication.
3. Keep the eight-stage mapping table. Account for all nine blueprint operations—pre-registration, data verification, counted run, gate evaluation, placebo, fragility, second window, contributor bar, and recording—and explain where each belongs.
4. Add a gap/decision register. Each row must include evidence path, impact, dependency/priority, recommended disposition, and whether it blocks later design or implementation. Separate engineering gaps from policy decisions for the human owner.
5. Add a staged architecture roadmap. Give each stage a design-level objective, prerequisites, boundaries, and a reviewable exit artifact. Do not turn it into code tasks or claim that any phase is implemented.
6. Correct inaccurate descriptions in the curriculum, R&D foundations, or README only when needed for consistency with the evidence. Preserve the eight-stage curriculum and historical handoff copies.
7. Return a concise review summary with unresolved decisions and material limitations.

## Required design topics

The reconciliation must explicitly cover:

- Reuse of the existing `src/pearleye/` package; no parallel `platform/` tree.
- Data provenance, point-in-time integrity, universe/panel versioning, pure signal boundaries, execution abstraction, orchestration, and research-result storage.
- Frozen config/hash and run identity; deterministic replay; computed gates; placebo/fragility artifacts; untouched second-window linkage; contributor analysis; and authoritative append-only recording.
- Stage 0 guardrail and power handling: distinguish the current declared `expected_trades` / monthly-cycle fields and keyword family screen from verified independent episodes and a full novelty review.
- Separation between research `ResearchStage` and sleeve `LifecycleStage`; Stage 6 paper evidence and Stage 7 admission; and the separate decision required for live execution.
- The governor conflict: Pearleye has automatic recovery; the historical blueprint calls for a human-released latch. Record alternatives and a recommendation, but leave the policy decision to the human owner.
- The record conflict: Pearleye uses mutable SQLite upserts; the blueprint expects an append-only source of truth and generated views. Distinguish monitoring copies from authoritative research history.
- The safety conflict: Pearleye defaults to simulated execution with live permission disabled, but has a `LIVE` enum/config path. There is no real broker route in this workspace. Do not claim “impossible by construction” without stronger evidence.

## Out of scope

- Any code, database/schema, API, UI, config, or data changes.
- Running unit tests, harnesses, backtests, replays, paper trading, or broker interactions.
- Network access, data downloads, live fetches, or resuming #107 / enabling its watcher.
- Re-scoring, editing, replacing, or importing historical tests, findings, grades, or verdicts.
- Changing governor behavior, sleeve stages, execution mode, live permissions, credentials, or broker routes.
- Dispatching this brief or sending messages to Muse, Neon, or another agent. The human manages Orca handoff.

## Deliverables

1. Updated `docs/FOUNDATION_RECONCILIATION.md` with cited architecture state, eight-stage mapping, gap/decision register, and design roadmap.
2. Minimal linked edits to current README/R&D docs only if needed to keep terminology and scope consistent.
3. A short return summary listing document paths, unresolved human decisions, and unavailable source material.

## Acceptance criteria

- Every `present` or `partial` claim names a current Pearleye path and relevant class/function; absent components are not inferred from the handoff.
- All six architecture layers receive a state and disposition. All nine historic judgement operations are accounted for under the eight authoritative curriculum stages.
- The review records the human owner's ruling that no Neon draft exists and evaluates Pearleye without attributing it to Neon.
- Historical paths, P0 status claims, harness counts, and old acceptance criteria are labeled as dated claims, not current facts.
- The gap register separates technical work from human policy decisions and explains dependencies and consequences.
- The roadmap describes design outputs and review gates only; it does not imply permission to implement.
- No code or data changes, tests, research runs, network fetches, record changes, or trades occur.

## Return format

Report the updated documents, principal architectural conclusions, design roadmap, unresolved decisions for the human owner, and any unavailable evidence. State explicitly that no code, tests, backtests, replays, data fetches, or trades were performed. If a claim cannot be supported by this workspace, mark it `unknown` rather than filling the gap from memory.
