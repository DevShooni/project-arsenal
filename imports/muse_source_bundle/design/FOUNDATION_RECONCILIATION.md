# Foundation Design Reconciliation

**Status: design review only (2026-12-04).** This document reconciles the recovered foundation blueprint and AG-001 handoff with the current Pearleye source tree and the eight-stage curriculum. It changes documentation only. It does not implement missing layers, run research tests, replay strategies, fetch data, or authorize trading.

## Sources and confidence

- The source blueprint is [`imports/arsenal/design/foundation_design_2026-12-03.md`](../imports/arsenal/design/foundation_design_2026-12-03.md), copied unchanged from `/Users/maccheese/Downloads/foundation_design.md`. SHA-256: `d3445c2f0f2ca25fffd44f16b4227b10ccac365a3397b12d695096d285908b93`. It is 707 lines. Its own status says design-only as of 2026-12-03; it is a historical design snapshot, not a description of the current code.
- AG-001 is preserved in [`imports/muse_handoff_addendum2/projects/ai-trading/arsenal/handoffs/antigravity/AG-001-foundation-core.md`](../imports/muse_handoff_addendum2/projects/ai-trading/arsenal/handoffs/antigravity/AG-001-foundation-core.md). It says a rough draft had already been deployed by Neon, so the original build-from-scratch brief was obsolete and needed review/reconciliation.
- The handoff archives contain AG-001 and the curriculum, but not `foundation_design.md` or the cited `paper_engine`, `qv_panel`, or index-generator source. The blueprint was recovered separately from Downloads. The supplied archives do not contain a Neon implementation.
- A local search found no separate Neon checkout or foundation implementation under the available Orca directories. Pearleye's current code is therefore the only implementation available for comparison. This does not establish that Neon authored it or that it is the draft mentioned in AG-001.
- The handoff memory says the blueprint had 713 lines, while the recovered file has 707. The handoff's “P0 already landed” module list, harness counts, paths, and status statements are historical claims. The underlying modules and harnesses are not present here, so they cannot be adopted or verified from this workspace.

## Reconciled architecture

Keep the blueprint's useful separation of concerns, but implement future work inside Pearleye's existing `src/pearleye/` package. Do not create a second `platform/` application beside it. The blueprint's six layers describe software responsibilities; the curriculum's eight stages are the user-facing research process. They are complementary taxonomies.

| Blueprint layer | Pearleye code available now | Reconciliation |
|---|---|---|
| L0 Data | No common source-adapter, cache, provenance, staleness, or point-in-time verification package. Strategies receive a `MarketSnapshot` supplied by the caller. | Blueprint contract remains relevant, but adapters and manifests are future work. Historical handoff fetchers are not included. |
| L1 Universe and Panel | No versioned universe registry, panel builder, or panel manifest. | Keep universe and panel construction separate from signal logic. The handoff's QV panel is reported as landed, but its source and data are absent here. |
| L2 Signal / Algo | `strategies/base.py` provides a strategy contract; `strategies/builtins.py` has built-in sleeves. | Partial match only. Current strategies emit target allocations and are not yet pure functions over versioned panels and frozen universes. |
| L3 Execution | `execution/planner.py` nets and constrains orders; `execution/broker.py` defines a `BrokerAdapter` base class and a `SimulatedBroker` that models fills and costs. | Partial match for simulated execution. A common interface exists, but there is no deterministic historical replay or reconciliation against the referenced paper engine. |
| L4 Conductor | `orchestrator/engine.py` coordinates sleeve targets, risk, simulated execution, and ledger writes; `risk/governor.py` implements graduated recovery. | A simulated orchestrator exists. It is not the blueprint's calendar-aware, data-freshness-aware forward conductor. The governor auto-recovers, while the blueprint specifies latched kills and explicit human release. This is an unresolved design conflict; do not silently change either behavior. |
| L5 Ledger / Results | `storage/db.py` and `storage/repository.py` persist mutable SQLite rows; importers load the historic Arsenal registry. | Useful monitoring persistence, but not the blueprint's append-only run registry or single generated verdict source. Repository upserts mean the historical-read-only principle is not enforced by storage. |

## Research pipeline mapping

The blueprint's nine internal operations map into the curriculum's eight stages as follows. This mapping keeps all honesty checks while avoiding a competing nine-stage tracker:

| Eight-stage curriculum | Foundation operations placed inside the stage |
|---|---|
| 0. Question | Hypothesis, payer/mechanism, falsification conditions, spawn guardrail, and feasibility/power screen. |
| 1. Data | Data verification, source provenance, point-in-time/census checks, freshness, and panel validation. |
| 2. Construction | Pre-registration, identifier profile, frozen config/hash, universe, protocol, gate, costs, seeds, windows, and family grid. |
| 3. First window | One counted run followed by computed gate evaluation. Gate tally is an output, not manually entered. |
| 4. Placebo and fragility | Registered placebo permutations and fragility variations, with flags/counts derived from artifacts. |
| 5. Second window | Separately declared untouched window, linked to the first run and judged under the same frozen specification. |
| 6. Paper | Forward-paper operation, fill/cost reconciliation, operational logs, and kill/release evidence. |
| 7. Admission | Standalone/contributor decision, contributor analysis where applicable, append-only finding and record. |

The current `ResearchStage` values match the eight curriculum stages. `research/rd_pipeline.py` enforces ordered transitions and a Stage 0 power check, but later exits are manual verdict attestations. `research/gates.py` evaluates Ruler v2 metrics, but the app does not connect it to a common run engine. There is no config freezer, data verifier, run registry, placebo/fragility runner, linked second-window validator, contributor bootstrap, or generated-index bridge in the current source tree.

## Material differences from the handoff brief

1. **AG-001's build premise is stale.** Its own status says a draft already exists, yet neither that draft nor the underlying foundation blueprint appeared in the handoff archives. The locally available Pearleye code can be reviewed as a candidate implementation, but it cannot be identified as Neon's deployed draft without source provenance.
2. **Paths and dependency claims are stale for this workspace.** AG-001 expects `platform/`, `paper_engine/`, `arsenal/qv_panel/`, and `arsenal/build_tests_index.py`. Pearleye is organized under `src/pearleye/`; the other code trees are absent. Preserve their described intent, not their old paths or claimed harness status.
3. **The old nine-stage pipeline wording is subordinate to the newer eight-stage curriculum.** The nine functions remain useful implementation steps under the table above; the UI and assignment template continue to expose eight stages.
4. **Several acceptance requirements conflict with the current design-only boundary.** AG-001 asks to run harnesses and end-to-end exits. Those are not part of this document reconciliation. Do not run them under this task; any implementation assignment must explicitly restore verification scope first.
5. **Live-safety language is stronger than current code.** Pearleye defaults to simulated execution with `allow_live_trading=False`, and its only broker implementation here is simulated. However, `ExecutionMode.LIVE` and a configurable allow flag exist, and the orchestrator has a live-stage path; the “impossible by construction” invariant from the blueprint is not proven by this implementation. There is no real broker route in this workspace. Live trading remains unauthorized and no live adapter or credential route should be added as part of this reconciliation.
6. **Kill release differs.** The blueprint says no automatic release; Pearleye's governor transitions through recovery automatically. The current eight-stage method requires a declared release rule and log but does not explicitly settle this conflict. Keep the conflict open for a design decision before changing risk behavior.
7. **Historical record immutability is not enforced.** The blueprint says the old Arsenal record is read-only and the index generator is its only writer. Pearleye imports records into SQLite through upserts; this is an application copy for monitoring, not an append-only authoritative research record. Do not treat the local database as the authority or overwrite the imported source files.

## Current design boundary

This reconciliation establishes the architecture vocabulary and accurate present-state claims only. The next engineering assignment, if commissioned, should scope one gap at a time, name the existing Pearleye modules to extend, define a design and data contract first, and separately state what verification is authorized. It should not recreate the historic `platform/` tree, import absent modules by assumption, alter old verdicts, resume #107, or promote any sleeve. The current imported record reports zero admitted strategies; research admission and live authorization remain separate decisions.
