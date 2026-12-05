# Pearleye — Quant Orchestrator & Research Core

Pearleye is a modular multi-strategy portfolio orchestrator, risk governor, and research gate platform designed to manage an individual portfolio for risk-adjusted passive income.

## Core Architecture

- **`domain/`**: Typed models (`SleeveDefinition`, `MarketSnapshot`, `TargetAllocation`, `OrderIntent`, `FillRecord`, `PortfolioSnapshot`, `IncomeEntry`) and strict lifecycle enums (`RiskTier`, `LifecycleStage`, `GovernorState`, `ExecutionMode`, `Verdict`).
- **`strategies/`**: Uniform `BaseStrategy` contract emitting sleeve-level target weights rather than competing raw orders.
- **`risk/`**:
  - `GraduatedGovernor`: 4-state scaling (`NORMAL` 100% -> `THROTTLED` 50% -> `STAND_DOWN` 0% -> `RECOVERING` 25%/50% -> `NORMAL`) with deterministic cooldown and re-entry recovery.
  - `portfolio_limits`: Cross-sleeve target netting, single-symbol caps, gross/net limits, and cash reserve floor.
- **`research/`**:
  - `gates.py`: `Ruler v2` statistical gate evaluator (`t >= 2.0`, HHI/concentration with denominator guard, placebo voiding, underpowered flag).
  - `importers.py`: Importers for Project Arsenal artifacts (`grades_v*.csv`, `tests_index.json`, `phase2a_replay_numbers.json`).
  - `rd_pipeline.py`: Eight ordered research stages from question through admission, with a Stage 0 power gate and a non-promotable lane for legacy stage labels. The tracker records manual attestations; it does not verify the full evidence bundle or run strategies.
- **`imports/arsenal/`**: Curated, project-facing organization of Muse's handoff artifacts. `imports/muse_handoff/` and `imports/muse_handoff_addendum2/` retain the original extracted source trees for provenance.
- **`execution/`**: Netted rebalance planner and `SimulatedBroker` with realistic fee/slippage accounting and idle cash yield sweep. Live execution is disabled by default and gated: it requires explicitly setting `allow_live_trading`, and the broker refuses LIVE orders while that flag is false.
- **`orchestrator/`**: The Conductor (`PortfolioOrchestrator`) coordinating governors, strategy targets, netting, execution, and income attribution.
- **`api/`**: Local REST API and zero-build dark monitoring UI (`http://127.0.0.1:8420`).

## Research Method

- [Algo Development Curriculum](docs/ALGO_DEVELOPMENT_CURRICULUM.md): the eight-stage method, market identifier rules, and admission tracks.
- [R&D Foundations](docs/RD_FOUNDATIONS.md): quantitative standards, gates, artifact requirements, and the current boundary between the method and software.
- [Foundation Reconciliation](docs/FOUNDATION_RECONCILIATION.md): recovered 2026-12-03 design compared with the Pearleye implementation and current eight-stage method.
- [AG-001 Foundation Reconciliation Brief](docs/assignments/AG-001-foundation-reconciliation.md): revised, design-only assignment for reviewing Pearleye's current architecture.
- [Quant AI Assignment Template](docs/QUANT_AI_ASSIGNMENT_TEMPLATE.md): copy-paste assignment contract following the curriculum.
- [Design Review Briefing](docs/DESIGN_REVIEW_BRIEFING.md): prioritized suggestions from the D1–D3 architecture and code review.

## Quickstart

```bash
# Run unit tests
PYTHONPATH=src python3 -m unittest discover -s tests -v

# Seed an isolated DEMO database (imports the committed Arsenal bundle and runs 3 simulated ticks)
python3 scripts/seed_demo.py --demo

# Launch monitoring dashboard + API
python3 scripts/run_server.py
```
