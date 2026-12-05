# Turn-of-month, drift-neutral redesign — Test #96 pre-registration

**Status: FROZEN 2026-11-30. No signal has been computed under this document.
Nothing here was tuned on numbers, because there are no numbers yet.**

## Guardrail — one sentence

**If this comes back positive, it rules out that #93's +102% / t = 2.43
was market drift rather than TOM timing — it would show the calendar
timing itself carries a tradeable edge once the drift is removed by
construction. If it fails or voids, calendar closes as a lens.** This is
a NEW pre-registration with a different construction, not a re-run of
#93: the long leg is #93 verbatim, the book is a different object (a
monthly long/short pair, not a long-only hold).

## 0. Context — what this test is and is not

**What it is.** One test: the turn-of-month anomaly traded as a
drift-neutral monthly pair on SPY — long the TOM window, short the
rest of the month at a duration-matched notional — judged under
Protocol W + Ruler v2 (9 binding checks, §5 temporal bars, §5.4
block-shuffle anchor, §5.3 compound rule, fragility F), PLUS a
time-shuffle placebo (§6.5) with pre-registered void triggers. The
calendar claim is a timing claim, so the placebo is again the deciding
instrument.

**What it is not.**

- Not a re-run of #93. #93 was long-only and was VOIDED by its own
  placebo on V-3 only (random 4-day holds clear t ≥ 2.0 in 13.0% of
  permutations because SPY drifts up +1,245.63% over 31 years). The
  construction here is different in exactly one respect: the book
  carries zero net drift exposure by construction (§3). The long leg,
  window, universe, capital, costs, blocks, gate, placebo triggers,
  and Protocol L second window are #93 verbatim unless this document
  states a change and justifies it pre-signal.
- Not a January-effect test, not a day-of-week test, not a
  month-end-rebalancing test. Exactly one pair definition (§3),
  frozen below.
- Not an ARGUS variant. No HMM governor, no Sharpe meta-allocator,
  no Kelly sizing, no vol targeting, no drawdown stand-down. Fixed
  calendar-determined pairs, one per month.

## 1. The power problem — stated honestly pre-signal

Twelve pairs a year is thin, and removing the drift costs power: the
short leg adds variance while the edge it isolates is a per-day rate
difference, not a level return.

- **Window: SPY daily bars 1993-01-29 → 2026-11-27** (the full clean
  SPY history; SPY inception 1993-01-29). ≈ 8,530 trading days.
  Reuses #93's verified `turn_of_month_test93/data/SPY.csv` in place
  (one source of truth, no copy); re-verified in the data
  verification log before any signal (§2).
- **Initial history: first 600 bars** (≈ 2.4 years, Protocol W).
  OOS starts at bar 600 (≈ 1995-06). OOS span ≈ 31.5 years.
- **Expected pooled OOS pairs: ≈ 377** (one per month over the OOS
  span; the exact count is calendar-determined and is stated in the
  data verification log BEFORE any signal is computed). The pair for
  month m is attributed by its LONG leg's entry date, exactly as #93
  attributed its trades, so the block structure is #93's.
- **Power arithmetic (Ruler v2 §5), from #93's PUBLISHED numbers
  only — no new computation:** per-pair volatility σ ≈ 2.2%. The
  long leg is a 4-trading-day hold, σ ≈ 2.0% (#93 §1: daily SPY
  σ ≈ 1%). The short leg covers N_m = 11–19 trading days,
  σ ≈ √N_m × 1% ≈ 3.3–4.4%, scaled by the hedge ratio 4/N_m ≈
  0.21–0.36, so its scaled σ ≈ 4/√N_m × 1% ≈ 1.0%. The legs are
  sequential and non-overlapping (§3), so to first order
  σ_pair ≈ √(2.0² + 1.0²) ≈ 2.2%.
- **Edge implied by #93's published daily means:** #93's
  rest-of-month diagnostic (report §"Rest-of-month") gives mean daily
  return on TOM days +0.081% vs +0.031% on other days — a per-day
  excess of 0.050pp. The pair's gross edge is 4 days × that excess
  ≈ **+0.20% per month**. Costs are ≈ 0.062% per pair (long leg
  $5.00 + short leg 0.05% of $2,368.52 (verified mean) ≈ $1.18; exact mean cost per
  pair is calendar-determined and stated in the verification log),
  so the net edge implied by #93's own numbers is ≈ **+0.14% per
  month**.
- **What the test can and cannot detect:** detecting a per-pair net
  edge δ at 80% power, two-sided α = 0.05, needs
  n ≈ ((1.96 + 0.84) · σ / δ)². At σ ≈ 2.2% and n = 377, the test
  is powered (80%) for δ ≈ **0.32% per month**. The t ≥ 2.0 bar is
  reached in expectation at n ≈ 178 for a true 0.30% edge, and at
  n ≈ 1,024 for the 0.14% edge #93's daily means imply — expected t
  at n = 377 for that edge is ≈ **1.2, below the bar**. This is
  stated here, before any P&L exists, so the verdict is read
  correctly: **a pass requires the true timing edge to be
  materially larger than #93's raw daily means imply (or a
  favourable realised sample); a t-fail with a positive point
  estimate rules out an edge ≥ ≈0.32%/month, not an edge of
  0.14%/month.** The verdict label still follows Ruler v2 §6
  (NULL at n ≥ 150 pooled pairs; INCONCLUSIVE below 150), but this
  power caveat is part of the verdict's reading and is carried into
  the report. The test is NOT re-run on a shorter window, a
  different window definition, or a different hedge ratio to
  manufacture power.
- **Why not breadth instead:** same reason as #93 §1 — ~300
  same-window trades would share one market move and inflate the
  per-trade t. The honest unit is the monthly pair, not the leg.

## 2. Universe and data

- **Universe: SPY only.** Same as #93. One instrument, one clean
  claim.
- **Prices:** #93's verified series, read in place from
  `turn_of_month_test93/data/SPY.csv` (8,516 bars, 1993-01-29 →
  2026-11-27). Raw `Close` only, never adjusted close (round-11
  rule). Yahoo `close` is split-adjusted and NOT dividend-adjusted
  — a price-return series, exactly the convention of every prior
  Yahoo-based test in this arsenal. Dividends are excluded by
  construction, stated not hidden: the test is on price return, and
  both legs trade the same price series, so the pair is
  like-for-like by construction.
- **Calendar:** SPY's own trading days. A "trading day" is a bar
  in the fetched series. No external calendar is used.
- **Data verification log** (`turn_of_month_neutral_test96/
  data_verification_log.md`), written BEFORE any signal is computed:
  bar count, first/last dates, missing-bar check, anchors (SPY
  2020-01-02 close = 324.87, per #92/#93; first bar 1993-01-29),
  md5 of the reused file, overlap cross-check against the cached
  `factor_breadth/prices/SPY.csv` series on the shared window, and
  the exact calendar-determined expected OOS pair count, the
  short-leg feasibility per month (N_m distribution, any month with
  N_m ≤ 0), the mean hedge ratio, and the mean cost per pair.
  **If the series is corrupt or the file differs from #93's verified
  copy, the run is BLOCKED** — no substitute series, no shorter
  window substituted silently. A blocked fetch is recorded as a
  deviation, not worked around.
- **Capital:** $10,000, single book, not restarted per block.
  Fractional positions, never rounded to whole shares.

## 3. The drift-neutral construction — the ONE thing that changes vs #93

The pair for calendar month m has two legs, both on SPY, both
calendar-determined, sequential (never open at the same time):

- **Long leg (verbatim #93 §3):** entry at the close of the
  **second-to-last trading day of month m**; exit at the close of
  the **3rd trading day of month m+1**. Hold 4 trading days. Notional
  **$10,000**.
- **Short leg (new):** entry at the close of the **3rd trading day
  of month m**; exit at the close of the **2nd-to-last trading day
  of month m**. This is exactly the non-TOM stretch of month m: the
  first 3 trading days of m belong to month m−1's TOM window and the
  last trading day of m belongs to month m's TOM window, so days
  4 … N−1 of month m are the days no TOM window covers. Number of
  trading days in the short leg: **N_m = (# trading days in month
  m) − 4**. Notional: **$10,000 × 4/N_m**.
- **Why the notional is 4/N_m and not equal notional — the design's
  central decision, settled here pre-signal.** Drift-neutrality is
  about drift DAYS, not dollars. Under a uniform daily drift μ, the
  long leg's expected return is 4μ and the short leg's expected
  return is −(4/N_m) × N_m × μ = −4μ. The pair's expected return
  under uniform drift is **exactly zero for any μ, including a μ
  that varies month to month** (as long as it is uniform within the
  month). The pair's expected return is therefore exactly
  4 × (μ_TOM − μ_nonTOM): the per-day TOM rate minus the per-day
  non-TOM rate, scaled to 4 days. That IS the claim — timing
  relative to the month itself — in tradeable form.
- **Rejected alternative, with the arithmetic (not a silent
  choice):** equal notional, $10,000 short over the full non-TOM
  stretch. That construction is net short ≈ 13 drift-days per month
  (4 long days vs ~17 short days): it replaces #93's long-drift
  confound with a short-drift confound. Under #93's own published
  daily means (TOM +0.081%/day, other +0.031%/day) an equal-notional
  pair would return ≈ 4×0.081% − 17×0.031% ≈ **−0.20% per month
  gross** — negative even if TOM timing were exactly as hot as #93
  measured — and ≈ −0.53% per month under uniform drift. Check 1
  (pooled return > 0) would be unpassable by construction even if
  the timing claim were true, so the test could not answer its
  guardrail question positively. Equal notional is therefore
  rejected as NOT drift-neutral, despite the task brief's example
  wording; the brief's governing requirement is drift-neutrality
  BY CONSTRUCTION, and duration-matching is the unique
  construction that delivers it for a full-month short leg. The
  strategy is NOT dollar-neutral (long $10,000 vs short ≈
  $2,105–$3,636, mean $2,368.52); it is drift-neutral (equal drift-days). Stated
  explicitly so the two are not confused.
- **Sequencing:** the short leg for month m enters at the close the
  previous month's long leg exits (close of the 3rd trading day of
  month m) and exits at the close the current month's long leg
  enters (close of the 2nd-to-last trading day of month m). The
  book is always invested, alternating short (non-TOM stretch) and
  long (TOM window); at any instant at most one leg is open.
  **Gross exposure:** instantaneous gross is max($10,000 long,
  ≈$2,369 short) = $10,000 = 100%; counting both legs' notionals
  together it is $10,000 × (1 + 4/N_m) ≈ $12,100–$13,600 =
  121–136% (mean 123.7%). Either way inside the 150% gross cap, enforced by
  construction and verified in the run log.
- **Costs:** 0.05% round-trip on each leg's notional, charged in
  full at that leg's entry (Protocol W realistic equities cost).
  Long leg $5.00 per pair; short leg 0.05% × $10,000 × 4/N_m ≈
  $1.05–$1.33 per pair. Mean cost per pair is calendar-determined
  and stated in the verification log.
- **P&L:** the pair is the trade. Per-pair gross $ = long gross $ +
  short gross $, where long gross $ = $10,000 ×
  (close_long_exit / close_long_entry − 1) and short gross $ =
  −$10,000 × (4/N_m) × (close_short_exit / close_short_entry − 1).
  Per-pair net $ = gross $ − (long cost $ + short cost $).
  Per-pair net % = net $ / $10,000. Every pair records both legs'
  entry/exit dates and closes, N_m, hedge ratio, gross $ and net $
  per leg, and the pair net $ and net %.
- **Skipped months:** a month m is skipped (counted, reported,
  never forced) if the TOM window is skipped under #93's rule
  (second-to-last trading day of m or 3rd trading day of m+1 does
  not exist in the series) OR the short leg is undefined (month m
  has fewer than 5 trading days, i.e. N_m ≤ 0 — no 3rd trading day,
  or the 2nd-to-last trading day is not after the 3rd). The short
  leg is traded ONLY as part of a complete pair: if the TOM window
  for month m is skipped, month m's short leg is not traded alone.
  Expected skips: 2 (one at each end, the same two edge months as
  #93: 1993-01 and 2026-11). A skip for any other reason is a
  deviation, recorded before the verdict.
- **No performance-based sizing anywhere.** No Kelly, no trailing
  scaling, no vol targeting, no stand-down. The calendar sets the
  pairs; the hedge ratio is calendar (N_m), not performance.
  Nothing else does.

## 4. What the strategy is being compared against (diagnostics, not the verdict)

- **Leg decomposition (diagnostic):** mean gross $ per leg (long
  vs short, the short already scaled by 4/N_m), so the reader can
  see where the pair return comes from. This states the anomaly in
  its own terms (does the TOM window's per-day rate exceed the
  rest-of-month's?) without being a gate check.
- **TOM vs other daily means (diagnostic, #93 §4 verbatim):** mean
  daily return on TOM days vs other days over the OOS span.
- **Buy-and-hold SPY (diagnostic only, not check 3):** long-only
  B&H of SPY, same price series, over the OOS span, reported for
  context. It is NOT the benchmark: this book's net drift exposure
  is zero by construction, so B&H is not what it is trying to beat.

## 5. Temporal spread — the clustering check this test must pass

Measured on the POOLED pair list (the pair is the trade):

- C10 max episode share, maximal simultaneously-open sets (Ruler v2
  §2.1). Binding under the revised C10: **diagnostic only**.
  (By construction pairs never overlap and the two legs of a pair
  never overlap, so the simultaneous episode is a single pair; the
  diagnostic is reported and expected to be small.)
- Largest calendar-month close share (b): |net P&L of pairs closing
  in a single calendar month| / |pooled net P&L|, excluding
  window-end forced closes. Binding: **≤ 25%**. (A pair closes on
  its long leg's exit date, in month m+1; one pair closes per month
  by construction, so (b) is the largest single pair's share.)
- Largest calendar-quarter close share (c): same, per quarter,
  excluding window-end forced closes. Binding: **≤ 40%**.
- Months with trades: distinct calendar months containing at least
  one OOS pair close. Binding: **≥ 24 months**. (Expected ≈ 377.)
- Largest asset-class (sector) share: **NOT APPLICABLE** — a
  single-instrument book has no sector attribution. Stated here so
  its absence is a design fact, not an omission. Concentration is
  judged on HHI + (b) + (c) + months breadth.
- Diagnostic (reported, not binding): top-5 pairs' combined share;
  per-block pair counts and net $.

**What counts as failing it (binding).** A fail on ANY of: (b) > 25%,
(c) > 40%, or months with trades < 24 — fails the test even if every
other check passes. These bars are set here, before any P&L exists,
and are not adjusted after seeing which months carry the result.

## 6. Test protocol — Protocol W + Ruler v2

### 6.1 Window, clock, capital

- **Window:** 1993-01-29 → 2026-11-27, daily bars. Expanding
  walk-forward: **600-bar initial history (OOS starts at bar 600,
  ≈ 1995-06)**, 9 OOS blocks (Protocol W). Blocks are 9 equal
  divisions of the OOS span by long-leg entry date (≈ 3.5 years
  each, ≈ 42 pairs per block) — identical to #93's blocks. A pair
  belongs to the block containing its LONG leg's entry date and is
  counted exactly once in pooled OOS. A pair whose long-leg entry
  bar is < 600 is initial history, not OOS. (Note: the first OOS
  pair's short leg enters before bar 600 — that is the pair's own
  leg, entered on the calendar; the pair is OOS by its long-leg
  entry date, and no parameter is fitted on any of it.)
- **Clock:** trading days (daily bars). Signals and trades at the
  close. No look-ahead: the pair for month m is known from the
  calendar alone; entry/exit prices are closes at or after the
  decision date. No fitted parameter exists to leak.
- **Capital:** $10,000, single book, not restarted per block.

### 6.2 Gate — Ruler v2's nine checks, applied to the pair series

| # | Check | Threshold | Binding? |
|---|-------|-----------|----------|
| 1 | Pooled OOS return | > 0% | Yes |
| 2 | Beats random (seed 42, matched pair-stack) | Strategy > random | Yes (seed 42 binding; 5-seed median reported) |
| 3 | Benchmark | Cash, 0% (Ruler v2 §3: hedged / market-neutral → cash) | **No — non-binding** |
| 4 | Avg gross / pair | > mean cost per pair (0.0618% of capital, verified) | Yes |
| 5 | Trade count | ≥ 30 pooled pairs | Yes |
| 6 | Max drawdown | ≤ 15% (on the daily marked-to-market equity curve, §6.2a) | Yes |
| 7 | Concentration | HHI ≤ 0.08 AND largest month-close share ≤ 25% AND largest quarter-close share ≤ 40% (both excluding window-end forced closes; denominator guard §2.2; marginal-exceedance adjudication §2.3) | Yes. Literal C10 (largest episode share) is a reported diagnostic only. |
| 8 | Block consistency | Net return > 0 in ≥ 5/9 OOS blocks (pairs attributed by long-leg entry date) | Yes |
| 9 | Significance | **t ≥ 2.0 on the mean per-pair NET OOS return** | **Yes — binding and primary** |

**§6.2a Drawdown definition.** Daily equity curve: initialised at
$10,000 at the first OOS pair's short-leg entry; only OOS pairs;
equity = $10,000 + cumulative realised pair P&L + mark-to-market
of the open leg (marked at each day's close vs its entry; long leg
marked +1×, short leg marked −(4/N_m)×, on its own notional).
Costs charged in full at each leg's entry. Max DD = largest
peak-to-trough decline of that curve, in %. No other DD definition
is used. (Starting the curve at the first OOS pair's short-leg
entry, rather than at bar 600, avoids a boundary artifact: that
short leg is open at bar 600 and its pre-600 MTM is the pair's own
P&L.)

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

Bootstrap 95% CI on mean per-pair net reported alongside the t-stat
(10,000 resamples, seed 42). Top-5 pair share is a reported
diagnostic only (Ruler v2 — it is not a check).

**Fragility (Ruler v2 §4):** V1–V6 computed from the saved pair
list. V1 cost stress 0.30% flat (both legs); V2 half costs (both
legs); V3 DD limit 25%; V4 tighter concentration (HHI ≤ 0.06,
month ≤ 20%, quarter ≤ 32%); V5 6 blocks (≥ 4/6 positive,
re-bucketing pairs by long-leg entry date into 6 equal time spans —
the §7.4 approximation, stated here); V6 random median of seeds
{42, 7, 123}. A pass with F > 0 is fragile and earns second-window
validation (Protocol L), not admission. A robust pass needs base
pass AND F = 0.

**Verdict labels (Ruler v2 §6):** powered fail = **NULL** (≥ 150
pooled pairs); thin fail = **INCONCLUSIVE** (< 150 pooled pairs),
never a flat "rejected". Any verdict resting on < 150 pooled pairs
is flagged UNDERPOWERED in the verdict line. The §1 power caveat
(80% power only for δ ≥ ≈0.32%/month) is carried into the report
alongside the label.

### 6.3 Power expectation — stated before the run

§1: expected ≈ 377 pooled OOS pairs; σ_pair ≈ 2.2%; powered (80%)
for a net pair edge δ ≈ 0.32%/month; the edge implied by #93's
published daily means (≈ +0.14%/month net) would give expected
t ≈ 1.2 at n = 377 — below the bar. No re-run on a shorter window
or a different construction to manufacture power.

### 6.4 Falsification criteria — what kills it (numbered, pre-committed)

- **F1 — Pooled OOS net ≤ 0:** the drift-neutral pair does not make
  money. NULL if powered (≥ 150 pooled pairs).
- **F2 — Pair count < 30 (or < 150 for the INCONCLUSIVE label):**
  the calendar yields almost no tradeable pairs. Reported as the
  finding, not worked around. (Not expected: the count is calendar.)
- **F3 — Any §5 binding bar breached:** time-clustering kills it,
  even if return, t-stat, and random all pass.
- **F4 — t < 2.0 on mean per-pair NET:** the sample cannot separate
  the edge from zero. Label per Ruler v2 §6, read with the §1 power
  caveat.
- **F5 — Beats-random fails (seed 42):** random timing through the
  same pair stack does as well or better.
- **F6 — Placebo void (§6.5):** the real pair return does not exceed
  the time-shuffle placebo median, or the placebo itself clears the
  bars. The timing claim is VOID, not a pass.

### 6.5 Placebo controls and benchmark diagnostics

- **Time-shuffle placebo (the deciding instrument, per leg of the
  claim).** The claim is that the TIMING of the long leg (last day
  + first 3 days) is special. For each OOS month, draw a random
  4-consecutive-trading-day window as the long leg: entry at the
  close of a uniformly random trading day within that calendar
  month, hold 4 trading days (the window may spill into the next
  month — it is still a random 4-day window anchored in month m;
  valid entries only, entry + 4 within the series, as in #93).
  Pair it with month m's ACTUAL short leg — same days, same
  notional $10,000 × 4/N_m, same costs. Same blocks, same gate
  arithmetic, 200 shuffles, seed 42. The placebo preserves one
  pair per month, the hold lengths, the short leg, and the monthly
  frequency, and randomises ONLY the long leg's timing — exactly
  the leg the claim rests on. (Note: the random long window may
  overlap the short leg's days; the placebo pair is then partially
  offset on the overlap. The t-stat is self-normalising, so this
  does not bias the V-3 share; and under the null the placebo pair
  is drift-neutral in expectation — random 4-day expected return
  4μ against the short leg's −4μ — which is the point: unlike #93,
  the placebo distribution here is centred near zero, not on the
  market's drift.) **Void conditions (any one triggers VOID — the
  test is discarded as an artefact, neither a pass nor a fail, per
  the #86/#90 shape):**
  - **V-1:** real pooled return ≤ placebo median pooled return.
  - **V-2:** median placebo pooled return ≥ 50% of the true pooled
    return (applies when true > 0).
  - **V-3:** placebo t ≥ 2.0 in ≥ 5% of the 200 permutations.
  The placebo distribution (median, p95, real's percentile, share
  with t ≥ 2.0) is reported. The void is checked BEFORE any pass
  is claimed: a void overrides a gate pass.
- **Random-selection placebo (gate check 2).** Random timing
  through the same pair stack: for each OOS month, a random
  4-day long window with entry uniform within the month's BLOCK
  bar span (not within the month — that is the §6.5 placebo),
  hold 4 trading days, paired with that month's actual short leg;
  matched count per block; seed 42 (binding) + 5-seed median
  {42, 1, 2, 3, 7} (reported). Same sizing and costs as the real
  pairs. (Distinct from the §6.5 placebo: check 2 randomises entry
  across the whole block; the placebo randomises within the month,
  preserving monthly frequency.)
- **No-signal ablation (A1, pre-registered, ARGUS-style).** The
  seed-42 draw of the time-shuffle placebo, singled out and
  reported as A1. If A1 matches the real book's return, the timing
  adds nothing and the pair stack is doing the work — the verdict
  is a fail on the signal, reported as such, not a pass. (In
  practice the placebo and A1 are the same 200-shuffle
  distribution with the seed-42 draw singled out; stated here so
  the two readings are not double-counted as two independent
  controls.)
- **Benchmark (non-binding, Ruler v2 §3):** cash, 0%. The book's
  net drift exposure is zero by construction, so cash is the
  §3 benchmark for a hedged / market-neutral book. B&H SPY is
  reported as a diagnostic only (§4).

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
take the pooled per-pair list; partition pairs by long-leg entry
date into contiguous 12-month blocks; shuffle the blocks
(reassigning each pair's entry/exit dates by the block offset,
preserving within-block structure and each pair's net $); recompute
(b)/(c) shares; 200 shuffles, seed 42; denominator guard applied
(shuffles with |pooled| < $500 excluded from the anchor
distribution). Report median and p95, with and without window-end
exits. **Sensitivity (reported, not binding):** the same
distribution under 24-month blocks. If the reading flips between
12- and 24-month blocks, the reading is "sensitive to block length"
and goes to review, not to vindication.

### 6.8 Validation and the paper bar

- **No second-window validation is triggered by a fail or a void.**
  A NULL, INCONCLUSIVE, or VOID verdict ends the test.
- **Protocol L is reserved for a passer.** The pre-registered second
  window is the SAME pair rule on **QQQ, 1999-03-10 → 2026-11-27**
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

- **Data verification log** (`turn_of_month_neutral_test96/
  data_verification_log.md`): bar count, first/last dates,
  missing-bar check, anchors (SPY 2020-01-02 = 324.87; first bar
  1993-01-29), md5 of the reused file, overlap cross-check vs cached
  `factor_breadth/prices/SPY.csv`, exact calendar-determined
  expected OOS pair count, short-leg feasibility (N_m
  distribution), mean hedge ratio, mean cost per pair, skipped
  months. Written BEFORE any signal is computed.
- **Per-pair list** (`turn_of_month_neutral_test96/results/
  pairs.csv`): every OOS pair with both legs' entry/exit dates and
  closes, N_m, hedge ratio, gross $ and net $ per leg, pair net $
  and net %, block. Leg-level detail in the same file (one row per
  pair, both legs' fields).
- **Gate scores** (`turn_of_month_neutral_test96/results/
  numbers.json` + `report.md`): Ruler v2's nine checks; fragility
  V1–V6 (F count); bootstrap 95% CI on mean per-pair net (10,000
  resamples, seed 42); HHI; literal C10 episode (diagnostic, with
  date); (b)/(c) month/quarter shares with and without window-end
  exits; months with trades; top-5 share (diagnostic); per-block
  net $ and pair counts; daily equity curve + max DD; placebo
  distribution (median, p95, real's percentile, share with
  t ≥ 2.0) and the void reading; random baselines (seed 42 +
  5-seed median); A1; leg decomposition and TOM-vs-other daily
  means diagnostics.
- **ARSENAL.md entry** as Test #96, with the verdict stated
  plainly. No `tests_index.json` / `findings.json` edit (the
  parent adds the index row at landing). No dashboard update —
  the dashboard is abandoned (2026-11-29); the record is
  ARSENAL.md.
- **PROGRESS.md** in `turn_of_month_neutral_test96/`: run log.

## 8. Decision log

| Date | Decision | Reason |
|---|---|---|
| 2026-11-30 | Construction = monthly pair: long TOM window (#93 verbatim, $10k) + short the non-TOM stretch of the same month at $10,000 × 4/N_m | The ONE change vs #93; drift-neutrality by construction (zero net drift-days) |
| 2026-11-30 | Equal-notional short REJECTED | Net short ≈13 drift-days/month — replaces the long-drift confound with a short-drift one; expected pair −0.20%/month even under #93's own daily means, so check 1 would be unpassable by construction |
| 2026-11-30 | Short leg = close of 3rd trading day of month m → close of 2nd-to-last trading day of month m; N_m = trading days in month m − 4 | Exactly the days no TOM window covers; calendar-determined, no placement parameter |
| 2026-11-30 | The pair is the trade (n ≈ 377 OOS pairs); t on mean per-pair net | Legs of a pair are not independent observations; the honest unit is the monthly pair |
| 2026-11-30 | Power arithmetic stated honestly: σ_pair ≈ 2.2%, 80% power at δ ≈ 0.32%/month; #93-implied edge ≈ +0.14% net gives expected t ≈ 1.2 | Drift-neutrality costs power; a t-fail with a positive point estimate rules out ≥0.32%/month, not 0.14%/month — recorded pre-signal so the verdict is read correctly |
| 2026-11-30 | Universe = SPY only, full history 1993-01-29 → 2026-11-27, reusing #93's verified SPY.csv in place (md5 recorded) | Same as #93; one source of truth, no copy |
| 2026-11-30 | Protocol W: 600-bar initial history, 9 equal OOS blocks by long-leg entry date (= #93's blocks) | Same walk-forward structure as #93 |
| 2026-11-30 | Benchmark = cash 0% (non-binding); B&H SPY diagnostic only | Ruler v2 §3: hedged / market-neutral → cash; net drift exposure is zero by construction |
| 2026-11-30 | Placebo = within-month time-shuffle of the long leg only, paired with the actual short leg; 200 shuffles, void triggers V-1/V-2/V-3 as #93 | Calendar claim is a timing claim; the placebo randomises only the long leg's timing and is drift-neutral in expectation under the null (unlike #93's, centred on drift) |
| 2026-11-30 | Check-2 random = block-wide random long windows through the same pair stack | Mirrors #93's check-2 vs placebo distinction (block-wide vs within-month) |
| 2026-11-30 | Protocol L second window pre-registered as QQQ 1999-03-10 → 2026-11-27, same pair rule | No earlier SPY data exists; a second index is the honest out-of-sample; named now so it cannot be chosen after seeing the result |
| 2026-11-30 | Sector bar not applicable (single instrument) | No sector attribution exists for a one-asset book; concentration judged on HHI + (b) + (c) + months breadth |
| 2026-11-30 | Equity curve initialised at the first OOS pair's short-leg entry; DD on that curve | Avoids a bar-600 boundary artifact (that short leg is open at bar 600); the curve is the OOS pairs' own P&L |
| 2026-11-30 | Literal C10 diagnostic only; binding concentration = HHI + (b) + (c) per revised C10 | Ruler v2 + ruler_c10_review.md; revised C10 is in force |
| 2026-11-30 | Verified calendar ranges replace design estimates (N_m 11–19 not 15–19; hedge ratio 0.2105–0.3636, mean 0.2369; short notional $2,105–$3,636, mean $2,368.52; mean cost $6.18/pair = 0.0618%; gross both legs 121–136%, mean 123.7%) | Data verification log, calendar arithmetic only, pre-signal; construction unchanged |
| 2026-11-30 | Record verified: #93 VOID on V-3 only (placebo t ≥ 2.0 in 13.0% of perms); this redesign is a new pre-registration, not a re-run | Guardrail check before building — the drift confound is removed by construction, not by re-running #93 |
