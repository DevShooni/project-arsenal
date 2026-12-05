# Governor re-entry rule — design note

**Status:** design only. No code changed, no run made. Written after the Phase 2A leg diagnosis (2026-12-04), which concluded that keeping any leg means changing the governor, not the factor.

## 1. The problem, in numbers

The Phase 2A replay (2015–2024) ended with all three legs in cash:

- **ROE-LONG** stood down Feb 2017 (K4, trailing gap 11.12pp vs a 10pp bar — 1.12pp over). Sat in cash **94 of 120 months**. Final return +11.29%; the factor it tracks earned ~+182% over the shared window.
- **EY-LONG** stood down Mar 2021 (K4). Sat in cash the last ~45 months. Final return +133.6%; all of it earned before the stand-down.
- **VOL** frozen May 2022 (K3). Sat in cash the last **31 months**. Final return +26.51%.
- The whole book sat idle the last 31 months while the benchmark compounded. Book +58.10% vs benchmark +271.61%.

The 2A verdict (FAILED) stands as judged. This note is about what would have to change before any re-run is worth doing.

## 2. What the design intended vs what the replay implemented

The pivot design (§5) intends kills as **latched until released**, not permanent:

- **K3 (VOL):** pause entries at 25% sleeve drawdown; "resume only when sleeve DD < 15% AND conductor re-enables."
- **K4 (QV):** leg "stood down for review"; capital "sits idle until re-enabled or removed by a new pre-registration."

Two gaps, one in each:

- **K3's release condition is unreachable in practice.** Drawdown is measured on the sleeve's own equity. While the leg is in cash its equity does not move, so a drawdown that latched at 25%+ stays there forever. The release level (15%) can never be reached by a leg that is not trading. The sleeve code has an explicit `release_governor()`, but it refuses to release while DD ≥ 15% — and DD can never fall while paused. Deadlock by construction.
- **K4 has no release path in the replay code at all.** `replay_driver._rebalance_qv` returns early for any stood-down leg, and `_check_k4` only ever appends to the stood-down list. Nothing in the driver can re-enable a leg. In a ten-year replay with no human in the loop, "stood down for review" is permanent by construction.

Both gaps have the same shape: **a release condition measured on something that stops moving the moment the kill fires.** Any re-entry rule must measure something that keeps moving while the leg is in cash.

## 3. Options

### For K4 (QV legs)

**A. Shadow-gap release (recommended).** While a leg is stood down, keep computing its shadow returns — the top-decile portfolio it *would* hold, marked monthly, no trades. Re-enter when the leg's trailing-12m return trails the benchmark by less than **5pp** (half the 10pp trip bar) for **two consecutive month-ends**. The threshold is half the trip bar on principle, not fitted to the 2A outcome: the trip bar says "10pp behind is a dead signal," so 5pp behind says "no longer clearly dead." Two consecutive months avoids re-entering on a single noisy month.

**B. Time-based release.** Re-enter automatically after **12 months** in cash, at full weight. Simple, mechanical, no shadow bookkeeping. Downside: it re-enters blind — a leg whose factor genuinely died comes back on a calendar, and in 2A it would have re-entered ROE in Feb 2018 into a factor that was still weak.

**C. Partial re-entry.** Re-enter at **half weight** when either A or B triggers, restoring full weight only after the leg beats the benchmark over a trailing quarter. Limits the damage if the re-entry is wrong, at the cost of a second threshold to freeze.

### For K3 (VOL leg)

**A. Shadow-sleeve release (recommended).** While paused, keep paper-trading the spreads in a shadow sleeve (same construction, no capital at risk). Release when the shadow sleeve's drawdown from its own peak falls below **15%** — the existing release level, now measured on something that moves. Conductor may still release early by explicit decision in forward paper.

**B. Time-based release.** Resume entries after **3 months** paused. Simple; re-enters blind into whatever vol regime follows, which is exactly the failure mode K3 exists to prevent (re-entering a falling market).

**C. Index-recovery release.** Resume when the underlying index (SPY) closes **5% above its low** since the pause. Measures the market, not the sleeve. Reasonable, but it is a new signal (mean-reversion on the index) smuggled into a risk rule.

## 4. Recommendation

Adopt **A for both**: shadow-gap release for K4, shadow-sleeve release for K3. Reasons:

- Both measure something that moves while the leg is in cash, which is the defect this note fixes.
- Both reuse thresholds already in the frozen design (5pp = half the K4 trip bar; 15% = the existing K3 release level), so no new number is fitted to the 2A outcome.
- Both are mechanical and testable in a replay — no human in the loop is required, which is what a backtest needs. The conductor's explicit release stays as an override for forward paper only.
- The shadow bookkeeping is cheap: the panel and the options dataset already exist; a shadow leg is the same computation with trades suppressed.

What this does **not** do: it does not rescue VOL (which failed its cash/breakeven null on the merits — a re-entry rule cannot give a leg an edge it does not have), and it does not change the 2A verdict. EY is the only leg with a standalone case for keeping; ROE's factor was weakly positive (spread t 1.85, below the 2.0 bar), so even with a re-entry rule its case is thin. The re-entry rule makes a re-run *informative*; it does not make the book pass.

## 5. What a re-run would need

A re-run is a **new pre-registration**, not an edit of the 2A one:

1. Corrected benchmark (finding F-2A-1): point-in-time universe or a published equal-weight index series (e.g. RSP total return), frozen before the run.
2. The re-entry rule from §4, frozen before the run — thresholds, shadow computation, and the two-month confirmation.
3. Same P1–P7 judgement, same legs and weights, same window (2015–2024). The re-run tests the book *with the fixed governor*, not a new book.
4. The 2A verdict stands as judged regardless of the re-run's outcome; the re-run is a separate, separately-recorded test.

## 6. Alternatives to a re-run

- **Leave the book standing as failed.** The pivot's legs failed their first real test; the honest reading is that the premium-harvesting book as built does not work, and the department's next move is elsewhere (foundation build, #107's assessment point, a fourth leg if #107 produces a candidate).
- **Drop VOL, re-run EY+ROE only.** Not recommended as a first step: dropping a leg after seeing it fail is selection on the outcome. If a leg is dropped, it is dropped in a new pre-registration with the reason recorded, and the re-run is judged as a different book.
