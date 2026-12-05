# Forward Conductor Integration Design (AG-007)

**Status:** Design-only integration contract, 2026-12-04. This design closes the AG-006 DEMO plumbing gaps in vertical slices. It does not authorize or implement a forward run, broker connection, strategy evaluation, or research verdict.

## 1. Purpose and boundaries

The target is a forward-running **DEMO** of the pivot book inside Pearleye's existing path: `DEMO book -> PortfolioOrchestrator -> SimulatedBroker -> segregated DEMO event/ledger store -> DEMO dashboard`. The nominal weights are EY-LONG 35%, ROE-LONG 35%, and VOL 30%, on a $100,000 notional reference. It is synthetic/sample-data plumbing evidence, not an investment result. DEMO fills are always simulated.

Reuse `src/pearleye/` and `PortfolioOrchestrator`, its existing order planner and `SimulatedBroker`, and the staged engine only after a separate compatibility review. Do not create a second orchestrator or claim the replay engine is a forward conductor. Broker/paper connectivity belongs to the human owner (Alpaca API or alternatives); this contract has no broker adapter or credential path.

### Binding decisions

1. Research has eight ordered curriculum stages; the nine internal blueprint operations map underneath them.
2. The generated test index is the canonical research record; SQLite is a monitoring projection. Historical tallies are not re-scored.
3. Gate reporting has nine rows, benchmark nonbinding, plus a separate binding tally. Guarded concentration is `N/A` with a reason and excluded from the tally denominator.
4. Stage 0 power floor is 150 effectively independent episodes OR 60 independent monthly carry/options cycles with tail bounds, sourced to `RD_FOUNDATIONS.md` §2. A declared count or keyword screen is not verification.
5. A placebo void supersedes a complete binding-gate pass only; an already failing gate remains failed. Passing requires registered placebo clearance and `F = 0`.
6. Paper readiness, research admission, sleeve promotion, broker-paper use, and live authorization are five separate approvals.
7. K3 and K4 releases use declared, logged time rules: K3 resumes after three months paused; K4 re-enters after twelve months in cash.
8. D2 identity, immutable artifact lineage, status separation, and canonical-index/SQLite boundary govern all evidence.
9. A `PAPER` label is not broker-paper proof. A fill counts as broker-paper only when linked broker evidence supports it.

These policies do not grant any approval or change the failed/voided Phase 2A result. Nothing in a DEMO record can change a verdict, grade, finding, admission, or canonical index entry.

## 2. DEMO eligibility and sleeve identity

Research `LifecycleStage` describes research progress; it is not an execution switch. A separate, run-scoped DEMO allowlist controls which synthetic sleeves can be instantiated. Each entry names the DEMO sleeve ID, immutable configuration, approved synthetic/sample inputs, maximum notional, start/end time, and `DEMO ONLY — NOT A STRATEGY` label. It cannot mutate a sleeve's research stage or verdict.

- **EY-LONG:** DEMO-only sample equity basket at the 35% target. Keep the current research record and imported result visible as historical research state; DEMO eligibility is independent.
- **ROE-LONG:** the current research stage is `GAUNTLET_QUEUE`. The conductor must not promote it. A synthetic DEMO clone may be enabled only by the run-scoped allowlist and remains labeled `DEMO ONLY — NOT A STRATEGY`.
- **VOL:** current sleeve is `RETIRED` and emits an SPY allocation proxy; the staged engine's options sleeve is reference material, not integrated or verified. The first DEMO must either (a) use the explicitly labeled **VOL SPY ALLOCATION PROXY — NOT OPTIONS / NOT PREMIUM / NO CONTRACTS** at 30%, with no claims about option risk/premium, or (b) stop the run until an options implementation is separately reviewed. Do not silently replace the proxy with a put-spread simulation or activate the retired research sleeve.

The DEMO book manifest binds all three components, proxy/contract status, input fixture identity, risk limits, simulator version, and labels. It states prominently that Phase 2A core verdict is FAIL and placebo is voided, and that the DEMO has no verdict-producing authority. DEMO identities and artifacts are disjoint from Stage 6 candidate evidence, broker-paper, and the canonical research index.

## 3. DEMO record and labeling contract

Each DEMO run has a unique `demo_run_id`, `mode=DEMO`, `record_class=PLUMBING_ONLY`, immutable config/input hashes, software identity, creation time, scheduled cadence, and explicit end condition. Every persisted row/event carries the run ID and DEMO classification. The record is append-only; corrections append a superseding event linked to the original. The run's SQLite ledger is an operational projection and cannot be imported as research evidence.

Required event families: `RUN_START`, `TICK`, `SKIP`, `TARGET`, `ORDER_INTENT`, `SIMULATED_FILL`, `POSITION_MARK`, `KILL`, `RELEASE`, `RECONCILIATION`, `INCIDENT`, and `RUN_END`. Include event ID/time, source fixture timestamp, actor/component, sleeve/book scope, config/rule versions, status/reason, and parent IDs. Fill records must say `SIMULATED`; no field may classify them as broker-paper.

The persistent banner on every DEMO view is `DEMO — PLUMBING ONLY · SYNTHETIC/SAMPLE INPUTS · SIMULATED FILLS · NO BROKER · NO RESEARCH VERDICT`. The dashboard marks the book, each sleeve, each order/fill, chart, export, and run log as DEMO. Show actual configured proxy status, active kill state, last eligible tick, skip/incident count, positions, simulated fills, and ledger/log health. Hide replay results in the DEMO profile and hide DEMO output from REPLAY. DEMO event export must retain labels and must not offer canonical-index import.

## 4. K1–K7 controls

Every trigger and state transition is versioned, timestamped, persisted before exposure can resume, and survives process restart. A missing state checkpoint, log failure, or unreconciled position/order state blocks new risk. “Release” below means only the adopted K3/K4 time release; other kills stay latched pending their specified review or redesign.

| Kill | Trigger and scope | Required action | Release / persistence |
|---|---|---|---|
| **K1** | Book drawdown `>=30%` from its recorded peak; book scope. | Stop all entries; flatten QV at the next permitted close under the declared protection rule; stop VOL entries; stand down all sleeves; freeze DEMO for conductor and owner review. | No automatic release. Require review disposition and a new run/config authorization; preserve peak, trigger measurements, orders, residual positions, and latch across restart. |
| **K2** | VOL sleeve drawdown `>=40%` from VOL peak; VOL scope. | Stop entries; do not force-close defined-risk spreads; track them to expiry only if actual contracts exist in an approved implementation. In SPY-proxy DEMO, label this rule **not equivalent to options K2** and apply stop/stand-down to proxy exposure. | Remain stood down pending review/new run authorization. Persist sleeve peak, trigger, positions, and latch. |
| **K3** | VOL sleeve drawdown `>=25%` from VOL peak; VOL scope. | Pause new VOL entries, retain an explicit paused-since timestamp, and manage existing exposure only by its declared rule. | Resume entries after three calendar months paused. Log clock calculation and eligibility; restart cannot reset the timestamp. |
| **K4** | Either QV leg trails the declared EW S&P benchmark by `>=10 pp` over trailing 12 months; affected QV leg only. | Stand down that leg and hold its allocation in cash; other legs continue unless another kill fires. | Re-enter after twelve months in cash. Persist benchmark identity/window, stand-down date, cash/position state, and release event across restart. |
| **K5** | A leg fails its contributor bar in the portfolio test; research-design scope. | Flag for removal at the next preregistered redesign; do not remove mid-test. DEMO does not run or revise this research gate. | No DEMO release/action. Historical Phase 2A contributor facts remain as sourced; any new research disposition uses the evidence pipeline and canonical record. |
| **K6** | Required data failure, including options data older than five trading days or EDGAR/Yahoo failure at a rebalance; affected leg. | Skip affected decision/entry, emit reason and age/coverage, never trade on stale data. If safe state cannot be reconciled, block the whole book. | Resume only on fresh, schema-valid inputs and successful reconciliation under the declared source contract; append the recovery event. |
| **K7** | Broker validation mean actual slippage plus fees exceeds modeled cost by `>50%` over at least 20 fills; broker leg. | Pause affected broker leg and recalibrate the cost model; do not retune strategy. | Not evaluable in this simulated DEMO: there are no broker observations. Show `NOT APPLICABLE — NO BROKER EVIDENCE`, never PASS. Future broker-paper scope is owner-authorized under D4 and requires broker evidence. |

K3/K4 exact calendar arithmetic, start/stop/reset conditions, holiday treatment, cash definition, treatment of residual holdings, and the rule for a renewed trigger during an existing pause require owner approval before implementation. The specified time rules themselves are settled and are not reopened here.

## 5. Forward conductor cycle

The conductor is an L4 service inside the current Pearleye architecture, with a run-scoped DEMO policy and DEMO repository. It does not read credentials, construct a broker adapter, subscribe to market feeds, or permit live mode.

1. **Schedule:** derive a single expected decision time from the DEMO profile. For deterministic plumbing, first use a synthetic clock/fixture; a later owner-approved forward DEMO can use a declared polling schedule and explicitly approved input source. Record scheduled and actual times and calendar/session.
2. **Gate eligibility:** verify DEMO mode, run allowlist, config hash, fixture/source health, calendar, source timestamps, required fields, session state, and persistent kill state before calling any sleeve. Failure records `SKIP`/`INCIDENT`; it cannot emit a regular zero-return tick.
3. **Build snapshot:** create the existing `MarketSnapshot` only from the declared fixture/source contract. Preserve observation time separately from processing time. Do not fill missing values silently.
4. **Evaluate and constrain:** call `PortfolioOrchestrator.run_tick` with only DEMO registry sleeves; retain proposed targets, netting, portfolio-limit decisions, governor/kill checks, and final order intents. Kill state is applied before order creation.
5. **Execute:** route only to `SimulatedBroker` in `SIMULATED` mode. Tag every fill simulated and DEMO. Simulated fill IDs are distinct from orders and can never be promoted to broker evidence.
6. **Reconcile:** compare planned orders to simulated fills, quantities, fees/slippage, positions, and cash using predeclared simulator arithmetic. Unmatched states block the next risk-increasing tick and create an incident.
7. **Append and project:** persist event/ledger entries append-only, then update SQLite read models. If durable append fails, do not continue. The dashboard reads that DEMO projection and the run manifest without reaching another profile's database.

Expected exchange closures are calendar skips, not stale data. Missing expected observations, out-of-order data, invalid schemas, or stale required sources trigger fail-closed skip. Source-specific cadence/freshness/coverage thresholds must be selected before any actual data-backed forward DEMO; this design does not invent them. The synthetic fixture slice uses explicit deterministic timestamps and should exercise closed-session, stale, malformed, and missing-input paths without network access.

## 6. Vertical build slices and acceptance

### Slice A — synthetic conductor fixture

Use an isolated DEMO fixture, run directory, and event store. Keep the scope to a tiny synthetic book so the path proves one scheduled tick and one failure/skip path through the existing orchestrator and simulator.

Acceptance: unique DEMO run identity; deterministic fixture hash and clock; visible DEMO labels in manifest, all event records, fills, and dashboard; simulated-only fill provenance; no access to research/candidate/canonical records; kill state and clock fields round-trip across process restart; stale/malformed input produces a logged skip and no risk increase; reconciliation mismatch stops the next tick; replay view and existing DEMO artifacts remain untouched.

### Slice B — pivot-book forward DEMO

Only after Slice A is reviewed, bind EY 35%, ROE 35%, and VOL 30% under a new run identity and a reviewed DEMO allowlist. Use the explicitly declared SPY proxy unless a separate options implementation review authorizes another representation. Start a finite supervised forward DEMO with the selected synthetic/sample input route; do not claim real market-feed operation unless a human separately approves and provides that route.

Acceptance: exact target weights/notional and sleeve identities in the manifest; ROE remains `GAUNTLET_QUEUE` and VOL remains `RETIRED` in research; DEMO eligibility does not change these; K1–K7 state is shown with K5 historical-only and K7 not applicable; K3/K4 clocks and high-water marks survive restart; every tick/order/fill/skip/kill/release is DEMO and append-only; dashboard shows equity/positions/fills/kill states with simulator origin; no broker evidence, research verdict, grade, finding, admission, or canonical-index write is created.

### Integration acceptance review

The reviewer checks the two vertical slices, exact path reuse, mode isolation, restart evidence, fixture and run hashes, fail-closed events, schema migration/projection recovery, and a visual inspection of DEMO vs REPLAY. Each gap in §1's assignment statement is closed by evidence, not by a label alone. The full integration is rejected if a DEMO action can mutate research stage/verdict, use a broker path, or continue after logging/reconciliation failure.

## 7. Human-owner decisions and evidence limits

Before implementation, the owner must select: (1) whether the forward DEMO uses synthetic fixtures throughout or an approved non-broker input source; (2) the source and exact cadence/freshness/coverage/calendar limits if not synthetic; (3) whether the SPY proxy is acceptable for the first pivot DEMO or options work is a prerequisite; (4) K1/K2 review authority and reauthorization process; (5) K3/K4 calendar arithmetic, clock reset, residual-position and cash semantics; (6) supervised duration, stop condition, and restart operator; (7) event-store durability, retention and dashboard/export access; and (8) review/approval names for the two implementation slices. Broker selection and connectivity remain the owner's separate D4/Phase 2C task (Alpaca API or alternatives).

Evidence unavailable or not established: actual forward-data vendor/cadence; source-specific thresholds; correctness/compatibility of the staged options/replay engine (not run); broker costs/fills (none observed); and whether a real forward DEMO can use approved feeds. The staged engine remains a historical replay reference. This design does not claim integration.

No code, tests, backtests, replays, data fetches, broker interactions, #107 continuation, orders, or trades were performed for AG-007. No verdict, grade, finding, or canonical-index record was changed.
