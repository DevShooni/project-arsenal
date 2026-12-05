# Mechanical chart patterns — pre-registration (test #106)

**Status: DESIGN ONLY — FROZEN 2026-12-01. No test has run under this document.
No numbers in this file are results; every threshold, rule, and date below
was fixed before any run. No signal has been computed under this document —
no pattern has been traded, no return has been measured. The only data touch
before the freeze is the definition-only pattern COUNT in §9 (counting
completions on a 26-name sample, recorded there), which is not a signal:
no return, P&L, or trade outcome was computed, and the count was never used
to adjust a definition. The detector code the run worker uses is
`chart_patterns_test106/scripts/detect_patterns.py`; its synthetic unit
tests (14/14 pass) are recorded in the data verification log.**

## §0 Guardrail

"If this comes back positive, it rules out that mechanical chart patterns carry no edge — the one technical-analysis family never tested in 105 tests, defined without discretion and judged under the same ruler as everything else."

## §1 What this test is and is not

- This is the **first chart-pattern test** in the arsenal, and a genuinely
  new lens: mechanically defined reversal patterns (head & shoulders,
  inverse head & shoulders, double top, double bottom) traded on neckline /
  valley breaks at breadth. Track B's last untested technical-analysis
  family, per `strategy_improvement_plan.md` §3.
- It is **NOT a rescue of any closed lens.** Momentum (EMA crossovers) and
  mean reversion (z-scores) ARE the RSI/MACD/Bollinger family and are
  closed; chart patterns use no indicator, no moving average, no
  oscillator, no z-score — only the geometry of pivot highs and lows
  (§3). It is not a variation on momentum or mean reversion: the unit is
  the mechanical pattern, judged under the same ruler as everything else.
- It is NOT a test of discretionary chart reading. Every pattern is defined
  by pivot arithmetic with stated tolerance bands (§3); there is no chart
  looking, no eyeballing, no judgement call at detection time. If a shape
  cannot be written as pivot arithmetic, it is not in this test (§3.5).
- **Scope: chart patterns ONLY.** No indicators (RSI/MACD/Bollinger) —
  those are the closed crossover/z-score families under different names.
  No volume condition is imposed (textbook volume patterns are described
  but not operationalised here; see §3.5). No target, no stop, no
  measured-move exit (§5).

## §2 Literature prior — WEAK, stated honestly

- Lo, Mamaysky & Wang (2000), "Foundations of Technical Analysis",
  *Journal of Finance* 55(4): 1705–1770. Kernel-regression detection of 10
  classical patterns on US equities 1962–1996. Return distributions
  conditional on patterns differed significantly from unconditional ones
  for 5 of 10 patterns on NYSE/AMEX and all 10 on Nasdaq at the 5% level
  — patterns carry *statistical* information. But the authors state
  explicitly that patterns optimal for detecting statistical anomalies
  need not be optimal for indicating trading profits, and the paper does
  not establish an after-cost trading edge.
- Osler (1998), "Identifying Noise Traders: The Head-and-Shoulders Pattern
  in U.S. Equities": head-and-shoulders patterns occur roughly once a year
  per stock, but trading them is on average unprofitable — mean profit
  −0.24% per round-trip over ~10-day holds, excluding transaction costs.
- Bulkowski, *Encyclopedia of Chart Patterns* (2nd ed., 2005): large-sample
  tallies of pattern outcomes; failure rates are material (e.g. ~19% of
  head-and-shoulders tops fail to fall even 5% after the breakout in his
  bull-market sample).
- **The prior for this test is WEAK.** The best available evidence says
  patterns are statistically detectable shapes with weak-to-no economic
  significance after costs. This test is the arsenal's first direct check
  of that claim under its own ruler — which is why it runs, and why a
  positive would be informative (§0) rather than expected.

## §3 Pattern definitions — mechanical, from textbook descriptions

### §3.1 Common machinery (all patterns)

- **Bars:** daily Yahoo OHLC, 2010-01-01 → 2026-10-31.
- **Pivot high at bar i:** `high[i]` is the strict maximum of highs over
  bars [i−5, i+5]. **Pivot low at bar i:** `low[i]` is the strict minimum
  of lows over [i−5, i+5]. (±5 bars is the conventional swing window.)
- **Alternation:** the pivot sequence is collapsed to alternating H/L: if
  two same-type pivots are adjacent in the sequence, only the more extreme
  (higher high / lower low) is kept. Same-type pivots are automatically
  ≥6 bars apart (a lower high inside another high's ±5 window cannot be a
  strict maximum there); the collapse is a safety net, not a parameter.
- **Span:** first pivot → completion bar must be ≥15 bars and ≤60 bars.
  (A shape that takes longer than 60 bars to confirm is not the textbook
  pattern; a shape confirming in under 15 bars is noise clustering.)
- **Confirmation lag:** the completion bar must be ≥6 bars after the last
  pivot bar — a pivot is only *known* once its ±5 window has closed
  (§4). No completion is read inside the confirmation lag.
- **Trigger prices use pivot HIGH/LOW prices** (the geometry's own
  extremes), while **completion is read on CLOSES** (the textbook
  confirmation: a close beyond the line, not a wick through it).
- **Scan order and consumption:** patterns are scanned chronologically
  along the pivot sequence. At each start pivot the 5-pivot family is
  tested first, then the 3-pivot family (§3.2–§3.3). After a completion at
  bar t, all pivots with bar ≤ t are consumed: the next pattern for that
  ticker must start with a pivot after t. No pyramiding, one position per
  ticker at a time (§8). If a shape passes but never completes inside its
  60-bar window, the scan advances to the next same-type start pivot.
- **Split guard:** any Yahoo split/spinoff event (chart meta
  `events.splits`) dated inside [first pivot bar, completion bar]
  invalidates the candidate (Yahoo OHLC is retroactively split-adjusted,
  so ratios across a split date inside the formation are distorted).
  The candidate is skipped, not repaired.
- **Tolerance bands are this design's own a priori round numbers**,
  chosen before any data was touched and stated here, not quoted from any
  book: the SHAPES below are the textbook definitions (Edwards & Magee
  1948; Murphy 1999); the NUMBERS operationalise them. No band was
  fitted, tuned, or selected after seeing a count.

### §3.2 Head & shoulders (HS, short) and inverse head & shoulders (IHS, long)

**Source of the shape:** Edwards & Magee, *Technical Analysis of Stock
Trends* (1948), reversal patterns — three successive peaks, the middle
one highest, with a neckline drawn through the two reaction lows between
them; the pattern is complete when price closes below the neckline.
Murphy, *Technical Analysis of the Financial Markets* (1999), ch. 5 —
same structure; confirmation is a close beyond the neckline. The inverse
is the mirror image (three troughs, middle lowest, close above the
neckline).

**HS — five consecutive pivots H,L,H,L,H** (left shoulder, trough 1, head,
trough 2, right shoulder), prices p1..p5, bars b1..b5:

| Condition | Rule |
|---|---|
| Head distinct | p3 ≥ p1 × 1.03 AND p3 ≥ p5 × 1.03 |
| Shoulders symmetric | \|p5 − p1\| / p1 ≤ 0.05 |
| Real reaction lows | p2 ≤ min(p1, p3) × 0.97 AND p4 ≤ min(p3, p5) × 0.97 |
| Neckline roughly level | \|p4 − p2\| / p2 ≤ 0.05 |
| Completion | first bar t ≥ max(b1+15, b5+6), t ≤ b1+60, with close[t] < neck(t), where neck(t) is the line through (b2, p2) and (b4, p4), linearly extrapolated beyond b4 |
| Direction | SHORT (−1) |

**IHS — five consecutive pivots L,H,L,H,L**, mirror image: head trough
p3 ≤ p1 × 0.97 AND ≤ p5 × 0.97; \|p5 − p1\| / p1 ≤ 0.05;
p2 ≥ max(p1, p3) × 1.03 AND p4 ≥ max(p3, p5) × 1.03;
\|p4 − p2\| / p2 ≤ 0.05; completion is the first bar t in the same window
with close[t] > neck(t); direction LONG (+1).

### §3.3 Double top (DT, short) and double bottom (DB, long)

**Source of the shape:** Edwards & Magee (1948); Murphy (1999), ch. 5 —
two peaks at approximately the same level with a reaction low between
them; confirmed when price closes below the intervening low (double top)
or above the intervening high (double bottom). Double top / double bottom
are **two patterns of one family** (the double family); HS / IHS are
**two patterns of one family** (the head-and-shoulders family). The test
therefore covers **4 patterns in 2 families**.

**DT — three consecutive pivots H,L,H**, prices p1..p3, bars b1..b3:

| Condition | Rule |
|---|---|
| Peaks level | \|p3 − p1\| / p1 ≤ 0.03 |
| Real valley | p2 ≤ min(p1, p3) × 0.95 |
| Peaks separated | b3 − b1 ≥ 10 bars |
| Completion | first bar t ≥ max(b1+15, b3+6), t ≤ b1+60, with close[t] < p2 (the valley low) |
| Direction | SHORT (−1) |

**DB — three consecutive pivots L,H,L**, mirror image: \|p3 − p1\| / p1
≤ 0.03; p2 ≥ max(p1, p3) × 1.05; b3 − b1 ≥ 10; completion is the first
bar t in the same window with close[t] > p2 (the intervening peak high);
direction LONG (+1).

### §3.4 What survives

Four patterns survive: HS, IHS, DT, DB. That is ≥2, so the test is not
blocked. No definition was changed after the freeze; the synthetic unit
tests (§12, 14/14 pass) verified the code against these written
definitions, and the two expectation errors found during testing were in
the test's hand arithmetic (trigger prices are pivot highs/lows, not
closes), not in the definitions — the definitions were not touched.

### §3.5 What was CUT in the design (pre-signal)

- **Ascending / descending triangles — CUT.** The textbook triangle needs
  a flat side (two highs/lows within tolerance) AND a sloping side (two
  higher lows / lower highs) AND a trend context (continuation vs
  reversal) AND an apex validity window. The joint tolerance (how flat is
  flat, how much slope is enough) has no single textbook-fixed band; any
  band picked here would be a free parameter chosen by fiat, and the apex
  condition would add a second one. Cut before any count, not after.
- **Broadening tops/bottoms, rectangles, wedges, flags, pennants,
  cup-and-handle — CUT** for the same reason: each needs a second
  tolerance or a trend-context rule with no textbook-fixed value.
- **Volume conditions — NOT imposed.** Edwards & Magee describe falling
  volume into the right shoulder, but no textbook states a numerical
  volume rule; imposing one would be a fitted parameter. Patterns are
  price-geometry only.
- **No pattern is added to replace the cuts.** The design does not widen
  the set to inflate the count (§9).

## §4 Look-ahead discipline — proof by construction

**Claim:** every input to every completion decision is a function of bars
≤ the completion bar t, and entry uses only the close of t.

- **Pivots:** a pivot at bar i requires bars [i−5, i+5]; it is therefore
  KNOWN only at bar i+5. The completion search starts at
  t ≥ last-pivot bar + 6, so every pivot in the shape is confirmed before
  the first bar at which a completion can be read. (Unit test T11
  verifies this: a neckline break 2 bars after the right shoulder — before
  its pivot is confirmed — does NOT complete, and the pattern never
  completes afterwards.)
- **HS/IHS neckline:** the line is fixed by the two trough/peak pivots,
  both confirmed before t; evaluating it at t uses only the line's
  (known) coefficients and t itself.
- **DT/DB trigger:** the valley low / intervening peak high is a confirmed
  pivot price, known before t.
- **Completion:** close[t] < or > the trigger, read on bar t's own close.
  Nothing after t is consulted.
- **Entry:** the next bar's open (t+1), which occurs after t's close.
  The engine enters at open[t+1] having seen only closes ≤ t.
- **Span bounds** (15/60 bars) and **tolerances** are functions of pivot
  bars/prices, all ≤ t.
- Therefore no pattern in this test can be defined by peeking at a future
  bar. A pattern that needed one would have been cut in §3.5; none did.

**What is NOT look-ahead (stated so the run worker does not
over-correct):** checking, at entry, whether Yahoo bars EXIST on every
trading day of the coming 20-day hold (§7 rule 3) uses future bar
*existence* only, never a future price — the same convention as #100
§5.4 rule 2. It cannot leak a return.

## §5 Entry / exit / direction (frozen)

| Item | Rule |
|---|---|
| Entry | Open of the bar after completion (entry bar = t+1), at that bar's open. No other entry. |
| Exit | Close of entry bar + 19, i.e. close of bar t+20 — a fixed 20-trading-day hold. One rule, no target, no stop, no measured-move exit. |
| Hold justification | 20 trading days is the standard measured-move horizon proxy: textbook measured moves for these patterns play out over weeks, and Osler (1998) finds H&S price effects largely gone in about two weeks. A fixed hold avoids introducing target/stop parameters (two more knobs). |
| Direction | Fixed by the pattern: HS short, IHS long, DT short, DB long. No discretion. |
| Window-end | A position open at 2026-10-31 force-closes at that close, pays the cost, and is excluded from month/quarter close shares (F-13 convention). |
| Overlapping signals | One position per ticker at a time (§3.1 consumption). A completion for a ticker already held is skipped and recorded. |

## §6 Universe, window, blocks

- **Universe:** S&P 500 constituents **per date**, reconstructed exactly as
  #102 §2 / #100: walk back from the current constituents list using the
  Wikipedia changes table (additions/removals with effective dates).
  Eligibility is membership **on the completion date**. The run worker
  derives daily membership from the same changes table #102 verified
  (414 rows, 1976-07-01 → 2026-10-30; 361 in-window) — the daily
  derivation is the same walk-back code path evaluated at the completion
  date instead of a month-end. If the changes table cannot be parsed as
  verified, the test is BLOCKED.
- **Filters at completion** (all stated pre-signal; a name failing any is
  ineligible that day and the exclusion is counted):
  1. S&P 500 member on the completion date (roster walk-back).
  2. ≥126 Yahoo daily bars before the completion bar (6 months of
     history; pivot windows need ~65 bars, the filter keeps patterns off
     listing noise). Same 13-month analogue as #102 §2, shortened because
     patterns need only price history.
  3. Yahoo bars exist on every trading day of the 20-day hold (§7 rule 3).
- **No market-cap filter.** S&P 500 membership is the size/liquidity
  screen (#102 D-4 precedent — share counts are not used anywhere).
- **Known lineage gap (NOT patched, same as #100/#102):** the FB→META
  rename (June 2022) has no Wikipedia changes row, so the roster carries
  META for all months and FB never appears. META's Yahoo prices start
  2012-05-18, so the 126-bar filter delays its eligibility to ~Nov 2012;
  the gap is recorded, not fixed.
- **Window:** completion dates 2010-01-01 → 2026-10-31. Entries and exits
  may run to the window end under the force-close rule (§5).
- **No warm-up, no in-sample fit.** No parameter is estimated from the
  data: tolerances are stated (§3), the hold is fixed (§5), sizing is
  fixed (§8). Every traded completion is therefore OOS by construction.
- **Trading calendar:** trading days are the days with a SPY daily bar
  in the fetched SPY series (#100 §3.3). If SPY cannot be fetched, the
  test is BLOCKED.
- **Protocol W blocks (entry-date assignment), fixed boundaries** — the
  #100 boundaries, with B9 extended one day to the 2026-10-31 window end
  (first eight blocks 683 days, last block 684):

| Block | Dates |
|---|---|
| B1 | 2010-01-01 → 2011-11-14 |
| B2 | 2011-11-15 → 2013-09-27 |
| B3 | 2013-09-28 → 2015-08-11 |
| B4 | 2015-08-12 → 2017-06-24 |
| B5 | 2017-06-25 → 2019-05-08 |
| B6 | 2019-05-09 → 2021-03-21 |
| B7 | 2021-03-22 → 2023-02-02 |
| B8 | 2023-02-03 → 2024-12-16 |
| B9 | 2024-12-17 → 2026-10-31 |

A trade belongs to the block containing its **entry** date (§10.1).

## §7 Prices and missing-data rules (pre-signal)

1. Fetch Yahoo daily OHLC (chart API `/v8/finance/chart`, `&events=split`
   — the same fetch path as #102 step3/step3b; the v7 quote endpoint is
   401 from this VM and is NOT used) for every S&P 500 member in-window
   plus SPY, before any signal is computed. Record per-ticker fetch
   success/failure in the data verification log.
2. **Trade prices are Yahoo `open` / `close` (raw closes, never
   adjclose as a trade price — Lesson 6 / round-11 rule).** Yahoo's
   `close` is split-adjusted; ratios within a pattern window are
   unaffected, and the split guard (§3.1) removes formations spanning a
   split. Long return = close[t+20]/open[t+1] − 1; short return is its
   negative. Dividends excluded by design (same accepted simplification
   as #87/#88/#102, applying equally to longs and shorts).
3. A trade whose entry open, exit close, or any bar in between is missing
   (no Yahoo bar, halt, delisting, pre-IPO) is skipped and recorded, not
   filled at a neighbouring price (#100 §6.2). Partial coverage is not
   enough.
4. No substitute data source. If Yahoo has no bars for a ticker, that
   ticker's completions are skipped — there is no second price vendor.
5. **Blocked, not weakened:** if SPY cannot be fetched (no trading
   calendar, §6) or the changes table cannot be parsed as verified, the
   test is BLOCKED.

## §8 Sizing, costs, capital (frozen)

- **Capital:** $10,000.
- **Per-position notional:** $1,000 (the #100 sizing — same book, same
  comparability). **Maximum 10 concurrent positions** — the slot cap is
  the gross cap: maximum gross exposure $10,000 = 100% of capital, inside
  the 150% gross cap, which is enforced at entry (a trade that would take
  gross above $15,000 is never entered; at $1,000/position and a 10-slot
  cap this cannot bind, and the enforcement is stated so the cap is real,
  not decorative).
- **If more signals complete than slots allow:** rank by completion date
  ascending, then ticker alphabetical; take the top 10 that fit the free
  slots; the rest are recorded as skipped (slot), not traded. (Expected
  to bind often — see the throughput arithmetic in §9 — which is why the
  rule is stated here, not discovered at landing.)
- **No performance-based sizing anywhere** (Lesson 4, hard ban). Sizing
  is $1,000 per position, set by the rule — never by any sleeve's or the
  test's own recent P&L.
- **Costs:** 0.05% round-trip on notional ($0.50 per position), charged at
  entry, deducted from net P&L. The realistic cost here IS the flat
  0.05% line (Lesson 5); the cost sensitivity is the V1 0.30% stress
  (§10.5).
- **P&L:** from Yahoo OHLC only (§7 rule 2). Net $ = $1,000 × return −
  $0.50.
- **Borrow:** shorting S&P 500 large caps is assumed available, as in
  #100/#102 — stated as an assumption, NOT verified. If this test passes,
  the borrow check is part of the Protocol L validation; borrow was never
  verified for any short-leg claim in this project.

## §9 Power — stated pre-signal (definition-only count)

**Method (mechanical, recorded, never used to adjust a definition).**
The frozen detector (`scripts/detect_patterns.py`) was run over the full
window 2010-01-01 → 2026-10-31 on a deterministic sample: the 336 Yahoo
price files in `factor_breadth/prices/` (the 2010 roster), sorted
alphabetically, every 13th file → 26 tickers. Counting completions is not
signal computation: no return, P&L, or trade outcome was computed. Script:
`chart_patterns_test106/scripts/power_count.py`; counts:
`chart_patterns_test106/data/power_count.json`,
`chart_patterns_test106/data/power_count_sample.csv`.

**Count (2026-12-01).** 24 of 26 tickers fetched (2 failures, both
delisted names Yahoo has dropped — MOT: no result; SYMC: 404 — recorded,
not substituted). 4,233 bars per name (SII 4,200).

| Pattern | Sample count (24 names) | Share |
|---|---|---|
| HS | 33 | 5.3% |
| IHS | 36 | 5.8% |
| DT | 292 | 46.7% |
| DB | 264 | 42.2% |
| **Total** | **625** | 100% |

Mean 26.0 completions per name over 17 years (~1.5/year — same order as
Lo et al.'s ~1/year for doubles; H&S is rarer here, ~0.17/year, because
the 5-pivot + tolerance + neckline-break definition is stricter than
their kernel-smoothing detection). Splits invalidated 4 candidates in
the sample (625 vs 629 without the split guard).

**Scaling.** 625 × (505/24) ≈ **13,150** completions universe-wide, or
625 × (505/26) ≈ **12,140** if the two unfetchable names are counted as
zero. This is a **pre-membership upper bound**: it counts completions
regardless of S&P 500 membership on the completion date, and the sample
is 2010-roster names (long-history names). Membership filtering, the
126-bar filter, and price-availability skips will cut it.

**Slot throughput bound (the binding limit).** 10 slots / 20-day holds =
0.5 trades/day maximum throughput → at most ~2,100 trades over the
4,233 trading days in-window, however many completions occur. The slot
rule (§8) will therefore skip most signals, in completion-date order.
**Expected pooled trades: ~1,500–2,100 (slot-bound).** Per-pattern, the
traded set will be dominated by doubles (DT+DB = 89% of completions);
HS/IHS should realise ~150–250 traded each — thin per-pattern, visible
in the diagnostics (§10.6), not hidden.

**Power arithmetic (ruler §5).** A 20-trading-day hold on a single name:
daily single-name σ ≈ 1.5–2.5%, so 20-day σ ≈ 7–11%. Central assumption
**σ = 8%**; sensitivity at 5% and 11% below. At n ≈ 1,800:

| σ | n for 80% power at δ = 0.30% | Expected t at n = 1,800, δ = 0.30% | Detectable δ at 80% power, n = 1,800 |
|---|---|---|---|
| 5% | 2,178 | 2.55 | 0.33% |
| **8%** | **5,578** | **1.59** | **0.53%** |
| 11% | 10,540 | 1.16 | 0.73% |

**Honest reading.** The test is **powered for a ≥~0.5% per-trade edge** at
the expected count, not for the canonical 0.30% edge: a true 0.30% edge
would clear t ≥ 2.0 only in expectation at σ = 5%, and would sit at
t ≈ 1.6 at σ = 8%. The slot cap, not the pattern rate, is what limits
power — the design cannot manufacture more slots without exceeding
capital, and it does not widen the pattern set to inflate the count.
A fail at ≥150 pooled trades is NULL per ruler §6, read with this caveat:
a NULL here rules out a ≥~0.5% per-trade edge, not a 0.30% one. If the
realised count falls below 150 (not expected), the verdict is
INCONCLUSIVE however the numbers read.

**Cross-sectional correlation caveat (stated pre-signal, #102 §9.1
precedent):** the per-trade t treats ~1,800 trades as independent, but
20-day holds overlap and completions cluster in volatile weeks, so the
true sampling noise is larger than the per-trade t implies. The
monthly-portfolio t (§10.1) is reported as a diagnostic guard; the
per-trade t remains the binding test by the project's portfolio
convention, but a pass whose monthly t is < 2.0 is flagged as
"position-level significance only".

## §10 Judging — Protocol W + Ruler v2

### §10.1 Gate mapping (all nine ruler rows; tally rule frozen — Lesson 12)

The gate score counts **all nine rows** of the Ruler v2 table. Check 7 is
ONE check. A not-read check (denominator guard binds) is NOT a pass.
Pass = all 8 binding checks pass AND the placebo does not void (§10.4).

| # | Check | Bar | Binding? | How it is read for this test |
|---|---|---|---|---|
| 1 | Pooled OOS return > 0% | > 0% | Yes | Portfolio net return on $10k, 2010–2026 |
| 2 | Beats random | A0 pooled return > A1 seed-42 pooled return; 5-seed median reported | Yes | A1 = random entry dates through the identical stack (§10.2) — the deciding check (Lesson 7) |
| 3 | Beats benchmark | Reported, never a fail | No | Cash 0% (mixed long/short book, ruler §3). Equal-weight S&P 500 price B&H reported as a diagnostic (§11) |
| 4 | Avg gross / trade > cost | > 0.05% | Yes | Mean per-trade GROSS return vs the 0.05% round-trip cost |
| 5 | Trade count | ≥ 30 pooled trades | Yes | Expected ~1,500–2,100 (§9) |
| 6 | Max drawdown | ≤ 15% | Yes | On the daily equity curve: open positions marked at close + closed P&L, from the $10,000 book |
| 7 | Concentration | HHI ≤ 0.08 AND largest month-close share ≤ 25% AND largest quarter-close share ≤ 40% (both ex window-end forced closes; denominator guard §2.2; marginal-exceedance adjudication §2.3) | Yes | HHI on per-trade net $ (winners only, ruler §2). Literal C10 (largest episode share, maximal simultaneously-open set, pooled across tickers per the cross-ticker episode rule) is a reported diagnostic only |
| 8 | Block consistency | Net return > 0 in ≥ 5 of 9 blocks | Yes | Blocks per §6, by entry date |
| 9 | Significance | t ≥ 2.0 on the mean per-trade NET OOS return | Yes — binding and primary | t = mean / (sd/√n), sample sd (ddof=1), on the per-trade net return series. Bootstrap 95% CI (10,000 resamples, seed 42) reported, not binding |

**Month breadth (additional binding bar, #100 §8.3 precedent):** fewer
than 12 distinct calendar months with trades → FAIL (the sample is one
season, not a strategy). Expected to pass trivially (completions span 17
years).

**Verdict labels (ruler §6):** powered fail (≥150 pooled trades) = NULL;
thin fail (<150) = INCONCLUSIVE. A pass is a pass subject to fragility
(§10.5) and validation (§13). A gate pass voided by the placebo is VOID
— the void supersedes the gate verdict (the #86/#90/#93 precedent).

### §10.2 Ablation A1 — random entry dates (the deciding check, Lesson 7)

- **Construction:** the IDENTICAL stack (same tickers, same directions,
  same 20-day holds, same $1,000 sizing, same 10-slot cap, same costs)
  with each real trade's entry date replaced by a random trading day drawn
  uniformly from the window (2010-01-01 → 2026-10-31). If the ticker is
  not an S&P 500 member on the random date or lacks bars over the random
  20-day hold, redraw (up to 20 redraws); if still invalid, the trade is
  skipped and recorded. The random twin keeps the pattern's tickers,
  directions, and holding period and randomises only *when* it trades.
- **Seeds:** seed 42 is the binding comparison (check 2); seeds
  {7, 123, 2024, 555} are also run and the 5-seed median is reported.
- **Reading (pre-registered):** A0 must beat A1-seed-42 on pooled OOS
  return (check 2). If A0 fails check 2, the patterns add nothing —
  whatever the t-stat says — and the verdict cannot be a pass. This is
  the #88/#97 failure mode, and it is binding here by design.

### §10.3 Cross-ticker episode rule (user's catch, 2026-11-29)

Episode/HHI checks are computed on the **pooled cross-ticker trade
list**: trades open on the same date across tickers are one episode
("one episode wearing three costumes"), not three. The pooled t-stat
still assumes independent trades, so a clustered episode means reading
the t-stat with a discount (§9 caveat).

### §10.4 Placebo — entry-date shuffle (binding void, rebuild, never permuted nets)

- **Construction:** for each of 200 permutations (seed 42), shuffle the
  entry dates across the pooled traded list — each trade keeps its ticker,
  direction, and 20-day hold, but takes another trade's entry date — and
  rebuild returns from prices at the shuffled dates with the same sizing,
  slot cap, and costs. (The label-shuffle for this event-driven design:
  the "label" is the completion date; shuffling it tests whether the
  return lives in *when* the patterns complete.) Placebo trades with
  missing price bars are skipped under the same rule as real trades (§7)
  and recorded.
- **Void triggers (the #100 §9 definitions, applied verbatim):**
  - **V-1:** real pooled return ≤ placebo median pooled return.
  - **V-2:** median placebo pooled return ≥ 50% of the true pooled return.
  - **V-3:** placebo t ≥ 2.0 in ≥ 5% of the 200 permutations.
  A void on ANY trigger discards the test as an artefact (neither pass nor
  fail) and supersedes the gate verdict.
- **Why this placebo can fire — the #98 disclosure, honoured.** Each
  permutation books genuine 20-day holds of the same stocks at shuffled
  dates, so placebo returns are real market returns over random 20-day
  windows — they can be positive, can exceed the real return, and can
  clear t ≥ 2.0 by chance. Triggers V-1 and V-2 fire on RETURN as well as
  on t (V-3 fires on t), so the placebo can void the test on the return
  itself, not only on significance. If the real return is just market
  drift over 20-day holds, the median placebo return will match it and
  V-1 or V-2 will fire — which is exactly what the guardrail (§0)
  requires a positive to rule out.
- **What the placebo does NOT test.** It preserves direction, so it does
  not test whether HS/DT-shorts and IHS/DB-longs are the right directions
  — that is check 2's job (§10.2). It tests timing only: is the return
  tied to the true completion dates, or would any 20-day hold of these
  stocks do as well?
- **Reported:** permutation count, seed, median/p5/p95 placebo return and
  t, share of perms with t ≥ 2.0, median placebo DD.

### §10.5 Fragility — Protocol R, variations V1–V6 (F reported with the verdict)

V1 cost stress 0.30% (re-score the same trade list with 0.30% entry
cost — the positions do not change, the detector does not depend on
costs); V2 half costs (0.025%); V3 DD 25%; V4 tighter concentration
(HHI ≤ 0.06, month ≤ 20%, quarter ≤ 32%); V5 6 blocks (re-bucket trades
by entry date into 6 equal spans, ≥ 4/6 positive); V6 random median of
A1 seeds {42, 7, 123} (A0 must beat the median too, else the variation
flips). F = number of variations that flip the verdict. A pass with
F > 0 is FRAGILE and earns Protocol L validation, not admission
(Lesson 11). A robust pass needs base pass AND F = 0.

### §10.6 Diagnostics reported with the verdict (not binding)

- Per-pattern gate scores (HS, IHS, DT, DB scored separately under the
  ruler's checks) — so a pooled pass carried by one pattern alone is
  visible, and so a pooled fail hiding a passing pattern is visible too
  (a passing pattern alone is a diagnostic, not an admission: the
  admitted unit is the frozen 4-pattern rule).
- Per-direction (long / short) gate scores.
- Literal C10 episode share, pooled and per-pattern, with the largest
  single-completion-date share (same-date completions are one rebalance
  decision, the natural episode unit here).
- Largest-month/quarter close shares with and ex window-end forced closes.
- Monthly-portfolio t (142+ monthly portfolio net returns — the guard in
  §9), per-trade σ realised vs the 8% assumption, slot-skip counts
  (skipped-slot by year), membership/price skip counts by reason.
- Turnover: completions detected vs traded (slot, membership, price).

### §10.7 Falsification criteria — what kills it

- **t < 2.0 on mean per-trade net with n ≥ 150 pooled trades → NULL.**
  Mechanical chart patterns carry no tradeable edge at this power, on
  this design. The chart-pattern lens closes.
- **Any binding Ruler v2 check fails → FAIL**, labelled NULL or
  INCONCLUSIVE per ruler §6. The verdict line names the failing checks.
- **A1 (random entry dates) beats or matches A0 → FAIL on check 2**,
  whatever the t-stat says (Lesson 7).
- **Placebo void on V-1/V-2/V-3 → VOID**, superseding the gate verdict.
- **Month breadth < 12 → FAIL on temporal concentration** (§10.1), even
  if the ruler checks pass.
- **Thresholds are never lowered after seeing numbers** — not the
  tolerances, not the 20-day hold, not the $1,000 notional, not the
  25%/40% bars, not the 15/60-bar span.

## §11 Benchmark (check 3, non-binding)

- **Benchmark:** cash, 0% (ruler §3 — mixed long/short book). Reported,
  never a fail on its own.
- **Diagnostic alongside:** buy-and-hold SPY over the window, and the
  equal-weight buy-and-hold of the traded universe (S&P 500 members) over
  the window — reported so a long-only drift reading is visible. Neither
  can fail the test on its own.

## §12 Episode structure — temporal spread at design time (Lesson 3)

The edge (if any) depends on completions scattered over 17 years × ~500
names. No single month should dominate: check 7's month-share bar (≤25%)
enforces it. **Honest caveat, stated now:** completions cluster in time
— volatile weeks print double tops/bottoms across many names at once, so
the effective number of independent bets is far below the trade count,
and the slot cap (§9) binds hardest exactly in those clusters. The
month/quarter close shares, the literal-C10 episode diagnostic, and the
largest-single-completion-date share (§10.6) are the instruments that
catch this; the monthly-portfolio t (§9) is the guard against over-reading
the per-trade t.

## §13 Validation and the paper bar

- **Second-window validation (Protocol L) is required before any paper
  claim:** a pass on 2010–2026 alone is a candidate, not an admission.
  The walk-forward itself is NOT a second window.
- **The second protocol for the paper bar is named pre-signal: Gate C on
  the pooled trade list** (the #100 validation's naming).
- **The paper bar is unchanged:** pass under at least two protocols AND
  survive second-window validation. Nothing has cleared it. Paper only —
  live trading is not decided and not in scope.

## §14 Required outputs — what the run must record

- Data verification log, written BEFORE any signal is computed (the
  design-phase log is `chart_patterns_test106/data_verification_log.md`;
  the run worker extends it with the full-universe fetch): universe
  formation verification (roster walk-back, §6); per-ticker fetch
  success/failure; price coverage per ticker; trading-calendar
  construction (SPY bars); split-event counts; anchors re-checked.
- Per-trade list: ticker, pattern, direction, completion date, entry
  date/open, exit date/close, trigger price, net $, net %. Per-trade net
  $ is mandatory (ruler §1.9).
- Completion list: every detected completion with its traded/skipped
  status and skip reason (not a member, <126 bars, missing price, split
  in span, already held, no slot).
- Temporal-spread report: C10 episode (pooled, per-pattern),
  largest-month/quarter close shares (with and ex window-end), month
  breadth, largest single-completion-date share, per-pattern and
  per-direction gate scores.
- Placebo results: permutation count, seed, median/p5/p95 placebo return
  and t, share of perms with t ≥ 2.0, void triggers evaluated.
- Random baseline (A1): seed-42 return and t, 5-seed median.
- Summary `.md` + `.json` following the project's result-file
  conventions. (The coordinator appends the index entry and ARSENAL.md
  entry at landing; the run worker writes the result files only.)
- Run log: verification steps, any skipped completions/trades with
  reasons, any dropped items with reasons.

## §15 Decision log

- **2026-12-01 (design worker, before any signal):** design written and
  frozen as test #106. Track B's last untested TA family (strategy
  improvement plan §3); 4 patterns in 2 families (HS/IHS, DT/DB);
  triangles and all other shapes CUT pre-signal (§3.5) for lack of a
  textbook-fixed tolerance. Definitions from Edwards & Magee (1948) and
  Murphy (1999), ch. 5; tolerances are this design's own a priori round
  numbers, stated in §3.1, not fitted. Completion = close beyond the
  neckline / valley / intervening peak, with the §4 look-ahead proof.
  Entry open t+1, exit close t+20 (fixed hold, no target/stop). Universe
  S&P 500 per completion date (walk-back roster, #102 §2 method); window
  2010-01-01 → 2026-10-31; blocks B1–B9 fixed in §6 (#100 boundaries,
  B9 extended one day). $1,000 notional, max 10 concurrent, 0.05%
  round-trip, borrow assumed (Phase-2 check). Power: definition-only
  count 625 completions on a deterministic 26-name sample (§9), scaled
  upper bound ~12,100–13,150 pre-membership, slot-bound expected pooled
  trades ~1,500–2,100; detectable edge ~0.53% at 80% power (σ = 8%) —
  powered for ≥~0.5%, not for the canonical 0.30%. A1 = random entry
  dates through the identical stack (deciding check); placebo = entry-date
  shuffle, 200 perms, void triggers V-1/V-2/V-3 (§10.4). Fragility V1–V6.
  Second protocol for the paper bar named pre-signal: Gate C on the pooled
  trade list. Literature prior WEAK (§2). Guardrail verbatim (§0).
- **2026-12-01 (design worker, before any signal):** detector built from
  the written definitions (`chart_patterns_test106/scripts/detect_patterns.py`)
  and unit-tested on synthetic bars only (14/14 pass —
  `scripts/test_detector_synthetic.py`; see the verification log). Two
  expectation errors found in testing were in the test's hand arithmetic
  (trigger prices are pivot highs/lows, not closes); the code was
  verified correct against the written definitions and the definitions
  were NOT changed. Power-count fetch verified the anchors (AAPL
  2020-01-02 = $75.09, SPY = $324.87) and the roster spot-checks (12/12,
  5 events both sides) — see the verification log. No signal computed
  under this document.

---

## Deviations

*(Empty at freeze. Any deviation found by the run worker before the run
starts is recorded here with a date, and the design is re-frozen before
the run proceeds. No deviation is recorded after a signal exists.)*

---

*Design only. No test runs under this document until the run is dispatched
with this file as its brief. Any change to a threshold, rule, date, or
window after the run starts is a new test, not a revision.*
