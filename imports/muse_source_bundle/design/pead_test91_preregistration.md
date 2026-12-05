# Post-earnings announcement drift (PEAD) — redesign with drift separation — pre-registration (test #91)

**Status: DESIGN ONLY — 2026-11-30. No test has run under this document.
No numbers in this file are results; every threshold, rule, and date
below was fixed before any run. Test number #91 is assigned at
dispatch; this document is the frozen brief for it. This is a NEW
pre-registration, not a re-run of #90.**

## 0. Guardrail

**If this comes back positive, what does it rule out that we don't
already know?** It rules out that #90's failure was the drift
confound — i.e. that the surprise ranking has no edge and #90's
+28.50% was only the traded event set drifting up. A positive
result here (powered, placebo-clean) would be the first evidence
in this arsenal that the earnings-day surprise ranking itself
predicts 20-day returns once the event set's mean drift is
removed. If it fails or voids again, PEAD closes as a lens.

## 1. What this test is and is not

- This is the **redesign of test #90**, which was VOID — placebo.
  #90's gate outcome was 7/9 (fails concentration month 37.28% /
  quarter 46.88% + t = 1.54), pooled +28.50%, 417 trades, DD
  11.42%, F = 0. Both §7.5 placebo triggers fired: median placebo
  pooled return +17.40% (61% of true), t ≥ 2.0 in 11.5% of perms.
  Mechanism (read from #90's saved trade list): the traded
  events' 20-day windows drift up on average (+1.44% if long,
  −0.65% if short); longs +$3,572.65, shorts −$722.66; an all-long
  version of the same events would make +$5,791.24. The slot cap
  bound hard (514 "no slot" skips), so the legs were unbalanced
  over time and the book was net-long — that is how the drift
  leaked in.
- **Same base as #90, ONE variable changed: the drift separation.**
  Every other rule — universe, window, surprise, quintiles, hold,
  sizing, slot cap, costs, dedupe, blocks — is #90 verbatim
  (§4 below restates them so this document stands alone).
- It is NOT a retest of the text edge (#85 NULL, #86 VOID).
  It is NOT a trend test, NOT a factor test, and NOT a re-score
  of anything. The lens it opens or closes is **PEAD**, now
  judged on the surprise ranking with the event set's drift
  removed.

## 2. Drift separation — mechanism chosen (frozen)

**(a) Cross-sectional demeaning — CHOSEN. (b) Market-hedging with
SPY — REJECTED.** Hedging with SPY removes only market beta,
while the event set's drift (+1.44% mean over 20 days) may
exceed the market's drift over the same windows, so
event-specific drift would remain and a fail under (b) would
not rule out the confound. Demeaning removes the event-set mean
drift by construction, whatever its source, so it answers the
guardrail question cleanly.

### 2.1 Cohort definition (exact)

- For each calendar month of announcement, the cohort is ALL
  Item 2.02 events in `pead_test90/results/events.csv` announced
  in that month with a computable 20-day post-event return.
- **Announcement month = calendar month of day0** (the first
  trading day on or after the acceptance date, #90 §5.1).
- **"All events" = all deduped-kept events** (2,713 in #90's
  file; the 162 deduped rows carry no day0 and cannot have a
  computable return). Cohort membership does NOT depend on
  traded/skipped status: below-quintile, no-slot, warm-up, and
  post-last-tradable events enter their month's cohort whenever
  their 20-day return is computable. Warm-up 2020 events enter
  2020 cohorts; events accepted after 2026-10-01 enter their
  month's cohort if their exit falls inside the price data.
- **20-day return** = entry open → exit close, #90's return
  convention: entry = open of the next trading day after day0,
  exit = close of the 20th trading day after entry (E … E+19,
  exit at close of E+19), from the same Yahoo OHLC files in
  `arsenal/event_driven/text_edge/prices/`. The cohort return is
  the LONG return (exit close / entry open − 1), irrespective
  of any trade direction.
- **Cohort mean m** = arithmetic mean of the cohort's computable
  20-day long returns. A traded event's own return is included
  in its own cohort mean (it is a member of the cohort).

### 2.2 Demeaned trade P&L (exact)

Let r be a traded event's 20-day LONG return (exit close /
entry open − 1), m its announcement month's cohort mean, and
d ∈ {+1, −1} its direction (long top quintile / short bottom
quintile).

- **Per-trade gross demeaned % = d × (r − m).**
- **Per-trade net demeaned % = d × (r − m) − 0.05%** (costs).
- **Per-trade net demeaned $ = $1,000 × net demeaned %.**
- **Pooled P&L** is the sum of per-trade net demeaned $.
  The gate's per-trade t-stat is on the mean per-trade NET
  demeaned return. Max drawdown is on the demeaned MTM equity
  curve (§2.3).

**Why the direction multiplies the demeaned return (and not the
other way round).** The demeaning is applied to the EVENT return
first, then signed by direction. With equal-weighted legs this
makes the demeaned pooled P&L equal the long/short spread P&L a
balanced book would earn: for N longs and N shorts in a month,
Σ_long (r_i − m) + Σ_short (−(r_j − m)) = Σ_long r_i − Σ_short r_j.
The demeaning enforces the neutrality the #90 slot cap broke,
so the test stays a money test, not a pure statistic. The
alternative — subtracting m from the already-signed trade return
— was REJECTED before the run: it would double-count the drift
on the short leg (a short's signed return already carries −m,
subtracting m again charges the drift twice) and breaks the
spread identity above.

### 2.3 Demeaned MTM equity curve (exact, for max drawdown)

For each open trade on trading day d (entry ≤ d < exit):
demeaned MTM $ = $1,000 × [direction × (close_d / entry_open − 1)
− m_cohort] − $0.50 cost, where close_d is the raw close on day d
(missing bar → last available close ≤ d, as in #90). A closed
trade contributes its final net demeaned $. Equity = $10,000 +
sum over trades. Max drawdown is the peak-to-trough decline of
this demeaned equity curve. (The constant −m per trade is applied
from entry: the demeaned path is the raw path shifted by the
cohort mean, so the curve measures the ranking edge's
mark-to-market, not the drift's.)

### 2.4 Lookahead note (stated before the run)

Entry decisions use only information known at entry (surprise
quintile from the trailing 12 months). Demeaning is a measurement
adjustment applied to realised returns at judging time — exactly
like the placebo shuffle — not a signal input. No trade decision
depends on any cohort mean. The cohort mean for a month is
computed from events in that month, some of which are announced
after a given trade's entry; that is legitimate here for the same
reason the placebo is legitimate: it judges realised returns, it
does not decide trades. A trade's cohort mean is never an input
to whether, or in which direction, the trade is taken.

### 2.5 What is unchanged from #90 (verbatim)

Because the trade-selection construction is unchanged, the
traded event set of this test is EXPECTED to be identical to
#90's 417 trades (same signals, same slot-cap outcomes, same
skips). Only the P&L measurement changes. The run reports the
realised trade count and confirms or corrects this expectation
as a fact, not as a design change.

## 3. Data sources — grounded in what is already on disk

- **Earnings events:** reuse `arsenal/pead_test90/results/events.csv`
  (all 2,875 Item 2.02 events with surprise and thresholds, as
  computed by #90 under its frozen design). No new EDGAR fetch.
  The data verification log (§8) re-verifies the file from disk
  before any signal is computed.
- **Prices:** Yahoo OHLC from `arsenal/event_driven/text_edge/prices/`
  (101 tickers + SPY.csv), raw closes as trade prices, never
  adjclose as a trade price — exactly as #90.
- **Filing corpus behind events.csv:** `event_driven/text_edge/filings_index.json`
  (9,297 8-K filings, 2020-01-01 → 2026-10-31), as verified in
  #90's data verification log. The #90 verification (split-day
  spot-checks AAPL Aug 2020, NVDA Jun 2024; price coverage; SPY
  calendar) is inherited; this test's verification log re-checks
  the events file and price files on disk and adds the cohort
  computability coverage (§8), and does not re-derive surprises.

## 4. Universe, window, signal, sizing (frozen — #90 verbatim)

- **Universe:** S&P 100, same list as #85/#86/#90
  (`event_driven/text_edge/universe.json`). Same survivorship
  caveat as #90 §4: today's S&P 100, survivors only.
- **Filing window:** 2020-01-01 → 2026-10-31. **Warm-up:**
  calendar year 2020 (417 events build the trailing surprise
  distribution only; no trades). **Trading window:**
  2021-01-01 → 2026-10-31. **Last tradable event:** 2026-10-01.
- **Day 0** = first trading day on or after the acceptance date
  (ET calendar date of `acceptanceDateTime`). **Surprise** =
  market-adjusted announcement-day return vs SPY (§5.1 of #90):
  `(close[day0]/close[prev] − 1) − (SPY close[day0]/SPY close[prev] − 1)`.
- **Quintiles:** trailing 12 months of Item 2.02 surprises
  (including the event itself), 20th/80th percentiles; long at
  or above 80th, short at or below 20th; minimum trailing count
  40; no pooled full-window ranking, ever.
- **Entry:** open of the next trading day after day 0. **Exit:**
  close of the 20th trading day after entry (E … E+19). No stop,
  no take-profit, no early exit.
- **Sizing:** $10,000 capital, $1,000 notional per position,
  maximum 10 concurrent positions (the #85 convention, kept
  verbatim — the slot cap stays, and stays binding as in #90).
  If more signals fire on a day than slots allow, rank by
  |surprise| descending and take the top 10; the rest are
  recorded as skipped, not traded.
- **Costs:** 0.05% round-trip on notional ($0.50 per position),
  charged at entry, deducted from net P&L.
- **Dedupe:** same CIK within 30 calendar days, keep earliest.
  **No pyramiding:** one position per ticker at a time.
- **Blocks (by entry date), as #90 §7.1:** B1 2021-01-01 →
  2021-08-25; B2 2021-08-26 → 2022-04-18; B3 2022-04-19 →
  2022-12-11; B4 2022-12-12 → 2023-08-05; B5 2023-08-06 →
  2024-03-28; B6 2024-03-29 → 2024-11-20; B7 2024-11-21 →
  2025-07-15; B8 2025-07-16 → 2026-03-08; B9 2026-03-09 →
  2026-10-31.

## 5. Temporal spread — what is measured (ruler + PEAD-specific)

The Ruler v2 concentration checks apply exactly as written
(HHI ≤ 0.08 AND month/quarter close shares ≤ 25%/40% ex
window-end, denominator guard §2.2, marginal-exceedance
adjudication §2.3; literal C10 diagnostic only), computed on
the DEMEANED net $ series. In addition, this test reports:

1. **Month breadth (binding):** fewer than 12 distinct calendar
   months with trades → FAIL. Same bar as #85 §5.2 / #90 §6.1.
2. **Largest calendar-quarter-of-entry share (diagnostic):**
   share of pooled net demeaned P&L from trades entered in a
   single calendar quarter.
3. **After-close split (diagnostic):** pooled net demeaned P&L
   and trade count split by whether the event was accepted
   before or after 16:00 ET.
4. **C10 episode share, pooled** (diagnostic, ruler §2.1),
   with its per-ticker breakdown — computed on demeaned net $.
5. **Cohort table (diagnostic):** per announcement month, the
   cohort size (events with computable 20-day return) and the
   cohort mean m, so the size of the removed drift is visible.

**What is NOT applied:** the #85 §5.2 earnings-season-week
share bar (> 50% fails) — inapplicable by construction, as in
#90 §6. **Note on the §2.2 denominator guard:** the guard may
bind on demeaned monthly P&L (|pooled net demeaned P&L| < 5% of
capital, $500) and applies as written — if it binds, the (b)/(c)
shares are reported as diagnostics flagged "not adjudicable
(denominator)" and the concentration check is not read. The
demeaned pooled total is expected to be smaller than #90's
+$2,849.90, so this is a live possibility, stated here before
the run.

## 6. Test protocol — Protocol W + Ruler v2

### 6.1 Gate

Primary verdict under **Protocol W + Ruler v2**
(`design/ruler_v2.md`, with the revised C10 in force per
`design/ruler_c10_review.md`): 9 OOS blocks (§4). A trade
belongs to the block containing its **entry** date. All binding
checks from ruler §1 apply, computed on the DEMEANED series:
pooled OOS (demeaned) return > 0%; beats random (seed 42
matched + 5-seed median reported — §6.2); avg gross/trade >
cost (0.05%) — where "gross" is the gross DEMEANED return
d × (r − m), so check 4 asks whether the demeaned edge exceeds
the cost it must pay; ≥ 30 pooled trades; max DD ≤ 15% (on the
demeaned MTM curve); HHI ≤ 0.08 AND month/quarter close shares
≤ 25%/40% ex window-end (denominator guard, marginal-exceedance
adjudication); net > 0 in ≥ 5/9 blocks; **t ≥ 2.0 on the mean
per-trade NET DEMEANED return — binding and primary** (ruler
§1.9); bootstrap 95% CI alongside (10,000 resamples, seed 42);
fragility F = 0 over V1–V6 (V4 = tighter concentration
HHI ≤ 0.06, month ≤ 20%, quarter ≤ 32%). Per-trade net demeaned
$ recorded for every trade. Sharpe reported as a diagnostic,
not binding. Month breadth ≥ 12 (§5.1) is an additional binding
bar.

### 6.2 Random baseline (check 2, frozen)

Matched random: the **same traded events** (same tickers, same
entry/exit dates, same cohort means), but each trade's direction
assigned at random (50/50 long/short) — seed 42 is the binding
comparison; the 5-seed median over seeds {42, 7, 123, 2024, 555}
is reported. Demeaned returns are recomputed per randomised
direction: d_random × (r − m) − cost. This isolates the quintile
ranking's edge from timing AND from drift: the random baseline
keeps the event timing and the sizing stack identical and
randomises only direction, on the same demeaned scale.

### 6.3 Benchmark and power expectation

- **Benchmark for check 3 (non-binding):** cash, 0% (ruler §3 —
  hedged / market-neutral). Equal-weight buy-and-hold of the S&P
  100 universe is reported as a diagnostic line alongside.
  Neither can fail the test on its own.
- **Power expectation, estimated before the run:** the trade set
  is expected to be #90's 417 trades exactly (§2.5). At the
  ruler's maths (§5: n ≈ 350 detects a 0.30% edge at 2% vol with
  80% power), the test is **plausibly powered**. The estimate is
  not a promise: the verdict label follows ruler §6 (NULL if
  powered fail, INCONCLUSIVE if thin), whatever the realised
  count is.

### 6.4 Falsification criteria — what kills it

- **t < 2.0 on mean per-trade net demeaned return with n ≥ 150
  pooled trades → NULL.** The surprise ranking carries no
  tradeable 20-day drift once the event set's mean drift is
  removed, at this power, on this design. **PEAD closes as a
  lens.**
- **Any binding Ruler v2 check fails → FAIL**, labelled NULL or
  INCONCLUSIVE per ruler §6. The verdict line names the failing
  checks.
- **Month breadth < 12 → FAIL on temporal concentration**
  (§5.1), even if the ruler checks pass.
- **Thresholds are never lowered after seeing numbers** — not
  the quintile cutoffs, not the 20-day hold, not the 12-month
  trailing window, not the 25%/40% bars, not the demeaning
  construction.

### 6.5 Placebo control — void condition, not diagnostic

**Surprise-shuffle placebo (binding), applied to the DEMEANED
returns.** Permute the surprise values across events (shuffle
surprises, keep the event dates, tickers, and entry/exit rules
fixed), recompute quintiles and the strategy, 200 permutations,
seed 42. Cohort means are FIXED across permutations (they do not
depend on surprise labels); only directions change. Per
permutation compute the demeaned pooled return and t.
**VOID if** the median placebo demeaned pooled return is ≥ 50%
of the true demeaned pooled return (clause applies only when
the true demeaned return is > 0, as in #90), **or** the placebo
t ≥ 2.0 in ≥ 5% of permutations. A void is neither a pass nor a
fail — the test is discarded as an artefact. **A void here
closes PEAD as a lens**: the redesign was the separation, and if
the separation itself does not separate, there is no further
redesign on this mechanism without a new structure.

### 6.6 Block-shuffle anchor

Run ONLY to adjudicate a marginal concentration exceedance, per
ruler §2.3 (12-month blocks, 200 shuffles, same engine; 24-month
sensitivity; denominator guard applied to the anchor shares).
Reported with its guarded distribution (median, p95) alongside
the verdict when run. Computed on demeaned net $.

### 6.7 Validation and the paper bar

- **Second-window validation (Protocol L) is required before
  any paper claim:** same design, same universe, 2014–2019
  Item 2.02 filings (non-overlapping with 2020–2026). A pass
  on the first window alone is a candidate, not an admission.
- **The paper bar is unchanged:** pass under at least two
  protocols AND survive second-window validation. Nothing here
  earns paper by itself.

## 7. Required outputs — what the run must record

- Per-trade list: ticker, CIK, filing accession number,
  acceptance datetime, day-0 date, surprise, trailing
  20th/80th percentile thresholds at entry, direction, entry
  date/open, exit date/close, cohort month, cohort mean m,
  raw 20-day long return r, gross/net DEMEANED $ and %.
  Per-trade net demeaned $ is mandatory (ruler §1.9).
- Event list: every Item 2.02 event with its surprise,
  trailing thresholds, traded/skipped status and skip reason
  (below quintile, deduped, already held, no slot, missing
  price, trailing count < 40, after last tradable date).
- Cohort table: per announcement month, cohort size and cohort
  mean m (`results/cohorts.csv`).
- Temporal-spread report: C10 episode (pooled, with per-ticker
  breakdown), largest-month/quarter close shares (with and ex
  window-end), month breadth, largest quarter-of-entry share,
  after-close split — all on demeaned net $.
- Placebo results: permutation count, seed, median placebo
  demeaned return and t, share of permutations with t ≥ 2.0.
- Random baseline: seed-42 return and t, 5-seed median.
- Summary `.md` + `.json` following the project's result-file
  conventions, and an ARSENAL.md entry as Test #91.
- Run log: verification steps, any skipped events/trades with
  reasons, any dropped items with reasons.
- Data verification log, written BEFORE any signal is computed:
  events.csv re-verified from disk (2,875 rows), price files
  re-verified, and 20-day-return computability coverage per
  §8 (how many events lack a computable 20-day return and why).

## 8. Data verification — what the log must establish before any signal

Written BEFORE any signal is computed. It verifies on disk:

1. `pead_test90/results/events.csv`: 2,875 event rows (plus
   header); the deduped rows, surprise/threshold columns, and
   traded/skipped statuses reproduce #90's counts (2,713 kept,
   162 deduped, 417 traded).
2. Price files: 102 CSVs in `event_driven/text_edge/prices/`
   present with Date/Open/Close columns; SPY calendar intact
   (2019-12-02 → 2026-11-13).
3. **20-day-return computability coverage:** for every
   deduped-kept event, whether entry open and exit close are
   computable from the Yahoo OHLC files (entry = next trading
   day after day0, exit = E+19); report how many events lack a
   computable 20-day return and why (missing price bar,
   exit beyond price data, missing day0), broken out by cohort
   month where material. Events lacking a computable return are
   excluded from their month's cohort and recorded — they are
   not filled at a neighbouring price.
4. Cohort month coverage: every announcement month in the
   trading window has a non-empty cohort; report the smallest
   cohort sizes.

No surprise, quintile, direction, or trade is computed in the
verification step. The verification establishes only that the
inputs exist and the cohort construction is computable.

## 9. Decision log

- **2026-11-30 (coordinator, before any signal):** #90 declared
  VOID — placebo; the redesign separates ranking from drift.
  Guardrail question fixed (§0): a positive result rules out
  that #90's failure was the drift confound.
- **2026-11-30 (coordinator, before any signal):** drift
  separation mechanism CHOSEN: (a) cross-sectional demeaning.
  (b) market-hedging with SPY REJECTED — removes only market
  beta while the event set's drift may exceed the market's
  drift over the same windows; a fail under (b) would not rule
  out the confound. Demeaning removes the event-set mean drift
  by construction, whatever its source.
- **2026-11-30 (coordinator, before any signal):** cohort
  definition fixed (§2.1): calendar month of day0; all
  deduped-kept events with a computable 20-day return, whatever
  their traded/skipped status; cohort mean = mean long 20-day
  return.
- **2026-11-30 (coordinator, before any signal):** demeaned
  P&L fixed (§2.2): direction × (r − m) − costs. Signed-subtraction
  alternative REJECTED (double-counts drift on shorts, breaks
  the balanced-book spread identity). Demeaned MTM curve fixed
  (§2.3). Lookahead note recorded (§2.4): demeaning is a
  judging-time measurement adjustment, not a signal input.
- **2026-11-30 (coordinator, before any signal):** judging fixed
  (§6): Protocol W + Ruler v2 exactly, revised C10 in force
  (binding month/quarter close shares ≤ 25%/40% ex window-end,
  denominator guard §2.2, marginal-exceedance adjudication
  §2.3; literal C10 diagnostic only); §2.2 guard may bind on
  demeaned P&L and applies as written. Placebo §6.5 applied to
  DEMEANED returns with both void triggers. Paper path (§6.7):
  a pass earns Protocol L second-window validation only; paper
  only after that (≥ 2 protocols + second window).
- **2026-11-30 (coordinator, before any signal):** everything
  else #90 verbatim (§4): S&P 100; window 2020-01-01 →
  2026-10-31, trading 2021-01-01 → 2026-10-31; surprise =
  market-adjusted day-0 return; quintiles from trailing 12
  months (min 40); 20-trading-day hold; $1,000 notional, max 10
  concurrent (slot cap stays); 0.05% costs; $10k capital;
  30-day dedupe; no pyramiding; 9 fixed blocks as #90.
- **2026-11-30 (coordinator, before any signal):** falsification
  fixed (§6.4): powered fail (t < 2.0, n ≥ 150) → NULL and PEAD
  closes as a lens; a void also closes PEAD as a lens (the
  redesign was the separation; no further redesign on this
  mechanism without a new structure).

---

*Design only. No test runs under this document until the run is
dispatched with this file as its brief. Any change to a
threshold, rule, date, window, or the demeaning construction
after the run starts is a new test, not a revision.*
