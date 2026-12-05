# Pearleye Paper and Conductor Design

**Status: design-only D3 contract (2026-12-04).** This document specifies the paper/conductor boundary, Stage 6 evidence, and operational audit contract. It is not a paper runner, approval, broker integration, or permission to trade. No paper mode is started by this design.

## 1. Authority and settled policy

The eight stages in [`ALGO_DEVELOPMENT_CURRICULUM.md`](ALGO_DEVELOPMENT_CURRICULUM.md) and [`RD_FOUNDATIONS.md`](RD_FOUNDATIONS.md) remain authoritative. This design depends on [`FOUNDATION_ARCHITECTURE.md`](FOUNDATION_ARCHITECTURE.md) (D1) and [`RESEARCH_EVIDENCE_PIPELINE.md`](RESEARCH_EVIDENCE_PIPELINE.md) (D2). It places operational evidence beneath Stage 6; it creates no new research stage.

Carry these decisions as binding policy:

1. Research remains the eight ordered stages; the nine historical operations map underneath them.
2. The generated machine-readable test index is the canonical research record; SQLite is its mutable monitoring projection. Historical records are not overwritten or re-scored.
3. A gate reports all nine rows; benchmark is nonbinding; a separate binding tally is required; guarded concentration is `GUARDED / N/A` with reason, omitted from the tally denominator.
4. The sourced Stage 0 floor is 150 effectively independent episodes OR 60 independent monthly carry/options cycles with tail bounds, per [`RD_FOUNDATIONS.md` §2, Stage 0 row](RD_FOUNDATIONS.md#2-eight-stage-curriculum). Declared counts and keyword screens do not verify it.
5. Placebo void supersedes a complete binding gate pass only. A failing gate remains failed; a passing candidate requires clean registered placebo and `F = 0`.
6. Paper readiness, research admission, sleeve promotion, broker-paper use, and live authorization are five distinct approvals.
7. Governor releases follow a declared, logged time rule: K3 resumes entries after three months paused; K4 re-enters after twelve months in cash. No silent metric-based recovery.
8. D2's artifact graph, identities, lineage, status separation, and append/amend/index boundary govern all Stage 6 evidence.

## 2. Current implementation boundary

The current `src/pearleye/orchestrator/engine.py:PortfolioOrchestrator.run_tick` accepts a `MarketSnapshot`, evaluates a metric/tick-based `GraduatedGovernor`, calls registered sleeves, nets targets, uses a `SimulatedBroker`, and writes fills, income, governor events, alerts, and portfolio snapshots to SQLite. `execution/broker.py:SimulatedBroker` applies configured fee/slippage estimates; `execution/planner.py:plan_rebalance_orders` converts target weights to orders. This is a local simulated tick, not a calendar-aware forward-paper conductor, external broker-paper connection, or Stage 6 evidence validator.

`config.py:PortfolioPolicy` defaults to `ExecutionMode.SIMULATED` and `allow_live_trading=False`; the current `ExecutionMode` enum includes `PAPER` and `LIVE`, while `SimulatedBroker` blocks only a live mode with the flag false. `SimulatedBroker` continues to generate local deterministic fills in `PAPER` mode and stamps `FillRecord.mode` from the configured mode, so a `PAPER` label does not prove an external paper broker was used. If `LIVE` is enabled, the same simulated broker still does not become a real live adapter. A boolean configuration path does not establish a fail-closed live boundary. `risk/governor.py:GraduatedGovernor.evaluate` currently recovers from tick cooldowns and drawdown/lag checks; it does not implement the settled K3/K4 clock policy. These are documented gaps, not implementation changes.

The current working tree also contains uncommitted Director Desk edits in `src/pearleye/api/server.py`, `api/static/{index.html,app.js}`, and a new `src/pearleye/desk.py`. Read-only inspection shows its Ruler worksheet is scratch and its governor walk is a dry-run; it does not create paper evidence. These changes are not treated as a conductor or paper-mode implementation. The Ruler endpoint produces scratch output; the governor endpoint is a dry-run of the current tick-based governor. Neither establishes freshness, a calendar, forward mode, a kill/release record, or paper evidence. The API/dashboard is a display and command surface, never an evidence verifier.

## 3. Operating modes and evidence boundary

| Mode | Purpose and inputs | Permitted output/evidence | Must not be represented as |
|---|---|---|---|
| **Historical simulation/replay** | Evaluate a frozen pass against historical, verified, point-in-time panels with declared calendars, costs and fill assumptions. Replays are deterministic research evaluations when the runner contract is verified. | Stage 3–5 artifacts under D2; local `SimulatedBroker` activity may be used only when the run manifest names its assumptions and implementation. | Forward paper, a broker fill, an admission, or live execution. |
| **Stage 6 paper-evidence run** | Forward-observe a pre-admission research candidate only after Stages 0–5 pass and the distinct Stage 6 entry/readiness authority is recorded. Use current forward inputs and the two predeclared protocols. | Timestamped forward input, decision, order/fill simulation or explicitly authorized broker-paper results, cost reconciliation, incidents, and the Stage 6 exit bundle. The Stage 6 research candidate is not yet a Stage 7-admitted algo. | Demo plumbing, a backtest, automatic research admission, or permission to promote/use a sleeve. |
| **Candidate paper mode** | Forward run of a Stage 7 research-admitted strategy, scoped by separate research-admission and sleeve-promotion records. It must point to the full immutable evidence bundle and exact approved scope. If broker paper is used, the separate broker-paper approval and account/environment record are required. | Ongoing candidate operations evidence, with no live capital. | Stage 6 evidence retroactively, an automatic approval, or a live authorization. |
| **Demo/sandbox mode** | Plumbing or operator-training exercise using synthetic/sample inputs or a specifically isolated sandbox. It is clearly marked demo at every boundary. Kill controls remain enabled; no candidate or live orders. | Demo health, serialization, order-state and UI-path diagnostics, segregated from research artifacts. | Candidate evidence, performance, fills usable for a verdict, admission, or Stage 6 exit evidence. |

The curriculum orders Stage 6 paper evidence before Stage 7 Admission, while AG-004 describes `candidate paper` as a run of an admitted strategy. Keep these concepts separate: the Stage 6 run is labeled as pre-admission paper evidence; `CANDIDATE_PAPER` is reserved for a post-admission strategy. Do not use a Stage 7 admission to imply Stage 6 was passed or vice versa. The minimum sequencing/evidence needed to transition a Stage 6 candidate into post-admission candidate mode is recorded below as an owner decision where it depends on the intended meaning of “paper readiness.”

No run may switch modes in place. Changing historical simulation to forward observation, candidate to demo, or demo to candidate requires a new run identity and manifest. Demo and candidate databases/ledgers, identifiers, orders, and dashboard labels must be segregated so a demo event cannot enter the canonical research index as candidate evidence.

## 4. Forward data, freshness, and calendar contract

A forward conductor evaluates eligibility before any signal or order decision. The Stage 1 verification and Stage 2 identifier profile provide the source list, expected cadence, PIT rules, freshness ceiling, coverage requirement, calendar, timezone, and missingness policy. D3 sets the fail-closed response; it does not invent universal age thresholds.

For each decision time, retain source and observation timestamps separately and check:

- source age against the preregistered source/asset-specific limit;
- required fields, schema, units, symbol mapping, and expected coverage;
- sequence gaps, duplicate/out-of-order observations, revision/correction indicators, and cross-source anchor discrepancies;
- PIT/as-of eligibility and whether any input was received after the decision cutoff;
- instrument/session calendar, exchange holiday, early close, time zone and daylight-saving transition; or for 24/7 markets, the declared UTC evaluation cadence and maintenance windows;
- expected source heartbeat and whether a market is open, closed, auctioning, halted, or in a declared no-trade window.

A closed market is not stale solely because no new bar is expected. A missed expected heartbeat or stale required input is a `SKIP`/data incident, not a zero return. On a stale, missing, invalid, or partial required input: do not compute a new signal or open/increase risk; record the reason and source evidence. Cancel unfilled opening orders where safe and predeclared. Existing positions are handled only by a separately preregistered risk-reduction/protection rule; never assume that old data supports a new exposure. If safe position handling itself cannot be verified, raise a kill/incident and require reconciliation before release.

Freshness/coverage thresholds are declared per source and identifier profile before Stage 6. Any new source, threshold relaxation, or calendar change is a new config/pass and cannot be introduced mid-run. The missingness policy may allow a skip; it cannot silently synthesize a valid observation.

## 5. Conductor cycle and operational evidence

The future L4 conductor follows a guarded cycle. It is concept only; no implementation is authorized.

1. **Schedule:** derive the expected decision from the registered calendar/cadence and record the scheduled instant and run/mode.
2. **Eligibility:** verify mode, exact approvals, Stage 1 source/panel rules, freshness, calendar/session, config hash, and kill state. Failure produces `SKIP` or `KILL`, never an ordinary zero-change tick.
3. **Decide:** evaluate the declared signal against immutable Stage 2 inputs; record input snapshot, output target and code/config identities.
4. **Constrain/plan:** record target netting, risk limits, current position source, generated order intents and rule version.
5. **Execute or simulate:** route only to the approved mode's adapter. Simulated, candidate-paper and demo/sandbox outputs have distinct mode IDs and storage boundaries.
6. **Reconcile:** match intents to acknowledgments/fills, costs, positions, cash, and expected state; unresolved discrepancy prevents the run from being marked healthy.
7. **Persist and summarize:** append the operational events and artifact references; the dashboard renders them but does not validate or promote them.

### Event contract

Every event has a unique `event_id`, event type, `event_time` and source time where relevant, `mode`, portfolio/sleeve/run IDs, actor or system component, config/rule version, status, reason, and links to D2 artifact IDs/hashes. Values are marked as `declared`, `observed`, `computed`, `reviewed`, or `approved`. Events are append-only; the current mode/state display is a projection.

| Event | Minimum event fields |
|---|---|
| `TICK` | Scheduled and actual time, calendar/session, source/panel freshness, input hash, mode, eligible/skipped outcome, linked run and resulting target/order IDs. |
| `SKIP` | Missed/blocked schedule, failing source or prerequisite, age/coverage and limit, reason, skipped decisions/orders, recovery condition. |
| `ORDER_INTENT` / `ORDER_ACK` | Intent/order IDs, symbol, side, quantity, limit/estimated price, target/sleeve attribution, mode, adapter, acknowledgments and timestamps. |
| `FILL` / `FILL_ADJUSTMENT` | Fill ID and parent order, quantity/price/time, fee, slippage estimate/actual, currency, liquidity/venue fields if available, source and adjustment reason. |
| `KILL` | Trigger ID/version, triggering measurements and artifacts, actor/system, time, affected scope/positions/orders, previous/new exposure state, cancellations/protective actions, and reconciliation status. |
| `RELEASE` | K3 or K4 rule/version, clock start/qualifying dates, computed elapsed interval, eligibility evidence, rule-evaluator/system identity, rule authorization, release scope, state transition and subsequent reconciliation. |
| `RECONCILIATION` | Expected versus actual open orders, fills, positions, cash and costs; quantities/differences; tolerances; result; unresolved items, owner and resolution link. |
| `MODE_CHANGE` / `APPROVAL` | Previous/new mode, subject and scope, approval type/status/approver, evidence links, effective/expiry times. This does not combine the five approvals. |

Storage tables in the current SQLite schema include fills, governor events, income, snapshots, and alerts. They do not currently constitute this complete append-only event stream: e.g. fills and snapshots have mutable/replacement semantics or no decision lineage, and there is no documented order-ack/skip/reconciliation ledger.

Stage 6 operational records are immutable evidence artifacts, not SQLite-only rows. The event manifest is periodically sealed by content hash and linked to the Stage 6 run. The canonical test index records the Stage 7 finding and links to the exact Stage 6 evidence manifest; it is not rewritten on every tick. SQLite may project event summaries for the dashboard, but it cannot be the only durable copy. If the append-only event sink or artifact sealing fails in candidate mode, stop new decisions/orders, emit or preserve a local incident record if available, and mark the interval incomplete; do not continue and backfill from memory. If the later canonical-index append fails, keep the sealed evidence and error record, leave admission/index landing pending, and retry through the designated generator under D2’s duplicate/amendment rules. No SQLite-only repair can make the canonical write successful. Operational UI records remain projections and cannot authorize a mode.

## 6. Kill and K3/K4 release workflow

A kill may be initiated by a preregistered automatic rule or an authorized human operator. Any authorized operator may stop new risk without first obtaining release approval. A kill is scoped (sleeve/book/account/mode), immediately blocks new exposure in that scope, identifies resting opening orders for cancellation, and invokes only the declared position-protection or risk-reduction plan. It does not automatically liquidate positions unless the declared rule requires it.

Release is permitted only by the declared and logged time-based K3/K4 rules:

- **K3:** resume entries after three months paused.
- **K4:** re-enter after twelve months in cash.

No healthy-tick, drawdown-recovery, benchmark-lag or elapsed-tick ramp can silently substitute for these rules. The current `GraduatedGovernor` must not be portrayed as implementing K3/K4. A release record cites the kill event, rule version, clock start, elapsed-calendar calculation, eligibility, current data health, positions/cash reconciliation, exact resumed scope, and evaluator identity. Release is rule-driven under K3/K4; it is not discretionary. An override, if ever separately authorized by policy, must be recorded as a distinct event and is not implied here. If any required evidence or reconciliation is missing, remain killed/paused and log a blocked release attempt. A renewed trigger creates a new kill event and clock; prior events remain.

Who may invoke a kill, delegated authority, calendar arithmetic for “months,” exact K3/K4 clock start/stop rules, cash/position definitions, and treatment of residual holdings require owner-approved operational rules before implementation. They do not reopen the selected time-based policy.

## 7. Fill and cost reconciliation

Reconciliation compares independent representations of the same declared order/run, not raw P&L totals with different assumptions. Each side is normalized by instrument, order ID/link, side, quantity, decision and fill time, price/currency, fee, slippage, and remaining position/cash.

**Standing evidence rule:** a `FillRecord.mode == PAPER` label is never sufficient to count a fill as broker-paper. Broker-paper classification requires linked broker-side order acknowledgment and fill evidence (with the broker/account/environment identity and timestamps) in the artifact chain. A local `SimulatedBroker` fill remains simulated even if its mode field says `PAPER`.

| Comparison | Contract |
|---|---|
| **Planner vs simulated broker** | Link each `OrderIntent` to simulated fills, explain partial/no fills and cash caps, and recompute fees/slippage from the registered `PortfolioPolicy`. The current broker uses deterministic bps estimates; it is a declared model, not an observed market fill. |
| **Simulated run vs staged replay reference** | For the same frozen orders, window and inputs, compare normalized fill/cost/position outcomes and explain model differences. The code under `imports/muse_source_bundle/paper_engine/` is reference only; its actual behavior and compatibility remain unverified. Do not execute it. |
| **Candidate paper vs later broker-paper** | If separately authorized in a future D4 task, retain broker acknowledgments and actual fills as observed evidence; compare them to preregistered estimates and simulated/replay baselines. A broker-paper discrepancy does not overwrite the simulated result. No broker route is authorized here. |

Reconciliation is `MATCH`, `WITHIN_REGISTERED_TOLERANCE`, `BREAK`, or `NOT_COMPARABLE`, with each leg and reason. It is a `BREAK` if there is a missing or duplicate fill/order, wrong symbol/side, unlinked quantity, time outside the declared session, cash/position mismatch, unmodeled fee, stale execution input, or price/fee/slippage/quantity deviation beyond the preregistered instrument-specific tolerance. A break blocks paper readiness/healthy status until explained and resolved by a linked event. A tolerance must be fixed before the run; absent a declared tolerance is not permission to accept any difference. Numeric thresholds remain a human-approved standard, not values invented here.

## 8. Stage 6 readiness and evidence bundle

### Entry/readiness bundle

Before a Stage 6 evidence run begins, its review packet must link:

- complete Stage 0–5 D2 evidence graph, passing Stage 3 gate under its recorded version, clean Stage 4 placebo/fragility (`F = 0`), and passing untouched Stage 5 window;
- canonical hypothesis/pass/prereg/config identity, data/panel hashes, identifier profile and exact approved scope;
- Stage 6 paper plan with at least two named protocols, windows/duration criteria, cadence, source freshness/coverage limits, execution/fill model, cost/tolerance assumptions, and governor/kill rules;
- mode selected (pre-admission Stage 6 evidence, post-admission candidate, or demo/sandbox), output store, and a check that mode cannot be confused with another;
- risk limits, capital/account boundary, positions/order baseline, cancel/protection plan and reconciliation procedure;
- proposed paper-readiness entry-approval record, with reviewer, scope, rationale, timestamp, expiry/review date and cited artifacts. This design recommends that the approval authorize collection of Stage 6 evidence after Stages 0–5; its timing remains subject to owner confirmation.

The Stage 6 approver cannot be the only researcher who generated the evidence; an independent review is required. The human owner approves the policy/permission; any delegate must be named with scope. Whether the separate paper-readiness approval authorizes entry into Stage 6 or is awarded after the Stage 6 bundle is complete remains open; this design recommends an entry approval and a distinct Stage 6 exit review.

### Stage 6 exit bundle

The exit bundle contains two-protocol forward records; every scheduled tick and skip; input freshness and calendar evidence; targets/orders/acknowledgments/fills; positions/cash; fees/slippage and reconciliation; incidents, kills/releases under K3/K4; downtime and missingness; hashes of logs and source/config versions; and a reviewer disposition for each protocol. The minimum duration and required number of eligible observations/cycles must be prospectively fixed. “Sustained” is not a subjective text label.

The curriculum requires paper under at least two declared protocols and fill/cost reconciliation. No minimum duration is set here: the human owner must approve the duration basis (calendar time, eligible sessions/cycles, and treatment of skips) and acceptable protocol-level criteria before Stage 6 implementation. Paper readiness is a distinct approval/evidence package; it does not equal Stage 7 research admission.

### G11 reporting during paper

Every Stage 6 report carries both (a) the Stage 0 power basis and evidence (`effective episodes` or `independent monthly cycles` with tail evidence) and (b) the Stage 3 gate version's raw-return `underpowered` diagnostic, if present. They are separate fields with separate source references and are not collapsed into a single powered/unpowered label. The D2-specified owner decision about display/gate-standard semantics remains open; D3 does not change a gate or historical verdict.

## 9. Candidate, demo/sandbox, and live boundary

### Candidate vs demo/sandbox

A post-admission `CANDIDATE_PAPER` run is forward, tied to an admitted hypothesis and complete evidence bundle, and requires separate Stage 6 paper-readiness, research-admission, and sleeve-promotion records. If it connects to a broker paper account, the distinct broker-paper-use approval is additionally required. Candidate data and events are eligible for the approved evidence record, subject to D2 validation; they still do not authorize live capital.

A `DEMO_SANDBOX` run tests plumbing only. It uses clearly isolated identifiers, storage, sample/synthetic data or a named non-production sandbox, synthetic/non-candidate strategy identity, kill controls, and explicit “DEMO — NOT RESEARCH EVIDENCE” status in every event and display. It cannot write a canonical test-index result, advance a stage, create a candidate fill, or count toward any performance, paper-duration or admission criterion. If the sandbox is an external broker environment, that connection itself requires separate human approval; this design does not authorize one.

The Stage 6 pre-admission paper-evidence run must be labeled distinctly from both post-admission `CANDIDATE_PAPER` and `DEMO_SANDBOX`. The approval needed to start Stage 6 and the approval needed for post-admission candidate paper may share supporting artifacts but remain separate approvals. The exact transition naming should be resolved by the human owner before implementation so the candidate/admission ordering is unambiguous.

### Live boundary

Live capital remains unauthorized. A config toggle alone must never enable it. A later live design requires independent fail-closed controls, including separate owner authorization bound to account/instruments/capital/risk scope and expiry; explicit live-mode state outside ordinary strategy configuration; verified account/environment identity; allowlisted adapter and credential references held outside research artifacts; preflight risk/order caps; operator kill path; reconciliation and alerting; and a recorded approval event. Missing, expired, mismatched or uncertain authorization blocks construction of any live route. Paper readiness, research admission, sleeve promotion, and broker-paper approval never imply live authorization.

This record authorizes no account setup, credentials, network route, broker connection, order, paper process, demo run, or live action.

## 10. Open decisions and evidence limits

Human-owner decisions required before D3 implementation:

1. Stage 6 minimum duration and sample sufficiency: calendar span, eligible observations/cycles, and how skips affect the clock.
2. Approval authority and timing: name the independent reviewer and any human-owner delegate, define scope/expiry, and confirm whether paper readiness authorizes Stage 6 entry (recommended) or is an exit approval after the Stage 6 bundle is complete.
3. Candidate sequencing/labels: reconcile curriculum Stage 6 evidence before Stage 7 admission with AG-004's description of candidate paper as an admitted strategy. Keep pre-admission Stage 6 evidence distinct until decided.
4. Source-specific freshness, heartbeat, coverage, calendar and anchor tolerances; permitted risk handling for stale data and outstanding orders.
5. Fill/cost/position discrepancy tolerances by instrument and protocol; minimum reconciliation acceptance and handling of partial fills/corporate actions/expiry/rolls.
6. K3/K4 clock arithmetic, start/stop and reset conditions, definition of “paused”/“in cash,” kill authority and residual-position treatment.
7. Mode-store and UI separation requirements, and whether a future demo may use any external sandbox (separate approval required).
8. D2 G11 display standard for the Stage 0 monthly-cycle route alongside the Stage 3 `underpowered` diagnostic.
9. Live authorization role and safeguards before any live implementation; no such permission currently exists.

Evidence not established here: behavior/correctness of the staged paper engine, replay or QV sources; fills against any real broker; calendar/freshness values for an actual chosen data vendor/asset profile; runtime enforcement of the proposed mode separation; and the new uncommitted Director Desk edits as a whole. The staged source bundle was not executed or integrated. These limits are `unknown`, not inferred passes.

D3 is complete as a design artifact once reviewed. D4 remains the separate broker-paper boundary design; no implementation or connection is authorized.

No code, database/schema, API, UI, config, or data changes were made. No tests, backtests, replays, data fetches, broker interactions, paper process, demo/sandbox run, #107 continuation, or trades were performed.
