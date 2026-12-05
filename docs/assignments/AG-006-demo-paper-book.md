# AG-006 — Pearleye DEMO Plumbing Run

**Status:** Re-scoped and completed by Luna on 2026-12-04; finite local simulated DEMO run completed.
**Owner:** Human project owner. This assignment is a plumbing demonstration only. It does not admit a strategy, start candidate paper, or enable broker use.
**Role:** Quant-AI engineer working in the Pearleye repository.
**Depends on:** D3 in [`docs/PAPER_CONDUCTOR_DESIGN.md`](../PAPER_CONDUCTOR_DESIGN.md) and Pearleye's existing orchestrator, simulated broker, SQLite repository, REST API, and dashboard.

## Goal

Run a finite, clearly labeled `DEMO` through Pearleye's existing simulated orchestration path to demonstrate `demo targets → PortfolioOrchestrator → SimulatedBroker → isolated SQLite ledger/run log → dashboard`. It is a serialization and display plumbing proof using synthetic input only. It is not a strategy evaluation, forward market run, paper-broker run, or research record.

## Binding boundary

1. **DEMO identity everywhere.** Use a run ID and explicit `DEMO — PLUMBING ONLY` label in the manifest, each JSONL event, dashboard banner, sleeve name/description, and every displayed fill. The fill origin is `SIMULATED`.
2. **No broker path.** Use only `ExecutionMode.SIMULATED` and `SimulatedBroker`. Do not read credentials, import broker SDKs, connect to a broker, start a subscription, or use live capital. `PAPER` labels are not used as proof of broker execution. The likely future broker direction is Alpaca API or an alternative selected and approved by the owner; this DEMO has no broker dependency.
3. **No research writes.** Do not access or modify the canonical test index, historical research ledger, findings, grades, hypotheses, or official sleeve statuses. Use a dedicated demo SQLite file and dedicated `data/demo/` run log. Emit no grade, verdict, finding, admission, or R&D stage transition.
4. **Reuse Pearleye.** Use the existing `PortfolioOrchestrator`, `SimulatedBroker`, repository, and dashboard/API. Do not run or integrate the staged historical replay engine for this demo; its replay-to-orchestrator wiring is absent and is not needed for synthetic plumbing. Do not create a parallel platform or broker.
5. **Finite synthetic input.** Run three or more deterministic, dated snapshots from an embedded sample fixture. Make no network calls, market-data fetches, data subscriptions, or claims about current prices.
6. **Demo-only sleeves.** Use IDs prefixed `DEMO-`; keep them in the isolated demo DB and mark their descriptions `DEMO ONLY — NOT A STRATEGY`. The nominal weights are EY 35%, ROE 35%, and VOL 30%. Use fixed sample equity baskets for EY/ROE; model VOL only as an explicitly labeled SPY allocation proxy. Do not describe it as options, premium, or a put spread. The dashboard must state that option contracts and premium accounting are not modeled.
7. **Do not claim K1–K7.** The current Pearleye path does not implement the book's K1–K7 controls or the declared K3/K4 calendar release. Do not simulate these as active or change governor policy. Display `K1–K7: NOT WIRED IN THIS DEMO`; ordinary portfolio limits and any existing governor events retain their actual names/semantics. Stop before extending risk logic.
8. **Read-only dashboard.** In DEMO profile, disable controls/endpoints that promote sleeves, advance hypotheses, score Ruler, or otherwise write research records. The run itself is executed by the finite demo runner, not a browser tick button.

## Work

1. Add a DEMO profile in `src/pearleye/` that constructs a separate demo registry and isolated database while reusing the current orchestrator and simulator.
2. Add a finite runner that records a manifest/config hash, `RUN_START`, each `TICK`, each `FILL`, any actual governor/alert events, and `RUN_END` as append-only JSONL under `data/demo/`. Each event includes `run_id`, `run_label`, `input_origin=SYNTHETIC`, and `fill_origin=SIMULATED` where applicable.
3. Add a read-only dashboard profile backed only by the demo database. The persistent banner must state `DEMO — PLUMBING ONLY · SYNTHETIC INPUTS · SIMULATED FILLS · NO BROKER · NO RESEARCH VERDICT`. Every fill row must show `SIMULATED`; every sleeve is visibly `DEMO ONLY`.
4. Run the finite synthetic demo once. Do not run unit tests, research tests, backtests, historical replays, placebo jobs, or any operation against #107.
5. Report the dashboard URL, demo database and log paths, exact plumbing proved, and limitations. No ongoing/persistent trading loop is part of this assignment.

## Commands

```bash
python3 scripts/run_demo.py
python3 scripts/run_server.py --demo --port 8421
```

The demo server reads only the run referenced by `data/demo/latest.json`; in DEMO mode, `--db` overrides are rejected and all POST routes are disabled.

## Stop conditions

Stop and report if a separate DB/log cannot be guaranteed, if a dashboard mode can write official research state, if the simulator is not the sole execution route, or if the demo requires K1–K7 implementation, real options valuation, staged replay integration, market-data access, or a new paper system. Do not relax a boundary to make the display look more complete.

## Out of scope

- Broker signup, credential handling, broker SDK/API, broker connection, orders, or paper-broker evidence.
- Candidate paper, live trading, admission, sleeve promotion, verdicts, grades, findings, canonical-index writes, or historical record changes.
- Changes to official lifecycle stages, research verdicts, `ExecutionMode`, live permissions, or governor release policy.
- Implementing K1–K7, real options-chain valuation/execution, or the Phase 2C broker adapter.
- Market-data fetching/subscriptions, #107 continuation, staged replay execution, backtests, research tests, tests, or placebo runs.
- A persistent scheduler or unattended trading process.

## Deliverables and acceptance

- A separately labeled dashboard profile showing a demo equity curve, positions, simulated fills, and actual local governor events/status; no route is presented as broker paper.
- An isolated SQLite demo record and append-only `data/demo/` JSONL log with run/config identities and every tick/fill tagged DEMO.
- Dashboard/API research-write controls are disabled in demo profile; canonical and official research records are unchanged.
- The synthetic input origin, SPY proxy limitation, and unwired K1–K7 controls are visible. No performance or strategy claim is made.

Return with the dashboard URL and artifact paths; state that no strategy was admitted, no verdict was produced, and no broker interaction or live-capital trade occurred.

## Completed run record

- Run ID: `demo-20261205T023324Z-99d0b9fd`
- Config SHA-256: `35bcd62a4396b6961062d565931e862a16b35febe479aba5bd680d0c2a787737`
- Dashboard: `http://127.0.0.1:8421` (read-only DEMO profile)
- Isolated database: `data/demo/demo-20261205T023324Z-99d0b9fd/pearleye_demo.db`
- Append-only run log: `data/demo/demo-20261205T023324Z-99d0b9fd/demo_run.jsonl`
- Run summary: 3 synthetic snapshots, 9 simulated fills, ending demo equity `$100,667.47`. These are fixture-driven plumbing values, not performance evidence.
- Limitations shown in the UI and run record: `K1–K7 NOT WIRED`; VOL is an SPY allocation proxy, not an options spread; no market-data source or broker is used.
- The demo DB contains no research tests or R&D hypotheses. No canonical record, grade, verdict, finding, or admission was created or changed. No tests, backtests, replays, data fetches, broker interactions, or trades were performed.
