# AG-008 — Dashboard Replay Display (Phase 2A re-run)

**Status:** Draft prepared by the director; ready for human review and dispatch.
**Owner:** Human project owner reviews the work and decides whether to authorize later steps. This is a small display-only implementation assignment: it renders already-computed numbers on the dashboard. It does not run a strategy, open a book, or produce a verdict.
**Role:** Quant-AI engineer; work from the Pearleye repository root.
**Depends on:** The staged Phase 2A re-run outputs in `imports/muse_source_bundle/paper_engine/` (`phase2a_rerun_numbers.json`, `phase2a_rerun_report.md`) and the existing dashboard at `src/pearleye/api/static/index.html` (normally served at `http://127.0.0.1:8420`).

## Goal

Show the Phase 2A re-run on the Pearleye dashboard as a clearly labeled REPLAY — a visible proof of concept of what the dashboard can display — using only the already-computed numbers. Nothing here is live, nothing is paper, and nothing is a new result.

## The numbers (already computed, do not recompute)

- Book **+149.58%** vs RSP total-return benchmark **+159.30%** (P1 FAIL by 9.7pp), t **2.3751** (P2 PASS), drawdown **22.12%** (P3 PASS). Core verdict: **FAIL**. Placebo voided (P5 VOIDED — median placebo +105.28%, 70% of real).
- Legs: EY **+267.15%** t 2.43, ROE **+130.95%** t 2.41, VOL **+39.87%** t 1.06.
- K4 releases 3, K3 releases 10. All three legs ended the decade in cash (ROE stood down again at the end).
- Source: `imports/muse_source_bundle/paper_engine/phase2a_rerun_numbers.json` and `phase2a_rerun_report.md`. If those files are missing or unreadable, report and stop — do not recompute the re-run, do not fetch data.

## What to display

- Equity curve (book vs RSP benchmark), leg breakdown (EY / ROE / VOL with their returns and t-stats), and the kill-switch states as historical facts (K3/K4 release counts).
- The core verdict FAIL and the placebo void, shown with the numbers — not buried.
- A separate view/section from the revised AG-006 DEMO (also in flight). The replay display must not interfere with the DEMO work and must use a distinct label.

## Rules (binding)

1. **REPLAY labeling everywhere.** Every view showing these numbers must label them REPLAY / historical replay of a finished backtest (Phase 2A re-run, 2015–2025). A viewer must be able to tell at a glance that this is not live, not paper, not a running book, and not a new result. The word "paper" must not appear on this display except inside the FAIL verdict explanation.
2. **Display only — no recomputation.** Use the staged numbers. No backtests, no replays, no placebo jobs, no data fetches, no new data subscriptions. Do not resume #107.
3. **No verdict implications.** This display does not change any test verdict, grade, finding, or the canonical index. Do not append anything to the canonical record.
4. **No broker access.** No broker connection, credentials, or orders. Broker/paper connectivity is the human owner's side (Alpaca API or alternatives).
5. **Reuse the existing dashboard.** Work inside `src/pearleye/api/static/index.html` and the existing API server. Do not create a parallel dashboard or a second display system. If the dashboard cannot render this cleanly, report the gap and stop.
6. **Do not dispatch work to another agent or make commitments on the human's behalf.** The human approves all dispatches. Leaving notes, return bundles, and commits in the shared repo for the next agent is expected and encouraged.

## Work

1. Read the staged re-run numbers and report; confirm they match the figures above. If they do not match, report the discrepancy and stop.
2. Add a REPLAY section/view to the dashboard showing the equity curve, leg breakdown, kill-switch history, and the FAIL verdict with the placebo void.
3. Verify the display serves correctly at the normal dashboard address and renders the numbers as staged.
4. Commit and push to GitHub.

## Return (through the human owner)

- The dashboard location (URL and the file changed), what it shows, and a screenshot or description of the REPLAY labeling.
- An explicit statement that no strategy was run, no book was opened, no verdict was produced, no broker interaction occurred, and the canonical index was untouched.

## Acceptance (director checks on return)

- Numbers on the display match the staged re-run figures exactly.
- REPLAY labeling is unmistakable; no "paper" or "live" implication anywhere on the display.
- No recomputation, no fetches, no verdict/index changes, no broker access.
