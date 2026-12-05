# ARGUS — Adaptive Regime-Governed Unified Sleeves (tailored algo design)

**Status: DESIGN ONLY (2026-11-29).** No test has been run, no parameter
has been fit or tuned on data, no backtest exists. Every number below is
fixed here, before any run, so a builder can implement ARGUS without
inventing anything — and so the test, when it runs, is a test of this
design, not of the builder's discretion. Paper only, no live trading,
no EC2.

**Why this algo, why now:** ~69 tests, zero admitted weapons, no
provisional leads outstanding. Broad basic-algo testing is paused on the
user's direction (2026-11-29); the focus is tailored algos. The strangle
family is 0-for-3 (v2 uncapped, v3 loss cap, v4 21-DTE exit — all
rejected, and each exit rule failed differently). The fitted-model round
(round 16) showed that fancier estimators on the same price-only data
degenerate to "price is a random walk" (Kalman q_drift → 1e-12, OU
half-life ~20 days and growing with history, HMM drift ≈ 0, Johansen
rank 0, spectral white noise). So ARGUS does not fit a fancier level
model. It is a different STRUCTURE built from what the 69 tests actually
showed — inductive — with higher-level mathematics as the machinery,
not as decoration.

## 1. The inductive evidence base (what the data showed)

Each claim below is an observed result, with its source. The design in
§2–§5 is built from these and nothing else.

- **E1 — Ranking carries weak but real information; direction does
  not.** Cross-sectional momentum beats random everywhere it was tried
  (B1, B7, B11; market-neutral beats random by ~19–23pp per fold), with
  pooled gross +1.39% (B11, long-only) to +1.66% (B7). Directional
  gross edges are ≈ 0 in both directions on every asset class
  (~60+ H1 cells, FX, stocks 1h, commodities). The market-neutral
  version (long top 3 / short bottom 3) keeps a positive hedged gross
  (+0.20%/trade) while beta cancels — but +0.20% < 0.30% costs, so the
  edge sits between cost regimes.
- **E2 — Vol regimes are persistent; vol itself is the only stable
  structure.** HMM found real persistent vol regimes (persistence
  0.83–0.85) even while its drift estimate was ≈ 0. Vol-of-vol gating
  was noise, but the regime persistence itself is real. Vol clusters;
  direction does not.
- **E3 — Tails dominate everything.** Single trades/episodes decide
  every near-miss: strangle v2 Mar-2020 trade −$8,486.30 (84.86% of
  capital, equity negative); NATGAS drawdown −54.59%; B11 top-5
  180.71% of gross (five Nov–Dec 2024 alt-season rides); portfolio
  sleeves top-5 54.67%. Concentration is the recurring killer, and
  every exit rule tried on the tail failed differently (v3 loss cap:
  saved the tail, bled in normal vol; v4 21-DTE exit: saved the tail,
  turned the best trade into the worst by locking in the panic price).
- **E4 — Price-only level models degenerate to random walk.** Round 16
  (Kalman MLE, fitted OU with tradeability gate), Johansen pairs (rank
  0 both pairs), spectral (white noise), corrected Hurst (16/16
  rejected). Fitting harder does not find what fixed rules missed; it
  measures the absence more precisely.
- **E5 — Costs decide verdicts.** GBPUSD fails at 0.30%, passes at
  0.05%; gap-fade gross sits between the two regimes; overnight drift
  break-even 0.0482% vs the 0.05% cost. Any design must be judged at
  realistic per-class costs, and its break-even cost reported.
- **E6 — The risk system is half the game.** The no-signal control
  (vol targeting + drawdown stand-down, zero signal) pooled +4.69%,
  Sharpe 0.27 — and the best signal hunt beat it by only +2.87pp of
  return and +0.23 of Sharpe on the same universe. Risk control alone
  is a lower-vol way to hold the market, not an edge — but the gap
  between "risk system alone" and "risk system + signal" is small,
  which means the risk system is doing much of the work in every hunt.
- **E7 — Fear has a real per-trade edge but sparse exposure.** Fear &
  Greed < 40: forward 5d +4.37%, t = 9.60, all 10 assets positive, and
  it survives a 1-day publication lag (+3.96%). But the forward test
  (B16) pooled only +1.74% (Sharpe 0.41) — fear days are rare, so the
  portfolio barely moves. The edge is real and episodic; it belongs as
  a sleeve, not a standalone weapon.
- **E8 — The vol premium exists in the data but no tested rule captures
  it.** Random strangles (5-seed median) made +16.46% over 2017–2024 —
  the premium is visible — while the 30-delta rule made +27.59% (v2)
  with a −124.73% drawdown, −3.90% with a loss cap (v3), and −33.05%
  with a 21-DTE exit (v4). The premium is real; the capture mechanism
  is the unsolved part. The vol sleeve below therefore sizes by
  worst-case loss, not by conviction, and exits on a vol-regime trigger
  rather than a P&L trigger (the two P&L/time exit rules both failed).

## 2. Design principles (from E1–E8)

1. **No single signal carries the portfolio.** Three sleeves from three
   different return sources (ranking, fear, vol premium), each weak
   alone, combined by a meta-allocator. The portfolio-sleeves test
   (B22, Gate B 7/8) showed diversification halves concentration
   (124.5%/105.2%/97.3% → 54.67%) — but its three sleeves all rode the
   same 4h crypto episodes. ARGUS's sleeves are chosen for low
   cross-correlation of RETURNS (verified at build time: pairwise
   sleeve daily-return correlation < 0.30 on the warm-up window, a
   pre-registered construction check, not a tuning knob).
2. **The risk system is a first-class component, not plumbing.** Vol
   targeting, quarter-Kelly caps, drawdown stand-down, and hard
   position caps are specified with the same precision as the signals.
3. **The regime model is a filter, not a signal.** It predicts the VOL
   regime (which is persistent, E2) and governs sizing and sleeve
   availability. It never predicts direction (E4: level models
   degenerate). This is the surviving value of the round-1 HMM, used
   the way the evidence supports.
4. **Size by vol, not by conviction.** Every position is vol-scaled;
   the vol sleeve is sized by worst-case (3σ) loss. Nothing in ARGUS
   is sized by how confident the signal looks.
5. **Every component is replaceable, and the test must be able to say
   the machinery mattered.** The ablation suite (§7) is part of the
   design: if the no-regime version matches the full version, the HMM
   adds nothing and the "tailored" claim is falsified even if the
   algo passes.

## 3. Architecture

```
                        ┌─────────────────────────────────┐
                        │  REGIME GOVERNOR (HMM, §4.1)  │
                        │  LOW / NORMAL / HIGH  (daily)   │
                        └──────────────┬──────────────────┘
                                       │ sets σ_target, sleeve on/off
        ┌──────────────────────────────┼──────────────────────────────┐
        │                              │                              │
 ┌──────▼───────┐            ┌─────────▼────────┐           ┌─────────▼────────┐
 │ Sleeve M     │            │ Sleeve F         │           │ Sleeve V         │
 │ ranking /    │            │ fear bounce      │           │ vol premium      │
 │ momentum     │            │ (F&G < 40)       │           │ short strangle   │
 │ market-neutral│           │                  │           │ vol-scaled,      │
 │ risk-adjusted│            │                  │           │ vol-trigger exit │
 └──────┬───────┘            └─────────┬────────┘           └─────────┬────────┘
        │                              │                              │
        └──────────────────────────────┼──────────────────────────────┘
                                       │
              ┌────────────────────────▼────────────────────────┐
              │  META-ALLOCATOR (§4.6, monthly, Sharpe-based)  │
              │  + QUARTER-KELLY CAPS (§4.7)                    │
              │  + PORTFOLIO VOL TARGETING (§4.8, daily, λ)     │
              │  + DRAWDOWN STAND-DOWN + HARD CAPS (§4.9)       │
              └─────────────────────────────────────────────────┘
```

**Test capital: $100,000** (not the $10k standard). Reason, stated
plainly: one SPY strangle's 3σ loss is ≈ $9,500 (worked example in
§4.5) — at the $10k standard the vol sleeve is untestable, because any
honest max-loss cap gives n = 0 strangles. All gates applied to ARGUS
are ratio-based (returns, Sharpe, DD%, top-5%, HHI, t-stat), so the
scale does not flatter any check; costs are charged in dollars exactly
as in v2/v3 ($0.65/leg, bid/ask spreads). The $100k scale is a
feasibility requirement of the vol sleeve, not a way to buy a better
score — and the design notes it as a limitation: ARGUS as specified
needs ≥ ~$50k of capital to run live; at $10k the vol sleeve cannot
exist.

**Configurations (two, both pre-registered here):**

- **ARGUS-FULL (primary):** all three sleeves, window 2024-01-02 →
  2026-11-27 (the intersection of the crypto 4h panel, the stock panel,
  and the options data), same 3 folds as every B hunt (Fold 1
  2024-09–2025-04, Fold 2 2025-05–2025-12, Fold 3 2026-01–2026-11).
  Protocols R + W + B. Warm-up for all estimators: 2024-01-02 →
  2024-08-30 (the B discovery warm-up window).
- **ARGUS-LONG (Protocol L):** sleeves M (stock panel only — the crypto
  4h panel's history, 2024–2026, does not support three windows) + V,
  windows 2008–2013 / 2014–2019 / 2020–2026. Fear sleeve excluded
  (Fear & Greed data starts 2018). Protocol L only.

**Data (all already fetched and cached in the arsenal — no new data
needed):** Panel C — 10-asset 4h crypto (BTC, ETH, SOL, XRP, ADA,
AVAX, DOGE, DOT, LINK, LTC), Binance.US, 6,371 bars each, same series
as B11/B12. Panel S — 6 US stocks daily (AAPL, MSFT, NVDA, SPY, AMZN,
GOOGL), Yahoo raw open/high/low/close, 2020–2026 (FULL) and 2008–2026
(LONG). SPY monthly option chains, GitHub mirror
(`anahatsingh-ui/options-dataset-hist`), validated in
`research/options_data_feasibility.md` (V1–V3 passed). Fear & Greed
daily, alternative.me (same series as B16). Costs: 0.30% round-trip on
crypto turnover, 0.05% on equities, options $0.65/leg at entry + the
bid/ask spread (sell at bid, buy back at ask).

## 4. Equations and rules (all parameters fixed here)

Notation: t indexes days (the portfolio operates on a daily clock;
the crypto sleeve rebalances daily at 00:00 UTC, the stock sleeve at
the daily close, the options sleeve monthly). E_t is portfolio equity
at the close of day t. All estimators use data strictly before t
(trailing windows only) — no look-ahead anywhere.

### 4.1 Regime governor — 3-state HMM on vol features

**Features (daily, computed from Panel S + SPY):**

- Realized vol: Yang–Zhang 20-day estimator on SPY OHLC. With N = 20,
  O_i, H_i, L_i, C_i the open/high/low/close of day i:

  (1) σ²_overnight = (1/(N−1)) · Σ_{i=1..N} [ln(O_i/C_{i−1}) − m_o]²,
      where m_o is the mean of ln(O_i/C_{i−1}) over the window.
      σ²_open-close = (1/(N−1)) · Σ [ln(C_i/O_i) − m_c]².
      σ²_RS = (1/N) · Σ [ln(H_i/C_i)·ln(H_i/O_i) + ln(L_i/C_i)·ln(L_i/O_i)].
      k = 0.34 / (1.34 + (N+1)/(N−1)).
      σ²_YZ = σ²_overnight + k·σ²_open-close + (1−k)·σ²_RS.
      σ_YZ = √σ²_YZ (daily vol; annualize × √252 where needed).

- Dispersion: D_t = std across the 6 Panel S assets of their trailing
  20-day log returns. (High dispersion = stock-picking environment;
  low dispersion = beta dominates.)
- Trend strength: T_t = |r_SPY,30d| / σ_YZ,30d, where r_SPY,30d is the
  trailing 30-day log return of SPY and σ_YZ,30d is the 30-day
  Yang–Zhang vol.

Feature vector x_t = [ln σ_YZ,20d, D_t, T_t], each component
standardized using the expanding-history mean and std (data strictly
before t).

**Model:** hidden states S_t ∈ {1, 2, 3}, Gaussian emissions with
diagonal covariance:

  (2) x_t | S_t = j ~ N(μ_j, diag(σ²_j)),  j = 1, 2, 3.
      Transition matrix A (3×3), initial distribution π.

**Estimation:** Baum–Welch (EM) maximizing the log-likelihood of the
observed feature sequence. Fit on expanding history only; re-estimated
on the first trading day of each month using all data before that day.
Initial fit on the warm-up window (FULL: 2024-01–2024-08; LONG:
2015–2019 — the options sleeve's history start). EM runs to
convergence (log-likelihood change < 1e-6) or 200 iterations, whichever
comes first; 5 random restarts, keep the highest-likelihood fit (this
is estimation, not tuning — the restarts are part of the estimator,
fixed here).

**State labels (fixes label-switching across refits):** after each fit,
label the states by their fitted mean realized vol: LOW = lowest
μ_j[ln σ], NORMAL = middle, HIGH = highest.

**Filtered regime (daily):** forward recursion
α_t(j) = P(x_1..x_t, S_t = j) = [Σ_i α_{t−1}(i)·A_{ij}] · N(x_t; μ_j, σ²_j);
γ_t(j) = α_t(j) / Σ_k α_t(k). Regime R_t = argmax_j γ_t(j), with
**5-day hysteresis:** a regime change takes effect only after 5
consecutive days with the same argmax; otherwise the previous regime
persists. (Without hysteresis the governor would whipsaw on every
one-day vol spike — the v3 lesson, restated as a rule.)

**Why this HMM is not round 1's HMM:** round 1's HMM estimated the
DRIFT of log price and traded on it; its drift came out ≈ 0 and the
model degenerated. This HMM estimates the VOL regime from vol,
dispersion, and trend-strength features and never touches price drift.
It governs sizing and sleeve availability; it never takes a directional
position.

### 4.2 Sleeve M — risk-adjusted cross-sectional momentum (market-neutral)

Panel C (4h, FULL) and Panel S (daily, LONG). Trailing 30 calendar
days for both (180 bars on 4h, 30 bars on daily).

  (3) s_{i,t} = (r_{i,30d} − r̄_mkt,30d) / σ_{i,30d},
      where r_{i,30d} is asset i's trailing 30d log return, r̄_mkt,30d
      is the equal-weight panel mean, and σ_{i,30d} is asset i's
      trailing 30d close-to-close daily vol.

  Selection: long the top 3 assets with s_{i,t} > 0; short the bottom
  3 with s_{i,t} < 0. Fewer if fewer qualify; an empty side holds cash.
  (Deliberate change from B11/proposal 1, which ranked on the RAW
  momentum ratio: raw ranking selects the most volatile assets — B11's
  top trades were all alt-season high-vol names. Dividing by σ_i is the
  inductive correction: rank on risk-adjusted momentum.)

  Within-side weights (inverse 14d vol):
  (4) w_{i,t} = (1/σ_{i,14d}) / Σ_{j in side} (1/σ_{j,14d}).

  Each side targets 5% vol (10% total) before the portfolio scaling
  in §4.8. Max-hold 5 days + re-entry ban (same as B12): after a
  position exits (max-hold or signal flip), that asset cannot re-enter
  the same side for 5 days. Rebalance daily (00:00 UTC for Panel C,
  close for Panel S).

### 4.3 Sleeve F — fear bounce (B16 verbatim)

  (5) If F&G_{t−1} < 40 (lagged 1 day — the publication lag B16
      verified): hold ALL 10 Panel C assets, inverse-14d-vol weights
      as in (4), 5-day hold + re-entry ban. Otherwise the sleeve holds
      cash. (B16's forward test: pooled +1.74%, gross +0.58%, Sharpe
      0.41, DD 3.59% — weak alone, episodic, uncorrelated with M.)

### 4.4 Sleeve V — vol premium, vol-scaled and vol-exited

Entry and selection are the v2 rule verbatim (the only strangle rule
that made money pooled, +27.59%): first trading day on which the NEXT
monthly (third-Friday) expiry is ≤ 45 DTE; nearest 30-delta call
(0.25–0.35) and put (−0.35 to −0.25) by dataset delta; filters bid > 0,
ask > bid, IV ≤ 1.0; skip months with no qualifying expiry and record
it; holiday rule (third Friday a market holiday → preceding Thursday,
OCC rule). Sell at bid; commissions $0.65/leg at entry; cash settlement
at intrinsic; early-assignment/pin risk unmodelled (same as v2/v3/v4).

**Exit — vol-triggered, not P&L-triggered (the one change from v2):**
let σ_entry be the 10-day Yang–Zhang vol of SPY at the entry close.
At each subsequent daily close compute σ_10d,t. Exit at the first
close where σ_10d,t > 2 · σ_entry on **3 consecutive closes**;
buy back both legs at ask at that close. If the trigger never fires,
hold to expiry as in v2.

  (6) Exit at the first t with σ_10d,t−2, σ_10d,t−1, σ_10d,t all > 2·σ_entry.

Why this trigger and not v3's loss cap or v4's 21-DTE exit: v3 fired on
the position's P&L and caught one-day mean-reverting spikes (5 of 11
firings in 2018, 5 winners killed); v4 exited on the calendar and
locked in the panic price (Apr-2020: +$1,233 → −$2,128). The vol
trigger with a 3-day confirmation fires only when the vol REGIME
itself has changed and stayed changed — a one-day gap that reverses
does not trigger it. Whether that distinction survives contact with
the data is exactly what the test measures.

**Sizing — worst-case loss, not conviction:**

  (7) L_3σ = 3 · σ_d · √DTE · S · 100,
      n_t = floor(0.10 · E_t / L_3σ), capped at n_t ≤ 3,
      where σ_d = daily Yang–Zhang vol of SPY at entry, DTE = calendar
      days to expiry, S = SPY close at entry, E_t = portfolio equity.

A 3σ move over the remaining life then costs at most 10% of equity per
strangle. Worked example (the numbers that forced the $100k capital):
E = $100,000, σ_d = 1.0%, DTE = 40, S = $500 →
L_3σ = 3 × 0.01 × √40 × 500 × 100 ≈ $9,487 → n = floor(10,000/9,487)
= 1. The Mar-2020 trade at this sizing loses $8,486 on $100k = 8.5%
instead of 84.86% — survivable, and the vol trigger would have fired
before expiry in any case. At the $10k standard, n = 0: the sleeve
cannot exist, which is itself a finding about the vol premium at
retail scale.

### 4.5 Meta-allocator (monthly)

On the first trading day of each month, for each sleeve s compute its
trailing-126-day Sharpe on standalone daily net returns (net of costs,
annualized by √252):

  (8) a_s = max(Ŝ_s, 0.2);  w_s = a_s / Σ_j a_j;
      then clamp w_s ∈ [0.10, 0.50] and renormalize to sum to 1.

The 0.2 floor on Sharpe and the 0.10 weight floor mean no sleeve is
ever zeroed by the allocator — the allocator tilts, it does not chase.
(The floor is the guard against the meta-allocator becoming a
momentum-chaser on sleeve performance; the 126-day window and monthly
rebalance are the speed limits.)

### 4.6 Quarter-Kelly cap (monthly, per sleeve)

Trailing-126-day sleeve daily net returns: mean μ̂_s, variance σ̂²_s.
Shrinkage toward zero (the honest response to a noisy mean — every
sleeve's μ̂ is small and uncertain):

  (9) μ̃_s = μ̂_s · 126 / (126 + 60) = 0.677 · μ̂_s.
      f*_s = 0.25 · μ̃_s / σ̂²_s, clamped to [0, 0.50].

Sleeve leverage L_s ≤ f*_s, applied after the vol-target scaling in
§4.7. If f*_s = 0 the sleeve's allocation sits in cash (its weight is
not reallocated — the floor in §4.5 and the Kelly cap in §4.6 can
disagree, and the resolution is cash, not reallocation). The clamp is
expected to bind often; that is intentional — quarter-Kelly on a noisy
μ̂ is aggressive, and the clamp is the safety.

### 4.7 Portfolio vol targeting (daily)

  (10) λ_t = σ_target(R_t) / σ̂_p,t,  λ_t ∈ [0, 1.5],
       where σ̂_p,t is the trailing-63-day realized vol of the
       portfolio's own daily net returns (annualized), and
       σ_target(R_t) = 12% if R_t = LOW, 10% if NORMAL, 6% if HIGH.

All positions are scaled by λ_t daily. The regime enters sizing here:
in HIGH, the target vol nearly halves.

### 4.8 Drawdown stand-down + hard caps (portfolio level)

Equity peak tracking: DD_t = E_t / max_{u≤t} E_u − 1.

  (11) If DD_t ≤ −10%: halve all exposure (λ × 0.5) until DD recovers
       above −10%. If DD_t ≤ −15%: flat (cash) for 20 calendar days;
       resume at half exposure; restore full exposure after 20 further
       days with DD > −10%. (Same rule as the B-track risk system.)

Hard caps (same as the simulated paper engine): single position ≤ 10%
of E_t; single sleeve ≤ 50% of E_t; gross exposure ≤ 150%.

### 4.9 Regime behaviour table (the complete specification)

| Regime | σ_target | Sleeve M | Sleeve F | Sleeve V |
|--------|----------|----------|----------|----------|
| LOW | 12% | full | full | full — new entries allowed |
| NORMAL | 10% | full | full | full — new entries allowed |
| HIGH | 6% | half size (the sleeve is market-neutral; the risk is gap risk on the short leg) | full (its edge IS fear days) | NO new entries; open strangles under the §4.4 vol-triggered exit |

The governor changes sizing and availability only. It never changes a
sleeve's signal, never picks direction, never overrides a sleeve's
own exit.

## 5. Test plan (pre-registered here, run later)

**Primary:** Protocol R (robustness) + Gate R on ARGUS-FULL; Protocol L
(long-horizon) + Gate C on ARGUS-LONG.

**Comparison (same trades, re-scored):** Protocol W + Gate W and
Protocol 2 + Gate B on both configurations. Protocol 1 (per-cell
70/30) does not apply to a portfolio and is recorded as N/A, not
forced — a portfolio has no single-asset cell to judge.

**Baselines (both configurations):** random entries matched on trade
count and holding period (seed 42 + 5-seed median, as in Gate B);
benchmark pre-registered by configuration: equal-weight buy-and-hold
of the traded panels for FULL (the B22 benchmark), cash (0%) for the
hedged/vol components — reported both ways, with the pre-registered
primary being the equal-weight B&H for FULL and cash for LONG's
hedged sleeve mix. (The benchmark choice is fixed here, not after
seeing numbers.)

**Ablations (run with the primary test, same data, same protocols):**

| ID | Variant | What it isolates |
|----|---------|------------------|
| A0 | ARGUS full (as specified above) | — |
| A1 | ARGUS-no-regime: regime fixed NORMAL (σ_target 10%, all sleeves full always) | Whether the HMM governor adds anything at all |
| A2 | ARGUS-equal-weight: meta-allocation replaced by w_s = 1/3 each | Whether the Sharpe-based allocator adds anything |
| A3 | ARGUS-no-Kelly: Kelly cap removed (f* = ∞) | Whether the Kelly cap adds anything |
| A4 | Single sleeves (M, F, V alone, with the same risk system) | What each sleeve contributes; M and F are already known (proposal 1, B16), V is v2/v3/v4 |

## 6. Prior (stated before running — what is expected and why)

- **Pooled gross:** +0.3–0.6% per trade. The components, standalone,
  are M +0.20% (hedged), F +0.58%, V ≈ +0.29% (v2's +$29.35/trade
  on $10k notional). A vol-targeted mix should land in that range —
  the combination is not expected to invent gross edge, only to
  preserve it while the risk system cuts the drawdown.
- **Sharpe:** 0.6–1.0 (best sleeve standalone was B12 at 1.37, best
  portfolio so far B22 at 1.10; ARGUS must beat B22's 1.10 to claim
  the machinery added anything).
- **Drawdown:** ≤ 15% (the stand-down + vol scaling must keep it
  there — v2's −124.73% is the failure to beat; B22's −4.15% is the
  standard to match).
- **Concentration:** top-5 ≤ 50%, HHI ≤ 0.08, episode share ≤ 25%
  (the construction claims to fix concentration — §7.3 is the test
  of that claim).
- **Significance:** t ≥ 2.0 on mean per-trade net OOS return.
- **Subjective P(pass Gate R): ~15–25%.** Deliberately low. Every
  component's standalone gross is small; the combination's value is
  in the risk system, and the risk system has never yet turned a ~0
  gross edge into a passing Sharpe (no-signal control: Sharpe 0.27).
  The prior is that ARGUS probably fails — most likely on gross edge
  (A0 ≈ A1 ≈ the sleeves) or on concentration (the vol sleeve's
  episodes). The design is worth testing because its failure modes are
  informative: each one tells us which part of the structure doesn't
  work, unlike the 69 single-rule tests, whose failure mode was always
  the same ("gross ≈ 0").

## 7. Falsification — what would kill this design

1. **Pooled gross ≤ 0 under Protocol R.** The combination adds no
   edge; the sleeves' weak grosses do not add up to a real one.
2. **Ablation A1 ≈ A0** (no-regime matches full on pooled return,
   Sharpe, and drawdown, within noise). The HMM governor adds nothing
   — the "tailored" claim is falsified even if A0 passes, and any pass
   is attributed to the sleeves, not the machinery.
3. **Fails Gate C's C9 (HHI) or C10 (episode share).** The design's
   central construction claim is that it fixes concentration. Failing
   them falsifies that claim even if returns are positive.
4. **Fails Protocol L** (≤ 1 of 3 windows pass on C1/C4/C6, or a
   gross-edge sign flip). Regime luck, same as the five withdrawn
   admissions.
5. **Drawdown > 15%.** The risk system failed its job — the one thing
   the design is most confident about.

Any one of these falsifies ARGUS as a tailored algo. (A pass under
Gate R + Gate C + Protocol L, with A1 clearly worse than A0, would be
the first evidence in 69 tests that structure + machinery beats
single rules — and it would still need the paper bar: two protocols +
second window, which Protocol L already embodies.)

## 8. Risks and limitations (stated before running)

- **Complexity is itself a failure mode.** ARGUS has more moving parts
  than any tested algo (HMM + 3 sleeves + meta-allocator + Kelly +
  vol targeting + stand-down). More parts = more ways to be wrong, and
  more ways for a bug to masquerade as an edge. Mitigation: the
  ablations (§5) and the trade-set cross-checks (the vol sleeve's
  trade set must match v2's 116 trades exactly, as v3 asserted and
  passed).
- **HMM state labels can rotate.** The §4.1 labelling rule (by fitted
  mean vol) fixes this mechanically, but a refit that splits NORMAL
  into two states (or merges LOW and NORMAL) changes behaviour
  without changing the spec. The monthly refit log (fitted μ_j, A,
  log-likelihood) is part of the test output so a rotation is visible.
- **The meta-allocator chases past Sharpe.** The 126-day window,
  monthly rebalance, 0.10 floor, and 0.50 cap are the speed limits —
  but a sleeve that had one good quarter will still be overweighted
  for the next one. Ablation A2 measures exactly this.
- **The vol sleeve needs ≥ ~$50k of capital.** At the $10k standard
  it cannot exist (n = 0 under the §4.4 sizing). ARGUS as specified
  is a $100k design; that is a real limitation on who can run it, and
  it travels with any admission.
- **The whole thing may repackage a ~0 gross edge with machinery.**
  That is the prior's central risk (§6) and the reason the ablation
  suite exists. If A0 ≈ A1 ≈ the sleeves, the honest conclusion is
  that structure did not help — and the next step is not a more
  complex ARGUS, it is a different return source (carry/roll data, or
  the maker-flow venue in the paper engine).

## 9. What ARGUS is not

- **Not a fitted level model.** No drift is estimated on price — the
  round-16 lesson (Kalman q_drift → 1e-12, OU half-life growing with
  history, HMM drift ≈ 0) is built into the design as a prohibition:
  the HMM predicts the VOL regime from vol/dispersion/trend-strength
  features, never the direction of price.
- **Not a prediction model.** No component forecasts the next move.
  The momentum sleeve ranks; the fear sleeve reacts; the vol sleeve
  harvests a premium. The only forecast in the system is "vol regimes
  persist" (E2, persistence 0.83–0.85) — and that forecast is about
  risk, not return.
- **Not a rescue of any closed lead.** It reuses components (the v2
  strangle rule, the B16 fear rule, the B12 momentum mechanics) but
  none of them is admitted, and ARGUS's verdict does not change any
  of theirs. NATGAS stays CLOSED, GBPUSD stays CLOSED, the strangle
  family stays 0-for-3.

## 10. Builder checklist (implementation, no invention allowed)

- [ ] Data: Panel C 4h (cached, B11/B12 series), Panel S daily
  (cached), SPY chains (mirror, cached under
  `research/options_data/`), F&G (cached, B16 series). No new fetches
  except re-verifying cached anchors (AAPL $75.09, SPY $324.87 on
  2020-01-02; strangle trade set = v2's 116 trades).
- [ ] HMM: Baum–Welch, 5 restarts, expanding history, monthly refit,
  5-day hysteresis, labels by fitted mean vol. Log every refit.
- [ ] Sleeves: M (§4.2), F (§4.3), V (§4.4) exactly as specified —
  including the max-hold + re-entry ban, the 3-day vol-trigger
  confirmation, and the n_t ≤ 3 cap.
- [ ] Sizing stack in order: sleeve signals → inverse-vol weights →
  meta-allocation (monthly) → Kelly cap (monthly) → vol-target λ
  (daily) → DD stand-down → hard caps. The order matters: the Kelly
  cap applies AFTER vol targeting, so it can only reduce leverage.
- [ ] Accounting: costs as in §3; strangle P&L exactly as v2 (premium
  − exit cost − $1.30); equity curve daily, marked at ask for open
  strangles (v3's stricter marking, not v2's intrinsic lower bound).
- [ ] Outputs: per-sleeve standalone results + A0–A4 ablations +
  Gate R + Gate C + Gate W + Gate B scores + t-stats + HHI + episode
  shares + the HMM refit log + the meta-allocation weight history.
- [ ] No tuning. If any parameter in §4 turns out to be unimplementable
  as written (missing data, ambiguous rule), STOP and report — do not
  substitute a value. The design is the spec; an unimplementable spec
  is a design failure, not a builder's choice.
