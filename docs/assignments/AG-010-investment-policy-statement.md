# AG-010 — Investment Policy Statement (IPS)

**Status:** Draft prepared by the director; ready for human review and dispatch.
**Owner:** Human project owner reviews the work and decides whether to authorize later steps. This assignment is design-only: it writes a one-page policy statement, it does not implement, trade, or admit anything.
**Role:** Quant-AI engineer; work from the Pearleye repository root. Write the investment policy statement that anchors the book-level and Stage 7 contributor criteria — the document OpenCode's review (finding #7) says is missing.
**Depends on:** The eight-stage curriculum (Stage 7 admission and contributor criteria), `design/premium_harvesting_portfolio_design.md`, `design/foundation_design.md`, the Phase 2A re-run numbers (`imports/muse_source_bundle/paper_engine/phase2a_rerun_numbers.json`, `phase2a_rerun_report.md`), the D1–D5 contracts, and the nine settled decisions.

## Goal

Write a one-page investment policy statement (IPS) for the premium-harvesting book: what the book is trying to do, in numbers, and what it will not do. Without it, the Stage 7 contributor bar and the book-level criteria are unanchored. The IPS is a policy document, not a strategy claim.

## Required content (all seven, numerically explicit)

1. **Objective, in numbers.** What "risk-adjusted passive income" means as measurable targets: target yield/return, and the risk-adjusted measure it is judged by (t-stat, Sharpe-style, or the gate's own bars — say which). Ground the proposed targets in the project's evidence: the Phase 2A re-run book (+149.58% vs RSP +159.30%, t 2.3751, DD 22.12%, core FAIL, placebo voided) and the sleeve records. Proposed targets are **proposals for the owner to approve, not decided facts** — mark every number as proposed.
2. **Vol and drawdown budget.** Maximum acceptable volatility and drawdown for the book, with the kill-switch consequence when breached (K1–K7, time-based K3/K4 release). Ground the proposal in the re-run's realized 22.12% drawdown.
3. **Benchmark.** RSP total-return series (the settled re-run benchmark). Say what beating or trailing it means for the book — and what it does not mean.
4. **Book composition and limits.** The pivot book as designed: EY-LONG 35%, ROE-LONG 35%, VOL 30% defined-risk put spreads, $100k notional. State plainly that this book **failed its Phase 2A verdict (core FAIL, placebo voided) and is not admitted** — the IPS describes the target for the book the department aims to run, not a claim about the current book. Include the sleeve rules that follow from the evidence (VOL as defined-risk spreads only, never the SPY proxy, unless the owner explicitly accepts the proxy).
5. **Liquidity, account, and tax constraints.** What the book may hold and where, in the paper context: account type (paper), liquidity requirements for the legs, and the tax/account treatment as it applies to a paper book (state what is not applicable rather than inventing it).
6. **Rebalance cadence and governance.** How often the book is rebalanced and reviewed, who approves changes, and how the IPS itself gets amended (owner approval, recorded, never silently rewritten).
7. **What the IPS does not authorize.** The five separate approvals (paper readiness, research admission, sleeve promotion, broker-paper use, live authorization) — the IPS grants none of them. Paper-only; a paper pass is not permission for live; live is a separate decision by the human owner.

## Rules (binding)

1. **Design-only.** No code, no tests, no backtests, no replays, no data fetches, no #107 resume, no broker signup, credentials, connection, or orders, no messaging other agents. Write the IPS document and update the decision register.
2. **One page.** The IPS must fit on one page. If a topic needs more than its share, it belongs in a referenced design doc, not in the IPS.
3. **Proposed, not decided.** Every target number (yield, return, vol, drawdown) is a proposal grounded in the re-run evidence, marked as awaiting owner approval. Do not present any target as settled, and do not invent evidence (no new backtests to justify a number).
4. **The nine settled decisions are binding policy** — record them, do not re-open them. In particular: kills release only by a declared, logged rule; a `PAPER` label is not broker-paper proof; paper readiness, research admission, sleeve promotion, broker-paper use, and live authorization are five separate approvals.
5. **No research verdicts.** Nothing in this IPS changes any test verdict, grade, finding, or the canonical index. The current book's failed verdict stands.
6. **Do not dispatch work to another agent or make commitments on the human's behalf.** The human approves all dispatches. Leaving notes, return bundles, and commits in the shared repo for the next agent is expected and encouraged.

## Work

1. Read the curriculum (Stage 7), the pivot-book design, the foundation design, the Phase 2A re-run report, and the D1–D5 contracts.
2. Write `docs/INVESTMENT_POLICY_STATEMENT.md` — one page, covering the seven required topics.
3. Update the decision register in `docs/FOUNDATION_RECONCILIATION.md` (record the IPS as the anchor for Stage 7 contributor and book-level criteria; list the proposed targets as open owner decisions awaiting approval).
4. Commit and push to GitHub.

## Return (through the human owner)

- The new `docs/INVESTMENT_POLICY_STATEMENT.md`, decision-register updates, and the proposed targets listed as open decisions for the human owner.
- State explicitly that no code, tests, backtests, replays, data fetches, broker interactions, or trades were performed, and that no research verdict, grade, finding, or canonical-index entry was changed.

## Acceptance (director checks on return)

- One page; all seven topics covered with numerically explicit targets.
- Every target is marked as proposed (awaiting owner approval) and grounded in the re-run evidence or stated as a judgment call, not invented.
- The failed Phase 2A verdict is stated plainly; the IPS claims nothing about the current book.
- The five separate approvals and the paper-only boundary are stated; nothing in the IPS grants any of them.
