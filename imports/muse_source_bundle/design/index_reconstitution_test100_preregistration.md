# Index reconstitution drift (S&P 500 additions/deletions) — pre-registration (test #100)

**Status: DESIGN ONLY — FROZEN 2026-11-30. No test has run under this document.
No numbers in this file are results; every threshold, rule, and date
below was fixed before any run. Test number #100 is assigned at
dispatch; this document is the frozen brief for it. No signal has been
computed under this document — no event has been traded, no return has
been measured, no price has been fetched for a signal.**

## 0. Guardrail

**If this comes back positive, what does it rule out that we don't
already know?** It rules out that index-reconstitution drift is just
market drift, or that the announcement is already fully priced in by
the time a trader can act. The design trades only the window between
the (reconstructed) announcement and the effective date (§5.1), long
additions / short feasible deletions. A positive result with power,
surviving the timing placebo (§9), would be the first evidence in
this arsenal that a dated, public, non-price event — an index change
announcement — carries a tradeable drift in the days before
implementation, distinct from holding the market or holding these
stocks at random dates. A powered negative closes index
reconstitution as a lens: the drift, if it exists, is not capturable
in the announcement→effective window at this size.

## 1. What this test is and is not

- This is the **first index-reconstitution test** in the arsenal, and
  a genuinely new lens: the drift around S&P 500 additions and
  deletions. Track B of `strategy_improvement_plan.md`. Nothing in
  the record has tested index changes in any form.
- It reuses the change-record methodology #88 built (Wikipedia
  "List of S&P 500 companies" changes table → roster), but it is NOT
  a re-test of #88: #88 tested factor premia on the 2010 roster;
  this tests the price drift around the change events themselves.
- It is NOT a PEAD test (#90/#91), NOT a text test, NOT a factor
  test, NOT a trend test. Different mechanism (index-fund
  rebalancing demand and announcement attention), different signal
  (the change event itself), a new test.
- The lens it opens or closes is **index reconstitution drift**:
  long additions / short deletions from the announcement to the
  effective date.

## 2. The two hard decisions, settled pre-signal

### 2.1 Announcement vs effective date — RECONSTRUCTED announcement (option b)

**The problem.** The Wikipedia changes table gives EFFECTIVE dates
only, never announcement dates. The classic tradeable anomaly is
the announcement→effective run-up: index funds must buy additions
and sell deletions at the effective date, so prices drift toward
the new weights between announcement and implementation. An
effective-date-only trade would buy additions *after* that run-up
— the anomaly should not survive there, and trading it would test
a post-inclusion reversal, a different hypothesis with no
literature premise in this design.

**The frozen choice.** The announcement date is reconstructed by
rule: **A = the 5th trading day before the effective date E**
(§5.1). Entry at the open of the trading day after A; exit at the
close of E. The hold is the 5 trading days A+1 … E.

**Justification.** S&P Dow Jones Indices announces index changes
after the market close, normally with about one week's notice, and
implements them at the open following the notice week — the
standard pattern is announcement in one week, effective at the
open of the next week's Monday, i.e. ~5 trading days later. The
5-trading-day lag is the design's stated proxy for that standard
notice period. It is a stated convention, NOT a fitted parameter:
no announcement date in the data was used to choose it, and it is
not tuned after seeing numbers.

**Stated risks (disclosed, not hidden).**
- The true announcement lag varies: ad-hoc changes (bankruptcies,
  acquisitions) are announced on shorter notice, quarterly
  rebalances on the standard notice. Where the true announcement
  is LATER than A, entry at A+1 is before the announcement — the
  trade still holds through the announcement and the run-up, so
  the error is dilution, not leakage. Where the true announcement
  is EARLIER than A, entry misses part of the run-up — again
  dilution, not leakage. The reconstruction can dilute the signal;
  it cannot leak the future, because entry never uses a price or
  fact dated after entry.
- The reconstruction cannot be verified from the available data:
  announcement dates are not in the Wikipedia table and no
  S&P DJI press-release feed is in hand. The run agent does NOT
  go and fetch announcement dates to "fix" the reconstruction —
  that would be a different design. A spot-check of a small
  sample against public S&P DJI announcements may be reported
  as a diagnostic only; it changes nothing in the rule.
- **If the reconstruction cannot be built** (e.g. no trading
  calendar can be constructed, §3.3), the test is BLOCKED, not
  run on an effective-date-only fallback. There is no silent
  fallback: the effective-date-only variant is a different
  hypothesis and would need its own pre-registration.

### 2.2 The deletion leg — TRADED ONLY UNDER FEASIBILITY RULES

**The problem.** Many deletions are acquisitions: the removed
stock is being bought out, its price is pinned to the deal price,
it often stops trading at or before the effective date, and
shorting a to-be-acquired name is dangerous and frequently
infeasible (borrow dries up, halts, delisting).

**The frozen choice.** The short deletion leg is traded ONLY for
deletions passing ALL of these feasibility rules (§5.4):
1. The `Reason` field is non-empty AND contains none of the
   acquisition/merger keywords (frozen list §5.4) — this removes
   the acquisition-driven deletions, which are 160 of the 337
   in-window deletions (verified §3.1).
2. Yahoo daily bars exist for the removed ticker on EVERY
   trading day in [entry, exit] — a missing bar anywhere in the
   hold window means skip, recorded, never filled at a
   neighbouring price.
3. No-pyramiding (§5.5).

Deletions failing any of these are skipped and recorded with the
reason. The additions leg has no reason filter (additions are
live public companies by construction) but is subject to the
same price-data rule.

**What is NOT claimed.** Borrow availability cannot be verified
from Yahoo price data. The backtest assumes a short is available
where price data is continuous through the hold window. That is
an assumption, stated here, not a verified fact. A pass does not
claim borrow was available; borrow is a Phase-2 execution check
before any paper claim, alongside the broker question. If the
short leg is what carries a pass, the run report must say so
plainly so the borrow question is not buried.

**Why not additions-only?** The two-sided construction is the
hypothesis: index demand pushes additions up AND deletions down
in the same window. An additions-only long leg would be a
long-only momentum bet on recent index entrants, confounded with
market drift — exactly what the guardrail (§0) says a positive
must rule out. The feasible-deletions short leg is what makes
the test a reconstitution test rather than a long-only drift
test. Per-leg gate scores are reported as diagnostics (§8.4) so
a pass carried by one leg alone is visible.

## 3. Data sources — grounded in what is already on disk

### 3.1 Index change records — VERIFIED ON DISK 2026-11-30

- **Source:** `arsenal/factor_breadth/data/wiki_sp500_historical.html`
  (1,136,783 bytes, fetched 2026-11-30): Wikipedia "List of S&P 500
  companies" page snapshot. First table is the changes table.
- **Verified 2026-11-30 by parsing the file (not copied from the
  brief):** 414 parseable data rows (412 with 7 cells, 2 with 6);
  columns Effective Date / Added (Ticker, Security) / Removed
  (Ticker, Security) / Reason; dates 1976-07-01 → 2026-10-30.
  Per-year counts match the brief (2010: 11, 2011: 19, 2012: 18,
  2013: 19, 2014: 16, 2015: 29, 2016: 30, 2017: 29, 2018: 23,
  2019: 26, 2020: 20, 2021: 20, 2022: 22, 2023: 17, 2024: 19,
  2025: 21, 2026: 22).
- **In-window (2010–2026) counts, verified 2026-11-30:**
  361 change rows; 340 with an added ticker; 337 with a removed
  ticker; 270 distinct effective dates; max 5 events on one
  effective date (2017-07-26). 160 of the 337 deletions have an
  acquisition/merger Reason (frozen keyword list §5.4) and are
  excluded from the short leg; **177 non-acquisition deletions**
  remain eligible before the price-data rule. Distinct tickers
  in-window: 336 added, 333 removed. 4 deletion rows and 4
  addition rows have an empty Reason; empty-Reason deletions are
  excluded from the short leg (§5.4 rule 1 — feasibility cannot
  be established).
- **Maximum tradeable events before price feasibility: 517**
  (340 additions + 177 non-acquisition deletions). The realised
  pooled trade count will be lower after the price-data rule;
  §7 states the expected range.
- **Reuse from #88:** the roster and change-record methodology
  (Wikipedia revision tables → roster2010.json) is reused where
  stated. The 2010 roster itself is NOT the universe here — the
  universe is the change events, and most event names are NOT in
  the 2010 roster (post-2010 additions, most deletions).

### 3.2 Prices — PARTLY ON DISK, FETCH REQUIRED (pre-signal rules in §6)

- **On disk:** `arsenal/factor_breadth/prices/` — 336 Yahoo daily
  CSVs for the 2010 roster names. Only 38 of the 388 distinct
  added tickers (all years) have a price file. Event names outside
  the 2010 roster do NOT have prices yet.
- **The run agent fetches Yahoo daily OHLC (Open/High/Low/Close/
  Volume) for every distinct event ticker in-window** (336 added +
  333 removed, deduped) plus SPY (trading calendar + benchmark
  diagnostic). Expected failures: delisted/acquired names Yahoo
  has dropped — handled by the §6 skip rules, never by
  substitution or neighbouring-price fills.
- **No price is fetched or used for a signal until the data
  verification log is written** (§12): change-record counts
  re-verified from disk, fetch success/failure per ticker,
  coverage per ticker, trading-calendar construction.

### 3.3 Trading calendar (frozen)

Trading days are the days with a SPY daily bar in the fetched
SPY.csv. If SPY cannot be fetched, the test is BLOCKED (no
fallback calendar — a union-of-tickers calendar would let
single-name halts define trading days). All "Nth trading day"
arithmetic in §5 uses this calendar.

## 4. Universe, window, blocks

- **Universe: the change events themselves.** Every row of the
  changes table with an effective date in-window is a candidate
  event (one long trade if it has an added ticker, one short
  trade if it has a feasible removed ticker — a row can generate
  up to two trades, one per leg, on different tickers).
- **Window: effective dates 2010-01-01 → 2026-10-30.** Dense
  coverage starts ~2010 (~20 events/year). Earlier years are
  sparse (1976–2009 mostly single digits per year) and price
  data is thinner — excluded, not patched. Last tradable event:
  effective date 2026-10-30 (exit at its close; prices must
  extend through it — §6).
- **No warm-up, no in-sample fit.** The rule has no parameter
  estimated from the data: the 5-trading-day lag is a stated
  convention (§2.1), the keywords are a stated list (§5.4), the
  sizing is fixed (§5.3). Every trade in the window is therefore
  an OOS trade by construction. There is no initial-history
  period to exclude.
- **Protocol W blocks (entry-date assignment), fixed boundaries
  computed 2026-11-30 before any signal** (9 equal 683-day spans
  over 2010-01-01 → 2026-10-30):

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
| B9 | 2024-12-17 → 2026-10-30 |

A trade belongs to the block containing its **entry** date.
Expected trades per block ≈ 50–60 at the §7 count.

## 5. Signal construction — the frozen rule

### 5.1 Dates (frozen)

- **Effective date E** = the row's Effective Date if it is a
  trading day on the §3.3 calendar, else the next trading day.
- **Reconstructed announcement date A** = the 5th trading day
  before E on the same calendar.
- **Entry:** open of the trading day after A (call it A+1).
- **Exit:** close of E. The position is held for trading days
  A+1 … E — 5 trading days. No stop, no take-profit, no early
  exit, no extension.

### 5.2 Direction (frozen)

- **Long** the added ticker over [A+1 open, E close].
- **Short** the removed ticker over [A+1 open, E close], subject
  to the §5.4 feasibility rules.
- No other direction, no ranking, no threshold: every eligible
  event trades.

### 5.3 Sizing, costs, gross cap (frozen)

- **Capital:** $10,000.
- **Per-position notional:** $1,000.
- **Maximum 10 concurrent positions** — the slot cap is the
  gross cap: maximum gross exposure $10,000 = 100% of capital,
  inside the 150% gross cap, which is enforced at entry (a trade
  that would take gross above $15,000 is never entered; at
  $1,000/position and a 10-slot cap this cannot bind, and the
  enforcement is stated so the cap is real, not decorative).
- **If more signals fire on a day than slots allow:** rank by
  effective date ascending, then ticker alphabetical; take the
  top 10; the rest are recorded as skipped (slot), not traded.
  (Expected to bind rarely: at most 5 events share one
  effective date, and 5-day holds overlap only across nearby
  effective dates.)
- **Costs:** 0.05% round-trip on notional ($0.50 per position),
  charged at entry, deducted from net P&L.
- **P&L:** from Yahoo OHLC returns only (entry open → exit
  close), never adjusted close as a trade price — the same
  convention as #90 §2.4, so split adjustments in Yahoo's
  series do not distort returns. Long return =
  (close[E]/open[A+1] − 1); short return = −(close[E]/open[A+1]
  − 1). Net $ = $1,000 × return − $0.50.

### 5.4 Deletion feasibility rules (frozen)

A removed ticker is shortable in this test only if ALL hold:
1. **Reason non-empty and not acquisition/merger-driven.**
   Frozen keyword list (case-insensitive substring match on
   the Reason field): `acquir`, `acquisit`, `merger`, `merged`,
   `takeover`, `buyout`, `bought`. Any match → excluded.
   Empty Reason → excluded (feasibility cannot be established).
2. **Full-window price data:** Yahoo daily bars exist for the
   removed ticker on every trading day in [A+1, E]. Any missing
   bar → skip, recorded.
3. **No-pyramiding** (§5.5).

The additions leg is subject to rule 2 (price data) and §5.5
only — no Reason filter.

### 5.5 Dedupe and no-pyramiding (frozen)

- **No pyramiding:** if a signal fires for a ticker already held
  (long or short), skip it and record it. One position per ticker
  at a time. (Matters for the 4 tickers added twice in-window and
  for any ticker added and later deleted inside an overlapping
  hold.)
- **Same-row double trade:** a row generating both a long
  (addition) and a short (deletion) trades both — they are
  different tickers, so no-pyramiding does not apply between
  them.
- **Same ticker, same effective date, two rows:** trade once;
  the duplicate is recorded as skipped.

## 6. Price-fetch and missing-data rules (pre-signal)

1. Fetch Yahoo daily OHLC for every distinct in-window event
   ticker (added + removed, deduped) and SPY, before any signal
   is computed. Record per-ticker fetch success/failure in the
   data verification log (§12).
2. A trade whose entry open or exit close is missing (no Yahoo
   bar, halt, delisting, pre-IPO) is skipped and recorded, not
   filled at a neighbouring price. For the short leg this is
   rule §5.4.2; for the long leg it is the same rule.
3. A fetched price file whose bars do not cover the trade's full
   [A+1, E] window fails the trade under rule 2 — partial
   coverage is not enough.
4. Split days inside a hold: Yahoo OHLC is split-adjusted, so
   open/close ratios are unaffected; the verification log
   spot-checks any split inside a traded hold for a return
   anomaly (a |return| > 50% on a 5-day hold is flagged and
   inspected before the verdict is read).
5. No substitute data source. If Yahoo has no bars for a ticker,
   that ticker's trades are skipped — there is no second price
   vendor in this design.
6. **Blocked, not weakened:** if SPY cannot be fetched (no
   trading calendar, §3.3) or the changes table cannot be
   parsed as verified in §3.1, the test is BLOCKED.

## 7. Power — stated honestly

- **Expected trade count.** Maximum 517 events (340 additions +
  177 non-acquisition deletions). Price-feasibility losses fall
  almost entirely on the short leg (delisted names Yahoo
  dropped) and on a few additions with late listings. At a
  10% overall loss, **expected pooled trades ≈ 450–500**
  (≈ 320–340 long, ≈ 130–160 short). The realised count is
  what it is; the verdict label follows ruler §6 on the
  realised count.
- **Per-trade σ assumption.** A 5-trading-day hold on a single
  name: daily single-name σ ≈ 1.5–2.5%, so 5-day σ ≈ 3–5%.
  Central assumption **σ = 3%**; sensitivity at 2% and 4.5%
  below. (The realised per-trade σ is reported; if it differs
  materially from 3%, the report says so — it does not change
  the verdict, which rests on the realised t.)
- **Power arithmetic (ruler §5: n ≈ ((1.96 + 0.84)·σ/δ)²,
  two-sided α = 0.05, 80% power), for the canonical δ = 0.30%
  per-trade edge:**

| σ | n for 80% power at δ = 0.30% | Expected t at n = 475, δ = 0.30% | Detectable δ at 80% power, n = 475 |
|---|---|---|---|
| 2% | 348 | 3.27 | 0.26% |
| **3%** | **784** | **2.18** | **0.39%** |
| 4.5% | 1,764 | 1.45 | 0.58% |

- **Honest reading.** At the expected n ≈ 450–500 the design
  is **marginally powered for the canonical 0.30% edge**: it
  detects a ≥ ~0.4% per-trade edge at 80% power at σ = 3%, and
  a true 0.30% edge would clear t ≥ 2.0 in expectation
  (expected t ≈ 2.2) but with substantial sampling variance —
  roughly a coin flip on the t-bar at σ = 3%, comfortable at
  σ = 2%, unlikely at σ = 4.5%. The design cannot manufacture
  more events: index changes happen ~20 times a year, and
  splitting one event into many trades is not justified and is
  not done.
- **How the verdict is judged under the power rule.** Ruler §6
  as written: a fail at **≥ 150 pooled trades is NULL**
  (powered); a fail at **< 150 pooled trades is INCONCLUSIVE**
  (underpowered). At the expected n ≈ 450–500 a fail is NULL.
  That label is read with the caveat above: a NULL at this
  power rules out a ≥ ~0.4% per-trade edge, not a 0.30% edge.
  The report states the detectable-edge floor alongside the
  label so a NULL is not over-read as "no edge of any size".
  If price-fetch failures cut the realised count below 150,
  the verdict is INCONCLUSIVE however the numbers read.

## 8. Test protocol — Protocol W + Ruler v2

### 8.1 Gate

Primary verdict under **Protocol W + Ruler v2**
(`design/ruler_v2.md`, revised C10 in force): 9 OOS blocks (§4),
all binding checks from ruler §1 apply — pooled OOS return > 0%;
beats random (seed 42 matched + 5-seed median reported, §8.2);
avg gross/trade > cost (0.05%); ≥ 30 pooled trades; max DD
≤ 15%; HHI ≤ 0.08 AND month/quarter close shares ≤ 25%/40% ex
window-end (denominator guard §2.2, marginal-exceedance
adjudication §2.3); literal C10 diagnostic only; net > 0 in
≥ 5/9 blocks; **t ≥ 2.0 on the mean per-trade NET OOS return —
binding and primary** (ruler §1.9); bootstrap 95% CI alongside
(10,000 resamples, seed 42); fragility F = 0 over V1–V6 (V4 =
tighter concentration HHI ≤ 0.06, month ≤ 20%, quarter ≤ 32%).
Per-trade net $ recorded for every trade. Sharpe reported as a
diagnostic, not binding. Month breadth ≥ 12 (§8.3) is an
additional binding bar.

### 8.2 Random baseline (check 2, frozen)

Matched random: the **same traded events** (same tickers, same
entry/exit dates), but each trade's direction assigned at random
(50/50 long/short) — seed 42 is the binding comparison; the
5-seed median over seeds {42, 7, 123, 2024, 555} is reported so
a seed artefact is visible. This isolates the leg direction's
edge from event timing: the random baseline keeps the event
timing and the sizing stack identical and randomises only
direction. (Distinct from the §9 placebo, which randomises
timing and keeps direction.)

### 8.3 Temporal spread — what is measured (ruler + event-specific)

The Ruler v2 concentration checks apply exactly as written.
In addition, this test reports:

1. **Month breadth (binding):** fewer than 12 distinct calendar
   months with trades → FAIL (the sample is one season, not a
   strategy). Same bar as #90 §6.1. Expected to pass trivially
   (~270 distinct effective dates across 17 years).
2. **Largest single-effective-date share (diagnostic):** share of
   pooled net P&L from trades sharing one effective date —
   the natural episode unit here, since same-date changes are
   one rebalance decision. Reported, not binding; the binding
   concentration read is the ruler's month/quarter close
   shares.
3. **C10 episode share, pooled** (diagnostic, ruler §2.1), with
   its per-leg breakdown.
4. **Per-leg gate scores (diagnostic):** the long-additions leg
   and the short-deletions leg scored separately under the
   ruler's checks, so a pooled pass carried by one leg alone
   is visible — and so a pooled fail that hides a passing leg
   is visible too (a passing leg alone is a diagnostic, not an
   admission: the admitted unit is the frozen two-leg rule).

### 8.4 §5.3 reading — pre-registered expectation

- **Literal C10 is expected NOT to be structurally inflated
  here.** Holds are 5 trading days, at most 5 events share one
  effective date, and typically 1–3 positions are open at once
  — the always-invested, ~40-overlapping-position structure
  that broke literal C10 for #87/Control A2 is absent. If
  literal C10 fails, it is a real overlap finding, reported as
  a diagnostic (not binding under the revised ruler).
- **Month/quarter close shares may be lumpy for a real reason:**
  changes cluster at quarterly rebalances (March/June/
  September/December), so one rebalance month can carry a
  large share of closes. That is the concentration the (b)/(c)
  bars exist to catch: an exceedance **> 5pp over its bar
  fails regardless of the anchor** (ruler §2.3); a marginal
  exceedance (≤ 5pp) goes to the block-shuffle anchor (§8.5).
  The pre-registered expectation is that (b)/(c) are the
  binding concentration read for this test, and that a fail
  there means the return rode one rebalance, not the
  reconstitution effect.
- **Denominator guard applies** (ruler §2.2): if |pooled net
  P&L| < $500, the (b)/(c) shares and literal C10 are not
  adjudicable and the concentration check is not read.

### 8.5 Block-shuffle anchor

Run ONLY to adjudicate a marginal concentration exceedance,
per ruler §2.3 (12-month blocks, 200 shuffles, same engine;
24-month sensitivity; denominator guard applied to the anchor
shares). Reported with its guarded distribution (median, p95)
alongside the verdict when run.

### 8.6 Fragility (Protocol R, ruler §4)

V1 cost stress 0.30%, V2 half costs, V3 DD 25%, V4 tighter
concentration (HHI ≤ 0.06, month ≤ 20%, quarter ≤ 32%), V5
6 blocks (≥ 4/6 positive), V6 random median of seeds
{42, 7, 123}. A pass with F > 0 is fragile and earns
second-window validation (Protocol L), not admission. A robust
pass needs base pass AND F = 0.

### 8.7 Falsification criteria — what kills it

- **t < 2.0 on mean per-trade net with n ≥ 150 pooled trades
  → NULL.** The announcement→effective drift carries no
  tradeable edge at this power, on this design. Index
  reconstitution is closed as a lens.
- **Any binding Ruler v2 check fails → FAIL**, labelled NULL
  or INCONCLUSIVE per ruler §6. The verdict line names the
  failing checks.
- **Month breadth < 12 → FAIL on temporal concentration**
  (§8.3.1), even if the ruler checks pass.
- **Thresholds are never lowered after seeing numbers** — not
  the 5-trading-day lag, not the keyword list, not the
  $1,000 notional, not the 25%/40% bars.

## 9. Placebo control — the deciding instrument (binding void)

**Event-date shuffle placebo (binding).** The claim is an
event-TIMING claim: the drift lives in the days between
announcement and effective date. The placebo randomises only
timing and keeps everything else fixed:

- For each of 200 permutations (seed 42): assign every traded
  event a random effective date drawn uniformly from the
  trading days in the window (2010-01-01 → 2026-10-30),
  keeping the ticker, the leg/direction, and the 5-trading-day
  hold construction (A = 5th trading day before the shuffled
  E, entry open A+1, exit close shuffled E). Recompute returns
  with the same sizing and costs. Placebo trades with missing
  price bars are skipped under the same rule as real trades
  (§6.2) and recorded.
- **VOID if any trigger fires:**
  - **V-1:** real pooled return ≤ placebo median pooled return.
  - **V-2:** median placebo pooled return ≥ 50% of the true
    pooled return.
  - **V-3:** placebo t ≥ 2.0 in ≥ 5% of the 200 permutations.
- A void is neither a pass nor a fail — the test is discarded
  as an artefact and redesigned. The void supersedes the gate
  verdict (the #90/#93 precedent). The placebo is computed on
  the traded event set and reported in the result file with the
  permutation count, the seed, the median/p95 placebo return
  and t, and the share of permutations with t ≥ 2.0.

**Why this placebo can fire — the #98 disclosure, honoured.**
A shuffle whose return readouts are vacuous by construction
(e.g. a shuffle that produces zero trades, or one whose
returns are zero by construction) cannot be the deciding
instrument. This placebo is not designed that way: each
permutation books genuine 5-day holds of the same stocks at
random dates, so placebo returns are real market returns over
random 5-day windows — they can be positive, can exceed the
real return, and can clear t ≥ 2.0 by chance. Triggers V-1
and V-2 fire on RETURN as well as on t (V-3 fires on t), so
the placebo can void the test on the return itself, not only
on significance. If the real return is just market drift over
5-day holds, the median placebo return will match it and V-1
or V-2 will fire — which is exactly what the guardrail (§0)
requires a positive to rule out.

**What the placebo does NOT test.** It preserves leg
direction, so it does not test whether long-additions /
short-deletions is the right direction — that is check 2's
job (§8.2). It tests timing only: is the drift tied to the
true effective dates, or would any 5-day hold of these stocks
do as well?

## 10. Benchmark (check 3, non-binding)

- **Benchmark:** cash, 0% (ruler §3 — hedged /
  market-neutral). Reported, never a fail on its own.
- **Diagnostic alongside:** buy-and-hold SPY over the window,
  and the equal-weight buy-and-hold of the added tickers from
  entry to window end — reported so a long-only drift reading
  is visible. Neither can fail the test on its own.

## 11. Validation and the paper bar

- **Second-window validation (Protocol L) is required before
  any paper claim:** a pass on 2010–2026 alone is a candidate,
  not an admission.
- **Honest constraint, stated now:** Protocol L's three
  non-overlapping windows cannot be taken straight from the
  design doc's 2008–2013/2014–2019/2020–2026 split, because
  this test's data starts in 2010 and the pre-2010 change
  record is too sparse (~53 events, 1976–2009) and too
  price-thin to serve as a full second window. The validation
  design is therefore settled AT LANDING TIME, before the
  validation run — the live options are (a) three
  non-overlapping sub-windows of 2010–2026 fixed then, or (b)
  a forward window on post-2026 changes once enough have
  accumulated. No validation window is fixed here, and none
  is run under this document.
- **The paper bar is unchanged:** pass under at least two
  protocols AND survive second-window validation. Nothing has
  cleared it.

## 12. Required outputs — what the run must record

- Data verification log, written BEFORE any signal is computed:
  change-record counts re-verified from disk; per-ticker fetch
  success/failure; price coverage per ticker; trading-calendar
  construction (SPY bars); split-day spot-checks for any split
  inside a traded hold.
- Per-trade list: ticker, leg (long-addition / short-deletion),
  change-row effective date, reconstructed announcement date A,
  entry date/open, exit date/close, Reason field, feasibility
  flags, net $, net %. Per-trade net $ is mandatory (ruler §1.9).
- Event list: every in-window change row with its tickers,
  Reason, traded/skipped status and skip reason (acquisition
  keyword, empty reason, missing price, already held, no slot,
  after last tradable date).
- Temporal-spread report: C10 episode (pooled, per-leg),
  largest-month/quarter close shares (with and ex window-end),
  month breadth, largest single-effective-date share, per-leg
  gate scores.
- Placebo results: permutation count, seed, median/p95 placebo
  return and t, share of permutations with t ≥ 2.0, void
  triggers evaluated.
- Random baseline: seed-42 return and t, 5-seed median.
- Summary `.md` + `.json` following the project's result-file
  conventions, and an ARSENAL.md entry as Test #100. (The
  parent handles the landing; the run agent writes the
  result files only.)
- Run log: verification steps, any skipped events/trades with
  reasons, any dropped items with reasons.

## 13. Decision log

- **2026-11-30 (design agent, before any signal):** design
  written and frozen. Track B of the strategy improvement
  plan; test #100. Window 2010-01-01 → 2026-10-30 (effective
  dates); blocks B1–B9 fixed in §4. Announcement reconstructed
  as 5th trading day before effective (§2.1 — S&P DJI standard
  ~1-week notice, stated convention, not fitted); entry open
  A+1, exit close E, 5-trading-day hold. Both legs traded;
  deletions only under the §5.4 feasibility rules (non-empty
  non-acquisition Reason + full-window price data); borrow
  assumed, disclosed as a Phase-2 check (§2.2). $1,000
  notional, max 10 concurrent (gross ≤ 100% of $10k capital,
  150% cap enforced). Costs 0.05% round-trip. No pyramiding.
  Random baseline = same events, directions randomised
  (§8.2). Benchmark = cash 0% (non-binding), SPY B&H
  diagnostic. Placebo = event-date shuffle, 200 perms, void
  triggers V-1/V-2/V-3 (§9). Power stated honestly in §7:
  expected n ≈ 450–500, marginally powered for a 0.30% edge
  at σ = 3% (detectable floor ≈ 0.39%); verdict label per
  ruler §6 on the realised count. §5.3 reading pre-registered
  (§8.4): literal C10 not structurally inflated; (b)/(c) the
  binding concentration read; rebalance-month lumpiness is a
  real finding if > 5pp over bar. Protocol L validation
  constraint stated (§11): pre-2010 data too sparse for a
  full second window; validation design settled at landing.
- **2026-11-30 (design agent, before any signal):** data
  inventory verified from disk before writing (§3): wiki
  snapshot 1,136,783 bytes; 414 parseable change rows,
  1976-07-01 → 2026-10-30; in-window 361 rows, 340 additions,
  337 deletions, 160 acquisition/merger-driven deletions,
  177 non-acquisition deletions, 270 distinct effective dates,
  max 5 events on one date; roster2010.json 500 tickers;
  336 price CSVs on disk, only 38 of 388 distinct added
  tickers covered — run agent fetches the rest per §6. No
  signal computed under this document.

---

*Design only. No test runs under this document until the run is
dispatched with this file as its brief. Any change to a
threshold, rule, date, or window after the run starts is a new
test, not a revision.*
