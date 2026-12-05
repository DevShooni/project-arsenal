# Post-earnings announcement drift (PEAD) — pre-registration (test #90)

**Status: DESIGN ONLY — 2026-11-30. No test has run under this document.
No numbers in this file are results; every threshold, rule, and date
below was fixed before any run. Test number #90 is assigned at
dispatch; this document is the frozen brief for it.**

## 0. Guardrail

**If this comes back positive, what does it rule out that we don't
already know?** It rules out that event-driven price effects are
exhausted — that the only thing left in the arsenal's event-driven
work is the text of filings, and that the market's own price reaction
to earnings carries no tradeable drift in the 20 days after the
announcement. A positive result with power would be the first
evidence in this arsenal that a price reaction to a dated event
predicts returns. A powered negative closes PEAD as a lens.

## 1. What this test is and is not

- This is the **first event-driven PRICE test** in the arsenal. The
  8-K work (#85 dictionary, #86 LLM) tested filing TEXT (sentiment).
  This tests the PRICE reaction to earnings itself: the market's
  underreaction to earnings news, measured in prices, not words.
- It is NOT a retest of the text edge (#85 NULL, #86 VOID —
  placebo; the informational lens stays closed as a text lens).
  It is NOT a trend test, NOT a factor test, and NOT a re-score
  of anything. A different mechanism (price drift after a dated
  event), a different signal, a new test.
- The lens it opens or closes is **PEAD**: long the strongest
  earnings-day reactions, short the weakest, hold 20 trading
  days. The literature premise (stated, not assumed to hold
  here): prices underreact to earnings news and drift in the
  direction of the surprise for weeks after the announcement.

## 2. Look-ahead discipline — hard constraint

1. **Every event is timestamped to when it was ACTUALLY public:**
   the EDGAR `acceptanceDateTime` of the 8-K Item 2.02 filing
   (to the second), never the filing date, never the period-end
   date, never the date on the document.
2. **The signal uses only prices known by entry.** The surprise
   is the market-adjusted return on day 0 (the first trading day
   on or after the acceptance date — §4.1). Entry is at the open
   of the next trading day after day 0. No intraday entry, no
   "it was public before the close" judgement calls.
3. **Quintile thresholds use only past events.** Thresholds are
   the 20th/80th percentiles of the trailing 12 months of Item
   2.02 surprises (§4.2) — all of them known at entry time. No
   pooled full-window ranking: a full-window quintile would let
   future events set the thresholds for past trades.
4. **Prices are Yahoo OHLC from the #85 corpus, never adjclose
   as a trade price.** All P&L is computed from returns
   (entry open → exit close), so the split adjustment in Yahoo's
   OHLC series does not distort returns; the verification log
   must spot-check split days (AAPL Aug 2020, NVDA Jun 2024)
   for return anomalies. A trade whose entry open or exit close
   is missing (halt, delisting, no Yahoo bar) is skipped and
   recorded, not filled at a neighbouring price.
5. **No re-scoring, no re-fitting, no threshold change after
   seeing numbers.** Any change is a new test with a new
   pre-registration.

## 3. Data sources — grounded in what is already on disk

All data for this test is already fetched and verified on this VM.
No new EDGAR fetch is needed unless the verification log finds a
gap; if a gap is found, the run agent fetches only the missing
items from `data.sec.gov` (User-Agent `ArsenalResearch
<devmoose@muse.ai>`, ≤ 5 requests/second) and records it.

### 3.1 Earnings events: 8-K Item 2.02 filings — VERIFIED ON DISK

- **Source:** `arsenal/event_driven/text_edge/filings_index.json`
  (the #85/#86 corpus index). Verified 2026-11-30 from the file:
  9,297 8-K filings, window 2020-01-01 → 2026-10-31, each with
  ticker, CIK, accessionNumber, filingDate, primaryDocument,
  `acceptanceDateTime`, `items` (comma-separated string).
- **Item 2.02 count, verified 2026-11-30: 2,875 filings**
  (substring match on the `items` string). Per year: 2020: 417,
  2021: 410, 2022: 420, 2023: 415, 2024: 414, 2025: 414,
  2026: 385. Distinct tickers: 101.
- **Dedupe load, verified 2026-11-30:** 162 same-CIK filings
  fall < 30 calendar days after the previous filing for that
  CIK — the §4.4 dedupe rule will remove about that many.
- **Timing diagnostic, verified 2026-11-30:** 42.8% of Item
  2.02 filings were accepted after 20:00Z (approx after 16:00
  ET). For those events the day-0 return does NOT contain the
  earnings reaction (the reaction lands on day +1, which is
  the entry day) — the signal for them is pre-news noise and
  the trade enters at the post-gap open. This dilutes the
  signal; it does not leak the future. The run reports the
  after-close share and the split of P&L between
  before-close-accepted and after-close-accepted events as a
  diagnostic (§7).
- **8-K/A excluded** in the corpus (per the #85 run log).
  Amended filings are not events.

### 3.2 Prices: Yahoo OHLC, S&P 100 + SPY — VERIFIED ON DISK

- **Source:** `arsenal/event_driven/text_edge/prices/` — 102
  CSVs (101 tickers + SPY.csv), columns Date/Open/High/Low/
  Close/Volume, verified 2026-11-30. Coverage 2019-12-02 →
  2026-11-13 for the full-history names.
- **Short-coverage files (genuine launch, not gaps):**
  GEV.csv from 2024-03-27 (GE spinoff), PLTR.csv from
  2020-09-30 (IPO), SNDK.csv from 2025-02-13 (relisting).
  Events for those tickers before their price history starts
  are skipped and recorded.
- **SPY.csv** is the market leg for the surprise (§4.1).
- **If a price bar is missing** for a trade's day-0, entry, or
  exit date, the trade is skipped and recorded, not filled.

### 3.3 Sourcing decision (recorded before any signal)

Earnings dates are sourced from the Item 2.02 filings in the
existing corpus — NOT from a separate earnings-calendar API,
NOT from press-release dates, NOT inferred from price moves.
If the verification log finds the Item 2.02 set cannot support
the design (e.g. the items field is unreliable for a material
share of events), the test is BLOCKED, not run on a weaker
proxy. The corpus is the source; there is no fallback ladder
beyond a targeted re-fetch of missing items from EDGAR (§3).

## 4. Universe, window, warm-up

- **Universe: S&P 100, same list as #85/#86**
  (`event_driven/text_edge/universe.json`, fetched 2026-11-29
  from Wikipedia). Same survivorship caveat as #85 §3: the list
  is today's S&P 100, so it is survivors only. The absolute
  pooled return is biased upward by that selection; the
  relative checks (beats seed-42 random, t-stat) are
  like-for-like inside the same universe and are unaffected.
- **Filing window: 2020-01-01 → 2026-10-31** (the corpus
  window).
- **Warm-up: calendar year 2020.** Events in 2020 (417) build
  the trailing surprise distribution only; no trades are taken
  on them. This is the initial history, mirroring Protocol W's
  600-trading-day initial history in the #85 design.
- **Trading window: 2021-01-01 → 2026-10-31.** First trades
  from 2021-01-01.
- **Last tradable event: 2026-10-01.** A trade entered after
  2026-10-01 cannot complete its 20-trading-day hold inside
  the price data (which ends 2026-11-13); events accepted
  after 2026-10-01 are recorded as skipped (insufficient exit
  data), not traded on a shortened hold.

## 5. Signal construction — surprise becomes a tradeable rule

### 5.1 Day 0 and the surprise (frozen)

- **Day 0** = the first trading day on or after the
  acceptance date (the calendar date, ET, of the filing's
  `acceptanceDateTime`). If the acceptance date is a trading
  day, day 0 is that day; if it is a weekend/holiday, day 0
  is the next trading day.
- **Surprise** = the stock's market-adjusted announcement-day
  return: `(close[day0] / close[prev trading day] − 1) −
  (SPY close[day0] / SPY close[prev trading day] − 1)`.
  Both legs use the same day-0 and previous trading day.
  If either close is missing, the event is skipped and
  recorded.
- **The surprise is a price reaction, not a fundamentals
  surprise.** No earnings-per-share data, no analyst
  estimates, no guidance text enters it. What is tested is
  whether the market's own day-0 reaction drifts further in
  the same direction over the next 20 days.

### 5.2 Quintile rule (frozen)

- **Trailing distribution:** for each event, the comparison
  distribution is the surprises of all Item 2.02 events
  (all S&P 100 names, after §5.4 dedupe) accepted in the
  trailing 12 calendar months, including the event itself.
  All of them are known at entry time.
- **Thresholds:** the 20th and 80th percentiles of that
  trailing distribution. Long if the event's surprise is at
  or above the 80th percentile; short if at or below the
  20th percentile; no trade otherwise.
- **Minimum trailing count:** if fewer than 40 events are in
  the trailing 12 months, the event is skipped (no quintile
  can be formed) and recorded. In practice the trailing count
  is ~400 after warm-up, so this binds only at the very start
  of the trading window, if at all.
- **No pooled full-window ranking, ever** (§2.3).

### 5.3 Entry, exit, hold, sizing, costs (frozen)

- **Entry:** open of the next trading day after day 0.
- **Exit:** close of the 20th trading day after entry — the
  position is held for trading days E … E+19, where E is the
  entry day; exit at the close of E+19. No stop, no
  take-profit, no early exit.
- **Sizing:** $10,000 capital. Each position $1,000 notional.
  Maximum 10 concurrent positions (the #85 convention). The
  slot cap is the gross cap: maximum gross exposure $10,000
  = 100% of capital. If more signals fire on a day than slots
  allow, rank by |surprise| descending and take the top 10;
  the rest are recorded as skipped, not traded.
- **Costs:** 0.05% round-trip on notional ($0.50 per
  position), charged at entry, deducted from net P&L.
- **Shorting:** the short leg is short common stock (same
  venue note as #85 §4.3: whether a paper broker supports it
  is a Phase-2 execution question, not a backtest question).

### 5.4 Dedupe and no-pyramiding (frozen)

- **Dedupe:** if two Item 2.02 filings for the same CIK fall
  within 30 calendar days, keep the earliest and record the
  other as skipped. Earnings are quarterly; a second 2.02
  inside 30 days is a repeat/amendment-adjacent filing, not a
  new earnings event.
- **No pyramiding:** if a signal fires for a ticker already
  held (long or short), skip it and record it. One position
  per ticker at a time.

## 6. Temporal spread — what is measured (ruler + PEAD-specific)

The Ruler v2 concentration checks apply exactly as written
(HHI ≤ 0.08 AND month/quarter close shares ≤ 25%/40% ex
window-end, denominator guard §2.2, marginal-exceedance
adjudication §2.3; literal C10 diagnostic only). In addition,
this test reports:

1. **Month breadth (binding):** fewer than 12 distinct
   calendar months with trades → FAIL (the sample is one
   season, not a strategy). Same bar as #85 §5.2.
2. **Largest calendar-quarter-of-entry share (diagnostic):**
   share of pooled net P&L from trades entered in a single
   calendar quarter — checks whether the drift is one
   earnings season wearing the whole test's clothes.
3. **After-close split (diagnostic):** pooled net P&L and
   trade count split by whether the event was accepted
   before or after 16:00 ET (§3.1) — the timing-dilution
   check.
4. **C10 episode share, pooled** (diagnostic, ruler §2.1),
   with its per-ticker breakdown.

**What is NOT applied:** the #85 §5.2 earnings-season-week
share bar (> 50% fails). PEAD trades enter in earnings
season by construction — the share would be ~100% and the
bar would fail the test for trading at all. The bar is
inapplicable here, not waived: the concentration risk it was
meant to catch is caught instead by the ruler's month/quarter
close shares and by block consistency (§7.1).

## 7. Test protocol — Protocol W + Ruler v2

### 7.1 Gate

Primary verdict under **Protocol W + Ruler v2**
(`design/ruler_v2.md`): 9 OOS blocks over the trading window,
fixed boundaries (equal 236/237-day spans, computed
2026-11-30 before any signal):

| Block | Dates |
|---|---|
| B1 | 2021-01-01 → 2021-08-25 |
| B2 | 2021-08-26 → 2022-04-18 |
| B3 | 2022-04-19 → 2022-12-11 |
| B4 | 2022-12-12 → 2023-08-05 |
| B5 | 2023-08-06 → 2024-03-28 |
| B6 | 2024-03-29 → 2024-11-20 |
| B7 | 2024-11-21 → 2025-07-15 |
| B8 | 2025-07-16 → 2026-03-08 |
| B9 | 2026-03-09 → 2026-10-31 |

A trade belongs to the block containing its **entry** date.
All binding checks from ruler §1 apply: pooled OOS return
> 0%; beats random (seed 42 matched + 5-seed median
reported — §7.2); avg gross/trade > cost (0.05%); ≥ 30
pooled trades; max DD ≤ 15%; HHI ≤ 0.08 AND month/quarter
close shares ≤ 25%/40% ex window-end (denominator guard,
marginal-exceedance adjudication); net > 0 in ≥ 5/9 blocks;
**t ≥ 2.0 on the mean per-trade NET OOS return — binding
and primary** (ruler §1.9); bootstrap 95% CI alongside
(10,000 resamples, seed 42); fragility F = 0 over V1–V6
(V4 = tighter concentration HHI ≤ 0.06, month ≤ 20%,
quarter ≤ 32%). Per-trade net $ recorded for every trade.
Sharpe reported as a diagnostic, not binding. Month
breadth ≥ 12 (§6.1) is an additional binding bar.

### 7.2 Random baseline (check 2, frozen)

Matched random: the **same traded events** (same tickers,
same entry/exit dates), but each trade's direction assigned
at random (50/50 long/short) — seed 42 is the binding
comparison; the 5-seed median over seeds {42, 7, 123, 2024,
555} is reported so a seed artefact is visible. This
isolates the quintile ranking's edge from timing: the
random baseline keeps the event timing and the sizing stack
identical and randomises only direction.

### 7.3 Benchmark and power expectation

- **Benchmark for check 3 (non-binding):** cash, 0% (ruler
  §3 — hedged / market-neutral). Equal-weight buy-and-hold
  of the S&P 100 universe is reported as a diagnostic line
  alongside. Neither can fail the test on its own.
- **Power expectation, estimated before the run:** 2,458
  Item 2.02 events in the trading window, minus ~150 deduped
  ≈ 2,300 events. Roughly 20% land in the top quintile and
  20% in the bottom ≈ 920 raw signals; after the slot cap
  and no-pyramiding skips, roughly **650–800 pooled trades**
  are expected. At the ruler's maths (§5: n ≈ 350 detects a
  0.30% edge at 2% vol with 80% power), the test is
  **plausibly powered**. The estimate is not a promise: the
  verdict label follows ruler §6 (NULL if powered fail,
  INCONCLUSIVE if thin), whatever the realised count is.

### 7.4 Falsification criteria — what kills it

- **t < 2.0 on mean per-trade net with n ≥ 150 pooled trades
  → NULL.** The earnings-day reaction carries no tradeable
  20-day drift at this power, on this design. PEAD is closed
  as a lens.
- **Any binding Ruler v2 check fails → FAIL**, labelled NULL
  or INCONCLUSIVE per ruler §6. The verdict line names the
  failing checks.
- **Month breadth < 12 → FAIL on temporal concentration**
  (§6.1), even if the ruler checks pass.
- **Thresholds are never lowered after seeing numbers** —
  not the quintile cutoffs, not the 20-day hold, not the
  12-month trailing window, not the 25%/40% bars.

### 7.5 Placebo control — void condition, not diagnostic

**Surprise-shuffle placebo (binding).** Permute the surprise
values across events (shuffle surprises, keep the event
dates, tickers, and entry/exit rules fixed), recompute
quintiles and the strategy, 200 permutations, seed 42.
**VOID if** the median placebo pooled return is ≥ 50% of
the true pooled return, **or** the placebo t ≥ 2.0 in ≥ 5%
of permutations. A void is neither a pass nor a fail — the
test is discarded as an artefact and redesigned. The
placebo is computed on the traded event set and reported in
the result file with the permutation count and the seed.

### 7.6 Block-shuffle anchor

Run ONLY to adjudicate a marginal concentration exceedance,
per ruler §2.3 (12-month blocks, 200 shuffles, same engine;
24-month sensitivity; denominator guard applied to the
anchor shares). Reported with its guarded distribution
(median, p95) alongside the verdict when run.

### 7.7 Validation and the paper bar

- **Second-window validation (Protocol L) is required before
  any paper claim:** same design, same universe, 2014–2019
  Item 2.02 filings (non-overlapping with 2020–2026). A pass
  on the first window alone is a candidate, not an admission.
- **The paper bar is unchanged:** pass under at least two
  protocols AND survive second-window validation. Nothing has
  cleared it.

## 8. Required outputs — what the run must record

- Per-trade list: ticker, CIK, filing accession number,
  acceptance datetime, day-0 date, surprise, trailing
  20th/80th percentile thresholds at entry, direction, entry
  date/open, exit date/close, net $, net %. Per-trade net $
  is mandatory (ruler §1.9).
- Event list: every Item 2.02 event with its surprise,
  trailing thresholds, traded/skipped status and skip reason
  (below quintile, deduped, already held, no slot, missing
  price, trailing count < 40, after last tradable date).
- Temporal-spread report: C10 episode (pooled, with
  per-ticker breakdown), largest-month/quarter close shares
  (with and ex window-end), month breadth, largest
  quarter-of-entry share, after-close split.
- Placebo results: permutation count, seed, median placebo
  return and t, share of permutations with t ≥ 2.0.
- Random baseline: seed-42 return and t, 5-seed median.
- Summary `.md` + `.json` following the project's
  result-file conventions, and an ARSENAL.md entry as Test
  #90.
- Run log: verification steps, any skipped events/trades
  with reasons, any dropped items with reasons.
- Data verification log, written BEFORE any signal is
  computed: corpus counts re-verified from disk, price
  coverage per ticker, split-day return spot-checks (AAPL
  Aug 2020, NVDA Jun 2024), SPY coverage, trading-calendar
  construction.

## 9. Decision log

- **2026-11-30 (coordinator, before any signal):** design
  written and frozen. Universe S&P 100 (same as #85/#86);
  window 2020-01-01 → 2026-10-31; warm-up 2020, trading
  2021-01-01 → 2026-10-31; last tradable event 2026-10-01.
  Surprise = market-adjusted day-0 return vs SPY. Quintiles
  from trailing 12 months, min 40 events. Hold 20 trading
  days. $1,000 notional, max 10 concurrent (the #85
  convention). Costs 0.05% round-trip. Dedupe 30 days,
  no-pyramiding. Blocks B1–B9 fixed above. Random baseline =
  same events, directions randomised. Benchmark = cash 0%
  (non-binding), eq-wt B&H diagnostic. Placebo =
  surprise-shuffle, 200 perms, void rule per §7.5.
  Earnings-season-week bar NOT applied (§6 — inapplicable
  by construction; concentration caught by ruler month/quarter
  shares + block consistency instead).
- **2026-11-30 (coordinator, before any signal):** sourcing
  decision recorded (§3.3) — Item 2.02 filings from the
  existing corpus; no earnings-calendar API, no
  press-release dates, no price-inferred dates; BLOCK if the
  Item 2.02 set cannot support the design. Corpus counts
  verified from disk before writing: 2,875 Item 2.02
  filings; 417 in 2020, 2,458 in 2021+; 162 same-CIK <30d
  pairs; 42.8% accepted after 20:00Z; 101 tickers; 102 price
  files incl. SPY; 3 short-coverage files are genuine
  launches (GEV, PLTR, SNDK).

---

*Design only. No test runs under this document until the run is
dispatched with this file as its brief. Any change to a
threshold, rule, date, or window after the run starts is a new
test, not a revision.*
