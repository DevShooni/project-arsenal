# Broker-Paper Boundary Design

**Status: design-only D4 contract (2026-12-04).** This document defines a future broker-paper boundary and Phase 2C acceptance plan. It is not an adapter, a broker approval, account access, or permission to connect or submit orders. No broker interaction occurred.

## 1. Authority and settled policy

This design extends [`FOUNDATION_ARCHITECTURE.md`](FOUNDATION_ARCHITECTURE.md) (D1), [`RESEARCH_EVIDENCE_PIPELINE.md`](RESEARCH_EVIDENCE_PIPELINE.md) (D2), and [`PAPER_CONDUCTOR_DESIGN.md`](PAPER_CONDUCTOR_DESIGN.md) (D3). The eight research stages remain authoritative; D4 adds no stage or verdict.

Carry these decisions as binding policy:

1. Research uses the eight ordered stages: Question, Data, Construction, First Window, Placebo and Fragility, Second Window, Paper, Admission. The nine foundation operations are nested responsibilities, not a second tracker.
2. The designated generator's machine-readable test index is the canonical research record. SQLite is a mutable monitoring projection. Historical entries, grades, tallies, and verdicts are not silently rewritten or re-scored.
3. A gate report has nine rows, with benchmark nonbinding, a separately labeled binding tally, and guarded concentration shown as `GUARDED / N/A` with a reason and omitted from the binding denominator.
4. Stage 0 requires 150 effectively independent episodes OR 60 independent monthly carry/options cycles with defined tail bounds, sourced to [`RD_FOUNDATIONS.md` §2](RD_FOUNDATIONS.md#2-eight-stage-curriculum). A declared count or keyword screen is not verification.
5. A placebo void supersedes a complete binding gate pass only. A failed gate remains failed with placebo evidence retained. A passing candidate needs registered clean placebo results and `F = 0`.
6. Paper readiness, research admission, sleeve promotion, broker-paper use, and live authorization are five separate approvals; one does not grant another.
7. Kills release only by a declared, logged rule: K3 resumes entries after three months paused; K4 re-enters after twelve months in cash.
8. The D2/D3 artifact graph, immutable identity and lineage, stage exits, failure/amendment semantics, canonical-index/SQLite boundary, operating modes, kill/release workflow, and fill/cost reconciliation govern broker evidence.
9. A `PAPER` label is not proof of broker-paper execution. A fill counts as broker-paper only when broker-side evidence supports it. A local simulator fill remains simulated regardless of its mode label.

The owner now indicates **Alpaca API or an alternative broker** is the likely future direction. The attached AG-005 source file names Alpaca, while the earlier dispatch named IBKR. This design treats broker selection as open pending the owner's final choice; do not sign up or connect based on this preference. No claim about current broker terms, account availability, or instrument support is made here. Paper-options support for whichever broker is selected must be verified as an acceptance item, not assumed.

## 2. Current implementation boundary

`src/pearleye/execution/broker.py` defines `BrokerAdapter` operations for cash, positions, and order execution, and `SimulatedBroker` produces local deterministic fills with configured fee/slippage estimates. The adapter does not expose broker order acknowledgments, external order/fill IDs, cancel/replace states, rejections, execution reports, or broker account/environment identity. `ExecutionMode.PAPER` can still be serviced by `SimulatedBroker`; its label therefore cannot establish an external broker fill.

`PortfolioOrchestrator.run_tick` calls `execute_orders` and persists returned fills. `FillRecord` has an `order_id` but no distinct `fill_id`, broker identity, broker order ID, execution status, or source-evidence link. `fills.order_id` is the primary key and `record_fill` uses `INSERT OR REPLACE`, so repeated partial fills for an order could overwrite prior rows. The current table is not a broker audit ledger.

`PortfolioPolicy.allow_live_trading` and `ExecutionMode.LIVE` permit a configuration path, while no external adapter exists. They are not a safe broker boundary. The current governor also uses metric/tick-based automatic recovery and does not enforce the settled K3/K4 calendar policy. These are current code gaps; D4 specifies target controls without changing code.

The staged `imports/muse_source_bundle/paper_engine/` is reference material only. Its design describes simulated fills and replay reconciliation, but it has not been integrated or run as part of D4. Compatibility and runtime behavior remain unknown. No source-bundle execution is claimed.

## 3. Mode and evidence boundary

| Mode | Fill origin | What its evidence can establish | What it cannot establish |
|---|---|---|---|
| `SIMULATED` | Pearleye `SimulatedBroker` or another explicitly named local fill model | Behavior under the declared model and inputs | Broker execution, candidate status, or a research verdict by itself |
| Historical replay | Staged or validated replay engine using frozen historical inputs | Reproducibility under that replay's assumptions | Forward operation or broker-paper fills |
| `BROKER_PAPER` | Named external broker's designated paper environment, tied to broker evidence | Execution quality and operational behavior for the approved account/environment and scope | Live-market performance, admission, live authorization, or evidence outside the approved scope |
| `LIVE` | Live-capital route | Not authorized by D4 | Anything; D4 creates no live permission |

Every run has an immutable mode/environment identity. It cannot switch from simulated to broker paper in place. A new mode requires a new run ID, manifest, approval set, and evidence chain. A dashboard label is a view of recorded state, not evidence verification.

## 4. Paper-broker adapter contract

A future adapter is constructed for one explicitly approved broker, account, environment, and instrument scope. Before it can be used, it must expose the following capabilities through a stable, versioned interface:

| Capability | Required contract and evidence |
|---|---|
| Environment identity | Return broker name, account identity (redacted/stable reference), paper-vs-live environment, supported asset/instrument classes, currency, and adapter/API version. The environment must be verified before order submission and periodically thereafter. |
| Account state | Return timestamped cash/buying power, positions, open orders, and account status with source timestamps and currency. Missing, stale, inconsistent, or unrecognized state fails closed. |
| Order lifecycle | Submit only a validated, scoped order intent; return broker order ID, accepted/rejected state, timestamps, and any reason. Support status lookup and cancellation. Idempotency keys prevent duplicate submission after retry or timeout. |
| Execution reports | Deliver immutable execution/fill IDs, parent broker order ID, quantity, price, currency, timestamp, fees/commissions, liquidity/venue fields where provided, and correction/bust references. Preserve raw broker payloads or source references under the approved secret-redaction policy. |
| Errors and uncertainty | Classify validation, rejection, timeout, rate limit, disconnect, partial/unknown submission, and broker outage. An unknown submission outcome blocks resubmission until broker state is queried and reconciled. |
| Options capability | Explicitly declare supported option order types, complex/multi-leg orders, time-in-force, partial-fill semantics, assignment/exercise behavior, buying-power treatment, fees, and paper-environment constraints. Verify with broker documentation and an owner-authorized capability check before any options demo or candidate scope; unsupported or unknown means disabled. |
| Reconciliation inputs | Provide order/execution history plus timestamped positions and cash suitable for independent matching to local intents and ledger events. Preserve sequence/cursor or retrieval window needed to detect missing events. |

The adapter must never:

- choose live capital or switch environments based on a mode label, ordinary config flag, default, or failed environment lookup;
- store, print, or place raw credentials in source, config files, research artifacts, logs, SQLite, browser output, or dashboard payloads;
- submit beyond the explicitly approved account, symbols/instruments, notional, order types, duration, and risk limits;
- translate an unknown order result into a fresh order submission, infer a fill from an acknowledgment, or mark a local fill as broker evidence;
- silently coerce unsupported options orders, currencies, or fractional quantities;
- bypass freshness, preflight limits, kill state, K3/K4, approval expiry, or unresolved reconciliation breaks.

Credential retrieval and rotation belong to an externally managed secret provider/operator process. Pearleye stores only a non-secret reference and approval scope. The adapter fails closed if the reference is missing, expired, mismatched, or unavailable.

## 5. Fail-closed authorization boundary

A configuration boolean alone is not a security boundary. The design requires **both** of these controls:

1. Remove `LIVE` from the operational `ExecutionMode` enum while no separately reviewed live adapter and live authorization exist. Do not let a live path be selected by ordinary portfolio configuration.
2. Require a scoped, expiring capability at adapter construction and each order authorization. It binds the run, broker, paper environment, account reference, allowed instruments/order types, notional and exposure caps, approval IDs, and expiry. The capability is issued outside strategy code after human approval; it cannot authorize live mode.

For broker paper, construction fails unless the approval is current and identifies the exact account/environment. An independent preflight verifies the connected environment using broker-returned account metadata. A mismatch, timeout, stale account state, missing approval, unknown mode, or failed risk check prevents order construction/submission. There is no automatic fallback to simulation that preserves a broker-paper label; switching to simulation creates a new run/mode identity.

Risk stops and kill handling are defense in depth. New entries/increases stop immediately on a kill, stale required input, account mismatch, unresolved order, adapter error, or reconciliation break. Cancel remaining opening orders where safe. Position reduction or flattening requires a separately defined, preapproved risk path and valid broker state; never pretend an unconfirmed cancel/fill succeeded. Log kill, attempted action, result, positions, cash, and any blocked release. K3 resumes entries after three months paused; K4 re-enters after twelve months in cash under the D1/D3 declared rule. No tick-based automatic recovery substitutes for it.

## 6. Fill identity and append-only ledger contract

An order may produce zero, one, or many executions. Preserve order and execution as separate entities:

- `order_id` is Pearleye's immutable intent identity; `broker_order_id` is the external broker's order identity.
- `fill_id` is unique per execution event; `broker_fill_id` is the broker's execution identity when supplied. Each fill links to its parent local and broker order IDs.
- Each partial fill is appended independently with its quantity, price, currency, timestamp, fee, raw-source reference/hash, and status. A later partial fill never replaces an earlier fill.
- A broker correction/bust is a new linked adjustment event referencing the original fill. Never mutate or delete the original event.
- Order status changes are append-only events (submitted, acknowledged, partial, filled, canceled, rejected, expired, unknown); a current-order view is derived from them.
- Cash/positions are timestamped broker observations with retrieval time and source cursor. They are reconciled to the fill stream and local expected state; neither side silently overwrites the other.

The broker's external execution report and account statement/history are evidence sources. Local `mode`, UI display, order intent, and simulated fill are not broker evidence. A fill may be classified as `BROKER_PAPER_VERIFIED` only if its broker/account/environment identity, broker order and execution evidence, timestamps, and reconciliation links are present and consistent. Missing broker fill IDs may be handled only with a documented broker-specific alternative evidence key and human review; never infer verification from a matching price alone.

## 7. Reconciliation contract

Reconciliation is performed per order, per fill, per instrument, and per account snapshot. It links four distinct records: registered target/order intent; local simulation or replay reference; broker acknowledgment/execution reports; broker account positions/cash/statement evidence.

Required comparisons include:

1. **Identity and state:** one-to-one parent order mapping; broker environment/account matches approval; submitted quantity and side match intent; every partial, cancellation, rejection, correction, and unknown outcome is accounted for.
2. **Quantity and position:** sum of verified partial fills matches broker completed quantity; broker positions/cash reconcile with opening balances and all fills, fees, corporate actions, option exercise/assignment, and other cash movements in the declared scope.
3. **Price and cost:** compare broker execution price with contemporaneous registered reference price and simulated/replay fill assumption. Report signed and adverse slippage in currency and basis points, fees/commissions, spread, and any unmodeled cost per execution and aggregate. Respect side, contract multiplier, currency conversion source/time, and multi-leg allocation.
4. **Completeness and time:** compare broker sequence/cursor and retrieval windows; identify missing/duplicate executions, out-of-order events, late reports, and stale account snapshots.

Reconciliation status is `MATCHED`, `MATCHED_WITH_REVIEWED_ADJUSTMENT`, `BREAK`, `INCOMPLETE`, or `NOT_EVALUABLE`. A missing execution, duplicate with no idempotent explanation, unknown order state, environment mismatch, unexplained position/cash difference, unsupported instrument field, or tolerance breach is `BREAK`/`INCOMPLETE`; it blocks new risk and cannot be converted to a pass by dashboard action. Repairs are append-only and preserve the original evidence and discrepancy.

Historical replay/simulation is a cost-model comparator, not an expected broker fill. Record actual-versus-assumed adverse cost and fills by instrument/side/order type, including unfilled and partial orders. Define the relevant tolerance prospectively before Phase 2C. If fills are materially worse than the engine assumed, the broker-paper acceptance fails for the affected leg; do not tune the strategy to the observed broker fills. The numerical “materially worse” threshold remains a human-approved standard.

## 8. Phase 2C broker-paper acceptance plan

Phase 2C is a separately authorized validation stage after D3. It is not Stage 6 readiness, research admission, sleeve promotion, or live authorization. The broker is not yet selected: Alpaca is the current likely preference, with alternatives open to the owner.

### Entry prerequisites

- Human-approved broker-paper-use record names the exact approved book/sleeves, Alpaca paper environment/account, instrument and order scope, operator, start/end window, risk limits, kill authority, and expiry. This approval is distinct from all other four approvals.
- Stage 6/paper-readiness evidence and required research/admission/sleeve-promotion records exist for the intended candidate scope. A demo or failed strategy is not promoted by Phase 2C.
- Adapter, environment verification, credential reference handling, idempotency/retry, cancel/unknown-order behavior, options support, and account reconciliation have been reviewed. Unknown options capability means no options order.
- Simulated/replay baseline, declared cost assumptions, instrument-specific fill-quality tolerance, freshness/calendar rules, K3/K4 semantics, operational logs, and escalation contacts are frozen before the run.
- Dry-run preflight shows no live route, correct account/environment, no unresolved state, sufficient buying power, and effective kill controls. Any mismatch blocks start.

### Acceptance sequence

1. **Boundary verification:** capture approval, adapter/version/config hashes, broker environment identity, account-reference hash, supported instrument capabilities, and non-secret credential-provider status. A live environment or mismatch is immediate failure and stop.
2. **Order lifecycle evidence:** under the separately approved paper scope, verify accepted, rejected, canceled, partial, duplicate-retry/idempotency, timeout/unknown, and reconciliation behavior with bounded paper orders. No state may be inferred from a local log alone.
3. **Forward observation:** run the approved candidate under the frozen protocols, calendars, freshness gates, portfolio limits, and K1–K7 rules. Capture every tick/skip, intent, acknowledgment, fill/partial, cancellation, account snapshot, fee, kill/release, incident, and recovery event. Data gaps or K3/K4 transitions are not omitted.
4. **Daily and terminal reconciliation:** reconcile the complete broker execution history and account statements/cash/positions to the append-only ledger, then compare execution costs/fill quality to the registered simulated/replay assumptions. Retain raw broker evidence references and a reviewer report.
5. **Independent disposition:** a named reviewer signs `PASS`, `FAIL`, or `INCOMPLETE` for the exact scope and window. A pass establishes only broker-paper execution acceptance for that scope. It does not grant any other approval or a new research verdict.

### Failure and stop conditions

Stop new orders and mark Phase 2C `FAIL` or `INCOMPLETE` on any account/environment mismatch; live-route detection; missing/duplicate/unlinked execution; unresolved order state; unaccounted position/cash; kill-switch failure; stale input used to increase risk; expired approval; non-idempotent retry; missing required broker evidence; options capability uncertainty; or cost/fill quality beyond the registered tolerance. Preserve open-order and position handling under the preapproved risk-reduction policy, record every action, and require human review. Never restart automatically after a stop.

## 9. Evidence bundle and approval record

The Phase 2C evidence bundle is a D2-linked operational artifact set, not a canonical test-index verdict:

- broker-paper authorization, scope, account/environment identity evidence, approver identity, expiry, and adapter/API version;
- frozen run/config/code hashes, instrument capability record, baseline simulation/replay artifact references, fill tolerance and cost model;
- timestamped source/calendar/freshness checks, target/order intents, broker acknowledgments/status changes, raw execution evidence references, partial fills, cancellations/rejections, and idempotency keys (redacted as needed);
- opening, periodic, and closing broker account snapshots/statements; local expected cash/position path; reconciliation reports and all append-only adjustments;
- K1–K7 events and state, K3/K4 clock inputs/releases, skips/incidents/alerts, kill handling, cost/slippage aggregation, missingness, and downtime;
- independent reviewer decision, exceptions, limitations, final state, and exact scope to which the disposition applies.

The bundle is sealed by content hash and linked to the approved D2 run/artifact identities. The designated generator alone may update the canonical research index; broker-paper operational events remain in their distinct append-only evidence store and SQLite remains a projection. Phase 2C cannot silently alter historical grades, gate tallies, or findings.

Approvals remain separate:

| Approval | Phase 2C meaning |
|---|---|
| Paper readiness | Authorizes the Stage 6 evidence plan under its own criteria; does not authorize broker use. |
| Research admission | Establishes Stage 7 disposition only; it does not authorize any order or broker connection. |
| Sleeve promotion | Authorizes the sleeve's Pearleye lifecycle scope only. |
| Broker-paper use | Explicit human authorization for the named broker paper environment, account, scope, and expiry. Required before connection or order. |
| Live authorization | Separate live-capital decision. Not granted by D4 or Phase 2C. |

The approver role, required independence, signoff sequence, and whether a second reviewer is mandatory are human-owner decisions. At minimum, the human owner must explicitly authorize the specific broker-paper connection before it occurs. A system or agent cannot infer that authorization from a prior assignment, stored keys, demo, or design acceptance.

## 10. Unresolved owner decisions and evidence limits

Resolve before implementation or any Phase 2C authorization:

1. Select the Phase 2C broker and environment. The owner currently expects Alpaca API or an alternative; the earlier dispatch said IBKR. Confirm a broker and account scope before signup or connection.
2. Set numeric fill-quality thresholds by asset/instrument, order type, side, and protocol, including how many observations are sufficient and how to handle market stress/outliers.
3. Name approver(s), independent reviewer, escalation contacts, approval expiry, and exact Phase 2C scope/window.
4. Verify the selected broker's paper options support, complex-order behavior, exercise/assignment, fee reporting, buying power, partial fills, and available execution history from authoritative broker evidence before any options scope; all are currently unknown here.
5. Set reconciliation tolerances for quantities, cash, currencies, timestamps, corporate actions, fees, and broker statement timing.
6. Choose the external secret-provider/operator process, account/environment preflight evidence, and permitted adapter API versioning.
7. Resolve the policy mechanics already identified in D3: source freshness/calendar limits, K3/K4 clock and position details, position-reduction handling, and authority to invoke kills.
8. Decide whether removal of the current `LIVE` enum or an additional stronger construction-time boundary requires a migration plan; this design recommends both controls before any operational broker route.

Evidence not available or not verified in this design: broker selection, signup/account status, terms and supported paper-options capabilities for any provider, actual credentials or key ownership, external adapter behavior, broker fill quality, and runtime integration of the staged engine. The downloaded AG-005 file mentions Alpaca keys and a Mac MCP path; that claim was not verified or used. The staged source was read as reference only and not executed. These points are unknown, not assumed.

D4 is complete as a design artifact only. No adapter, approval mechanism, ledger, migration, broker integration, or acceptance run is implemented here. D5 scale remains a separate future design decision.

No code, tests, backtests, replays, data fetches, broker signup, credential request, connection, broker interaction, orders, live-capital activity, or trades were performed.
