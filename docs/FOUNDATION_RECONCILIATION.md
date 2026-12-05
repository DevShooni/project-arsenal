# Foundation Design Reconciliation

**Status: design-only review (2026-12-04).** This document reconciles Pearleye's current architecture with the recovered foundation blueprint and the eight-stage curriculum. It records an inventory, gaps, human decisions, and a design roadmap. No code, tests, backtests, replays, data fetches, or trades were performed.

## Sources and authority

- The recovered blueprint is preserved at [`imports/arsenal/design/foundation_design_2026-12-03.md`](../imports/arsenal/design/foundation_design_2026-12-03.md). SHA-256: `d3445c2f0f2ca25fffd44f16b4227b10ccac365a3397b12d695096d285908b93`; 707 lines, matching the director-verified source. It is a dated design snapshot, not a specification of current Pearleye code.
- The eight-stage method in [`ALGO_DEVELOPMENT_CURRICULUM.md`](ALGO_DEVELOPMENT_CURRICULUM.md) and [`RD_FOUNDATIONS.md`](RD_FOUNDATIONS.md) controls researcher-facing stage names and order.
- The original Muse AG-001 remains archived unchanged. The current design-only reconciliation brief is [`assignments/AG-001-foundation-reconciliation.md`](assignments/AG-001-foundation-reconciliation.md).
- Director ruling: the full handoff contains `paper_engine/`, `arsenal/qv_panel/`, `arsenal/build_tests_index.py`, and `arsenal/design/foundation_design.md`. The inspection below describes what was actually extracted into this workspace; it does not claim those files were absent from the director-verified full archive. No Neon draft exists; review Pearleye only.

## Workspace inventory

The files below are the relevant expected archive paths and their current extracted-workspace locations. “Not extracted here” describes the searched workspace paths, not whether the full archive contains the file.

| Handoff content | Expected archive-relative path | Exact workspace state |
|---|---|---|
| Foundation design | `projects/ai-trading/arsenal/design/foundation_design.md` | Preserved as `imports/arsenal/design/foundation_design_2026-12-03.md`; source copy at `/Users/maccheese/Downloads/foundation_design.md`. Hash matches director-provided SHA. The unmodified raw extraction path `imports/muse_handoff_addendum2/projects/ai-trading/arsenal/design/foundation_design.md` is not present. |
| Paper engine source | `projects/ai-trading/paper_engine/` (including `engine.py`, `options_data.py`, `options_sleeve.py`, `replay_driver.py`) | Core source files are not extracted in Pearleye. The addendum extraction at `imports/muse_handoff_addendum2/projects/ai-trading/paper_engine/` contains only `phase2a_rerun_report.md`, `phase2a_rerun_numbers.json`, `phase2a_rerun_diagnostics_checkpoint.json`, and `phase2a_rerun_diagnostics.log`. Addendum 1 adds `imports/muse_handoff/projects/ai-trading/paper_engine/run_phase2a_rerun_diagnostics.py`. The extracted directory `/Users/maccheese/Downloads/arsenal_handoff/projects/ai-trading/paper_engine/` likewise contains the four diagnostics artifacts only. |
| QV panel | `projects/ai-trading/arsenal/qv_panel/` | Not extracted under `imports/`, `/Users/maccheese/Downloads/arsenal_handoff/`, or the Pearleye source tree. |
| Index generator | `projects/ai-trading/arsenal/build_tests_index.py` | Not extracted under `imports/`, `/Users/maccheese/Downloads/arsenal_handoff/`, or the Pearleye source tree. |
| Current archive file at expected local name | `/Users/maccheese/Downloads/arsenal_handoff.tar.gz` | Current file is 636 KiB, SHA-256 `f27c7e84cf1dcca147f23d29596540e4c2df9b6a60954b1916fce3bc02ab2a1c`, identical to `arsenal_handoff_addendum2.tar.gz`. Its local listing has 42 members and is the Addendum 2 state bundle, not the director-verified full source archive. The extracted tree is `/Users/maccheese/Downloads/arsenal_handoff/` (29 files). The full archive referenced by the director has not been identified or extracted into this workspace. |

The exact-file search was run under `/Users/maccheese` excluding Library and `.git` object trees. For the full archive payload, the workspace was inspected at `/Users/maccheese/Downloads/arsenal_handoff/`, `imports/muse_handoff/`, and `imports/muse_handoff_addendum2/`. The present local archive path listed above was inspected with `tar -tzf`. The question left open is extraction of the director-verified full archive into Pearleye, not whether the listed contents exist in that archive.

## Pearleye module inventory by foundation layer

Foundation layers are responsibilities, not required directory names. The project remains under `src/pearleye/`; do not create a parallel `platform/` tree.

| Layer | Current Pearleye modules and relevant symbols | Current status |
|---|---|---|
| **L0 — Data** | No `data/` package. `src/pearleye/domain/models.py` and `src/pearleye/domain/__init__.py` expose `MarketSnapshot`, an input model rather than a source adapter. | **Absent** as a shared data layer. No common PIT, staleness, or source-manifest enforcement. |
| **L1 — Universe & Panel** | No `universe/` or `panels/` package under `src/pearleye/`. | **Absent**. The handoff's QV panel source was not extracted into this workspace. |
| **L2 — Signal / Algo** | `src/pearleye/strategies/__init__.py`, `base.py` (`BaseStrategy.generate_targets`), `builtins.py` (built-in sleeves and `StrategyRegistry`); `src/pearleye/domain/models.py` (`TargetAllocation`). | **Partial**. Strategy modules exist, but their contract accepts `MarketSnapshot` and allocated capital; it is not yet a pure signal over a versioned panel and frozen universe. |
| **L3 — Execution** | `src/pearleye/execution/__init__.py`, `broker.py` (`BrokerAdapter`, `SimulatedBroker`), `planner.py`; `src/pearleye/domain/models.py` (`OrderIntent`, `FillRecord`); execution policy in `src/pearleye/config.py`. | **Partial**. Simulated execution, netting, fee/slippage accounting, and an adapter abstraction exist. Historical deterministic replay and the referenced paper-engine integration are unavailable here. |
| **L4 — Conductor** | `src/pearleye/orchestrator/__init__.py`, `engine.py` (`PortfolioOrchestrator.run_tick`); `src/pearleye/risk/__init__.py`, `governor.py` (`GraduatedGovernor`), `portfolio_limits.py`; `src/pearleye/domain/models.py` (portfolio/governor records). | **Partial**. A simulated portfolio tick exists. It does not implement the blueprint's calendar/data-freshness-aware forward loop. Governor policy is automatic recovery, not a K3/K4 time-based release implementation or human latch. |
| **L5 — Ledger / Results** | `src/pearleye/storage/__init__.py`, `db.py`, `repository.py`; `src/pearleye/research/__init__.py`, `gates.py`, `importers.py`, `rd_pipeline.py`; `src/pearleye/domain/models.py` (`RDHypothesis`) and `enums.py` (research/lifecycle stages). Monitoring is exposed through `src/pearleye/api/server.py` and `src/pearleye/api/static/{index.html,styles.css,app.js}`. | **Partial**. SQLite supports monitoring, imported test records, and manual R&D stages. Upserts are mutable; there is no run registry, append-only verdict store, or generated-index bridge. `gates.py` is not wired to a shared run pipeline. |

Cross-cutting modules and entry points: `src/pearleye/__init__.py`, `src/pearleye/config.py`, `src/pearleye/api/__init__.py`, `src/pearleye/api/server.py`, `src/pearleye/api/static/{index.html,styles.css,app.js}`, `scripts/run_server.py`, `scripts/seed_demo.py`, `pyproject.toml`, and `README.md`. The API displays the current ledger; it is not evidence verification. The current R&D tracker blocks stage skipping and applies a declared Stage 0 power threshold, but its stage exits are manually attested. The Stage 0 `expected_trades`/monthly-cycle fields and keyword family guardrail do not verify independent-episode counts or establish novelty by themselves.

## Eight-stage mapping of the blueprint pipeline

The blueprint's nine internal operations remain implementation responsibilities. They are nested under the authoritative curriculum stages:

| Curriculum stage | Foundation operations mapped into it |
|---|---|
| **0. Question** | Hypothesis, payer/mechanism, falsification conditions, spawn guardrail, data feasibility, and power screen. |
| **1. Data** | Data verification, source provenance, PIT/census checks, freshness, and panel validation. |
| **2. Construction** | Pre-registration/config freeze and hash, universe, protocol, gate, costs, seeds, windows, and family grid. |
| **3. First window** | One counted run followed by computed gate evaluation. |
| **4. Placebo and fragility** | Rebuilt placebo permutations and registered fragility variations; flags and counts derive from artifacts. |
| **5. Second window** | Separately declared untouched window linked to the first run. |
| **6. Paper** | Forward-paper operation, fill/cost reconciliation, operational logs, and governor evidence. |
| **7. Admission** | Standalone/contributor decision, contributor analysis when applicable, and append-only recording. |

## Gap and decision register

Priority meanings: **P0** blocks an evidence-backed architecture baseline; **P1** blocks a trustworthy research run or paper recommendation; **P2** is needed before broker-paper operation or scale. “Decision owner” means the human project owner; recommendations do not enact policy.

| ID / priority | Evidence and gap | Impact / dependency | Recommendation and disposition | Decision owner / blocker |
|---|---|---|---|---|
| G0 / P0 | Full source handoff has not been extracted into this workspace. Current expected file and inspected extracted paths are listed above. | Prevents source-level reuse/compatibility review of paper engine, QV panel, and generator. | Locate and extract the director-verified full archive into a clearly named, provenance-preserving handoff tree; compare hashes before adapting any module. | Human provides/identifies the correct archive if not already present. Blocks claims that Pearleye has adopted those modules. |
| G1 / P1 | L0 absent; no shared adapter, cache, provenance, freshness, or PIT validation. | Without this, upstream data quality cannot be consistently established before signal work. | Design a source-neutral adapter/provenance contract and data-verification artifact; keep source-specific fetches outside signal code. | Engineering design gap. Blocks Stage 1 certification. |
| G2 / P1 | L1 absent; no versioned universe/panel service. | Signals cannot cite a reproducible, survivorship-aware panel build. | Design frozen universe references, panel manifests, extractor versions, dropped-name accounting, and validation results. | Engineering design gap. Blocks reproducible Stage 2/3 work. |
| G3 / P1 | L2 partial; `BaseStrategy` consumes snapshots and capital rather than a frozen panel/universe contract. | Input boundary may mix signal, market access, and allocation concerns. | Specify pure signal inputs/outputs and keep sizing/allocation downstream; reuse current strategy interface where it fits. | Engineering design gap. Blocks a shared research-run contract. |
| G4 / P1 | No frozen research config/hash or unique run registry. | Preregistration edits, duplicate counted runs, and artifact lineage cannot be enforced. | Define immutable config identity, run IDs, input hashes, versions, seed capture, and re-run amendment rules before a runner is designed. | Engineering design gap. Blocks Stage 2/3 evidence integrity. |
| G5 / P1 | `gates.py` exists, but no common counted-run, placebo, fragility, second-window, or contributor pipeline links files to verdicts. | A dashboard stage attestation cannot establish a passing result. | Design the artifact schemas and deterministic stage functions; computed outputs should be validated before recording. | Engineering design gap. Blocks admission claims and Stage 5 paper recommendation. |
| G10 / P1 | `research/gates.py` returns nine named checks but `binding_passed` / `binding_total` omit the benchmark check (explicitly nonbinding) and can omit concentration under the denominator guard. The curriculum says report all nine rows, including the benchmark row. | A single `x/y` tally can disagree with the curriculum's nine-row report and obscure which rows are binding. | Specify both the nine per-row outcomes and a separately labeled binding tally; define how denominator-guarded concentration is displayed. Do not change historical tallies under this review. | Human owner confirms reporting semantics before the shared judgement pipeline is designed. Blocks gate-result schema finalization. |
| G6 / P1 | `rd_pipeline.py` has `expected_trades` / cycle fields and keyword matching, but does not independently verify effective sample size or novelty. | Stage 0 could treat expected raw trade counts as effective independent episodes. | Define how dependence-adjusted episodes and tail bounds are evidenced; keep keyword screening as a warning, not a novelty verdict. | Human approves thresholds; design work must distinguish proposal from verified observation. Blocks Stage 0 certification. |
| D1 / P1 | `risk/governor.py` auto-recovers by drawdown/lag thresholds. Historical blueprint calls for human release; the adopted Phase 2A K3/K4 rule is time-based (K3: resume entries after 3 months paused; K4: re-enter after 12 months in cash). | Different release rules change exposures and book results. Current Pearleye governor does not encode the adopted K3/K4 rule. | **Recommendation:** allow release only by a declared, logged rule, with the already-adopted time-based K3/K4 rule as the current candidate. Alternatives: retain Pearleye's metric-based automatic recovery, or require explicit human release after cooldown. | **Human owner makes the final policy call.** Blocks risk/governor design finalization; no behavior changes here. |
| G7 / P1 | SQLite repository upserts; historical handoff expects append-only authoritative records and generated views. | Corrections or imports can mutate stored state; UI copy can be mistaken for source of truth. | Separate mutable monitoring projections from immutable run artifacts and a canonical append-only research record; document the authority chain. | Human confirms canonical record location/ownership. Blocks trustworthy verdict recording. |
| D2 / P2 | `ExecutionMode.LIVE` and `allow_live_trading` path exist, though only `SimulatedBroker` is present and live is unauthorized. | The blueprint's “impossible by construction” statement is stronger than current enforcement. | Keep simulated/paper-only operation; before future paper/broker scope, design a fail-closed boundary that cannot be unlocked by a config toggle alone. | Human approval required for any broker-paper expansion; live capital remains a separate decision and is not authorized. |
| D3 / P2 | Research `ResearchStage` and sleeve `LifecycleStage` are separate, but the lifecycle can list `PAPER_SHADOW` / `LIVE_ACTIVE`; the tracker does not certify the Stage 6 artifact bundle. | A stage label could be read as operational permission. | Keep research admission, paper readiness, sleeve lifecycle, and live authorization as distinct records and transitions. Require explicit evidence links at each boundary. | Human confirms promotion governance before any operational integration. |
| G8 / P2 | L3 has a broker abstraction and simulated execution; no deterministic replay implementation or recovered paper-engine source is currently available. | Model-to-replay and later fill comparison cannot be assessed from the workspace. | Review the extracted paper-engine code once available; define replay and fill audit contracts before considering broker-paper work. | Blocked by G0; no broker interaction in this assignment. |
| G9 / P2 | L4 orchestrates simulated ticks but lacks data freshness, calendar scheduling, and human-approved kill-release workflow. | Current tick is not the blueprint's forward conductor and should not be described as such. | Design separate replay and forward orchestration responsibilities; make skip, kill, release, and reconciliation events auditable. | Human resolves D1 first. Blocks a forward-paper design. |

## Staged design roadmap

These are **design stages only**, not authorization to build or execute. Each exit is a document reviewed by the human owner.

| Design stage | Objective and prerequisites | Reviewable exit artifact | Boundary |
|---|---|---|---|
| **D0 — Source inventory** | Identify the director-verified full archive, extract it without overwriting source snapshots, and record exact paths/hashes. | Completed workspace inventory that resolves G0 and identifies which modules can be reused. | No fetches, runs, verdict updates, or edits to archived handoff content. |
| **D1 — Architecture contracts** | Reconcile L0–L5 to `src/pearleye/`; settle package boundaries, data lineage, research record authority, Stage 0 evidence, and D1 governor policy. | Foundation architecture decision record with interfaces, ownership boundaries, and accepted/open decisions. | Design only; no parallel `platform/` tree or implementation changes. |
| **D2 — Research evidence pipeline** | Specify immutable configs/run IDs and artifact lineage; map the eight stages to data verification, counted runs, gates, placebo/fragility, second window, contributor analysis, and recording. Depends on D0/D1. | Versioned research-artifact schema and stage-exit contract, including failure/void behavior. | No research/backtest execution; historical results remain unchanged. |
| **D3 — Paper and conductor design** | Define simulated/forward separation, data freshness, calendars, operational logging, kill/release and fill/cost reconciliation. Depends on D1 and human decision D1. | Paper-readiness design with explicit two-protocol evidence and governor release rules. | No paper process or broker connection starts under this roadmap. |
| **D4 — Broker-paper boundary** | Consider a paper-broker adapter, reconciliation, and fail-closed controls after D3 and separate human authorization. | Broker-paper design decision and acceptance plan. | No broker signup, credentials, connection, orders, or live capital in this assignment. |
| **D5 — Scale** | Consider additional books, legs, universes, and data sources only after D2–D4 have approved designs and the human owner authorizes the next phase. | Multi-book architecture decision with isolated configs/state and shared record semantics. | Future scope only; no multi-book implementation implied. |

## Human-owner decisions still open

1. **Governor release policy (D1):** recommended declared, logged time-based release using the adopted K3/K4 rules (K3 resumes entries after 3 months paused; K4 re-enters after 12 months in cash). Alternatives are Pearleye's metric-based automatic recovery or a human-only latch release. The human owner makes the final choice.
2. **Authoritative research record (G7):** choose the canonical append-only record and define how the mutable SQLite monitoring projection relates to it.
3. **Gate reporting semantics (G10):** confirm the nine-row display alongside binding tally and denominator-guard handling.
4. **Operational promotion boundary (D2/D3):** define separate approvals for Stage 6 paper readiness, Stage 7 research admission, sleeve lifecycle promotion, broker-paper use, and any future live authorization.

## Current design boundary

The six foundation layers remain useful responsibility boundaries, but only L2–L5 have partial Pearleye implementations and none yet satisfies the full historical blueprint contract. L0/L1 and the shared judgement machinery remain design gaps. Keep the UI honest about manual attestations. Do not call current sleeves admitted because imported records show no admitted strategies. Research admission never enables live execution.

No code, tests, backtests, replays, data fetches, #107 continuation, agent messages, or trades were performed for this review. The full source archive is confirmed by the director to exist, but the local path has not been identified and its source modules have not been extracted into this workspace; paper-engine/QV/generator compatibility therefore remains unassessed.
