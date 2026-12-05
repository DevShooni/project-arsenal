# AG-003 — Research Evidence Pipeline (D2)

**Status:** Approved for dispatch; completed by Luna as a design-only D2 review (2026-12-04).
**Owner:** Human project owner reviews the design and decides whether to authorize later implementation.
**Role:** Quant-AI architecture reviewer and technical writer; work from the Pearleye repository root and edit only the assigned design documents.
**Depends on:** AG-001 reconciliation and the completed D1 contract in [`docs/FOUNDATION_ARCHITECTURE.md`](../FOUNDATION_ARCHITECTURE.md). This assignment is roadmap stage D2.

## Goal

Specify a reviewable, evidence-linked research pipeline for Pearleye's authoritative eight-stage curriculum. Define the conceptual artifact schemas, identity and lineage rules, stage exit checks, failure/void behavior, and the path by which computed evidence becomes a canonical research record and a SQLite monitoring projection.

This is design work only. It does not authorize implementing a runner, verifier, schema, API, database migration, importer, generator, or UI.

## Settled decisions to carry in

Record these as binding policy; do not reopen or revise them:

1. **Eight ordered stages:** Question, Data, Construction, First Window, Placebo and Fragility, Second Window, Paper, Admission. The nine foundation operations are responsibilities nested under these stages; do not introduce another stage tracker.
2. **Research record authority:** The machine-readable test index, written only by its designated generator, is canonical. Pearleye SQLite is a mutable monitoring projection. Historical entries, grades, tallies, and verdicts are not silently rewritten or re-scored.
3. **Gate result shape:** Report all nine Ruler rows, mark benchmark as nonbinding, and show a separate binding tally. Under the concentration denominator guard, show `GUARDED / N/A` and the reason, and exclude that row from the binding numerator and denominator.
4. **Stage 0 power floor:** Preserve the documented floor in [`docs/RD_FOUNDATIONS.md` §2, Stage 0 row](../RD_FOUNDATIONS.md#2-eight-stage-curriculum): 150 effectively independent episodes OR 60 independent monthly carry/options cycles with defined tail bounds. A declared `expected_trades` value or keyword screen is not verification.
5. **Placebo precedence:** A placebo void supersedes a full binding gate pass only; a failing gate remains failed with placebo evidence retained. A passing candidate requires registered clean placebo results and `F = 0`.
6. **Promotion separation:** Paper readiness, research admission, sleeve promotion, broker-paper use, and live authorization remain five distinct approvals. Evidence or approval at one boundary does not grant another.
7. **Governor:** Preserve the declared/logged K3/K4 release policy from D1. D2 records links to governor evidence; it does not redesign governor operations or change behavior.

## Source order

Treat these as controlling, in order:

1. Current Pearleye source and current project docs.
2. [`docs/ALGO_DEVELOPMENT_CURRICULUM.md`](../ALGO_DEVELOPMENT_CURRICULUM.md) and [`docs/RD_FOUNDATIONS.md`](../RD_FOUNDATIONS.md) for stage names, sequence, and research standards.
3. [`docs/FOUNDATION_ARCHITECTURE.md`](../FOUNDATION_ARCHITECTURE.md) for D1 boundaries, settled policy, authority, gate shape, and open details.
4. [`docs/FOUNDATION_RECONCILIATION.md`](../FOUNDATION_RECONCILIATION.md) for the current evidence gaps and roadmap.
5. `imports/muse_source_bundle/` and other Muse handoff materials as dated reference only. The bundle is extracted and manifest-verified, but its paper engine, QV panel, and index generator have not been validated for Pearleye or adopted. Do not claim integration. Do not execute its scripts or tests.

The eight-stage curriculum controls the public research sequence. The stage tracker in `src/pearleye/research/rd_pipeline.py` currently records manual attestations and does not independently validate the required artifacts. Review Pearleye only; no Neon draft exists.

## Review scope

Read the assigned sources before designing. At minimum inspect:

- `src/pearleye/domain/models.py` and `src/pearleye/domain/enums.py` — current hypothesis, run-related and lifecycle vocabulary.
- `src/pearleye/research/gates.py` — gate input/result and current boolean checks/tally behavior.
- `src/pearleye/research/rd_pipeline.py` — stage order, Stage 0 declarations, transition checks, manual attestation boundary.
- `src/pearleye/research/importers.py` — imports into mutable SQLite projection.
- `src/pearleye/storage/db.py` and `src/pearleye/storage/repository.py` — current tables, upserts and operational records.
- `src/pearleye/orchestrator/engine.py` and `src/pearleye/api/server.py` — how current lifecycle/commands and display interact with records.
- `scripts/seed_demo.py` and `scripts/run_server.py` — bootstrap versus production/authority boundaries.
- `docs/ALGO_DEVELOPMENT_CURRICULUM.md`, `docs/RD_FOUNDATIONS.md`, `docs/FOUNDATION_ARCHITECTURE.md`, and `docs/FOUNDATION_RECONCILIATION.md`.

Use the source bundle as a read-only reference if useful. Do not run code from it, inspect external systems, or infer undocumented behavior. Mark unsupported claims `unknown`.

## Work

1. Create [`docs/RESEARCH_EVIDENCE_PIPELINE.md`](../RESEARCH_EVIDENCE_PIPELINE.md) as the D2 design artifact. Define conceptual records and links; do not define or modify runtime classes, tables, APIs, or files under `src/`.
2. Specify the immutable identity contract for hypothesis/family, pass, preregistration/config, counted run, gate version, input data/panel, output artifact, and amendment. State which changes require a new pass/run and how a repeat/duplicate submission is handled.
3. Define the minimum artifact and lineage manifest fields for all eight stages. Include artifact identity, media/schema, content hash, producer/version, creation/as-of time, input references, validation status, and parent/child links where relevant. Distinguish `declared`, `observed`, `computed`, `reviewed`, and `approved` facts.
4. For each stage, specify entry conditions, required evidence, validation/exit condition, permitted terminal outcomes, and the reason/status recorded when evidence is missing, invalid, underpowered, blocked, failed, placebo-voided, or amended. A manual attestation must remain distinguishable from an independently computed verification.
5. Specify Stage 0 evidence: structural payer, falsification, spawn guardrail, sample unit and predeclared episode grouping, raw versus effective episode count, dependence adjustment method and uncertainty, monthly-cycle independence, and registered tail-bound evidence. Preserve the floor stated in [`docs/RD_FOUNDATIONS.md` §2, Stage 0 row](../RD_FOUNDATIONS.md#2-eight-stage-curriculum); identify statistical choices that need a later human-approved standard rather than inventing thresholds.
6. Specify the nine gate rows, row-level status/value/threshold/reason/evidence, nonbinding benchmark designation, separate binding numerator/denominator, and denominator-guard presentation. Preserve the exact gate version and historical result; do not recompute historical records.
7. Define Stage 4 placebo/fragility record and precedence; Stage 5 untouched-window linkage to the frozen config and Stage 3 pass; Stage 6 two-protocol paper evidence; and Stage 7 standalone/contributor decision evidence, including book-level analysis for the contributor track.
8. Define canonical-index append/amend semantics versus the SQLite projection, generator-only canonical writes, duplicate IDs, conflict handling, correction lineage, projection reconciliation, and recovery from partial/failed writes. The staged generator's actual conformance is unknown unless established by direct, non-executing source review; do not run it.
9. Update the gap/decision register and D2 roadmap row in `docs/FOUNDATION_RECONCILIATION.md` only for items the D2 design actually resolves or newly identifies. Do not mark D2 implemented. Leave D3 governor/conductor operations and D4 broker-paper design distinct.
10. Return a concise review summary with artifacts changed, unresolved human decisions, evidence limitations, and explicit confirmation that no execution occurred.

## Required design topics

- The artifact graph across all eight curriculum stages, with stage order authoritative and terminal outcomes separate from ordinary stage advancement.
- Reproducibility: frozen config, identifier profile, protocol/gate version, source/panel/code hashes, seeds, run identity, and declared windows.
- Provenance from L0/L1 and evidence ancestry through signal, run, computed gate, placebo/fragility, second window, paper, and admission.
- Distinct status vocabularies for evidence validation, stage disposition, statistical verdict, approval, and operational state; avoid using a single `PASS` label to mean all of them.
- Immutable canonical research history with explicit amendments; mutable SQLite as a rebuildable projection, not a second authority.
- Deterministic, computed gate rows and explicit guarded/N/A concentration, without rewriting historic tallies.
- Evidence-linked, independently reviewable exits; current UI clicks/manual notes are not machine verification.
- Stage 0 effective sample and tail evidence; keyword family match/no-match is not a definitive novelty judgement.
- Missing, stale, partial, conflicting, corrupted, or duplicate artifacts and fail-closed behavior.
- Security boundary: evidence manifests may identify credentials by non-secret reference but must not contain tokens, keys, or secret values.

## Out of scope

- Any code, database/schema, migration, API, UI, config, or data changes.
- Running unit tests, static application checks, harnesses, backtests, replays, placebo jobs, paper trading, or broker interactions.
- Network access, data downloads, live fetches, importing data, or resuming #107 / enabling its watcher.
- Executing the Muse source bundle, its generator, tests, verification scripts, or replay scripts.
- Re-scoring, editing, replacing, importing, or reconciling historical tests/findings/grades/verdicts in the canonical record or SQLite.
- Changing governor behavior, lifecycle stages, execution mode, live permissions, credentials, or broker routes.
- Dispatching this brief or sending messages to Muse, Neon, or another agent. The human manages Orca handoff.

## Deliverables

1. New `docs/RESEARCH_EVIDENCE_PIPELINE.md` with the eight-stage evidence/artifact contract and identity, lineage, gate, failure, amendment, and authority rules.
2. Targeted updates to `docs/FOUNDATION_RECONCILIATION.md` for newly resolved D2 design questions and remaining implementation gaps; no historical findings are rewritten.
3. A concise return summary listing the design docs, unresolved decisions, unavailable evidence, and actions explicitly not performed.

## Acceptance criteria

- Every stage has entry/exit evidence, lineage, validation, and terminal/failure semantics that agree with the eight-stage curriculum.
- Every artifact is traceable to a hypothesis/pass/run and immutable upstream references; changed inputs/config create a new pass or an explicit linked amendment, never a silent overwrite.
- The distinction among declared, observed, computed, reviewed, and approved evidence is explicit.
- Stage 0 retains the floor sourced to [`docs/RD_FOUNDATIONS.md` §2, Stage 0 row](../RD_FOUNDATIONS.md#2-eight-stage-curriculum): 150 effectively independent episodes OR 60 independent monthly carry/options cycles with defined tail bounds. Declared counts and keywords are not verification.
- Gate schema includes nine row outcomes and a separately labeled binding tally; benchmark is nonbinding; guarded concentration is `GUARDED / N/A` with reason and excluded from the denominator.
- Failure/blocked/underpowered/voided states cannot be advanced as successful evidence; placebo precedence matches settled policy.
- Stage 5 is linked to an untouched declared window and the same frozen config; paper readiness and Stage 7 admission remain distinct.
- Canonical index authority and generator-only write path are preserved; SQLite remains a projection and historical records are untouched.
- Current code capabilities and Muse source availability are described accurately; unverified behavior is marked unknown.
- D2 roadmap status is described as design complete only after reviewable deliverables exist; no implementation is implied.
- No code or data changes, tests, research runs, network fetches, record changes, broker interactions, or trades occur.

## Return format

Report the new pipeline design, any updates to the gap register, unresolved human decisions, and material limitations. State explicitly that no code, tests, backtests, replays, data fetches, broker interactions, or trades were performed. If a claim cannot be supported by the workspace, mark it `unknown` rather than inferring it.
