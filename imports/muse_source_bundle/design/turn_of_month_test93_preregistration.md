# Turn-of-month calendar effect — Test #93 pre-registration

**Status: FROZEN 2026-11-30. No signal has been computed under this document.
Nothing here was tuned on numbers, because there are no numbers yet.**

## Guardrail — one sentence

**If this comes back positive, it rules out that the turn-of-month anomaly
is dead / arbitraged away in the modern window — it would show the
calendar timing itself still carries a tradeable edge on the most liquid
index in the world, over 30+ years. If it fails, calendar closes as a
lens.** This is a NEW test, not a re-test of anything: no
calendar/seasonality test exists anywhere in the arsenal (verified
against `tests_index.json`, 99 entries, and `ARSENAL.md` — zero hits
for calendar / seasonal / turn-of-month / January effect).

## 0. Context — what this test is and is not

**What it is.** One test: the classic turn-of-month (TOM) anomaly —
returns concentrate in the window around the turn of the month —
traded long-only on SPY, judged under Protocol W + Ruler v2
(9 binding checks, §5 temporal bars, §5.4 block-shuffle anchor,
§5.3 compound rule, fragility F), PLUS a time-shuffle placebo (§6.5)
with pre-registered void triggers. The calendar claim is a timing
claim, so the placebo is the deciding instrument.

**What it is not.**

- Not a re-test of any closed lens under a new name. Price-only
  trend/momentum/mean-reversion, pairs, PEAD, factor breadth, and
  vol premium are separate lenses with their own verdicts; none of
  them is a calendar test. No rule, threshold, or universe from any
  of them is reused here except the shared Protocol W / Ruler v2
  machinery.
- Not a January-effect test, not a day-of-week test, not a
  month-end-rebalancing test. Exactly one window definition (§3),
  frozen below.
- Not an ARGUS variant. No HMM governor, no Sharpe meta-allocator,
  no Kelly sizing, no vol targeting, no drawdown stand-down. Fixed
  full-notional long-only holds, one per month.

## 1. The power problem — the design's central risk, addressed pre-signal

Twelve windows a year is thin. The design answers it with a LONG
WINDOW, not with breadth:

- **Window: SPY daily bars 1993-01-29 → 2026-11-27** (the full clean
  SPY history; SPY inception 1993-01-29). ≈ 8,530 trading days.
- **Initial history: first 600 bars** (≈ 2.4 years, Protocol W).
  OOS starts at bar 600 (≈ 1995-06). OOS span ≈ 31.5 years.
- **Expected pooled OOS trades: ≈ 375–380** (one per month over the
  OOS span; the exact count is calendar-determined and is stated in
  the data verification log BEFORE any signal is computed).
- **Power arithmetic (Ruler v2 §5):** per-trade volatility of a
  4-trading-day SPY hold is σ ≈ 2.0% (daily SPY σ ≈ 1%). Detecting
  a per-trade edge δ = 0.30% at 80% power, two-sided α = 0.05, needs
  n ≈ ((1.96 + 0.84) · σ / δ)² ≈ ((2.80 × 2.0) / 0.30)² ≈ 349
  trades. Expected n ≈ 378 gives ≈ 82% power at δ = 0.30%; the
  t ≥ 2.0 bar is reached in expectation at n ≈ 178 for a true
  0.30% edge. The test is powered for the 0.30% bar and comfortably
  above the 150-trade UNDERPOWERED flag line. If the realised pooled
  count lands below 150 (it should not — the count is calendar, not
  signal), the verdict is INCONCLUSIVE by the ruler's flagging rule
  and the bar is not lowered.
- **Why not breadth instead:** adding a 317-name panel would put
  ~300 trades in the same 4-day window every month. The pooled
  per-trade t-stat would then treat ~300 same-window trades as
  independent observations when they share one market move — an
  inflated t. The honest unit for breadth would be the monthly
  window, not the trade, and that is a different test design. The
  long single-asset window keeps the per-trade t honest: windows
  are non-overlapping and (to first order) independent. Breadth
  across indices (QQQ, IWM, EFA) is a candidate follow-up test,
  not part of this one.

## 2. Universe and data

- **Universe: SPY only.** The anomaly literature (Lakonishok &
  Smidt 1988 and successors) is an index-level claim; SPY is the
  most liquid expression of it. One instrument, one clean claim.
- **Prices:** Yahoo daily closes, fetched fresh from the v8 chart
  API (`query1.finance.yahoo.com/v8/finance/chart/SPY`), raw
  `Close` only, never adjusted close (round-11 rule). Yahoo `close`
  is split-adjusted and NOT dividend-adjusted — a price-return
  series, exactly the convention of every prior Yahoo-based test
  in this arsenal. Dividends are excluded by construction, stated
  not hidden: the test is on price return, and the B&H benchmark
  below is computed on the same price series, so the comparison
  is like-for-like.
- **Calendar:** SPY's own trading days. A "trading day" is a bar
  in the fetched series. No external calendar is used.
- **Data verification log** (`turn_of_month_test93/
  data_verification_log.md`), written BEFORE any signal is computed:
  bar count, first/last dates, missing-bar check, anchors
  (SPY 2020-01-02 close = 324.87, per #92; first bar 1993-01-29),
  overlap cross-check against the cached `factor_breadth/prices/
  SPY.csv` series (2009-12-01 → 2026-11-27) on the shared window,
  and the exact calendar-determined expected OOS trade count.
  **If the fetch fails or the series is corrupt, the run is
  BLOCKED** — no substitute series, no shorter window substituted
  silently. A blocked fetch is recorded as a deviation, not worked
  around.
- **Capital:** $10,000, single book, not restarted per block.
  Fractional positions, never rounded to whole shares.

## 3. The turn-of-month definition — frozen pre-signal

The window for calendar month m is:

- **Entry:** at the close of the **second-to-last trading day of
  month m** (so the position holds the last trading day of the
  month).
- **Exit:** at the close of the **3rd trading day of month m+1**.
- **Hold:** 4 trading days (last day of m + first 3 days of m+1).
  This is the canonical Lakonishok & Smidt window (last day +
  first three days), stated exactly so it cannot be redefined
  after seeing which days carry the return.
- **Direction:** long-only SPY. Cash (0%) outside the window.
- **Sizing:** full $10,000 notional per trade. Gross exposure
  100% at all times a position is open, inside the 150% gross cap
  — the cap is enforced by construction (one position at a time,
  never overlapping: windows for consecutive months do not
  overlap) and verified in the run log.
- **Costs:** 0.05% round-trip on notional ($5.00 per trade),
  charged in full at entry (Protocol W realistic equities cost).
- **P&L:** per-trade gross $ = $10,000 × (close_exit / close_entry
  − 1). Net $ = gross $ − $5.00. Per-trade net % = net $ / $10,000.
  Every trade records entry/exit dates, gross $, net $, net %,
  exit reason (window exit / window-end force-close).
- **Skipped months:** a month m is skipped (counted, reported,
  never forced) if the second-to-last trading day of m or the 3rd
  trading day of m+1 does not exist in the series. This binds at
  the series edges only: the first window (month Dec 1992) has no
  data, and the last window (month Nov 2026) has no 3rd trading
  day of Dec 2026 in the series. Expected skips: 2 (one at each
  end). A skip for any other reason is a deviation, recorded
  before the verdict.
- **No performance-based sizing anywhere.** No Kelly, no trailing
  scaling, no vol targeting, no stand-down. The calendar sets the
  trades; nothing else does.

## 4. What the strategy is being compared against (diagnostics, not the verdict)

- **Rest-of-month return (diagnostic):** the mean 4-trading-day
  return of non-TOM windows vs the mean TOM return, over the OOS
  span. This states the anomaly in its own terms (does the return
  concentrate in the window?) without being a gate check.
- **Buy-and-hold SPY (check 3, non-binding, Ruler v2 §3):**
  long-only directional → B&H of the traded universe, same price
  series, over the OOS span. Reported, never a fail on its own.
  (A TOM strategy is invested ~19% of the time; beating B&H is
  not what it is trying to do — capturing a disproportionate
  share of B&H's return while invested ~19% of the time is.)

## 5. Temporal spread — the clustering check this test must pass

Measured on the POOLED trade list:

- C10 max episode share, maximal simultaneously-open sets (Ruler v2
  §2.1). Binding under the revised C10: **diagnostic only**.
  (By construction windows never overlap, so the simultaneous
  episode is a single trade; the diagnostic is reported and
  expected to be small.)
- Largest calendar-month close share (b): |net P&L of trades closing
  in a single calendar month| / |pooled net P&L|, excluding
  window-end forced closes. Binding: **≤ 25%**. (One trade closes
  per month by construction, so (b) is the largest single trade's
  share.)
- Largest calendar-quarter close share (c): same, per quarter,
  excluding window-end forced closes. Binding: **≤ 40%**.
- Months with trades: distinct calendar months containing at least
  one OOS trade close. Binding: **≥ 24 months**. (Expected ≈ 378.)
- Largest asset-class (sector) share: **NOT APPLICABLE** — a
  single-instrument book has no sector attribution. Stated here so
  its absence is a design fact, not an omission. Concentration is
  judged on HHI + (b) + (c) + months breadth.
- Diagnostic (reported, not binding): top-3 months' combined share;
  per-block trade counts and net $.

**What counts as failing it (binding).** A fail on ANY of: (b) > 25%,
(c) > 40%, or months with trades < 24 — fails the test even if every
other check passes. These bars are set here, before any P&L exists,
and are not adjusted after seeing which months carry the result.

## 6. Test protocol — Protocol W + Ruler v2

### 6.1 Window, clock, capital

- **Window:** 1993-01-29 → 2026-11-27, daily bars. Expanding
  walk-forward: **600-bar initial history (OOS starts at bar 600,
  ≈ 1995-06)**, 9 OOS blocks (Protocol W). Blocks are 9 equal
  divisions of the OOS span by entry date (≈ 3.5 years each,
  ≈ 42 trades per block). A trade belongs to the block containing
  its ENTRY date and is counted exactly once in pooled OOS.
  A trade whose entry bar is < 600 is initial history, not OOS.
- **Clock:** trading days (daily bars). Signals and trades at the
  close. No look-ahead: the window for month m is known from the
  calendar alone; entry/exit prices are closes at or after the
  decision date. No fitted parameter exists to leak.
- **Capital:** $10,000, single book, not restarted per block.

### 6.2 Gate — Ruler v2's nine checks

| # | Check | Threshold | Binding? |
|---|-------|-----------|----------|
| 1 | Pooled OOS return | > 0% | Yes |
| 2 | Beats random (seed 42, matched) | Strategy > random | Yes (seed 42 binding; 5-seed median reported) |
| 3 | Benchmark | B&H SPY, same price series, OOS span | **No — non-binding** |
| 4 | Avg gross / trade | > cost (0.05%) | Yes |
| 5 | Trade count | ≥ 30 pooled trades | Yes |
| 6 | Max drawdown | ≤ 15% (on the daily marked-to-market equity curve, §6.2a) | Yes |
| 7 | Concentration | HHI ≤ 0.08 AND largest month-close share ≤ 25% AND largest quarter-close share ≤ 40% (both excluding window-end forced closes; denominator guard §2.2; marginal-exceedance adjudication §2.3) | Yes. Literal C10 (largest episode share) is a reported diagnostic only. |
| 8 | Block consistency | Net return > 0 in ≥ 5/9 OOS blocks (trades attributed by entry date) | Yes |
| 9 | Significance | **t ≥ 2.0 on the mean per-trade NET OOS return** | **Yes — binding and primary** |

**§6.2a Drawdown definition.** Daily equity curve: $10,000 +
cumulative realised trade P&L + mark-to-market of the open position
(marked at each day's close vs its entry). Max DD = largest
peak-to-trough decline of that curve, in %. No other DD definition
is used.

**§6.2b Denominator guard (Ruler v2 §2.2).** When |pooled net P&L| <
5% of capital ($500), the (b)/(c) shares — and literal C10 — are not
adjudicable: reported as diagnostics flagged "not adjudicable
(denominator)", and the concentration check is not read. The verdict
then rests on the other checks.

**§6.2c Marginal-exceedance adjudication (Ruler v2 §2.3).** If (b) or
(c) exceeds its fixed bar, run the §5.4 block-shuffle anchor
(12-month blocks, 200 shuffles, denominator guard applied to the
anchor shares). An exceedance **≤ 5pp over its fixed bar** that sits
**within the guarded anchor distribution (≤ p95)** does NOT fail the
check: reported as "within archetype distribution" and the
concentration finding goes to review. An exceedance **> 5pp over its
fixed bar** fails regardless of the anchor. The anchor is run ONLY
to adjudicate an exceedance, not for every test.

Bootstrap 95% CI on mean per-trade net reported alongside the t-stat
(10,000 resamples, seed 42). Top-5 P&L share is a reported diagnostic
only (Ruler v2 — it is not a check).

**Fragility (Ruler v2 §4):** V1–V6 computed from the saved trade
list. V1 cost stress 0.30% flat; V2 half costs; V3 DD limit 25%;
V4 tighter concentration (HHI ≤ 0.06, month ≤ 20%, quarter ≤ 32%);
V5 6 blocks (≥ 4/6 positive, re-bucketing trades by entry date into
6 equal time spans — the §7.4 approximation, stated here); V6 random
median of seeds {42, 7, 123}. A pass with F > 0 is fragile and earns
second-window validation (Protocol L), not admission. A robust pass
needs base pass AND F = 0.

**Verdict labels (Ruler v2 §6):** powered fail = **NULL** (≥ 150
pooled trades); thin fail = **INCONCLUSIVE** (< 150 pooled trades),
never a flat "rejected". Any verdict resting on < 150 pooled trades
is flagged UNDERPOWERED in the verdict line.

### 6.3 Power expectation — stated before the run

§1: expected ≈ 375–380 pooled OOS trades; ≈ 82% power at a 0.30%
per-trade edge; t ≥ 2.0 reached in expectation at n ≈ 178 for a
true 0.30% edge. The test is powered. No re-run on a shorter window
or a different window definition to manufacture trades.

### 6.4 Falsification criteria — what kills it (numbered, pre-committed)

- **F1 — Pooled OOS net ≤ 0:** the TOM window does not make money
  long-only. NULL if powered (≥ 150 pooled trades).
- **F2 — Trade count < 30 (or < 150 for the INCONCLUSIVE label):**
  the calendar yields almost no tradeable windows. Reported as the
  finding, not worked around. (Not expected: the count is calendar.)
- **F3 — Any §5 binding bar breached:** time-clustering kills it,
  even if return, t-stat, and random all pass.
- **F4 — t < 2.0 on mean per-trade NET:** the sample cannot separate
  the edge from zero. Label per Ruler v2 §6.
- **F5 — Beats-random fails (seed 42):** random 4-day holds through
  the same sizing stack do as well or better.
- **F6 — Placebo void (§6.5):** the real TOM return does not exceed
  the time-shuffle placebo median, or the placebo itself clears the
  bars. The timing claim is VOID, not a pass.

### 6.5 Placebo controls and benchmark diagnostics

- **Time-shuffle placebo (the deciding instrument, per leg of the
  claim).** The claim is that the TIMING (last day + first 3 days)
  is special. For each OOS month, draw a random 4-consecutive-
  trading-day window: entry at the close of a uniformly random
  trading day within that calendar month, hold 4 trading days
  (the window may spill into the next month — it is still a random
  4-day window anchored in month m). Same sizing ($10,000
  notional), same 0.05% cost, same blocks, same gate arithmetic,
  200 shuffles, seed 42. The placebo preserves one trade per
  month, the hold length, and the monthly frequency, and
  randomises ONLY the timing — exactly the leg the claim rests on.
  **Void conditions (any one triggers VOID — the test is discarded
  as an artefact, neither a pass nor a fail, per the #86/#90
  shape):**
  - **V-1:** real pooled return ≤ placebo median pooled return.
  - **V-2:** median placebo pooled return ≥ 50% of the true pooled
    return (applies when true > 0).
  - **V-3:** placebo t ≥ 2.0 in ≥ 5% of the 200 permutations.
  The placebo distribution (median, p95, real's percentile, share
  with t ≥ 2.0) is reported. The void is checked BEFORE any pass
  is claimed: a void overrides a gate pass.
- **Random-selection placebo (gate check 2).** Random 4-day long
  holds on SPY: matched to the real OOS trade count, one entry per
  month is NOT imposed — entry day uniform within the trade's
  block, hold 4 trading days, long-only; seed 42 (binding) +
  5-seed median {42, 1, 2, 3, 7} (reported). Same sizing and costs
  as the real trades. (Distinct from the §6.5 placebo: check 2
  randomises entry across the whole block; the placebo randomises
  within the month, preserving monthly frequency.)
- **No-signal ablation (A1, pre-registered, ARGUS-style).** The
  seed-42 draw of the time-shuffle placebo, singled out and
  reported as A1. If A1 matches the real book's return, the timing
  adds nothing and the sizing/trading stack is doing the work —
  the verdict is a fail on the signal, reported as such, not a
  pass. (In practice the placebo and A1 are the same 200-shuffle
  distribution with the seed-42 draw singled out; stated here so
  the two readings are not double-counted as two independent
  controls.)
- **Benchmark (non-binding, Ruler v2 §3):** B&H SPY, same price
  series, OOS span. Rest-of-month mean 4-day return reported as a
  diagnostic (§4).

### 6.6 The §5.3 compound-failure rule — pre-registered reading

Adopted from #88 §5.2 / positive_control §5.3, in this shape: if the
book fails a concentration dimension AND the drawdown/blocks
dimension together, the two dimensions are read independently — the
concentration dimension under the §5.3 rows ((b)/(c), with (b)/(c)
anchored to the §5.4 block-shuffle placebo), and the drawdown/blocks
dimension as a window statement only. The book carries two separate
readings; a compound failure licenses neither a general "gate
vindicated" nor a general "gate miscalibrated" claim. Because literal
C10 is diagnostic-only under the revised C10, the compound rule here
applies to (b)/(c) + DD/blocks.

### 6.7 The §5.4 block-shuffle anchor — pre-registered construction

Only run to adjudicate a (b)/(c) exceedance (§6.2c). Construction:
take the pooled per-trade list; partition trades by entry date into
contiguous 12-month blocks; shuffle the blocks (reassigning each
trade's entry/exit dates by the block offset, preserving within-block
structure and each trade's net $); recompute (b)/(c) shares;
200 shuffles, seed 42; denominator guard applied (shuffles with
|pooled| < $500 excluded from the anchor distribution). Report
median and p95, with and without window-end exits. **Sensitivity
(reported, not binding):** the same distribution under 24-month
blocks. If the reading flips between 12- and 24-month blocks, the
reading is "sensitive to block length" and goes to review, not to
vindication.

### 6.8 Validation and the paper bar

- **No second-window validation is triggered by a fail or a void.**
  A NULL, INCONCLUSIVE, or VOID verdict ends the test.
- **Protocol L is reserved for a passer.** The pre-registered second
  window is the SAME rule on **QQQ, 1999-03-10 → 2026-11-27**
  (QQQ inception), same gate, same costs, window and blocks defined
  here before any P&L is computed under it. (QQQ, not a SPY split:
  there is no earlier SPY data, and a second index is the honest
  out-of-sample for a calendar claim.) Protocol L is validation,
  not a second chance to tune.
- **The paper bar sits above this ruler unchanged:** pass under at
  least two protocols AND survive second-window (or Protocol L)
  validation. A pass here earns Protocol L validation before any
  paper claim. Nothing in this design admits anything to paper.

## 7. Required outputs — what the run must record

- **Data verification log** (`turn_of_month_test93/
  data_verification_log.md`): bar count, first/last dates,
  missing-bar check, anchors (SPY 2020-01-02 = 324.87; first bar
  1993-01-29), overlap cross-check vs cached
  `factor_breadth/prices/SPY.csv`, exact calendar-determined
  expected OOS trade count, skipped months. Written BEFORE any
  signal is computed.
- **Per-trade list** (`turn_of_month_test93/results/trades.csv`):
  every OOS trade with entry/exit dates, gross $, net $, net %,
  exit reason, block.
- **Gate scores** (`turn_of_month_test93/results/numbers.json` +
  `report.md`): Ruler v2's nine checks; fragility V1–V6 (F count);
  bootstrap 95% CI on mean per-trade net (10,000 resamples,
  seed 42); HHI; literal C10 episode (diagnostic, with date);
  (b)/(c) month/quarter shares with and without window-end exits;
  months with trades; top-5 share (diagnostic); per-block net $
  and trade counts; daily equity curve + max DD; placebo
  distribution (median, p95, real's percentile, share with
  t ≥ 2.0) and the void reading; random baselines (seed 42 +
  5-seed median); A1; rest-of-month diagnostic.
- **ARSENAL.md entry** as Test #93, with the verdict stated
  plainly. No `tests_index.json` / `findings.json` edit (the
  parent adds the index row at landing). No dashboard update —
  the dashboard is abandoned (2026-11-29); the record is
  ARSENAL.md.
- **PROGRESS.md** in `turn_of_month_test93/`: run log.

## 8. Decision log

| Date | Decision | Reason |
|---|---|---|
| 2026-11-30 | Universe = SPY only, full history 1993-01-29 → 2026-11-27 | Canonical index-level anomaly; long window answers the power problem without breadth-induced t inflation |
| 2026-11-30 | Window = last trading day of month m + first 3 trading days of m+1; entry close of 2nd-to-last day of m, exit close of 3rd day of m+1; 4-day hold | Canonical Lakonishok & Smidt window, frozen exactly |
| 2026-11-30 | Long-only, $10,000 notional per trade, cash otherwise; 0.05% round-trip cost | Full deployment per window; gross 100% by construction, inside the 150% cap |
| 2026-11-30 | No breadth leg in this test | ~300 same-window trades would share one market move and inflate the per-trade t; the honest breadth unit is the monthly window, a different design |
| 2026-11-30 | Protocol W: 600-bar initial history, 9 equal OOS blocks by entry date | Same walk-forward structure as #90/#92 |
| 2026-11-30 | Placebo = within-month time-shuffle, 200 shuffles, void triggers V-1/V-2/V-3 | Calendar claim is a timing claim; the placebo randomises only timing, preserving frequency and hold length |
| 2026-11-30 | Protocol L second window pre-registered as QQQ 1999-03-10 → 2026-11-27, same rule | No earlier SPY data exists; a second index is the honest out-of-sample; named now so it cannot be chosen after seeing the result |
| 2026-11-30 | Sector bar not applicable (single instrument) | No sector attribution exists for a one-asset book; concentration judged on HHI + (b) + (c) + months breadth |
| 2026-11-30 | Benchmark B&H SPY (non-binding); rest-of-month diagnostic | Ruler v2 §3 long-only benchmark; the anomaly stated in its own terms |
| 2026-11-30 | Literal C10 diagnostic only; binding concentration = HHI + (b) + (c) per revised C10 | Ruler v2 + ruler_c10_review.md; task brief confirms the revised C10 is in force |
| 2026-11-30 | Record verified: no calendar/seasonality test in the 99-entry index or ARSENAL.md | Guardrail check before building — this is a new lens, not a re-test |
