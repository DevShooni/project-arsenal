# Premium-Harvesting Portfolio — Design

**Status: DESIGN ONLY (2026-12-03).** No backtest has been run for this
book, no fetch has been made, no test has been spawned. This document is
the design and the pre-registration skeleton for the first portfolio
test. It follows the ground-zero redesign
(`arsenal/ground_zero_redesign.md`): the pivot rule, the five
principles, and the honesty rules (pre-register before running, no
tuning after seeing numbers, placebo + second-window validation).
Paper only. No live money anywhere in this design.

**Decision (user, 2026-12-03 02:37 PST):** move towards the
premium-harvesting portfolio as the product, instead of continuing the
alpha hunt. #105 (insider purchases) and #107 (aggregate 13F) keep
running to completion — see §11 for the contingency. The pivot becomes
final at assessment point 1 if neither produces a candidate that
passes first window + clean placebo.

## 0. The pivot in one paragraph

The alpha hunt tested 117 entries and admitted zero. The record's own
summary of what was ever real is two things: long legs on quality/value
ranking (t 6–7) and the vol premium (real, but unbankable standalone —
the tail keeps killing it). The pivot stops searching for a new signal
and builds a book out of exactly those two verified payments, with
defined risk and sizing that survives the tail: a long-only
quality/value tilt that collects the equity premium with a ranking
edge, plus a defined-risk put-write leg that collects the vol premium
one bounded spread at a time. The book is the unit, judged on paper
P&L — not each leg clearing a gate. A risk-management problem, not a
signal problem (ground-zero principle 1).

## 1. What the record actually says — the honest foundation

Every leg below is built only on numbers already in the record. The
failures matter as much as the passes: they are what keep this book
from being a repackaging of dead ideas.

### 1.1 The two real payments

| Payment | Evidence | Numbers |
|---|---|---|
| Long-side quality/value ranking | #104 A0 long leg (top earnings-yield decile) | **+225.39%, t 7.27**, 5,831 trades, DD −29.99% (`valuation_pershare_test104/results/report.md`) |
| Long-side quality/value ranking | #102 A0 long leg (top ROE decile) | **+273.93%, t 6.08**, 3,542 trades, DD −29.93% (`ml_fundamentals_test102/results/report.md`) |
| Long-side quality/value ranking | #102 A2 hand-built ROE sort, long leg | **t 7.75**, +$7,833.67 on $5k (`ml_fundamentals_test102/results/report.md`) |
| Long-side quality/value ranking | #104 A2 hand-built earnings-yield sort, long leg | **+$9,569.82** on $5k (`valuation_pershare_test104/results/report.md`) |
| Vol premium (defined-risk spreads) | #84 pooled put spreads | **+73.23%, t 2.20**, 282 trades, DD −50.63% (`volatility/short_strangle/put_write_defined_risk.md`) |
| Vol premium as a sleeve | #89 vol sleeve (#84 × 1/6) | **+79.06%, t 2.32**, 350 trades, DD −49.15%; labelled **CONTRIBUTOR — portfolio-only** under the §7 contributor bar (`portfolio_test89/results/report.md`) |

### 1.2 The caveats that shape the design (do not skip these)

1. **The long legs' t-stats are against zero, not against the market.**
   #104 states this explicitly: "a long-only claim would be a new
   pre-registration (with its own market-beta accounting — the long
   leg's t is computed against zero, not against the market it
   rides)." The long legs ride a bull market. #104's A0 long leg made
   +225.39% while the equal-weight S&P 500 benchmark made +190.74% —
   the ranking beats the market by ~35pp over ~12 years, not by 225pp.
   **This book is therefore judged against the benchmark, not against
   zero** (§9, P1). A book that matches the market is a failure, not a
   pass.
2. **The pooled dollar-neutral books that produced those long legs both
   FAILED.** #104 pooled +2.40%, t 0.21, 7/9, FAIL NULL. #102 pooled
   +2.93%, t −0.01, 4/9, FAIL NULL. In both, the short leg gives back
   almost exactly what the long leg earns (#104 short −79.07%,
   t −6.93; #102's short leg the same shape). The design takes the
   long legs only and drops the shorts entirely — long-only default
   (ground-zero principle 4). The short legs killed nearly everything
   we ran; no short leg is in this book.
3. **The hand-built sorts beat the ML rankers on the same stacks.**
   #104: hand-built V1 earnings-yield sort +21.45%, t 1.42, vs GBM
   +2.40%, t 0.21. #102: ROE sort +39.04%, t 1.84, vs GBM +2.93%,
   t −0.01. The legs below use the **hand-built sorts, not the ML
   rankers**. ML adds nothing here and is not in the book.
4. **The hand-built sorts themselves do NOT pass.** #104 A2: +21.45%,
   t 1.42, 7/9 — fails concentration (month 39.13%, quarter 45.03%)
   and t. #102 A2: +39.04%, t 1.84, 6/9 — fails t. Neither earns a
   standalone pass, and neither is claimed as one here. They are
   premium-harvest tilts with a real long-side ranking, not admitted
   algos. Their admission to the book is as **tilts inside a
   portfolio test**, judged as a book (§9) — not as standalone passes.
5. **The vol premium loses to random selection.** #84: real +73.23%
   vs random put spreads +74.35% (seed 42) and +79.16% (5-seed
   median). #89: vol sleeve +39.53% of book vs random vol +43.66%.
   The 30-delta/10-delta selection carries **no edge over random
   spread selection**. The premium is in the *structure* (short
   spreads collect premium), not in the selection. §9 handles this
   honestly: the vol leg's null is cash/breakeven, not random
   selection (its t 2.20 with bootstrap CI [+0.04%, +1.44%]
   excluding zero is the leg beating its null). Pretending the vol
   leg beats random selection would contradict the record.
6. **The vol tail is structural, not a sizing choice.** #84's
   conclusion: "Naked, the tail is a crash (−80.94%); defined-risk,
   the tail is a bear market (−50.63%, one 6-trade cluster = 59% of
   P&L). Capping the loss per trade does not cap the loss per
   episode, because the strategy re-enters every month into the same
   falling market across three correlated tickers." Median credit
   $273.50 against median max loss $1,593 (risks ~5.8× what it
   collects); 86% win rate; 10 max-loss hits in 282 trades. The
   sizing in §4 is built around this fact, not around the average
   trade.
7. **The rescue hypothesis is already ruled out in the strong form
   (F-21).** #89 combined the two best-verified premiums (MOP trend +
   defined-risk put-write) and still failed 6/8 on the same things
   that killed the legs alone. This book does **not** claim
   diversification rescues the vol tail. It claims the tail is
   survivable *at the sized weight* (§4) — a sizing claim, tested by
   the portfolio test, not a diversification claim.

### 1.3 What is NOT in the book, and why

| Excluded | Evidence | Reason |
|---|---|---|
| #88 value (B/M) and quality (ROE) long/short legs | F-a 8/9 FAIL NULL; value leg VOID on time-shuffle placebo (real +15.13% < shuffle median +16.84%); quality leg −4.16%, t −0.80, VOID | The factor-premia-at-breadth construction fails. The book's quality/value legs come from #102/#104, **not** #88 — different construction (earnings-yield / ROE deciles, walk-forward), and the distinction is load-bearing. Do not substitute #88's legs. |
| #88 low-vol leg | 9/9, t 10.04 — but return identical to the time-shuffle median (+147.98% = shuffle median to 4 decimals); underperforms EW benchmark by 259pp | Market beta, not a premium. The selection adds ~0. Excluded. |
| #89 trend sleeve (MOP trend) | +1.42%, t 0.21 in the fresh 2015–2024 window; **NOT A CONTRIBUTOR** (corr to book 0.0607; sign-flip p95 2.60 > real t 2.31); timing placebo median +39.89% vs real +40.24% | Flat in two fresh windows. Adds no return, no significance, ~$490 of cushion against a ~−$2,640 vol episode. Excluded. |
| #90 PEAD | VOID — placebo (7/9, +28.50%, t 1.54) | Voided by its own placebo. Excluded. |
| #92 pairs | VOID — placebo (2/9, −2.87%, t −0.47) | Voided by its own placebo. Excluded. |
| #87 / #97 (Grade B, portfolio-only queue) | 87c 8/9 t 2.07; #97 8/9 t 1.18 — both FAIL NULL, both need a surviving second window before ANY paper, even in a portfolio | Not legs now. They are the only other portfolio-queue candidates; if either survives a second window in future work, it may be proposed as a fourth leg under a new pre-registration. Not assumed, not sized in. |
| #98 iron condors, #99 term-structure vol | #98 −16.21%, t −1.57 (F-31); #99 −0.20%, t −0.06 (F-32) | Vol family 0-for-6 standalone structures (#84) plus these two. No other vol structure is in the book. |
| Any short leg | #104 short −79.07% t −6.93; #110 short leg bankrupts the book (F-42) | Long-only default. No shorts. |

## 2. The legs

Book notional: **$100,000 paper** (see §3 for why this size — it is
driven by integer-spread executability of the vol leg, not by
ambition). Weights are of book notional. All legs are monthly.

### Leg 1 — EY-LONG: earnings-yield long tilt

- **Construction (from #104 A2, frozen):** S&P 500 universe; rank by
  trailing-12m diluted EPS / price (V1 earnings yield); long the top
  decile, equal weight; 1-month holds; monthly rebalance; 0.05%
  round-trip costs. **Long only. No short leg.**
- **Record:** A2 pooled (long+short) +21.45%, t 1.42, 7/9, FAIL NULL
  (#104). Long leg alone +$9,569.82 on a $5,000 half-book; A0 long leg
  (same ranking family, GBM) +225.39%, t 7.27, DD −29.99%, 5,831
  trades. Placebo clean (#104). Hand rule beats the ML ranker
  decisively on the same stack.
- **Weight:** 35% of book ($35,000).
- **Caveats carried into the design:** the long leg's t is vs zero,
  not vs the market (§1.2.1); the pooled sort fails concentration
  (month 39.13%, quarter 45.03%) and t — the leg is a tilt, not a
  pass; EPS panel carries the XBRL context defect (F-39: latent AMZN
  TTM-context defect in shared `extract_entries` — the panel must be
  rebuilt with the fixed extractor before the portfolio test runs;
  the defect is immaterial to #104's verdict but a live panel must
  not inherit it knowingly).

### Leg 2 — ROE-LONG: ROE long tilt

- **Construction (from #102 A2, frozen):** S&P 500 universe; rank by
  ROE (net income / equity, per-share-free construction per #102);
  long the top decile, equal weight; 1-month holds; monthly
  rebalance; 0.05% round-trip costs. **Long only. No short leg.**
- **Record:** A2 pooled (long+short) +39.04%, t 1.84, 6/9, FAIL NULL
  (#102). Long leg alone +$7,833.67 on a $5,000 half-book, t 7.75;
  A0 long leg +273.93%, t 6.08, DD −29.93%, 3,542 trades. Placebo
  clean (#102). Hand rule beats the GBM (+39.04% vs +2.93%).
- **Weight:** 35% of book ($35,000).
- **Caveats carried into the design:** same market-beta accounting
  caveat as Leg 1; the two long legs are correlated (same market,
  overlapping names — the book test measures the combination, it does
  not assume diversification between them); #102's pooled book fails
  on t outright, so this leg's standalone claim is ranking-only.

### Leg 3 — VOL: defined-risk put-write

- **Construction (from #84, frozen verbatim):** SPY + QQQ + IWM;
  first trading day the next monthly (third-Friday) expiry is ≤ 45
  DTE; short nearest 30-delta put (delta −0.35 to −0.25), long
  nearest 10-delta put (delta −0.15 to −0.05), same expiry, strike
  strictly below short strike; filters bid > 0, ask > bid, IV ≤ 1.0
  on both legs; sell short at bid, buy long at ask; hold to expiry;
  payoff at intrinsic vs underlying close; commissions $0.65/leg,
  $2.60/spread. Skip months with no qualifying pair (record the
  skip; no substitution). **Spreads only — never naked short vol.**
- **Sizing (from #84):** 1 spread per $10,000 of sleeve capital per
  underlying. Sleeve capital $30,000 → 3 spreads/month (one per
  underlying). This is exactly #84's unit; the % economics are #84's.
- **Record:** pooled +73.23%, t 2.20, 282 trades, DD −50.63%
  (2022-06-16), episode 59.45% (2022-05-03, 6 spreads,
  −$13,061.60), 8/9 blocks positive, F = 0. Loses to random spreads
  (+74.35% seed 42, +79.16% median) — no selection edge. As a sleeve
  in #89: +79.06%, t 2.32, DD −49.15%, CONTRIBUTOR (corr to book
  0.9702; sign-flip real book t 2.31 vs flipped p95 1.77).
- **Weight:** 30% of book ($30,000).
- **New rules in this design (frozen here, untested — flagged, not
  hidden):**
  - **Re-entry ban (R1):** after any spread hits max loss at expiry
    for an underlying, skip that underlying's next monthly entry.
    #84's failure mode is re-entering every month into the same
    falling market; R1 breaks the chain. R1 was NOT in #84 or #89 —
    it is a new rule, frozen in this design, and the portfolio test
    is its first evidence. If R1 is what makes the book pass, the
    pass belongs to the book-with-R1, and R1's contribution is
    measured by the placebo/ablation in §9, not asserted.
  - **Sleeve governor (R2):** if sleeve drawdown from peak reaches
    25%, stop new entries until sleeve drawdown recovers below 15%
    and the conductor re-enables. Open spreads are held to expiry
    (defined risk, already paid for — there is nothing to flatten).
- **Caveats carried into the design:** intrinsic marking is a LOWER
  BOUND on true mark-to-market drawdown (#84, #89) — the reported
  −50.63% understates the real drawdown; margin pressure on the
  short legs is unmodelled; early assignment / pin risk unmodelled;
  IWM is the weak leg (+17.12%, t 0.39 in #84 — small-caps fall
  harder and stay down).

## 3. Book construction

| Item | Rule |
|---|---|
| Notional | $100,000 paper. Chosen because the vol leg needs $30,000 of sleeve capital for integer spreads at #84's unit (1 spread per $10k per underlying × 3 underlyings), and the vol leg is 30% of the book. At the engine's $10,000 default the vol leg would be fractional spreads (as in #89's 1/6 spreads) — a simulation artifact with no real-broker equivalent. The $100k is paper notional, not a live size; "small" in this design means the risk budget in §4, not the notional. |
| Weights | EY-LONG 35% ($35k), ROE-LONG 35% ($35k), VOL 30% ($30k). Fixed weights; no tactical reweighting, no Kelly, no vol-targeting overlay (ARGUS showed trailing-performance sizing buys after strength and sells after weakness on mean-reverting sleeves — no performance-chasing allocator in this book). |
| Rebalance | QV legs: monthly, at month-end close, equal-weight top deciles. VOL: monthly entries per #84's calendar. Cash: uninvested sleeve cash sits idle (no sweep, no yield assumed). |
| Gross exposure | ≤ 100% of book notional at any rebalance (long-only legs fully invested; vol leg's notional is its sleeve capital, not its strike width — width exposure is bounded separately by the max-loss budget in §4). |
| Costs | QV legs 0.05% round-trip (as tested). VOL $2.60/spread (as tested). Engine fill model on top in sim (§7): spread 5bps, slippage 2bps base, fee 5bps — the portfolio test reconciles engine fills against these backtest costs and reports the divergence. |
| Benchmark | Equal-weight S&P 500 price return (the benchmark #104's long leg was measured against: +190.74% over 2015–2026). The book must beat it net of costs (§9 P1). |
| Correlation assumption | None assumed. The QV legs are assumed correlated with each other (same market); the vol leg is assumed correlated with the QV legs in a bear market (2022: all three legs lose together). The sizing in §4 assumes coincident worst cases, not diversification. |

## 4. Sizing and the tail — the arithmetic

This is the section the whole design stands or falls on. All numbers
are from the record (§1); the arithmetic is shown, not asserted.

### 4.1 The vol leg at 30% weight

- #84's worst episode: 2022-05-03, 6 spreads, **−$13,061.60 on
  $30,000 of sleeve capital = −43.5% of the sleeve**. At 30% book
  weight that is **−13.1% of the book** in one episode.
- #84's worst drawdown: **−50.63% of sleeve** (2022-06-16,
  intrinsic marking — a lower bound). At 30% weight that is
  **−15.2% of the book** from the vol leg alone.
- #84's median trade: credit $273.50 against median max loss
  $1,593. A full max-loss month across all three underlyings
  (3 spreads) loses ~$4,800 on $30,000 of sleeve capital
  (16% of sleeve, 4.8% of book) in one month. The 2022 episode
  was two consecutive such months.
- Expected premium (arithmetic on historical numbers, not a
  forecast): #84 OOS +73.23% over 8 years ≈ +7.1%/yr on sleeve
  capital → **≈ +2.1%/yr on the book at 30% weight**, before the
  tail. The premium is real and modest.

### 4.2 The QV legs at 70% combined weight

- Long-leg worst drawdowns: −29.99% (#104) and −29.93% (#102).
  At 70% combined weight, both legs at worst simultaneously cost
  **−20.9% of the book**. The legs are correlated (same market,
  overlapping names) — assume coincidence, not diversification.
- Expected tilt (arithmetic on historical numbers, not a forecast):
  #104's long leg beat the EW benchmark by ~35pp over ~12 years
  (≈ +2.7%/yr over market) → **≈ +1.9%/yr on the book at 70%
  weight**, before costs. The tilt is real and modest.

### 4.3 The joint tail — why the book kill switch is 30%

In a 2022 repeat with all legs at their historical worst
simultaneously: −13.1% (vol episode) + −20.9% (QV legs) ≈
**−34% of the book**. #89's evidence says the legs are not
perfectly coincident (the trend sleeve gained ~$490 into the 2022
episode while the vol sleeve fell ~−$2,640), so −34% is a
planning worst case, not a prediction — but the design sizes and
kills against it, not against the average case:

- **Book drawdown kill switch: 30%** (§5, K1). It fires *before*
  the historical joint worst case completes. A book that needs a
  15% drawdown bar (the engine default, the ruler's bar) cannot
  hold a long-only equity tilt through a bear market — the market
  itself fell further. The 30% bar is set from the legs' own
  historical worst cases, not from an aspirational threshold.
- **Vol sleeve kill: 40% sleeve drawdown** (§5, K2) — fires before
  #84's −50.63% worst is reached.
- **Vol governor: 25% sleeve drawdown** (§5, K3) — pauses new
  entries while the episode is developing.
- The book's expected return (market + ~4%/yr gross, §4.1 + §4.2)
  is the payment for carrying a ~30% tail. If that exchange is
  not acceptable, the book should not be run — the numbers do not
  support a smaller tail at these weights, and reducing the vol
  weight below ~20% makes its ~+2%/yr contribution immaterial
  while keeping most of the QV tail. The weights are what they are
  because the arithmetic says so, not because 35/35/30 is round.

## 5. Kill switches

No auto-resume anywhere. A stood-down leg or book stays down until
the conductor explicitly re-enables it, with the reason recorded.
Re-enabling after a kill requires a written note (what changed, why
the trigger will not immediately re-fire) — not a button press.

| ID | Trigger (exact) | Action | Scope |
|---|---|---|---|
| K1 | Book drawdown ≥ **30%** from peak (daily mark-to-market, engine equity curve) | Flatten QV legs at next close; stop all vol entries; all legs stood down; book frozen pending conductor + user review | Book |
| K2 | VOL sleeve drawdown ≥ **40%** from sleeve peak | Stop vol entries; open spreads held to expiry (defined risk — nothing to flatten); sleeve stood down pending review | VOL leg |
| K3 | VOL sleeve drawdown ≥ **25%** from sleeve peak | Pause vol entries (governor); resume only when sleeve DD < 15% AND conductor re-enables | VOL leg |
| K4 | Either QV leg trails the EW S&P benchmark by ≥ **10pp** over trailing 12 months | Leg stood down for review (signal-death check); other legs unaffected; leg's capital sits idle until re-enabled or removed by a new pre-registration | QV leg |
| K5 | Any leg fails its contributor bar in the portfolio test (§9 P6) | Leg flagged for removal at the next pre-registered redesign; **not** removed mid-test | Leg |
| K6 | Data failure: options data stale > 5 trading days, or EDGAR/Yahoo fetch failure for a rebalance | Affected leg skips the rebalance/entry; no trading on stale data; event logged | Affected leg |
| K7 | Broker-validation fill failure: real-broker fills systematically worse than the engine model (mean slippage + fees > modeled by > 50% over ≥ 20 fills) | Pause the affected leg on the broker; recalibrate the fill model; **do not retune the leg** to fit the broker | Broker leg |

Notes: K1's 30% is the book's hard stop, not a target — the book is
expected to draw down 15–25% in a normal bear market without
triggering. K4 is a *relative* kill because the QV legs are
market-beta by construction: an absolute drawdown kill on them
would fire in every correction and is meaningless. K2/K3 exist
because the vol leg's failure mode is re-entry into a falling
market (§1.2.6); the kills stop new risk, they cannot undo open
spreads — that is what "defined risk" means, and it is why the
sizing in §4 assumes the full episode loss happens anyway.

## 6. Paper-trade plan

Hybrid route, as decided by the user 2026-11-29: simulated engine
first, then a real broker's paper account to validate fills. Small
size, kill switches live from the first paper trade, judged on paper
P&L.

| Phase | What | Judge | Gate to next phase |
|---|---|---|---|
| 2A — Simulated replay | Run the frozen book (§9 design) in the engine on replayed 2015-01 → 2024-12 bars; reconcile engine equity vs backtest equity per the engine's `reconcile()` | Portfolio Test #1 pass criteria (§9 P1–P7) | All of P1–P7 pass. Any fail = book fails; no tuning, no leg swap mid-test. |
| 2B — Forward paper (simulated) | Engine forward run on live feeds, minimum 12 months or until 2 stress episodes, whichever is later; kill switches live (K1–K7); monthly reporting vs benchmark | Same P1–P7 adapted to the forward window (monthly-return t on forward months; benchmark-relative return; contributor bar re-run) | Pass = the book is a paper product. Fail = pivot killed (§10) or leg removed by new pre-registration. |
| 2C — Broker paper validation | Same legs on a real broker's paper account (QV legs: Alpaca paper or equivalent; VOL leg: IBKR paper — decided 2026-12-03); compare fills vs engine model fill-by-fill | Fill validation (K7): real fills within 50% of modeled slippage+fees over ≥ 20 fills per leg | Pass = fills validated; the book's paper P&L is real. Fail = recalibrate fill model and re-run 2B; if the edge does not survive realistic fills, the leg dies (§10). |

Judged on paper P&L throughout: the book makes paper money with
controlled drawdowns, or it does not. A replay pass is not a product
— only 2B + 2C passing makes the book the product. Live trading is
not in scope at any phase; a paper pass does not authorize live, and
live is a separate decision for the user.

## 7. Data requirements per leg — and gaps

No signup or spend is assumed anywhere below. Data subscriptions stay
the user's call; where a gap needs a paid route, it is flagged as a
gap, not silently filled.

### Leg 1 & 2 (QV legs)

| Need | Source (record) | Status |
|---|---|---|
| EPS / fundamentals (TTM diluted + basic EPS, ROE inputs) | EDGAR companyfacts, free, keyless — panel already built for #102/#104 (`valuation_pershare_test104/data/panel_eps.parquet`, 165,034 rows) | **Available, needs rebuild.** The panel must be rebuilt with the fixed extractor (F-39 AMZN TTM defect) and refreshed monthly going forward. EDGAR fetches are slow and large — the #105/#107 fetches running now are the live evidence of that cost. |
| Prices (daily closes) | Yahoo Finance, free, unofficial — used by #102/#104/#88 | **Available, fragile.** #88 lost 165/500 names to Yahoo drops (acquired/delisted). Yahoo rate-limits and drops dead names; the QV panel must carry the same exclusion accounting #102/#104 used. Paid alternative (Tiingo Power $30/mo, EODHD $19.99/mo unverified) is the user's call — not assumed. |
| Universe (S&P 500 roster) | Wikipedia revision, free | Available. Roster drift (adds/drops) must be handled by the frozen rule, not discretion. |
| Benchmark (EW S&P 500) | Same price source, equal-weight | Available. |

### Leg 3 (VOL leg)

| Need | Source (record) | Status |
|---|---|---|
| Options chains (bid/ask, delta, IV, expiry) 2015–2024 | GitHub mirror `anahatsingh-ui/options-dataset-hist`, free — already downloaded, validated in #84 (V1/V2/V3) | **Available for replay only (Phase 2A).** |
| Options chains, current (forward paper) | **Yahoo Finance via yfinance — DECIDED by the user 2026-12-03.** Verified live that day (SPY 28, QQQ 28, IWM 27 expiries; bid/ask + IV + volume + OI on every contract; no delta column — delta is computed from IV by Black-Scholes in the options module, which is part of the module build anyway). Free, no key, no signup. Same fragility caveat as the equities side: unofficial, 15-minute delayed, rate-limits and drops names. Nasdaq's own option-chain API did not verify (400s). |
| Options execution (broker paper) | **IBKR paper — DECIDED by the user 2026-12-03.** Verified live that day from IBKR's own pages: paper trading supports options; multi-leg spreads work with "limited combo trading" in paper, and US options do not receive penny fills. Two ways in: free TWS trial (no live account, 30 days) or permanent paper account once a live account is approved (IBKR's pages disagree on whether funding is required first — Campus lesson says approved is enough, guides page says funded). Default virtual balance $1M, configurable down to the book's $100k. Without a real-time OPRA subscription, paper quotes are 15-min delayed — fine for a monthly-entry vol leg. |

### Engine

| Need | Status |
|---|---|
| Engine core (fills, risk, reconciliation, replay determinism) | **Ready.** 26/26 harness checks pass (2026-11-29); deterministic replay verified; cash conservation to < $0.000001 (`paper_engine/test_report.md`). |
| Capital parameter | **Needs a one-line change.** Engine default is $10,000 fixed; this book needs $100,000 (§3). Percentage-based risk rules scale; the parameter does not. |
| Risk overrides | **Needs configuration, not code.** Per-algo DD 10% and portfolio DD 15% defaults are too tight for this book (a market-beta book draws down 15% in a normal correction) — override to K1–K4 (§5) via `RiskConfig`. |
| Equities live feed (Phase 2B) | **GAP.** The engine's only live feed is `BinancePublicFeed` (Binance.US klines, no retry/backoff, no gap detection). No equities feed is wired. Yahoo polling or a broker feed is Phase 2B work. |
| Options support (Phase 2A/2B) | **GAP — engine work required.** `engine.py` has no options concepts at all: no expiry, no strike, no intrinsic settlement, no bid/ask spread fills for options, no hold-to-expiry. The vol leg needs an options sleeve module (or a separate options paper module that reports sleeve equity into the engine's book). Not a parameter change — new code, with its own harness tests, before Phase 2A. |
| Conductor wiring | **GAP.** No live loop drives the engine yet (poll prices → ask legs for orders → enforce risk). Moose is conductor for now; the wiring is Phase 2 work. |

## 8. Engine readiness — summary

| For | Ready? | What it still needs |
|---|---|---|
| QV legs, Phase 2A replay | **Yes, after two small changes** | Capital parameter $10k → $100k; `RiskConfig` overrides (K1–K4). Replay uses cached bars — no live feed needed. |
| QV legs, Phase 2B forward | **No** | Equities live feed + retry/backoff/gap detection; conductor wiring. |
| VOL leg, Phase 2A replay | **No** | Options sleeve module (expiry/intrinsic/bid-ask fills) + its harness tests. The #84/#89 engines exist as reference implementations but are backtest engines, not the paper broker. |
| VOL leg, Phase 2B forward | **No** | Options module + live options data route (decided: Yahoo via yfinance, §7) + conductor wiring. |
| Broker validation, Phase 2C | **No** | Broker decision (user's call); fill comparison harness (engine `reconcile()` extended to real fills). |

The engine is a sound broker for equities replay. It is not yet a
broker for this book. The gap list above is the Phase 2 work queue,
in order: options module → capital/risk config → equities feed
hardening → conductor wiring → broker decision.

## 9. Pre-registration skeleton — Portfolio Test #1 (the book, as a book)

Frozen design: legs §2, weights §3, sizing §4, kill switches §5,
costs §3. Window for the replay test: **2015-01-01 → 2024-12-31**
(the legs' own OOS window — this test validates the *combination*,
sizing, and kill switches; it is NOT a fresh window for the legs,
and the fresh-window evidence comes from Phase 2B forward paper).
Run once, no tuning after seeing numbers. Legs judged individually
*and* the book judged as a book.

### Pass criteria (all must pass; any one fails = the book fails)

- **P1 — Beats the benchmark.** Book return > equal-weight S&P 500
  price return, net of all costs, over the window. (The claim is
  ranking + premium over the market, not the market itself.)
- **P2 — Significance.** Monthly book-return t ≥ 2.0 (n = 120
  months). Monthly unit, not per-trade — the legs trade on
  different clocks and the book is monthly.
- **P3 — Drawdown.** Book max drawdown ≤ 30% (the K1 kill level).
  Hitting K1 during the test = fail.
- **P4 — Beats random.** Book return > seed-42 random book (random
  decile selection through the identical QV sizing stack +
  random-delta spreads through the identical vol stack, same
  weights). 5-seed median reported.
- **P5 — Placebo.** Time-shuffle each leg's signals (QV ranks
  shuffled within month; vol entries shuffled across months),
  200 perms, book rebuilt each perm. Must NOT fire: V-2 (median
  placebo book return ≥ 50% of real) or V-3 (placebo monthly t ≥
  2.0 in ≥ 5% of perms).
- **P6 — Contributor bar, per leg** (grading system §5; #89 §7):
  correlations of each leg's monthly returns to the book recorded
  BEFORE judging; sign-flip bootstrap (1,000 flips per leg, seed
  42) — a leg passes iff the real book t exceeds the p95 of the
  flipped book t-stats. Every leg must pass. Leave-one-out reported
  as a diagnostic, not binding.
- **P7 — Fragility F = 0.** V1 cost stress (QV 0.30% round-trip;
  vol +$30/spread); V2 half costs; V3 DD bar 25% (tighter, not
  looser); V4 tighter concentration; V5 6 blocks (≥ 4/6 positive);
  V6 random median of seeds {42, 7, 123}. No variation flips the
  verdict.

### Leg-level random tests (honest nulls)

- **QV legs:** null is random decile selection through the identical
  sizing stack (as in #102/#104 A1). Each QV leg must beat its
  seed-42 random twin. (Record: #104 A0 beats A1 seed-42 by 14.6pp;
  A2 beats random — the legs clear this on record.)
- **VOL leg:** null is **cash/breakeven**, not random selection —
  the record shows the leg loses to random spreads (#84, #89), so a
  random-selection bar would be a bar the leg is known to fail. The
  leg passes its leg-level test iff its monthly sleeve-return t ≥
  2.0 and its bootstrap CI excludes zero (as #84's [+0.04%,
  +1.44%] does). This distinction is stated here, in the frozen
  design, before any run — it is not a post-hoc lowering of the
  bar. If a future reader thinks the vol leg should beat random
  selection, the record says it does not, and this book does not
  claim otherwise.

### Second-window plan

The replay test (Phase 2A) is not the second window. The second
window is **Phase 2B forward paper**: minimum 12 months live on the
engine with kill switches live, judged on the same P1–P6 (monthly t
on forward months; benchmark-relative return; contributor bar
re-run). A replay pass earns forward paper; a forward pass earns
broker validation (Phase 2C); a broker-validated forward pass makes
the book the product. No leg is added, removed, or reweighted
between phases except by a new pre-registration.

### Ablation (diagnostic, reported not binding)

Re-run the replay with R1 (re-entry ban) disabled, all else equal.
Report the difference in book return, DD, and episode share. This
measures what R1 contributes — it does not decide the verdict, and
R1 stays in the frozen design either way.

## 10. What would kill the pivot

The pivot is a hypothesis with a kill list, not a commitment. Any one
of these, observed in the portfolio test or forward paper, kills the
pivot (the department then stops — per the ground-zero pivot rule,
the alpha hunt has already stopped; there is no third direction
pre-registered):

1. **The QV long legs do not survive a fresh window.** In Phase 2B,
   either QV leg trails the EW benchmark over trailing 12 months by
   ≥ 10pp (K4 fires) and does not recover on review, or the book
   fails P1 in the forward window. The t 6–7 long legs were
   walk-forward OOS, but still in-window (2015–2026); a forward
   window where the ranking adds nothing over the market means the
   tilt was the window, not the ranking.
2. **The vol leg's episode exceeds its risk budget at the sized
   weight.** A single vol episode loses > 13.1% of the book (the
   2022-repeat budget, §4.1), or sleeve drawdown exceeds 40% (K2
   fires), or R1 + the governor demonstrably fail to break the
   re-entry chain (two consecutive max-loss months at full size
   after R1 is in force).
3. **The book fails to beat its benchmark net of costs** in replay
   (P1 fails) or forward (P1 fails). Matching the market is not a
   product.
4. **The placebo fires on the book** (P5). Drift, not signal — the
   book's return is the market's, and the legs add nothing.
5. **Any leg fails the contributor bar twice** (replay + forward, P6).
   A leg that does not carry the book's significance is a passenger,
   and passengers get removed — a book that loses a leg to P6 twice
   is re-designed or closed, not patched.
6. **Broker fills kill the edge** (K7). If realistic fills erase the
   premium (vol) or the tilt (QV) and the fill model was correctly
   calibrated, the leg dies. The model gets recalibrated once; the
   legs do not get retuned to fit the broker.
7. **The vol leg has no live data route.** If no options data +
   execution route is secured (user's call) and the vol leg can
   never leave replay, the book is a two-leg QV tilt, not the
   designed three-leg book — that is a different product and needs
   its own pre-registration, not a quiet amputation of the vol leg.

## 11. Contingency — #105 and #107

#105 (insider purchases) and #107 (aggregate 13F) are still in flight
and will land in the next day or so. The pivot becomes final at
assessment point 1 if neither produces a candidate that passes first
window + clean placebo. If one does produce a candidate:

- It goes through the gauntlet (placebo, second protocol,
  second-window validation) — the same gauntlet as always. No
  shortcuts because the pivot is underway.
- If it survives, it joins the book as a **fourth leg**, with its own
  pre-registered construction, sizing (risk-budgeted the same way
  as §4 — its worst historical drawdown/episode sets its weight),
  and kill switches (same K1–K7 structure, leg-specific triggers).
  It does not change the construction of the three founding legs,
  and it does not change the book's pass criteria (§9) — it must
  pass P6 (contributor bar) in the next portfolio test to stay.
- If it fails the gauntlet, the pivot stands as designed here.

## 12. Open questions (for the user — all are his call)

1. **Broker for vol validation (Phase 2C):** **RESOLVED 2026-12-03: IBKR paper**, user chose it. Free TWS trial (30 days, no live account) is the no-commitment way in; permanent paper account needs a live account approved first.
2. **Live options data route** for the forward vol leg (§7 gap) — **RESOLVED 2026-12-03: Yahoo Finance via yfinance**, user chose it over holding out for the broker route. Broker data remains an option for Phase 2C execution validation, but the forward vol leg's data route is Yahoo.
3. **Book notional $100,000 paper** (§3) — confirm, or set another
   number (the vol sleeve must stay ≥ $30,000 for integer spreads
   at #84's unit, or the vol weight/sizing must be re-derived).
4. **QV data rebuild:** the EPS panel rebuild with the fixed
   extractor (F-39) plus a monthly refresh cadence — worth the
   fetch cost now, or deferred until the portfolio test is staffed?
5. **Endgame (unchanged from ground zero):** family fund or a
   business trading for others? Unanswered — it decides nothing in
   this design, but it decides what "the product" means in Phase 3.

## References (record only)

- `arsenal/ground_zero_redesign.md` — pivot rule, five principles,
  stages and assessment points.
- `arsenal/design/grading_system.md` §5 — contributor bar vs Grade B
  (contributor status needs the #89 bar: correlation before the
  combined return + sign-flip bootstrap; only labelled contributor
  is #89's vol sleeve).
- `arsenal/design/portfolio_test89_preregistration.md` §7 +
  `arsenal/portfolio_test89/results/report.md` — contributor bar
  first use; rescue hypothesis ruled out (F-21).
- `arsenal/volatility/short_strangle/put_write_defined_risk_design.md`
  + `put_write_defined_risk.md` — #84 design + results.
- `arsenal/valuation_pershare_test104/results/report.md` —
  #104 (F-37); `arsenal/ml_fundamentals_test102/results/report.md`
  — #102 (F-36).
- `arsenal/factor_breadth/results/report.md` — #88 (F-18, F-19):
  why the book's legs are #102/#104, not #88.
- `arsenal/pead_test90/results/report.md` (#90 VOID),
  `arsenal/pairs_test92/results/report.md` (#92 VOID).
- `arsenal/research/` findings F-20, F-21, F-31, F-32, F-36, F-37,
  F-39 — see `arsenal/findings.json`.
- `~/workspace/projects/ai-trading/paper_engine/PAPER_ENGINE.md` +
  `test_report.md` — engine design + harness results (26/26).
