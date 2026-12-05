# AG-007 — Forward Conductor Integration Design

**Status:** Draft prepared by the director; ready for human review and dispatch.
**Owner:** Human project owner reviews the work and decides whether to authorize later steps. This assignment is design-only: it specifies the integration, it does not build it.
**Role:** Quant-AI engineer; work from the Pearleye repository root. Specify how the demo book becomes a real forward-running DEMO, closing the gaps AG-006 found. Do not write implementation code in this assignment.
**Depends on:** The D1–D4 contracts (`docs/FOUNDATION_ARCHITECTURE.md`, `docs/RESEARCH_EVIDENCE_PIPELINE.md`, `docs/PAPER_CONDUCTOR_DESIGN.md`, `docs/BROKER_PAPER_DESIGN.md`), the AG-006 first return (five gaps), the OpenCode design review (`docs/DESIGN_REVIEW_BRIEFING.md`, finding #8: vertical slice), and the revised AG-006 currently in flight (DEMO within the existing architecture — this design is the follow-on that closes the gaps the revision works around, not a replacement for it).

## Goal

Specify the integration that turns the demo book into a forward-running DEMO on Pearleye's conductor: the pivot book (EY-LONG 35%, ROE-LONG 35%, VOL 30%, $100k notional) ticking forward on simulated fills, with DEMO labeling, a DEMO ledger, and K1–K7 kill switches active under the confirmed time-based K3/K4 release rule. The design must be buildable in vertical slices, not as a big-bang rewrite.

## The five gaps to close (AG-006 first return, verified by the director against source)

1. **ROE sits in `GAUNTLET_QUEUE`** (`src/pearleye/strategies/builtins.py:101`) — a research lifecycle stage, not a runnable sleeve state. The design must define how a sleeve becomes demo-eligible without changing its research stage or verdict.
2. **VOL sits in `RETIRED` and emits an SPY proxy** (`builtins.py:144`, `:162–176` — `symbol="SPY"`, `target_weight=scale * 0.25`, "Delta-equivalent proxy weight when active"). The design must specify the defined-risk put-spread sleeve from the staged engine (#84/#89) and how it replaces the proxy — or, if the proxy stays for the DEMO, the exact label that makes the substitution unmistakable.
3. **No DEMO ledger or DEMO labeling** anywhere in `src/pearleye/`. The design must specify the DEMO record (separate from the canonical index and from candidate paper), the labeling contract across records and dashboard views, and the separation between DEMO, candidate paper, and research records.
4. **Governor has no K1–K7 controls** (`src/pearleye/risk/governor.py` — only a docstring mention of K3/K4). The design must specify the K1–K7 implementation, including the settled rule that kills release only by a declared, logged rule (K3 resumes entries after 3 months paused; K4 re-enters after 12 months in cash), event logging, and what happens on restart (cooldown/K3/K4 clock and high-water mark must survive).
5. **Staged engine is a historical replay reference, not a wired forward conductor.** The design must specify the forward loop: tick source, freshness/calendar skip rules, order planning, `SimulatedBroker` fill path, ledger append, and dashboard display — and how it reuses `src/pearleye/` and the staged paper engine without a parallel system.

## Required design topics

- Sleeve lifecycle for the demo: how ROE and VOL become demo-eligible, what their research stages still mean, and what must never change a research verdict, grade, finding, or the canonical index.
- DEMO ledger schema and labeling contract: record identity, separation from candidate paper and research, dashboard display rules, and what "DEMO" must appear on.
- K1–K7 governor specification: each kill's trigger, scope (leg vs book), release rule, event log, and restart survival.
- Forward conductor loop: tick source and cadence, data freshness and calendar rules, order planning, simulated-fill path, ledger append, and failure/skip handling (fail-closed).
- Dashboard contract for the forward DEMO: equity curve, positions, fills, kill-switch state — and how it differs from the replay display (AG-008).
- Build order as vertical slices: synthetic/toy fixture first, then the first real demo-book pass. Each slice's acceptance criteria. What is explicitly NOT in scope (no broker adapter — broker/paper connectivity is the human owner's side via the Alpaca API or alternatives; no live capital; no research verdicts).
- Acceptance criteria for the built integration: what a reviewer checks to say each gap is closed.

## Rules (binding)

1. **Design-only.** No code, no tests, no backtests, no replays, no data fetches, no #107 resume, no broker signup, credentials, connection, or orders, no messaging other agents. Write the design document and update the gap/decision registers.
2. **The nine settled decisions are binding policy** — record them, do not re-open them. In particular: a `PAPER` label is not broker-paper proof; a fill counts as broker-paper only with broker evidence; paper readiness, research admission, sleeve promotion, broker-paper use, and live authorization are five separate approvals.
3. **Broker/paper is the human owner's side.** Alpaca API or alternatives will be used by the user for broker and paper. This design specifies the simulated DEMO path only and must not enable broker access.
4. **No research verdicts.** Nothing in this design changes any test verdict, grade, finding, or the canonical index. The demo book failed its Phase 2A verdict (core FAIL, placebo voided); the design must keep that visible.
5. **OpenCode finding #8 governs build order:** vertical slice first (synthetic fixture, then the real demo-book pass). Do not specify a generic L0/L1 platform build or a big-bang rewrite.
6. **Do not dispatch work to another agent or make commitments on the human's behalf.** The human approves all dispatches. Leaving notes, return bundles, and commits in the shared repo for the next agent is expected and encouraged.

## Work

1. Read the D1–D4 contracts, the AG-006 first return, the OpenCode review, and the current Pearleye source (`src/pearleye/`, especially `orchestrator/engine.py`, `strategies/builtins.py`, `risk/governor.py`, `execution/broker.py`, `storage/repository.py`).
2. Write `docs/FORWARD_CONDUCTOR_DESIGN.md` covering the required design topics above, with the build order as vertical slices and acceptance criteria per slice.
3. Update the gap register and roadmap in `docs/FOUNDATION_RECONCILIATION.md` (new gaps or gap closures as specified, D5/D6 roadmap row if needed).
4. Record open decisions for the human owner (anything the design cannot settle: tolerances, approvers, sequencing).
5. Commit and push to GitHub.

## Return (through the human owner)

- The new `docs/FORWARD_CONDUCTOR_DESIGN.md`, gap/decision register updates, and open decisions for the human owner.
- State explicitly that no code, tests, backtests, replays, data fetches, broker interactions, or trades were performed, and that no research verdict, grade, finding, or canonical-index entry was changed.

## Acceptance (director checks on return)

- Design covers all five gaps with specified (not hand-waved) contracts.
- Build order is vertical slices with acceptance criteria per slice.
- Nine settled decisions recorded; broker/paper correctly assigned to the human owner (Alpaca API or alternatives); no broker access specified.
- No verdict, grade, finding, or canonical-index implications.
