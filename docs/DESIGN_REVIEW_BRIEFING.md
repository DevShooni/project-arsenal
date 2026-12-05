# Pearleye Design Review Briefing

**Date:** 2026-12-04
**Status:** Review notes only. No code, policy, data, or execution changes are implied.
**Scope:** D1–D3 design documents and the current `src/pearleye` implementation.

## Summary

The foundation is unusually rigorous. The main risk is no longer missing architecture; it is that several contracts remain prose, and a few statistical and control gaps could let the implementation drift from the design. The recommendations below are ordered by leverage.

## 1. Make the gate statistically coherent before building around it

- `evaluate_ruler_v2` can return `PASS` on a 30-trade run while `underpowered=True`. Stage 0 requires 150 effective episodes or 60 independent monthly cycles, so a strategy can pass Stage 3 and proceed despite failing the power basis. Decide now: make power a binding row, add `PASS_PROVISIONAL`, or block paper/admission until the effective-sample basis is met.
- `compute_t_stat` is an iid t-test on per-trade returns. The documents correctly worry about pooled episodes and overlapping positions, but the binding significance row ignores that dependence. Use a cluster/block bootstrap by episode or entry date, or report both and pre-register which one is binding.
- A family grid with `t >= 2` per variant needs a multiple-testing rule. Pre-register the primary variant and apply Holm/Bonferroni or a deflated-Sharpe adjustment; otherwise a family of 20 variants will eventually produce a false pass.
- 200 permutations is coarse at the 5% tail. Tie the count to the desired p-value resolution for new passes (1,000+), without rewriting history.

## 2. Turn D2 into executable contracts

The highest-leverage next code is schemas, fixtures, and a validator:

- JSON Schema/Pydantic models for the run manifest, artifact manifest, gate result, approval, and operational event.
- Golden examples under `contracts/examples/` and a `pearleye validate` CLI.
- Hash canonical JSON (sorted keys, normalized floats), not Python `repr`.

This makes the Quant AI assignment template machine-checkable and prevents the documents from drifting away from the code.

## 3. Fix the stage/verdict conflation

`RDHypothesis` has one `verdict`, and `validate_stage_transition` checks `hyp.verdict == PASS` for every later stage. Once a Stage 3 pass is set, it can carry through 4 → 5 → 6 without new evidence, and the history is overwritten. Add a per-stage verdict/evidence record keyed by `(hyp_id, stage, run_id)`, and require the current stage's exit artifact—not just any PASS. Also change `expected_trades` from a default of 150 to 0/None so a blank hypothesis does not auto-pass the power check.

## 4. Fail closed in the governor and promotion paths

Concrete code issues worth fixing before any paper work:

- `run_tick` defaults missing risk metrics to `drawdown=0`, so an unmonitored sleeve stays healthy. Missing metrics should be a `SKIP`/incident, not a pass.
- `GraduatedGovernor.set_state` restores state/scale but loses cooldown, recovery streak, and the K3/K4 clock start. Persist event history and rebuild; make the transition a pure function of `(state, events, now)`.
- `_peak_equity` resets on restart; persist the high-water mark.
- `promote_sleeve` allows `PAPER_SHADOW` with `PENDING`/`FAIL_NULL`, and allows `PASS_FRAGILE` toward `LIVE_ACTIVE`, contradicting the `F = 0` requirement. Require an explicit approval record and `Verdict.PASS`.

## 5. Model approvals as records, not labels

Add an `Approval(type, subject, scope, approver, status, evidence, issued_at, expires_at)` record. Promotion and execution should require the specific approval, not infer it from `LifecycleStage`. For live trading, a config boolean is not a boundary: either remove `LIVE` from the operational enum until a real adapter exists, or require a scoped capability object passed to the broker constructor.

## 6. Clarify portfolio construction and accounting

- Split `generate_targets` into a pure signal output and a separate sizer/portfolio constructor; make `TargetAllocation`'s weight basis explicit.
- `portfolio_limits` caps net symbol weight, not gross; offsetting long/short in one symbol can hide gross exposure. Cap both.
- `max_gross_exposure_pct=120` allows more than 100% gross without a margin/financing model, and the cash-reserve interaction is underspecified. Either cap at 95–100% until margin is modeled, or add financing/margin-call mechanics.
- Split income attribution into carry (interest/dividends/premiums), trading P&L, and costs. `realized_income_total` currently mixes fees/slippage and realized trading P&L with actual income; `monthly_income_run_rate` only counts cash + SGOV.

## 7. Write the missing portfolio objective

The research gates judge a strategy; nothing yet defines the book's target. Write a one-page investment policy statement (IPS): target yield/return, volatility/drawdown budget, benchmark, liquidity, account/tax constraints, rebalance cadence, and what “risk-adjusted passive income” means numerically. Without it, Stage 7 “contributor” and book-level criteria are unanchored.

## 8. Scope the first vertical slice

Do not build a generic L0/L1 platform or D4 next. Pick one asset class and one data source, then implement:

`raw source → provenance/PIT artifact → frozen panel manifest → one pure signal → run manifest → gate report → canonical index append → SQLite projection`

Use a synthetic/toy panel first to prove the plumbing, then run the first real Stage 0–3 pass. Add real dependencies (`pandas`/`pyarrow`, `exchange-calendars`, `jsonschema`/`pydantic`), timezone-aware UTC datetimes, and Decimal or integer cents for the ledger.

## 9. Make the ledger append-only and transactional

`record_fill` uses `INSERT OR REPLACE` with `order_id` as the primary key, so partial fills overwrite; a tick commits each row separately, so a crash leaves partial state. Use `fill_id` as the primary key plus a parent `order_id`, append-only events, one transaction per tick, and a migration/version table. Treat SQLite as a rebuildable projection, as D2 says.

## 10. Reduce document drift

D1–D3 overlap and will drift. Add `docs/STATUS.md` with contract → code → test → owner decision, and an ADR index with stable IDs. Freeze/version each design document. Reconcile the uncommitted `desk.py`/API edits explicitly as scratch, not evidence.

## Suggested next two weeks

1. Write the IPS and settle the gate v3 decision.
2. Add schemas/validator, fail-closed governor/promotion checks, and the portfolio-limit fix.
3. Build one-source panel plus a synthetic end-to-end fixture and index/projection.

Then run the first real research pass.

## Artifacts reviewed

- `docs/FOUNDATION_ARCHITECTURE.md`
- `docs/RESEARCH_EVIDENCE_PIPELINE.md`
- `docs/PAPER_CONDUCTOR_DESIGN.md`
- `docs/FOUNDATION_RECONCILIATION.md`
- `docs/RD_FOUNDATIONS.md`
- `docs/ALGO_DEVELOPMENT_CURRICULUM.md`
- `src/pearleye/research/gates.py`
- `src/pearleye/research/rd_pipeline.py`
- `src/pearleye/risk/governor.py`
- `src/pearleye/risk/portfolio_limits.py`
- `src/pearleye/orchestrator/engine.py`
- `src/pearleye/storage/repository.py`
- `src/pearleye/storage/db.py`
- `src/pearleye/config.py`
