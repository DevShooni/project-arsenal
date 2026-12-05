# Step 3 — Pooled long-history trend + cross-sectional carry basket — pre-registration

**Status: DESIGN ONLY. No test has run under this document. Nothing here was
tuned on numbers, because there are no numbers yet. The §8 decisions were
resolved by the user 2026-11-29 (see §8) and the Phase A run is dispatched
as test #87.**

**Step 3 of the new direction** (user chose "all three, in that order,"
2026-11-29): (1) ruler fix + put-write retest — complete (Ruler v2 + test
#84); (2) text/informational edge — test #85, dictionary leg landed as a
powered NULL; (3) this test. Price-only, 3–12 asset, short-window testing
is CLOSED as a lens. This test is the sanctioned successor to two closed
questions: trend at 3–12 assets (never tested at breadth) and carry at
2 pairs / 2+2 legs (test #78 / #79).

**Test number:** to be assigned at dispatch (the LLM leg is test #86, so
this is expected to be test #87). The design does not depend on the number.

## Guardrail — one sentence per leg

**Trend leg.** If this comes back positive, it rules out that time-series
trend following has no edge at real breadth — that the failures at 3–12
assets were a breadth problem (too few markets for the pooled sample to
detect a real per-trade edge, and too concentrated for any one market's
regime to wash out), not a signal problem. A positive result with power
would be the first evidence in this arsenal that trend works when the
panel is wide enough. A powered negative closes trend as a lens at
breadth, not just at 3–12 assets.

**Carry leg (FX).** If this comes back positive, it rules out that the
carry premium is unharvestable at realistic scale — that test #78's
failure (carry exists at +0.20%/trade but is dwarfed by spot noise) was
a breadth problem (7 currencies, 2+2 legs, 90 trades), not a premium
problem, and that a wide cross-sectional basket diversifies the spot
noise enough for the premium to show. A powered negative closes carry
as a lens at breadth.

**Carry leg (commodities, gated).** If this comes back positive, it rules
out that roll yield is unharvestable — that the test #79 block was only
a data problem, and the premium shows once the futures curve is actually
observable. A powered negative, on real curve data, closes the
roll-yield family for good.

## 0. Context — what this test is and is not

**What it is.** One test with two legs (three sleeves in Phase B), judged
as a combined portfolio AND per leg, under Protocol W + Ruler v2:

- **Leg 1 — trend:** time-series momentum (trailing 12-month return) on
  a 40-market daily panel, 2010 → 2026, long/short per market on its own
  trend, inverse-vol sized, monthly rebalance. Pooled across markets for
  power — the breadth this arsenal has never had.
- **Leg 2 — carry:** cross-sectional, long high-carry / short
  low-carry, in two sleeves:
  - **2a FX carry** (runnable now): 10–14 currencies on FRED 3-month
    rates, long top 3 / short bottom 3 vs USD, monthly rebalance — the
    breadth version of test #78.
  - **2b Commodity backwardation** (GATED — see §1): test #79's design
    verbatim, long top 2 backwardated / short bottom 2 contangoed of
    GC/SI/CL/HG/NG on the two-month futures curve.

**What it is not.** Not a re-test of anything already decided:

- Not B7/B11 cross-sectional momentum (4h crypto, long-only ranking —
  tested, rejected on concentration). Leg 1 is time-series (each market
  on its own trend), daily, 40 markets, long/short.
- Not test #78 at a different lag/threshold/leg count. Leg 2a changes
  the structure (breadth: 7 → 10–14 currencies, 2+2 → 3+3 legs, 90 →
  ~1,000 trades) — the sanctioned successor per #78's own "what would
  change our mind" (a different structure, not a different parameter).
- Not test #79 re-probed on free data. Leg 2b runs only on a keyed
  source (§1). No curve is fabricated, proxied, or reconstructed from
  front-month + spot.
- Not an ARGUS variant. No HMM governor, no Sharpe meta-allocator, no
  Kelly sizing — §4 states what is banned and why, from the ARGUS
  diagnosis.

**The combined portfolio is the primary verdict, per risk-split variant (§4.4.3).** The two legs are
different return sources (trend vs carry) combined at fixed risk
weights — the portfolio-of-algos structure the whole project is building
toward. Three risk splits are pre-registered and each is judged as its
own combined portfolio, so the verdict can be filtered by risk split.
Per-leg verdicts are reported alongside (same gate, same ruler)
so a combined pass or fail can be decomposed, not swept.

## 1. THE DEPENDENCY — commodities data gates half the carry leg (read first)

**Phase A runs now. Phase B waits on the user. Nothing in Phase A waits
on Phase B.**

Test #79 probed 8 free sources from this VM and none yields a usable
two-month futures curve: Yahoo expired contracts 404; Nasdaq Data Link
CHRIS 403 without a key; Stooq timeout (front-month only anyway); CME
403, IP blocked for suspected scraping; Barchart 403; Investing.com
Cloudflare 403; TurtleTrader ends Dec 1999; the Hugging Face sample is
4 commodities, 38–60% flat bars, future-dated rows, full catalog paid.
The full probe is in `framework_b/results/commodity_backwardation_b.md`
§2. **Do not re-probe free sources in this run.**

**What unblocks Leg 2b (a human step, not a code step):** the user
provides access to a keyed source. Recommended, verified 2026-11-29
(Claude review + Moose's own live check): **Databento, CME Globex
MDP 3.0** — covers CME, CBOT, NYMEX and COMEX, so all 5 commodities
(GC/SI/HG on COMEX, CL/NG on NYMEX); history from 6 June 2010;
usage-based historical pricing from $0.50/GB with no subscription,
$125 free credits for a new account (expire 6 months after signup).
A daily front+second-month pull on 5 symbols over 17 years is a few
MB, so it will likely cost nothing out of the credit. Note the history
starts 6 June 2010, not 1 Jan 2010, so Leg 2b's window would start
then. Alternatives: CME DataMine, or a broker paper account with
futures data. **Nasdaq Data Link / Quandl CHRIS is NOT a viable
source — it was deprecated in Sep 2024 (Nasdaq confirmed it is no
longer updated, no alternate feed; the API returns 410 Gone), so it
is struck from this design.** **No agent signs up for anything,
requests any key, or creates any account.** The signup goes to the
user, at the commodities data source, only if and when he decides to
unblock Leg 2b — he decided 2026-11-29 to skip it for now (§8).

**How the gating works, pre-registered:**

- **Phase A (runnable now):** Leg 1 (trend) + Leg 2a (FX carry),
  combined at equal risk weights, judged pooled under Protocol W +
  Ruler v2. Its verdict stands as its own record.
- **Phase B (gated):** when the keyed source is provided, Leg 2b
  (commodity backwardation) is added as a third sleeve at equal risk
  weight (1/3 each), and the three-sleeve portfolio is judged pooled
  under the same ruler. The Phase A verdict is NOT overwritten or
  re-run — Phase B is a new, separately recorded verdict on the
  three-sleeve portfolio.
- **If the keyed source never arrives:** Leg 2b stays BLOCKED, not
  rejected, exactly as test #79. The roll-yield family remains
  untested, not falsified. Phase A's verdict is unaffected.
- **Data the keyed source must supply (stated now, so the signup goes
  to the right place):** daily settlement prices for the front-month AND
  second-month contract for each of GC, SI, CL, HG, NG, covering as
  much of 2010-01-01 → 2026-11-27 as the source holds. If the source's
  history starts later than 2010, Leg 2b runs on its available window
  and is judged on its own pooled sample (with the UNDERPOWERED flag
  if < 150 trades) — it does not hold up Phase A, and it does not
  borrow Phase A's window.

## 2. Data sources — grounded in what is actually fetchable

### 2.1 Trend leg — Yahoo Finance daily bars (VERIFIED pattern)

Yahoo daily bars are the project's workhorse source (used in rounds 7,
11, 13, #77, #78, #82, #83, #85): `query2.finance.yahoo.com/v8/
finance/chart/{SYM}` returns daily OHLC + volume. **Raw closes only,
never adjusted close** — the round-11 rule, kept ever since (anchors
verified on every fetch: AAPL $75.09, SPY $324.87 on 2020-01-02).
Dividends are therefore excluded by design; the trend signal is a
price-return signal, the same basis as every test since round 11.

**Symbols:** the 40-market universe in §3. All are standard Yahoo
symbols with multi-year histories. FX pairs are the Yahoo `=X` series
(EURUSD=X etc.) — **known quirk, pre-registered:** Yahoo FX bars are
date-shifted (Fridays labelled Sunday, per test #77); bar-index maths
is unaffected, and no date-label arithmetic is used anywhere in this
test. Crypto is Yahoo `BTC-USD` / `ETH-USD` / `SOL-USD` (daily bars
from 2014 / 2017 / 2020); the Binance.US public klines used in rounds
1–16 are the fallback if a Yahoo crypto series fails to fetch.

**Fetch rule (pre-registered):** fetch all 40 symbols before any signal
is computed. Record the exact symbol list, bar counts, and first/last
dates. A market qualifies only if it has ≥ 252 trading days of history
before its panel-entry date (§3). **The run does not proceed if fewer
than 30 markets qualify** — that is a data failure, reported as
BLOCKED, not a thinner test run on 12 markets. No symbol is replaced
after seeing its returns.

### 2.2 FX carry leg — FRED OECD MEI 3-month rates (VERIFIED, test #78)

FRED OECD MEI 3-month interbank rates, monthly, **free, no key**
(`fredgraph.csv`), resolved by test #78: all 7 currencies fetched
2026-11-29. Series used (OECD MEI `IRSTCI01…M156N` family): USD, EUR,
GBP, JPY, CHF, AUD, CAD verified; NZD, SEK, NOK, MXN, KRW to be
fetched at run time under the same family. **Two-month publication
lag, verbatim from #78:** the rebalance in month *m* uses the
observation dated the 1st of month *m−2*. EUR carry-forward rule from
#78 is retained if any series stops early (carry the last observed
rate forward; record it; run the #78-style sensitivity check with the
ECB deposit facility rate as the alternative EUR value and report
whether any selection changes).

**Known failed probes (do not re-probe):** Swiss code
`IRSTCI01CHEM156N` 404 (correct: `…CHM156N`); `IRSTCI01DEUM156N`
404; `ECBESTER` 404.

### 2.3 Commodity carry leg — keyed source only (GATED, §1)

No free source. See §1 for the gating and the exact data requirement.

### 2.4 NOT sources (established, do not re-probe in this run)

- Any free source from the #79 probe table (Yahoo expired contracts,
  Nasdaq CHRIS without a key, Stooq, CME public endpoints, Barchart,
  Investing.com, TurtleTrader, the Hugging Face sample).
- Front-month continuous prices (GC=F etc.) as a curve proxy — they
  supply ONE leg of the curve and are usable for the trend leg's price
  series only, never for roll yield.
- Adjusted closes anywhere in this test.

## 3. Universe — 40 markets, chosen on power and breadth grounds

### 3.1 Trend leg — 40 markets, daily, 2010-01-01 → 2026-11-27

| Asset class | Markets (Yahoo symbol) | Count |
|---|---|---|
| US equities | SPY, QQQ, IWM, DIA | 4 |
| US sectors | XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY | 9 |
| International equities | EFA, EEM, VEA, VWO | 4 |
| Bonds / rates | TLT, IEF, HYG, LQD, AGG, TIP | 6 |
| Real assets | VNQ, GLD, SLV, USO, UNG, DBC, DBA, GDX | 8 |
| FX majors | EURUSD=X, GBPUSD=X, USDJPY=X, USDCHF=X, AUDUSD=X, USDCAD=X | 6 |
| Crypto | BTC-USD, ETH-USD, SOL-USD | 3 |
| **Total** | | **40** |

**Asset-class grouping for the §5 concentration check (pre-registered, added 2026-11-29 on review):** US equities and US sectors count as ONE class — "US equities incl. sectors", 13 markets — for the largest-asset-class bar. The 9 sector ETFs are sub-components of the same market-cap-weighted index and move together in a macro trend, so tallying them separately would let combined US-equity-beta exposure exceed 50% while each bucket passes — the same shape of error as the per-ticker vs pooled episode bug. Every other class follows the table above.

**Why this universe.** It is the widest panel this project can build from
sources already proven fetchable — every symbol above is a standard Yahoo
daily series, and the equity/bond/commodity ETFs in it are the same names
the sector, rotation, and B-track tests already fetched. It spans seven
asset classes so that no single market's regime decides the test (the
failure mode of every 3–12 asset test: one alt-season, one gold bull
run, one NATGAS spike). 40 markets is the breadth the Claude critique
asked for (30–50+) and the user direction ordered.

**Panel-entry rule (pre-registered, no survivorship fabrication).** The
37 non-crypto markets all have Yahoo daily history from before 2010, so
the panel is balanced from 2010-01-01. Crypto enters at inception + 252
trading days of history: BTC-USD (data from 2014), ETH-USD (2017),
SOL-USD (2020). A market that has not yet accumulated 252 bars is
simply absent from the panel — it is not backfilled, proxied, or
assumed. The exact entry date per crypto market is recorded at fetch
time. No market is added or dropped after its returns are seen.

**Minimums (pre-registered gates on the run itself).** ≥ 30 markets
must qualify under §2.1 or the run is BLOCKED (data failure, not a
thinner test). Each qualifying market must have ≥ 252 bars before
panel entry. If a symbol fails to fetch, it is recorded as excluded
with the fetch error — and the run proceeds only if ≥ 30 remain.

### 3.2 FX carry leg — 10–14 currencies

Target set, all vs USD: G10 — USD, EUR, GBP, JPY, CHF, AUD, CAD, NZD,
SEK, NOK — plus MXN and KRW where FRED OECD MEI 3-month rates exist.
(#78 verified 7 of these; the remaining 5 are fetched under the same
series family at run time.) **Minimum: ≥ 10 currencies must qualify**
with a complete rate series (allowing the #78 EUR carry-forward rule)
or the FX carry leg does not proceed. The exact qualifying set is
determined at fetch time, recorded before any P&L is computed, and is
not adjusted after seeing selections.

### 3.3 Commodity carry leg — 5 commodities (GATED, §1)

GC, SI, CL, HG, NG — the #79 universe, unchanged. Runs only on the
keyed source, on whatever window that source covers.

## 4. Signal construction — the rules, fixed before running

### 4.1 Leg 1 — trend: trailing 12-month time-series momentum

- **Signal (per market, per month):** trailing 252-trading-day total
  price return, computed on raw closes at the month-end close.
  `r_252d > 0` → long; `r_252d < 0` → short; `r_252d = 0` (measure
  zero) → flat. No threshold, no z-score, no cross-sectional rank —
  the signal is the sign of each market's own 12-month return. This
  is the canonical time-series momentum rule (Moskowitz–Ooi–Pedersen
  12-month); it is chosen because it is the standard, not because it
  was fitted to anything in this arsenal (no 12-month rule has ever
  been run here — B-track momentum was 20–30d cross-sectional).
- **Rebalance:** first trading day of each calendar month, on the
  close. Positions are held until the signal flips — there is no fixed
  hold and no max-hold cap (monthly cadence + a 252d signal makes a
  max-hold arbitrary). A flip closes one trade and opens the next;
  trade accounting is round-trip (entry → exit), per-trade net $ and
  net % recorded (Ruler v2 §1.9).
- **Costs:** 0.05% round-trip on traded notional for ETF/FX/commodity
  legs; 0.10% for crypto legs (Protocol W realistic costs, Ruler v2
  §1 check 4). Costs are charged on the notional that actually turns
  over (a market whose signal does not change pays nothing that month).
- **P&L basis — bonds/rates sleeve (pre-registered, user decision
  2026-11-29):** total return. Trades are entered and exited at raw
  closes (the round-11 rule stands — adjclose is never a trade
  price), but a trade's P&L accrues the distributions: for a holding
  period, total return = adjclose_exit / adjclose_entry (Yahoo
  adjusted close), so the coupon is earned by longs and paid by
  shorts, as in a real account. The signal above stays on price
  return (raw closes) — only the P&L measurement changes. All other
  sleeves stay price-only (dividend yield 0–2% of return — a small,
  accepted simplification, stated here).
- **Benchmark (non-binding, Ruler v2 §3):** equal-weight buy-and-hold
  of the traded panel. Reported, never a fail on its own. The trend
  leg is long/short by construction, so cash (0%) is the natural
  benchmark for the hedged portion; both are reported.

### 4.2 Leg 2a — FX carry: cross-sectional, 3+3 legs

Verbatim from test #78 except breadth and leg count (the structure
change #78's own write-up sanctions):

- **Signal:** lagged FRED OECD MEI 3-month rate, 2-month publication
  lag (rebalance in month *m* uses the observation dated the 1st of
  month *m−2*). Rank qualifying currencies by rate.
- **Selection:** long top 3 foreign / short bottom 3 foreign vs USD,
  monthly rebalance on the first trading day, 1-month hold as a monthly
  roll (all legs closed and reopened — same trade definition as #78).
  If a side has fewer than 3 qualifiers, hold fewer; if a side has 0,
  that leg is cash that month — no forced position.
- **Carry accrual:** daily at (i_f − i_USD)/360, ACT/360, exactly as
  #78. Carry and spot components are decomposed and reported
  separately (the #78 decomposition is the finding: carry +4.50pp vs
  spot +1.81pp).
- **Costs:** 0.05% on net weight change (turnover formula, per #78's
  pre-run correction — a leg that stays selected costs ~0 extra at the
  roll).
- **Benchmark (non-binding):** cash, 0% (hedged carry portfolio).

### 4.3 Leg 2b — commodity backwardation: test #79 verbatim (GATED)

- **Signal:** roll yield at each monthly rebalance,
  `roll = (front − next) / front`, on settlement closes of the
  front-month and second-month contracts.
- **Selection:** long top 2 by roll (most backwardated) / short bottom
  2 (most contangoed); equal weight within each leg; dollar-neutral
  (50% long / 50% short of capital, gross 1.0x). If a side has no
  qualifier, that side holds cash — no forced short into
  backwardation.
- **Rebalance:** first trading day of each calendar month, on the
  close; 1-month hold.
- **Costs:** 0.05% on traded notional (Protocol W realistic futures
  cost — NOTE: #79's design said 0.30% because it was a Gate B test;
  this test judges under Protocol W, so the realistic cost applies,
  and the 0.30% level is retained as fragility variation V1).
- **Benchmark (non-binding):** cash, 0%.
- **Unmodelled (stated in advance, as in #79):** borrow costs on the
  short leg, storage/insurance, roll execution (assumed filled at
  settlement), margin. A pass is a ranking/carry result, not a
  tradeable admission, until those are modelled.

### 4.4 Sizing — per-sleeve-type, from the ARGUS diagnosis (read before the run)

**The governing finding (ARGUS, test #70).** One uniform sizing rule
across sleeves with different return characteristics does not fail
uniformly — it fails differently per sleeve, and each failure hides
the others:

- **A3 (no-Kelly) −26.53% vs A0 −1.49%:** the quarter-Kelly cap was
  the only thing standing between the portfolio and the momentum
  sleeve's −66% standalone return. Sizing saved the portfolio from M
  — and in doing so killed everything else.
- **Kelly zeroed M and V outright.** f_M = 0 for every month Sep 2024
  → Nov 2026; f_V = 0 after May 2025. All three sleeves were zero on
  41% of OOS days, 100% in Jun–Nov 2026.
- **Kelly wrong-footed F.** In the 15 months F was ON, standalone F
  summed to −0.87%; in the 12 OFF months, +4.84%. The biggest wins
  (Mar 2025 +4.28%, Oct 2024 +1.73%) were OFF months; the biggest
  loss (Apr 2025 −3.37%) was ON. A trailing-126d-mean Kelly fraction
  turns a sleeve ON after it has done well and OFF after badly — and
  F's returns mean-revert at monthly scale, so the allocator
  structurally buys after strength and sells after weakness on a
  signal where that is backwards. **This will happen to ANY
  mean-reverting sleeve sized off its own trailing performance.**
  (Operating note, carried forward from the ARGUS decomposition.)
- **V's Kelly went to zero off a single warm-up trade** (Jul-2-2024,
  the only V trade taken; Sep/Oct/Nov entries skipped on eff_V = 0
  after its loss). A trailing-mean Kelly fraction off too few trades
  is noise, not a signal about whether the sleeve works. The 0.677
  shrinkage scales the estimate but adds no information. **A sizing
  estimate's history bar must scale with trade frequency: a monthly
  sleeve needs far longer than 126 days to estimate from.**

**The sizing rules for this test, derived from the above (all fixed
before the run):**

1. **NO performance-based sizing anywhere in this test.** No Kelly
   fraction (full, quarter, or shrunk), no trailing-mean scaling, no
   trailing-Sharpe allocation, no "turn the sleeve up after it wins."
   This is a hard ban, not a parameter choice. The F-mistiming
   mechanism (trailing performance → wrong-footed on mean-reverting
   sleeves) and the V single-trade mechanism (trailing mean off too
   few trades = noise) are both pre-empted by construction. Since
   this design uses no performance-based sizing at all, the
   history-bar question is moot by construction — stated here so a
   future reader does not reintroduce it.
2. **Per-sleeve-type sizing, matched to return type:**
   - **Trend leg (trending, slow, many trades):** inverse-63d-vol
     position sizing per market (risk-parity within the sleeve),
     sleeve vol target 10% annualised. Sizing is set by volatility
     — a state variable — never by the sleeve's own recent P&L.
   - **FX carry leg (structural premium, slow, monthly):** equal
     weight within each leg (3 longs / 3 shorts), inverse-63d-vol
     scaling across legs, sleeve vol target 10% annualised. Carry
     accrues steadily; its sizing must not chase its own recent
     returns.
   - **Commodity carry leg (episodic, monthly):** same as FX carry —
     equal weight within each leg, inverse-63d-vol scaling, sleeve
     vol target 10% annualised. No performance scaling.
3. **Sleeve weights are fixed before the run — three pre-registered
   splits, each judged independently (user decision 2026-11-29: test
   different risk splits; the arsenal must be filterable by them).**
   Phase A variants: **87a trend 50% / FX carry 50%** (equal risk,
   the baseline); **87b trend 60% / FX carry 40%** (trend-heavy);
   **87c trend 40% / FX carry 60%** (carry-heavy). No split is
   chosen after seeing numbers — all three run, all three are
   reported, each with its own gate verdict and its own
   `risk_split` tag in every output (§7) so entries can be filtered
   by split. Phase B (gated): trend 1/3, FX carry 1/3, commodity
   carry 1/3. Fixed before the run, never reallocated by
   performance. (ARGUS A2: equal-weight −0.52% beat the Sharpe
   meta-allocator's −1.49% — that shows a FIXED split beats a
   performance-chasing allocator, not that 50/50 beats 60/40, since
   both are fixed and non-reactive. Corrected 2026-11-29 on review:
   the 50/50 baseline (87a) is the lowest-assumption default because
   there is no established basis in this project for trusting trend
   over carry or vice versa going in — not something ARGUS proved.
   That is why this test runs all three splits instead of picking
   one.) Per the user's algo definition,
   each split is a different algo (same math, different
   protocol-criteria) — hence the separate variant tags, not one
   blended verdict.
4. **Hard caps (verbatim from ARGUS, which never bound except
   position):** single-market position ≤ 10% of sleeve capital;
   sleeve ≤ 50% of portfolio risk budget in Phase A (1/3 in Phase B
   is inside this); portfolio gross exposure ≤ 150%.
5. **Portfolio vol targeting:** 10% annualised, applied by scaling
   positions to trailing-63d realised vol (a volatility rule, not a
   performance rule). The vol target is a risk control; it is not
   allowed to become a sizing-by-returns rule through the back door.
6. **Drawdown stand-down (portfolio level only):** halve all
   positions at −10% portfolio drawdown; move to cash for 20
   calendar days at −15% (same as Gate B / ARGUS). Applied at
   portfolio level, never per sleeve — a per-sleeve stand-down would
   reintroduce performance-based sizing by another name.

## 5. Temporal spread — the clustering check this test must pass

The recurring killer in this arsenal is time-clustering, not single-trade
concentration (Ruler v2 §7.3): B22/#72 lost 69–84% of pooled P&L to one
Sep–Dec 2024 window; #73 lost 49% to one crash; #83 lost 38% to one
month. A 40-market panel does not fix this by itself — 40 markets can
all trend the same way in the same quarter. So the temporal-spread
checks are binding, alongside HHI/C10, and are measured on the POOLED
cross-ticker trade list (the cross-ticker rule: trades open on the same
date across markets are one episode, not forty).

**Measured and reported (alongside HHI / C10):**

- C10 max episode share, maximal simultaneously-open sets (Ruler v2
  §2.1), pooled cross-ticker. Binding: ≤ 25%.
- Largest calendar-month P&L share: |net P&L of trades closing in the
  best/worst single calendar month| / |pooled net P&L|. Binding: ≤ 25%.
- Largest calendar-quarter P&L share: same, per quarter. Binding:
  ≤ 40%. (New for this test: a monthly-rebalanced system can cluster
  by quarter even when no single month breaches 25%.)
- Months with trades: distinct calendar months containing at least one
  OOS trade close. Binding: ≥ 24 months. (A 17-year test that trades
  in only a handful of months is not a breadth result.)
- Largest asset-class P&L share: |net P&L of trades in the largest
  asset class| / |pooled net P&L|. Binding: ≤ 50%. (Breadth across
  markets is hollow if one class carries the P&L. Asset classes as in
  §3.1, except US equities and US sectors count as one class for this
  check — see the grouping note in §3.1.)
- Diagnostic (reported, not binding): top-3 months' combined share;
  per-leg month breadth; the largest episode with its per-market
  breakdown.

**What counts as failing it (binding).** A fail on ANY of: C10 > 25%,
largest month > 25%, largest quarter > 40%, months with trades < 24, or
largest asset class > 50% — fails the test even if every other check
passes. These bars are set here, before any P&L exists, and are not
adjusted after seeing which months or classes carry the result.

## 6. Test protocol — Protocol W + Ruler v2

### 6.1 Window, clock, capital

- **Window:** 2010-01-01 → 2026-11-27, daily bars. Expanding
  walk-forward: 600-bar initial history (≈ 2.4 years, so OOS starts
  ≈ 2012-05), 9 OOS blocks (Protocol W). The 12-month trend signal
  needs 252 bars; the 600-bar initial history satisfies it before the
  first OOS block.
- **Clock:** trading days (daily bars). Monthly rebalance on the first
  trading day of each calendar month, on the close. The FX carry leg
  shares this clock (its rates are monthly; the 2-month lag is applied
  on the monthly grid).
- **Capital:** $10,000, single book, restarted per phase (not per
  fold — Protocol W is one expanding book, not restarted folds).
  Returns are scale-invariant; $10k is the B-track convention, chosen
  by the user 2026-11-29 for this test (the $100k book in the draft
  is superseded). At $10k the average market position is ~$250 —
  small but valid for a backtest; position sizes are fractional in
  the engine, never rounded to whole shares. Capital-size sensitivity
  (e.g. $100k) is later work, not this test. Per-trade net $ and net %
  are recorded for every trade (Ruler v2 §1.9).

### 6.2 Gate — Ruler v2's nine checks, applied twice

The gate is Ruler v2 §1 (Gate W's eight checks + t ≥ 2.0 binding and
primary). It is applied to the **combined portfolio (primary verdict,
per risk-split variant 87a/87b/87c)** and to **each leg separately
(reported verdicts)** — same checks, same thresholds, same ruler. Benchmarks (non-binding, Ruler v2 §3): trend
leg → equal-weight B&H of the traded panel; FX carry → cash 0%;
commodity carry → cash 0%; combined portfolio → equal-weight B&H of
the trend panel (reported, never a fail on its own).

**Fragility (Ruler v2 §4):** V1–V6 computed for the combined portfolio
and per leg. V1 cost stress 0.30% flat; V2 half costs; V3 DD limit 25%;
V4 tighter concentration (HHI ≤ 0.06, episode ≤ 20%); V5 6 blocks
(≥ 4/6 positive); V6 random median of seeds {42, 7, 123}. A pass with
F > 0 is fragile and earns second-window validation (Protocol L), not
admission. A robust pass needs base pass AND F = 0.

### 6.3 Power expectation — stated before the run

Detecting a 0.30% per-trade edge at ~2% per-trade vol needs ≈ 350
trades at 80% power (Ruler v2 §5). Expected OOS trade counts:

- **Trend leg:** ~250–400 round-trips (40 markets × ~6–10 signal
  flips over 17 years). Powered for a ~0.4% edge; marginal for 0.30%.
  The per-leg verdict on trend alone is therefore reported with its
  own t-stat and the UNDERPOWERED flag if it lands below 150 trades.
- **FX carry leg:** ~900–1,100 leg-months (3+3 legs × ~170 months).
  Powered.
- **Pooled Phase A:** ~1,200–1,500 trades. Powered with margin.
- **Commodity leg (Phase B):** ~150–200 leg-months (2+2 legs ×
  ~40 months on a 2024–2026 window, more if the keyed source's
  history runs longer). Reported with its own t-stat; the
  UNDERPOWERED flag applies if < 150.

**The pooled combined portfolio is the primary verdict and is
expected to be powered.** If pooled OOS trades land below 150, the
verdict is INCONCLUSIVE by the ruler's flagging rule — the bar is not
lowered and the test is not re-run on a shorter window to manufacture
trades.

### 6.4 Falsification criteria — what kills it

- **Combined pooled gross ≤ 0:** the breadth hypothesis fails. Trend
  at 40 markets and carry at 10–14 currencies, combined, earn nothing
  over costs. This is a NULL if powered (≥ 150 pooled trades).
- **One leg's gross ≤ 0 while the other passes:** decompose, don't
  sweep (ARGUS rule). The passing leg is reported on its own merits
  (its own gate, its own t-stat); the failing leg is a per-leg NULL /
  INCONCLUSIVE. A combined pass carried by one leg is reported as
  such, with the carrying leg named.
- **C10 episode > 25% or any §5 binding bar breached:** time-clustering
  kills it — the recurring killer, caught by the check that exists
  for it. This fails the test even if return, t-stat, and random all
  pass.
- **t < 2.0 on mean per-trade NET:** the sample cannot separate the
  edge from zero. Label per Ruler v2 §6 (NULL if ≥ 150 trades,
  INCONCLUSIVE if < 150). A t ≥ 2.0 that rests on one episode is
  still failed by C10 — significance and independence are different
  claims, and the episode check polices the second.
- **Beats-random fails (seed 42):** the signal adds nothing over
  chance selection through the same sizing stack. Fail, regardless of
  the return sign.

### 6.5 Placebo controls — void conditions, not diagnostics

- **Trend leg — time-shuffled signal placebo.** Shuffle each market's
  252d-return series in time (breaks the signal-timing link, keeps
  the return distribution), run the identical engine, 200 shuffles.
  **Void condition:** if the real trend leg's pooled return does not
  exceed the shuffle-placebo median, the signal claim is VOID — the
  signal's timing adds nothing, and the leg's verdict is void, not a
  pass. (The shuffle is the trend leg's version of the text test's
  timestamp-shuffle: it tests whether the signal is doing the work.)
- **Carry legs — random-selection placebo.** Same engine, random
  top/bottom selection each rebalance, seed 42 + 5-seed median pooled.
  This is also the gate's random baseline (check 2). If the real leg
  does not beat the random median, it fails check 2.
- **A1 no-signal ablation (pre-registered, ARGUS-style).** Random
  signals through the IDENTICAL sizing stack (inverse-vol, vol
  target, stand-down, fixed sleeve weights), seed 42 + 5-seed median.
  If A1 matches the real portfolio's return, the signal adds nothing
  and the sizing stack is doing the work — the verdict is a fail on
  the signal (reported as such, not a pass). This guards against the
  ARGUS outcome (beats random by losing less, driven by Kelly's cash
  discipline, not a signal) — here the sizing stack has no Kelly, so
  A1 is the honest control for "the risk machinery is the edge."

### 6.6 Validation and the paper bar

- **No second-window validation is triggered by a fail.** A NULL or
  INCONCLUSIVE verdict ends the test.
- **Protocol L is reserved for a passer.** The pre-registered second
  window is 2000-01-01 → 2009-12-31 for legs with data that far back
  (trend markets with Yahoo history from 2000; FRED rates from 1999+).
  The qualifying subset is determined at fetch time and recorded
  before any P&L is computed. Protocol L is validation, not a second
  chance to tune. Note (2026-11-29 review): a 2000–2009 window would
  be unbalanced for the same reason as a 2000 primary start (§8 item
  3) — Real Assets absent until 2006–07 — so if Protocol L is ever
  triggered, its qualifying subset must be defined at that time, not
  assumed to be the full panel.
- **The paper bar sits above this ruler unchanged:** pass under at
  least two protocols AND survive second-window (or Protocol L)
  validation. Nothing has cleared it.

## 7. Required outputs — what the run must record

- **Data verification log:** exact symbol list, bar counts,
  first/last dates, panel-entry dates (crypto), excluded symbols with
  fetch errors, qualifying currency set (FX carry), keyed-source
  coverage (commodity leg, Phase B). Written before any signal is
  computed.
- **Per-trade lists (all legs, pooled and per leg):** entry date, exit
  date, market/currency/commodity, leg, sleeve, direction, notional,
  gross $, net $ (after all costs), net % — per Ruler v2 §1.9, so the
  t-stat is computed on net, not gross. Every trade row and every
  gate-score record carries its `risk_split` tag (`87a 50/50`,
  `87b 60/40 trend`, `87c 40/60 carry`) so the ARSENAL.md entry and
  the dashboard can be filtered by split.
- **Per-leg decomposition:** trend leg — per-market P&L table;
  FX carry — carry vs spot components per leg-month (the #78
  decomposition); commodity carry — roll vs spot components.
- **Gate scores:** Ruler v2's nine checks for the combined portfolio
  and per leg; fragility V1–V6 (F count); bootstrap 95% CI on mean
  per-trade net (10,000 resamples, seed 42).
- **Concentration and temporal spread:** HHI, C10 episode (pooled
  cross-ticker, maximal simultaneously-open sets), largest month /
  quarter / asset-class shares, months with trades, top-3 months'
  combined share, largest episode with per-market breakdown.
- **Placebos and ablation:** shuffle-placebo distribution (trend),
  random baselines (seed 42 + 5-seed median, all legs), A1 no-signal
  ablation.
- **ARSENAL.md entry** as the step-3 test, with the Phase A verdict
  and (when it runs) the Phase B verdict as a separately recorded
  entry. Dashboard Test Log updated in the batch of 10, in the
  existing format — not by this run.

## 8. Open decisions needing the user

1. **Universe — approve the 40-market list (§3.1)?** Substitutions
   welcome: drop crypto (cleaner 2010-balanced 37-market panel, no
   late entries)? Add EM bonds, TIPS already included, or a second
   commodity basket (DBA/DBC already in)? Any market you would not
   want traded?
2. **Commodities data source — which keyed source?** Nasdaq Data Link
   / Quandl CHRIS (API key), CME DataMine, Databento (account signup,
   $125 free credits advertised), or a broker paper account with
   futures data — or defer Leg 2b indefinitely and let Phase A stand
   alone. This is the one step that needs you; nothing else in this
   design waits on a human.
3. **Window — 2010 start (balanced panel) or 2000 start?** 2010 gives
   a balanced 37-market panel from day one. 2000 gives ~10 more years
   of history but an unbalanced early panel (several ETFs and both
   EM series start after 2000; crypto is absent until 2014 either
   way) and fewer qualifying markets in the early blocks. The
   walk-forward handles either; the choice is yours.
4. **Sleeve risk weights — equal risk (50/50 Phase A, 1/3 each Phase
   B) or trend-heavy 60/40?** Equal risk is specified (§4.4.3) on the
   ARGUS A2 evidence (equal-weight beat the Sharpe allocator). A
   trend-heavy split is defensible if you want the breadth leg to
   carry more of the test — but it must be fixed before the run, not
   after seeing which leg wins.
5. **Capital — $100k book as specified, or $10k (B-track
   convention)?** Returns are scale-invariant; $100k keeps 40-market
   position sizes realistic. $10k matches the B-track convention.
   Either is fine — pick one before the run.
6. **Crypto in the trend leg — include or exclude?** Include: three
   more markets, shorter history, higher vol (inverse-vol sizing
   handles the vol, but the history is short and the 2020–2026 crypto
   regime dominates their sample). Exclude: a cleaner 37-market
   panel, all with full 2010 history, no late entries at all.

**Resolved 2026-11-29 (user decision):** bond pricing — the
bonds/rates sleeve uses total-return P&L (see §4.1). This was a
pre-registration fix from the design review, not one of the six
items above.

**Resolved 2026-11-29 (user decisions on all six §8 items):**

1. **Universe — keep as is.** The 40-market list in §3.1 stands, no
   substitutions. Separate note from the user, recorded for later R&D
   (not a change to this test): the testing procedure needs refining
   for later R&D on other assets — a procedure question to take up
   after this run, not a blocker.
2. **Commodities source — SKIP for now.** Leg 2b stays BLOCKED, not
   rejected, exactly as test #79. Phase A stands alone; no signup
   is requested at this time. Recorded for when/if Leg 2b is ever
   unblocked (Claude review + Moose's live check, 2026-11-29):
   recommended source is **Databento CME Globex MDP 3.0** (all 5
   commodities' exchanges, history from 6 Jun 2010, usage-based
   from $0.50/GB, $125 new-account credit — a daily front+second
   pull on 5 symbols is a few MB, likely free). **Nasdaq CHRIS is
   deprecated (Sep 2024, 410 Gone) and is NOT a viable source.**
3. **Window — 2010 start.** 2010-01-01 → 2026-11-27 as specified
   in §6.1. The 2000-start option is not run. The trade-off is worse
   than the draft stated (Claude review, 2026-11-29): a 2000 start
   would leave the entire 8-market Real Assets class absent or
   mostly absent until 2006–07 (GLD 2004, VNQ 2004, SLV/GDX/DBC/USO
   2006, DBA/UNG 2007) and emerging markets absent until 2003/05
   (EEM 2003, VWO 2005), so the earliest OOS block would trade on
   little beyond US equities, US sectors and a couple of bonds —
   the concentrated-in-one-factor scenario this breadth test is
   designed to avoid, and a real risk of tripping the
   largest-asset-class bar in that block specifically. Inception
   years to be confirmed by the run's data verification log. 2010
   gives a genuinely balanced panel from day one; the pooled
   combined portfolio is expected to be well-powered either way.
4. **Sleeve risk weights — test different splits.** Three
   pre-registered Phase A splits (§4.4.3): 87a 50/50, 87b 60/40
   trend-heavy, 87c 40/60 carry-heavy. Each is a separate algo by the
   user's definition and is judged independently, with `risk_split`
   recorded on every output (§7) so the arsenal can be filtered by
   split. (Dashboard filtering by split is follow-up work — the Test
   Log keeps its existing format; the tag is what makes filtering
   possible later.)
5. **Capital — $10k.** The B-track convention, as specified in §6.1
   (amended from the $100k draft). Different capital-size tests
   come later, not in this run.
6. **Crypto — INCLUDE (Moose's discretion, per the user's
   delegation).** BTC/ETH/SOL stay in the trend leg under the
   panel-entry rule in §3.1: each enters at inception + 252 trading
   days of history (BTC 2014, ETH 2017, SOL 2020), never backfilled
   — the timeframe is adjusted accordingly, as the user put it in
   item 1. Excluding crypto would have given a cleaner balanced
   panel; including it keeps three more markets and tests whether
   the breadth result survives their shorter, regime-dominated
   history.

**Reviewed 2026-11-29 (Claude input, relayed by the user) — two points
NOT adopted, with reasons recorded so they are not re-litigated as open
questions:**

- **Drop crypto (Claude): not adopted.** The correlation point is fair
  — BTC/ETH/SOL are effectively one factor, the same way GLD/SLV or
  EFA/VEA are each one bet — but the user explicitly said "keep crypto"
  and delegated the call to Moose, and Moose's call stands: the
  evolving panel composition is handled by the panel-entry rule plus
  the per-market breakdown and the §5 clustering checks, and keeping
  crypto tests whether the breadth result survives a short-history,
  regime-dominated sleeve. Overturning the user's own "keep crypto"
  on a second opinion alone would also mean re-dispatching a run
  already underway. If the user changes his mind, crypto is dropped
  by his word, not Claude's.
- **$100k capital (Claude): not adopted for this run.** The lot-size /
  rounding concern is a live-trading concern; this backtest uses
  fractional positions, never rounds to whole shares, and returns are
  scale-invariant, so $10k introduces no rounding artifact here. The
  user chose $10k with capital-size tests later — $100k is the later
  capital-size test, not a correction to this one.
