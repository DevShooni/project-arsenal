# Trading Arsenal — Living Scorecard

Paper trade only. No live money. No EC2.
Created 2026-11-29 (framework step of the arsenal build).
Conventions: $10,000 paper, 0.30% round-trip costs (0.10% fee + 0.05%
slippage per leg), 70/30 in-sample/out-of-sample split, fit only in-sample,
no lookahead, no tuning on the test set. Default window: 120 days,
2026-08-01 → 2026-11-29 (BTC/ETH 15m: 11,521 bars; 1h: 2,881 bars;
split 2026-10-24 09:00 UTC). See `README.md` and `../FOUNDATIONS.md`.

**Labelling cutover (2026-11-29):** NULL = powered failure (|t| ≥ 2.0 where a t-stat was computed, else ≥ 150 pooled OOS trades); INCONCLUSIVE = underpowered failure (|t| < 2.0, else < 150 trades). Earlier entries were relabelled under this rule; the 150-trade fallback is a heuristic, not a power calculation. INCONCLUSIVE means the entry failed as observed — the label says only that the failure lacks the power to be a firm null, not that the entry might be an edge.

## Phase 2 — Simulated paper engine (built 2026-11-29, infrastructure only)

Route decided by the user 2026-11-29: hybrid — simulated engine first,
then a real broker's paper account to validate fills. The validation
broker does **not** have to be Alpaca (user correction 2026-11-29):
Alpaca is one option; IBKR paper or another broker's paper account are
equally valid. Paper trading itself **cannot start yet** — zero admitted
algos, no provisional leads. The engine is ready for the day an
algo+protocol combo qualifies (bar: passes under at least two protocols
AND survives second-window validation).

`../paper_engine/`: `PaperBroker` — algo-agnostic simulated broker,
$10k fixed capital, fills at modelled bid/ask + slippage (grows with
order size vs bar volume) + fees, per-algo books with portfolio-level
netting, risk rules (per-algo position limit, portfolio gross-exposure
limit, per-algo drawdown 10%, portfolio drawdown 15%) with kill
switches that stand an algo (or all algos) down and flatten its book —
stood-down algos never auto-resume. Long-only; no shorting. Replay mode
is deterministic from cached bars; a Binance.US public-klines feed
(no keys) is the live-forward feed. Daily P&L reconciliation against
backtest prediction is built in. Test harness `test_engine.py`: **26/26
checks passed**, including a dummy two-algo BTC 1h replay (36 fills,
equity $9,119.28, deterministic across runs). The dummies are test
placeholders, NOT admitted algos. Still missing before Phase 2 starts:
admitted algos; conductor wiring to drive the engine live; the
real-broker validation step (if real fills are systematically worse
than modelled fills, the fill model is re-calibrated, not the algos);
live-feed hardening (retry/backoff, gap detection). See
`../paper_engine/PAPER_ENGINE.md` and `../paper_engine/test_report.md`.

## Category map — framework categories (weapon families)

Each family is a folder with its own harness/scorecard adapted to it.
All families share one small common module (`common.py`: capital, costs,
split, data, indicators, metrics, baselines) and one admission gate
(`scorecard.py`). A family harness never redefines the gate.

| Category | What it is for | Used when (market conditions) | Weapons |
|----------|---------------|-------------------------------|---------|
| `trend_following/` | Ride sustained directional moves; buy strength, exit when it fades | ADX high, EMA separation wide, persistent direction | H1 momentum ❌, H2 momentum ❌, spectral dominant-cycle ❌, Hurst-gated ❌ (round-2 pass was a broken estimator; corrected R/S + DFA failed 16/16 cells in round 3 (15 INCONCLUSIVE, 1 NULL)), H2 momentum 4h/daily ❌, stocks daily 6y ❌ (11/12 cells, round 4), FX majors daily 6y ❌ (round 7, 0/12), stocks 1h 2y ❌ (round 8, 0/12), commodities daily 6y ❌ (round 13, 0/5 momentum cells — GOLD momentum closest: OOS +40.71%, 26t, gross +1.748%, fails only on trade count <30) |
| `mean_reversion/` | Fade extremes back to a (moving) mean | Ranging markets, stretched z-scores, stationary levels | H1 mean reversion ❌, 1h mean reversion (long window) ❌, H2 mean reversion ❌, OU ❌, H1 mean reversion 4h ❌ (round-2 provisional admissions WITHDRAWN in round 3 — rising-window validation falsified them), H1 mean reversion daily ❌, VoV-gated mean reversion ❌, AMZN 1d mean reversion ❌ (round-4 provisional WITHDRAWN in round 5 — falsified on 2014–2019 window), FX majors daily 6y ❌ (round 7, 0/12), stocks 1h 2y ❌ (round 8, 0/12), GBPUSD 1d mean reversion ❌ (round-9 admission WITHDRAWN in round 10 — third window 2008–2013 falsified it: OOS −5.86%, gross −0.102%), overnight gap fade ❌ (round 11, 0/6 — fade is ~+0.2%/trade OOS, below 0.30% costs, negative in-sample; also ❌ 0/6 under Framework W, first test of the new protocol — see Framework W section), cross-sectional idiosyncratic-move fade ❌ (round 12, 0/6 — gross edge ~0%/trade, dead zero, not even positive like the gap fade), commodities daily 6y ❌ (round 13, 4/5 mean-reversion cells — GOLD −33.98%, SILVER −39.28%, OIL −13.39%, COPPER +12.37% but loses to random; NATGAS 1d mean reversion ❌ (round-13 provisional admission WITHDRAWN in round 14 — second window 2014–2019 falsified it: OOS −47.41%, gross −1.259%, the largest sign flip yet) |
| `volatility/` | Model hidden vol/trend states; let the state choose trade/direction/size | Volatility clusters, regimes persist, direction is noise but vol is signal | HMM ❌ (falsified on second window, 0-for-8 cells), VoV-gated mean reversion ❌ (gate is noise), vol term structure ❌ (round 4, 0/4) |
| `breakout/` | Buy breaks of a compressed range | Vol compressed into a tight, well-defined range | Volatility breakout (Donchian-20 + ATR stop) ❌ |
| `pairs_relative_value/` | Trade the spread between two co-moving assets, not direction | Pair cointegrated / spread stationary in-sample | BTC–ETH cointegration ❌, lead-lag ❌, order-flow proxy ❌, funding-rate carry ❌ (round 4, 0 trades — threshold never fired; round 5 v2 at +30% in bull window also ❌ — gross barely clears 0.30%, negative at true 0.60% two-leg cost), BTC-dominance rotation ❌ (round 4, 0/2) |
| `event_driven/` | Trade only around a pre-registered event/session; sit out the rest | One fixed, pre-registered window; claim falsifiable in advance | US-session timing ❌, regime-switching ❌ (see note), funding-rate extreme fade ❌ (round 15, 0/2 — gross edge negative OOS on both cells) |
| `microstructure/` | Trade what happens inside the bar, at tick level: signed flow, book state, intraday seasonality | Tick-level signal with a 5-min (or shorter) horizon; flow, not price direction | Signed trade-flow imbalance (OFI) ❌ (round 6, 0/2 — gross edge dead zero) |

**Placement choices (documented):**
- **HMM → `volatility/`**, not trend-following. It models hidden vol/trend
  states; the state then informs trend/regime decisions elsewhere. Its
  outputs may be consumed by other families — an admitted HMM weapon's
  scorecard records which family consumes its signal.
- **Stochastic volatility / Ornstein-Uhlenbeck → `mean_reversion/`**
  (volatility-adjusted), with its vol model noted. If the vol model turns
  out to be the whole edge, it may gain a second home in `volatility/`.
- **Regime-switching → listed under `event_driven/`** with a note: it is a
  switching weapon (the regime event chooses the rule/direction/size), not
  a single rule. Its trend/mean-reversion legs are also recorded under
  their own families. It fails in all four cells either way (NULL on 15m, 249/251t; INCONCLUSIVE on 1h, 63/65t).

## Admission gate

A weapon is admitted **per asset/timeframe cell** (e.g. "admitted on BTC 15m"),
never globally. In-sample never admits a weapon. All five conditions must hold
**out-of-sample** on the 120-day window, applied mechanically by
`scorecard.admission_check()`:

1. **Beats random** — OOS total return > random entries on the same segment
   (seed 42, trade count and holding period matched to the weapon).
2. **Beats buy-and-hold** — OOS total return > buy-and-hold on the same segment.
3. **Positive gross edge above costs** — average gross profit per trade OOS
   > **0.30%** round-trip costs (i.e. average net per trade > 0%).
4. **Positive OOS return** — OOS total return > 0%. (For fixed-size weapons
   this follows from condition 3; for variable-size weapons it is an
   independent guard against sizing turning a per-trade edge into a loss.)
5. **Enough trades to trust** — **>= 30 OOS trades** in that cell.
   Why 30: the 1h mean-reversion "lead" (+3.0% BTC / +1.8% ETH) rested on
   15/17 trades and collapsed to −11.12%/−20.42% on 64 trades. Below 30,
   one or two trades decide the verdict. A weapon with fewer OOS trades
   may be reported as *promising* but is never admitted; it needs a longer
   window (or pooled BTC+ETH evidence, stated explicitly) to reach 30.

An admitted weapon is still only admitted **on the cells it passed**.
The AI later runs a weapon only where admitted, possibly several at once.
Admission on this single 120-day window is not a green light for live paper
trading — a second, different window is required first (see `README.md`).

**Realistic-cost gate variant (round 9 only, so far):** the standard gate
above uses the 0.30% crypto protocol cost. Where an asset class has a
demonstrably lower realistic cost — FX majors, ~0.02–0.05% round-trip —
a test may be pre-registered at that cost, with the gross-edge threshold
set to the same pre-registered cost, implemented in the test's own script
(the shared `common.py` / `scorecard.py` are never edited for it). An
admission under such a variant is labelled as such everywhere it appears
and is **not** interchangeable with a 0.30%-gate admission: at 0.30% the
round-9 cell loses money. The variant exists because the cost assumption
is a framework choice, and for FX the 0.30% bar tests the cost model,
not the rule.

## Admitted weapons

**Zero admitted weapons.** The round-13 provisional admission (NATGAS 1d mean reversion, standard 0.30% gate) was **WITHDRAWN in round 14** — see below. The arsenal is back to zero admitted weapons, no provisional leads outstanding, and the conductor has nothing to run yet. The round-9 admission (GBPUSD 1d mean reversion, realistic-FX-cost gate, 0.05%) was **WITHDRAWN in round 10** — see below.

### ❌ Round-13 admission (PROVISIONAL) — NATGAS 1d mean reversion — WITHDRAWN in round 14

Round 13 admitted natural-gas daily mean reversion (verbatim H1, Yahoo continuous front-month NG=F, window 2020-01-02 → 2026-11-27, split 2024-10-30) under the **standard 0.30% gate**: OOS **+103.30%** (41t, win 61.0%, PF 2.07, gross **+2.307%**/trade — the largest gross edge anywhere in the arsenal) vs random −5.94% (seed 42) and B&H +28.96%; in-sample positive too (+7.50%, 104t, gross +0.967%) — same sign, no flip. Caveats, stated plainly in round 13: (1) the random baseline is unreliable on natural gas — multi-seed random mean is **+33.15%** (range −50.44% to **+208.46%**); (2) concentration: top-5 trades are **85.2%** of OOS gross P&L (IS top-5 138.6%); (3) OOS return is ~14x the in-sample return. Round 14 validated it verbatim on a non-overlapping window (2014-01-02 → 2019-12-31, split 2018-03-15): OOS **−47.41%** (37t, win 40.5%, PF 0.44, gross **−1.259%**) vs random +3.84% (multi-seed mean +10.72%, range −38.85% to +65.06%) and B&H −18.35%, while in-sample on the new window was **+88.02%** (88t, gross +1.213%, PF 1.44). The gross edge flipped sign across the split (+1.213% → −1.259%), a 2.47pp swing — the largest sign flip of any second-window validation. **Admission withdrawn; NATGAS 1d mean reversion is INCONCLUSIVE across two windows (round-14 validation: 37t). Do not run it, even on paper.** This is the fifth lead killed the same way (HMM round 1→2, 4h mean reversion round 2→3, AMZN round 4→5, GBPUSD round 9→10, now NATGAS round 13→14). Source: `trend_following/commodities/natgas_window2.md`, `trend_following/commodities/natgas_window2.json`.

### ❌ Round-9 admission — GBPUSD 1d mean reversion — WITHDRAWN in round 10

Round 9 admitted GBPUSD daily mean reversion under the realistic-FX-cost gate (0.05%) on a second window (2014–2019): OOS **+5.00%** (39t, gross +0.185%, PF 1.25, win 56.4%) vs random −2.12% and B&H −5.07%, in-sample positive too (+6.88%, gross +0.136%) — no flip signature, the first lead to survive a second window with in-sample intact. The round-7 window re-read at 0.05% (arithmetic, not a fresh run) also passed (+8.71% implied). Round 10 validated it verbatim on a third, non-overlapping window (2008–2013, split 2012-03-16): OOS **−5.86%** (38t, gross **−0.102%**, PF 0.73) vs random −7.46% (multi-seed mean −0.87%) and B&H **+5.48%**, while in-sample on the new window was **+17.14%** (92t, gross +0.233%, PF 1.37). The gross edge flipped sign across the split — the same instability that killed HMM / 4h / AMZN, in the opposite direction from round 7. At the standard 0.30% cost the third window is OOS −14.42% and even in-sample fails (−6.92%). **Admission withdrawn; GBPUSD 1d mean reversion is INCONCLUSIVE across three windows (third window: 38t) (two passes at 0.05% were regime luck). Do not run it, even on paper.** This is the fourth lead killed the same way (HMM round 1→2, 4h mean reversion round 2→3, AMZN round 4→5, now GBPUSD round 9→10). Source: `trend_following/fx_gbpusd_window3/gbpusd_window3.md`, `trend_following/fx_gbpusd_window3/gbpusd_window3.json`.

### ❌ Round-4 provisional — AMZN 1d mean reversion — WITHDRAWN in round 5

AMZN daily mean reversion cleared all five gate checks mechanically on the 6-year window (2020-01-02–2026-11-27, split 2024-10-30): OOS **+38.89%** (41t, win 63.4%, PF 1.49, avg gross **+1.299%**/trade vs random +33.52% and B&H +31.85%). Round 5 validated it verbatim on a non-overlapping 2014–2019 window (split 2018-03-15): OOS **−1.45%** (33t, gross +0.346%, PF 1.03), losing to buy-and-hold (+16.78%) and losing money outright, while in-sample on the new window was again −44.72% (83t, gross −0.327%). The gross edge shrank ~75% and the return flipped sign. **Provisional admission withdrawn; AMZN 1d mean reversion is INCONCLUSIVE across two windows (second window: 33t). Do not run it, even on paper.** This is the third lead killed the same way (HMM round 1→2, 4h mean reversion round 2→3, now AMZN round 4→5). Source: `trend_following/stocks_long_window2/amzn_window2.md`, `trend_following/stocks_long_window2/amzn_window2.json`.

### ❌ Round-2 provisional admissions — WITHDRAWN in round 3

The three 4h mean-reversion cells passed the gate mechanically on the 240-day window (Apr 3–Nov 29 2026, split Sep 18): BTC +9.76% (35t, gross +0.596%), ETH +11.33% (31t, +0.689%), SOL +10.71% (33t, +0.656%). Round 3 validated them on a rising-regime second window (Jan 26–Sep 22 2026, OOS B&H +35%/+53%/+54%) and all three **flipped sign**: BTC −16.24% (33t, gross −0.216%), ETH −14.74% (30t, −0.176%), SOL −19.10% (32t, −0.314%), losing to random and buy-and-hold everywhere. The edge was mean-reversion shorts in a falling market — regime-dependent, not stable. **Provisional admissions withdrawn; 4h H1 mean reversion is INCONCLUSIVE on BTC/ETH/SOL across two windows (rising-window validation: 33/30/32t). Do not run it, even on paper.** Source: `mean_reversion/slow_tf_window2/meanrev_4h_window2.md`. This is the second lead killed the same way (HMM round 1→2, now 4h mean reversion round 2→3): a mechanical gate pass on one window, in-sample contradiction, sign flip on a different-regime window. The second-window rule earns its keep.

## Round 1 results (2026-11-29) — HMM, OU, volatility breakout, BTC–ETH pairs

All four tested on the 120-day window, $10k, 0.30% costs, 70/30 split. **Admitted: none.**

### ❌ HMM — FALSIFIED on second window (round 2)

Round 1: the 3-state HMM cleared the gate mechanically on **BTC 1h only** (+3.04% OOS, 97t, gross +0.339%/trade) but was not admitted — fitted drift ≈ 0, in-sample sign flip, margin t ≈ 0.3. Round 2 ran the exact same HMM (code imported verbatim, no retuning) on a different 120-day window, Apr 3–Aug 1 2026: BTC 1h OOS **−27.32%** (86t, gross −0.065% ± 0.108% SE), losing to random (−22.64%) and buy-and-hold (+5.46%). The mechanism is the same in both windows: fitted drift ≈ 0 (μ_mid −0.0189%/bar vs σ 0.336%), the model draws short and sits in the directional state ~69% of OOS bars. Window 1's OOS was a falling market so the noise-short won; window 2's OOS was rising so it lost. Pooled BTC 1h gross edge across both windows ≈ +0.14%/trade, well below 0.30% costs. **HMM as a directional weapon is 0-for-8 cells across two windows — NULL on 15m (274–365t), INCONCLUSIVE on 1h (86–97t).** Its only surviving value is as a volatility-regime filter for other families, and only if a consumer can show the regimes add value. Source: `volatility/hmm/hmm_window2.md`, `volatility/hmm/hmm_window2.json`.

### ⚠️ Hurst — mechanical pass on ETH 1h, NOT admitted (estimator flaw)

The Hurst-regime-gated weapon passes the gate mechanically on **ETH 1h only** (+3.18% OOS, 46t, gross +0.391%/trade vs random −20.25% and B&H −31.56%) but is **not admitted**: the R/S estimator was applied to log *price* (an integrated series), so H ≈ 1.0 everywhere — 100% persistent / 0% neutral / 0% anti-persistent in every cell, in- and out-of-sample. The gate never bound; the weapon degenerated into plain 20-bar momentum (in-sample ETH 1h −16.52%, gross 0.184%). A corrected estimator (R/S or DFA on returns, not price level) and a second-window validation are needed before any reliance. Source: `trend_following/spectral_hurst/spectral_hurst.md`.

## Round 2 results (2026-11-29) — HMM window 2, spectral/Hurst, slow timeframe + SOL, lead-lag/flow

Four tests, same protocol ($10k, 0.30% costs, 70/30 split). **Admitted (provisional): 4h mean reversion on BTC/ETH/SOL only. Everything else failed — see row verdicts.**

| Weapon | Cells | OOS headline | Verdict |
|---|---|---|---|
| HMM, exact round-1 code, window 2 (Apr 3–Aug 1) | BTC/ETH 1h/15m | BTC 1h −27.32% (86t, gross −0.065%) | ❌ NULL (15m: 274/325t) / INCONCLUSIVE (1h: 86/94t) |
| Spectral dominant-cycle | BTC/ETH 15m/1h | BTC 15m −87.79% (652t); spectrum is white noise (peak share <0.6%) | ❌ NULL (15m: 626/652t) / INCONCLUSIVE (1h: 110t) |
| Hurst-regime-gated | BTC/ETH 15m/1h | ETH 1h +3.18% (46t, gross 0.391%) mechanical pass, estimator flawed | ⚠️ NOT admitted |
| H1 mean reversion, 4h (240-day window) | BTC/ETH/SOL 4h | +9.76% / +11.33% / +10.71%, gross 0.60–0.69% | ✅ PROVISIONAL (second window required) |
| H2 momentum, 4h/daily | BTC/ETH/SOL | 0–6 OOS trades, starved | ❌ INCONCLUSIVE (0–6t) |
| H1 mean reversion, daily | BTC/ETH/SOL | 0% to −28.5%, gross −2.6% to −7.8% | ❌ INCONCLUSIVE (5–6t) |
| Lead-lag (BTC↔ETH, lag 1) | 15m/1h | Best active cell −68.82%; lag-1 cross-corr ≈ 0 (contemporaneous 0.82–0.84) | ❌ NULL (ETH-leads-BTC 15m 1,149t; BTC-leads-ETH 1h 288t) / INCONCLUSIVE (0-trade cells) |
| Order-flow proxy (CLV + volume) | BTC/ETH 15m/1h | Best gross +0.028%/trade; win rates 12–31% | ❌ NULL (15m: 542/533t) / INCONCLUSIVE (1h: 127/123t) |

Full per-cell tables: `volatility/hmm/hmm_window2.md`, `trend_following/spectral_hurst/spectral_hurst.md`, `trend_following/slow_tf/slow_tf.md`, `pairs_relative_value/leadlag_flow/leadlag_flow.md`.

## Round 3 results (2026-11-29) — 4h window 2, corrected Hurst, vol-of-vol, stocks

Four tests, same protocol ($10k, 0.30% costs, 70/30 split). **Admitted: none. Provisional admissions withdrawn.**

| Weapon | Cells | OOS headline | Verdict |
|---|---|---|---|
| 4h H1 mean reversion, rising window (Jan 26–Sep 22) | BTC/ETH/SOL 4h | −16.24% / −14.74% / −19.10%, gross −0.22% / −0.18% / −0.31% | ❌ INCONCLUSIVE (35/31/33t) — provisional admissions withdrawn |
| Corrected Hurst, R/S on returns | BTC/ETH 15m/1h × 2 windows | Best gross +0.179% (BTC 1h w1, −4.72% OOS) | ❌ INCONCLUSIVE all 8 (max 123t) |
| Corrected Hurst, DFA on returns | BTC/ETH 15m/1h × 2 windows | Best gross +0.253% (BTC 1h w1, 15t, −0.85% OOS) | ❌ NULL (BTC 15m w1, 154t) / INCONCLUSIVE (other 7 cells, ≤132t) |
| Vol-of-vol gated mean reversion | BTC/ETH 15m/1h | Best gross +0.092%; gate better on 15m, worse on 1h | ❌ INCONCLUSIVE all 4 (29–145t) |
| US stocks daily, mean reversion + momentum | AAPL/MSFT/NVDA/SPY | AAPL momentum gross +2.033% (14t), meanrev +1.130% (19t) — but 11–19 trades, loses to random/B&H | ❌ INCONCLUSIVE all 8 (trade-starved, 11–19t, not falsified on edge) |

Full per-cell tables: `mean_reversion/slow_tf_window2/meanrev_4h_window2.md`, `trend_following/hurst_corrected/hurst_corrected.md`, `volatility/volofvol/volofvol.md`, `trend_following/stocks/stocks.md`.

### Round 3 lesson

The second-window rule killed its second lead, and the pattern is now unmistakable: every "edge" so far has been the market's direction wearing a model's clothes — falling-market shorts (HMM, 4h mean reversion) or a broken estimator (Hurst on price). What survived round 3 as genuinely open, not falsified: (1) US stocks — AAPL's per-trade gross (+2.03% momentum, +1.13% mean reversion) is the largest anywhere in the arsenal, but daily bars over 3 years give only 11–19 OOS trades, so the gate cannot judge it; a longer window or intraday bars is the honest next step for that asset class. (2) The arsenal has now tested the obvious lenses — momentum, mean reversion, HMM, OU, spectral, Hurst (×2 estimators), vol-of-vol, lead-lag, flow, timing, switching — and none has a gross edge above costs on crypto at 15m/1h/4h across two windows. The next ideas must attack a different assumption: cross-asset or cross-timeframe structure the single-series tests cannot see (e.g. BTC dominance / alt rotation, funding-rate carry as a structural edge, volatility term structure), or accept that the edge, if it exists, lives at a scale (intraday microstructure, or multi-year) not yet tested.

## Round 4 results (2026-11-29) — stocks 6y, funding carry, rotation, vol term structure

Four tests, same protocol ($10k, 0.30% costs, 70/30 split). **Admitted (provisional only): AMZN 1d mean reversion, 1 of 12 stock cells. Everything else failed or untestable.**

| Weapon | Cells | OOS headline | Verdict |
|---|---|---|---|
| US stocks daily 6y, H1 rules | AAPL/MSFT/NVDA/SPY/AMZN/GOOGL × momentum/meanrev | AMZN meanrev +38.89% (41t, gross +1.299%) mechanical pass; AAPL momentum gross fell +2.033% → +0.664% | ⚠️ PROVISIONAL (1/12, in-sample sign flip) |
| Funding-rate carry, annualised > +50%, 72h hold | BTC/ETH perp, 365 days | 0 trades in-sample and OOS on both assets — threshold never fired | ❌ UNTESTABLE (trade-starved, not falsified on edge) |
| BTC-dominance rotation (daily / 4h) | BTC vs 50/50 ETH/SOL | −27.78% / −27.94% OOS, 1 leg switch in OOS | ❌ NULL (4h, 216t) / INCONCLUSIVE (daily, 36t) |
| Vol term-structure fade (TS > 1.5, 8-bar hold) | BTC/ETH 15m/1h | Best gross +0.368% (BTC 1h, 10t, loses to random); BTC 15m −4.90% (49t, gross +0.202%) | ❌ INCONCLUSIVE all 4 (10–49t) |

Full per-cell tables: `trend_following/stocks_long/stocks_long.md`, `pairs_relative_value/funding_carry/funding_carry.md`, `pairs_relative_value/rotation/rotation.md`, `volatility/vol_term_structure/vol_term_structure.md`.

### Round 4 lesson

With trade count fixed, stocks are edge-starved too, not just trade-starved: 10 of 12 stock cells have 30+ OOS trades and 8 of 12 have negative gross edge. The round-3 AAPL lead did not survive the longer window. The one mechanical pass (AMZN) carries the exact fragility signature of the two leads the second-window rule has already killed. Funding carry is a different kind of failure: the extreme it waits for (annualised funding > +50%) never occurred in Nov 2025–Oct 2026 — max funding was +0.010%/8h all year on both symbols, verified against Mar 2024 / Apr 2021 where the same archive shows 21–43 settlements above threshold. An always-on carry would have collected only +3.47% (BTC) / +2.51% (ETH) gross over the year. Rotation failed because the 14-day dominance signal fired once in 36 OOS days — effectively buy-and-hold BTC minus a losing alt detour. Vol term structure: neither tail of the ratio predicts the next 8 bars. Open, not falsified: AMZN mean reversion on a second window; funding carry at a lower threshold or in a bull-market window (where the trigger fires 20+ times/month); the Framework B inductive hunts running in parallel.

## Round 5 results (2026-11-29) — AMZN window 2, funding carry v2

Two tests, same protocol ($10k, 0.30% costs, 70/30 split). **Admitted: none. Provisional admission withdrawn.**

| Weapon | Cells | OOS headline | Verdict |
|---|---|---|---|
| AMZN 1d mean reversion, second window (2014–2019, non-overlapping) | AMZN 1d | −1.45% (33t, gross +0.346%), loses to B&H +16.78%; IS −44.72% | ❌ INCONCLUSIVE (33t) — round-4 provisional withdrawn |
| Funding-rate carry v2, +30% annualised, 72h hold, Jan 2023–Jun 2024 (split puts Mar 2024 spike in OOS) | BTC/ETH perp | BTC +0.24% (11t, gross +0.322%), ETH +0.12% (12t, gross +0.310%); at true 0.60% two-leg cost −3.02% / −3.42% | ❌ INCONCLUSIVE (11/12t; 3/5 gate checks, <30 trades, loses to B&H) |

Full per-cell tables: `trend_following/stocks_long_window2/amzn_window2.md`, `pairs_relative_value/funding_carry_v2/funding_carry_v2.md`.

### Round 5 lesson

The second-window rule has now killed its third lead, and the pattern is
unmistakable across all three: a mechanical gate pass on one window, an
in-sample loss of −45% to −57% on the same rule, and a sign flip or
collapse on a different window. AMZN's gross edge shrank ~75%
(+1.299% → +0.346%/trade) and its return went +38.89% → −1.45%.
Funding carry is no longer untestable — it was tested where it fires
most (Mar 2024) and the collected funding barely covers one leg of
costs (+0.32% gross vs 0.30% protocol cost) and does not cover two
(−3.0% / −3.4% at 0.60%). The trigger does select better funding than
random (random carry −2.1% OOS), but selection (~+0.2pp/trade) is
smaller than costs (0.30–0.60pp). Both round-5 tests were edge tests,
not admission hunts, and both answered: no working edge. Open, not
falsified: nothing from rounds 1–5 survives as a lead — the arsenal has
no provisional leads outstanding. The next honest candidates are a
different assumption entirely (intraday microstructure at a scale not
yet tested, or a fresh Framework B inductive lens), or accepting that
no tested edge exists on these assets/windows and the conductor has
nothing to run yet.

## Round 6 results (2026-11-29) — intraday microstructure: signed trade-flow imbalance

One test, same protocol ($10k, 0.30% costs, 70/30 split). **Admitted: none.**

Data first, honestly: historical order-book depth is **not available**
from any public endpoint (live snapshots only) — stated plainly, not
invented. Historical tick trades **are** available: Binance.US public
`aggTrades` fetched in full for the 30-day 1m window — **BTC 942,509
trades, ETH 636,232 trades**. Thin venue (~200 trades in a quiet hour,
~1,500–2,000 in a busy hour); the flow measured is this venue's flow,
not global. Tick-aggregated 1m closes match the saved klines with
median error 0.0% (max 0.006% BTC / 0.012% ETH), so the tick file is
correct.

| Weapon | Cells | OOS headline | Verdict |
|---|---|---|---|
| Signed trade-flow imbalance (OFI5 ≥ 0.30, 5-min hold) | BTC/ETH 1m, 30-day window | BTC −92.89% (859t, gross −0.007%), ETH −97.24% (1,199t, gross +0.001%) — both lose to random (−91.84% / −97.02%) | ❌ NULL both cells (859/1,199t) |

Full per-cell tables: `microstructure/order_flow_imbalance/order_flow_imbalance.md`, `microstructure/order_flow_imbalance/order_flow_imbalance.json`.

### Round 6 lesson

The signal has no directional information at all: forward 5-min returns
after |OFI| ≥ 0.30 signals are within ±0.008% of zero in every segment,
and OOS on BTC the sign is even backwards (after LONG signals −0.007%,
after SHORT signals +0.007%). The binding constraint is arithmetic: the
mean |5-min move| is 0.10–0.15%, less than half the 0.30% round-trip cost,
and the signal fires on 46–51% of bars, trading ~200 times a day against
a zero edge — equity wiped out in-sample too (−100.0% on both assets),
same as random with the same trade count. The 1-minute scale is now
closed for this arsenal: nothing at 1m has ever shown a gross edge above
~0.01%/trade. What this does NOT prove: that signed flow is useless
everywhere — a deeper venue, sub-minute horizon, or sub-0.30% cost model
could in principle differ, but that is a new pre-registered test, not a
revision of this one. Open, not falsified: nothing from rounds 1–6
survives as a lead — the arsenal has no provisional leads outstanding,
and the conductor has nothing to run yet. The honest next candidates are
a fresh Framework B inductive lens, a different asset class/timeframe
not yet tried at scale, or accepting that no tested edge exists on these
assets/windows.

## Round 7 results (2026-11-29) — FX majors, daily: a different asset class

One test, same protocol ($10k, 0.30% costs, 70/30 split). **Admitted: none — 0/12 cells.**

Framework choices, pre-registered as first-class design decisions (the
user's note: the framework is as crucial as the algo — universe,
rebalance, sizing, and costs decide outcomes as much as the signal):
universe = 6 majors vs USD only (EURUSD, GBPUSD, USDJPY, AUDUSD,
USDCAD, USDCHF — liquid, no exotics; all six share USD as one leg, so
the cells are correlated by construction, not six independent
confirmations); window = 2020-01-02 → 2026-11-27, ~1,798 bars/pair;
rebalance = daily close only, one position at a time per cell; sizing =
fixed $10k notional, 1x, no leverage (leverage scales returns and
drawdowns equally — it cannot create a per-trade gross edge); costs =
0.30% round-trip KEPT for comparability — deliberately harsh for FX
(real retail FX round-trip is ~0.02–0.05%), so a pass would have been a
strong pass. Rules verbatim H1: mean reversion z ±1.5, exit at 0 or 6
bars; momentum EMA12>EMA48 long-only, exit on cross-down or 12 bars.

Data, honestly: Yahoo Finance chart API, fetched fresh, 0 pairs dropped.
Mean |daily move| by pair is only **0.299–0.490%** — the arithmetic the
test turns on: a 0.30% cost eats most of a typical day's move before the
rule has done anything.

| Cell | OOS return | OOS trades | Win % | PF | Avg gross/trade | Random OOS | B&H OOS | Verdict |
|------|-----------:|-----------:|------:|---:|----------------:|-----------:|--------:|---------|
| EURUSD_1d_H1_meanrev | -14.91% | 42 | 35.7 | 0.35 | -0.079% | -6.09% | 1.63% | INCONCLUSIVE |
| EURUSD_1d_H1_momentum | -4.98% | 25 | 40.0 | 0.73 | 0.106% | 8.01% | 1.63% | INCONCLUSIVE |
| GBPUSD_1d_H1_meanrev | -2.54% | 45 | 51.1 | 0.87 | 0.247% | -12.02% | 0.96% | INCONCLUSIVE |
| GBPUSD_1d_H1_momentum | -8.46% | 27 | 37.0 | 0.52 | -0.020% | -2.36% | 0.96% | INCONCLUSIVE |
| USDJPY_1d_H1_meanrev | -7.08% | 40 | 40.0 | 0.59 | 0.121% | -24.26% | 4.14% | INCONCLUSIVE |
| USDJPY_1d_H1_momentum | -10.15% | 30 | 46.7 | 0.44 | -0.050% | -9.19% | 4.14% | INCONCLUSIVE |
| AUDUSD_1d_H1_meanrev | -4.53% | 44 | 45.5 | 0.82 | 0.205% | -19.51% | 1.03% | INCONCLUSIVE |
| AUDUSD_1d_H1_momentum | -8.64% | 27 | 44.4 | 0.61 | -0.021% | -5.56% | 1.03% | INCONCLUSIVE |
| USDCAD_1d_H1_meanrev | -13.99% | 45 | 35.6 | 0.30 | -0.032% | -8.35% | 2.58% | INCONCLUSIVE |
| USDCAD_1d_H1_momentum | -8.69% | 27 | 33.3 | 0.45 | -0.031% | -10.78% | 2.58% | INCONCLUSIVE |
| USDCHF_1d_H1_meanrev | -15.63% | 39 | 30.8 | 0.34 | -0.126% | -26.52% | -3.37% | INCONCLUSIVE |
| USDCHF_1d_H1_momentum | -11.49% | 24 | 37.5 | 0.40 | -0.199% | -16.75% | -3.37% | INCONCLUSIVE |

Full per-cell tables: `trend_following/fx_majors/fx_majors.md`, `trend_following/fx_majors/fx_majors.json`, script `trend_following/fx_majors/fx_majors.py`.

### Round 7 lesson — the framework decided this one, not the signal

Every OOS cell is negative, and the gross edge is below the 0.30% bar
in all 12 (best: GBPUSD mean reversion +0.247%, AUDUSD mean reversion
+0.205% — the two closest cells in the whole round, still short).
Momentum cells are also trade-starved (24–30 OOS trades — the slow EMA
plus 12-bar cap fires rarely on daily bars). The in-sample/out-of-sample
flip repeats: USDJPY momentum was +7.37% in-sample (gross +0.425%) and
−10.15% OOS (gross −0.050%).

The framework point, in numbers: at the pre-registered 0.30% cost the
round is a clean 0/12. But the cost assumption is doing most of the
work — mean |daily move| (0.30–0.49%) is barely above the cost itself.
Arithmetic, not a re-test: at realistic FX costs (~0.05%) the best cell
(GBPUSD mean reversion, gross +0.247%, 45t, beats random −12.02% and
B&H +0.96%) would flip to roughly +0.197% net/trade, ~+9% OOS. That is
**not** a pass — the cost was pre-registered at 0.30% and is not lowered
after seeing numbers — and the same cell lost in-sample (−30.51%,
gross −0.04%), the same flip signature that kept HMM / 4h / AMZN out.
It is a lead for a NEW pre-registered test only: GBPUSD mean reversion
on a second, non-overlapping window at a pre-registered realistic FX
cost, or not at all. Open, not falsified: nothing from rounds 1–7
survives as a lead — the arsenal has no provisional leads outstanding,
and the conductor has nothing to run yet. The honest next candidates
are US stocks intraday (daily stocks showed the largest gross edges
anywhere, intraday untested at that scale), a second-window FX test at
realistic costs, or accepting that no tested edge exists on these
assets/windows.

## Round 8 results (2026-11-29) — US stocks intraday (1h): the daily edges were small-sample artefacts

One test, same protocol ($10k, 0.30% costs, 70/30 split). **Admitted: none — 0/12 cells.**

Framework choices, pre-registered as first-class design decisions (the
user's note: the framework is as crucial as the algo): universe = the
SAME 6 names as round 4 daily (AAPL, MSFT, NVDA, SPY, AMZN, GOOGL) —
chosen because they produced the largest daily gross edges, not
cherry-picked after seeing intraday numbers (none had been seen yet);
window = 2024-11-29 → 2026-11-27, ~3,451–3,457 1h bars each; rebalance
= each 1h bar close, one position at a time per cell; sizing = fixed
$10k notional, 1x; costs = 0.30% round-trip kept for comparability
(real US stock costs ~0.02–0.05% + spread, so a pass would have been a
strong pass). Rules verbatim H1, now on 1h bars — so the max holds are
6h and 12h, not 6d/12d: mean reversion z ±1.5, exit at 0 or 6 bars;
momentum EMA12>EMA48 long-only, exit on cross-down or 12 bars.

Data, honestly: Yahoo Finance chart API, 1h, range 2y, fetched fresh, 0
stocks dropped. 1h is the finest HONEST interval — 15m covers only
~60 days (too short for a 70/30 split with 30+ OOS trades) and 1m only
~7 days. Regular session only; overnight gaps are earned/paid by trades
held over the close-to-open gap. Mean |1h move| by stock is 0.228%
(SPY) to 0.649% (NVDA) — above the 0.30% cost, unlike FX daily and
crypto 1m, so the move itself is NOT the binding constraint here.

| Cell | OOS return | OOS trades | Win % | PF | Avg gross/trade | Random OOS | B&H OOS | Verdict |
|------|-----------:|-----------:|------:|---:|----------------:|-----------:|--------:|---------|
| AAPL_1h_H1_meanrev | -20.10% | 82 | 42.7 | 0.56 | 0.036% | -18.94% | 30.85% | INCONCLUSIVE |
| AAPL_1h_H1_momentum | -12.06% | 60 | 43.3 | 0.77 | 0.109% | 15.22% | 30.85% | INCONCLUSIVE |
| MSFT_1h_H1_meanrev | -15.09% | 75 | 44.0 | 0.72 | 0.097% | -14.35% | 18.24% | INCONCLUSIVE |
| MSFT_1h_H1_momentum | -9.20% | 48 | 37.5 | 0.89 | 0.162% | 28.43% | 18.24% | INCONCLUSIVE |
| NVDA_1h_H1_meanrev | -12.59% | 84 | 40.5 | 0.93 | 0.225% | 34.64% | -24.86% | INCONCLUSIVE |
| NVDA_1h_H1_momentum | -25.32% | 43 | 30.2 | 0.61 | -0.323% | -42.03% | -24.86% | INCONCLUSIVE |
| SPY_1h_H1_meanrev | -23.82% | 76 | 26.3 | 0.30 | -0.054% | -12.40% | 2.79% | INCONCLUSIVE |
| SPY_1h_H1_momentum | -18.35% | 52 | 34.6 | 0.37 | -0.084% | -10.32% | 2.79% | INCONCLUSIVE |
| AMZN_1h_H1_meanrev | -16.61% | 83 | 45.8 | 0.76 | 0.109% | -34.54% | -0.38% | INCONCLUSIVE |
| AMZN_1h_H1_momentum | -23.77% | 40 | 40.0 | 0.49 | -0.350% | -35.08% | -0.38% | INCONCLUSIVE |
| GOOGL_1h_H1_meanrev | -14.32% | 83 | 42.2 | 0.77 | 0.130% | -33.63% | -18.93% | INCONCLUSIVE |
| GOOGL_1h_H1_momentum | -19.41% | 39 | 28.2 | 0.60 | -0.213% | -49.13% | -18.93% | INCONCLUSIVE |

Full per-cell tables: `trend_following/stocks_intraday/stocks_intraday.md`, `trend_following/stocks_intraday/stocks_intraday.json`, script `trend_following/stocks_intraday/stocks_intraday.py`.

### Round 8 lesson — the daily gross edges do not survive scale

Every OOS cell is negative (−9.20% to −25.32%), and the gross edge is
below the 0.30% bar in all 12 (best: NVDA mean reversion +0.225%, MSFT
momentum +0.162% — still short). In-sample is negative in 11/12 cells
too — the rules do not even work in-sample at 1h. The one in-sample
positive, GOOGL momentum (+8.86%, gross +0.394%), flips to −19.41% OOS
(gross −0.213%): the same flip signature that kept HMM / 4h / AMZN out.

The daily edges were small-sample artefacts. Round 3/4 daily gross
edges — AAPL momentum +2.033% (14t), AMZN mean reversion +1.299%
(41t) — collapse with 39–84 OOS trades per cell at 1h: AAPL momentum
+0.109% (60t), AMZN mean reversion +0.109% (83t). More trades did not
reveal a hidden edge; they revealed there was none. Caveat, stated not
hidden: the random baseline is noisy at this trade count and short
holds — NVDA mean reversion's seed-42 random is +34.64% while its
multi-seed mean is −23.8% (range −51.93% to +34.64%), so seed 42 was a
lucky draw; the cell still fails the gate on gross edge and positive
return, and the multi-seed read is the honest one. Open, not falsified:
nothing from rounds 1–8 survives as a lead — the arsenal has no
provisional leads outstanding, and the conductor has nothing to run
yet. The honest next candidates are the second-window FX test at
pre-registered realistic costs (GBPUSD mean reversion only), a
genuinely different structure (not another verbatim-H1 re-run on a new
scale — H1 rules are now 0-for-~60 cells across crypto, stocks daily,
stocks 1h, and FX), or accepting that no tested edge exists on these
assets/windows.

## Round 9 results (2026-11-29) — GBPUSD second window at realistic FX costs: the first admission (0.05% gate only)

One test, one cell, GBPUSD only, verbatim H1 mean reversion, $10k, **0.05% round-trip costs (pre-registered, fixed — the conservative top of the realistic retail FX range ~0.02–0.05%)**, 70/30 split, window 2014-01-02 → 2019-12-31 (1,562 bars, split 2018-03-15), entirely non-overlapping with the round-7 window (2020–2026). **ADMITTED under the realistic-FX-cost gate — the first admission of any kind in the arsenal.**

| Cell | OOS return | OOS trades | Win % | PF | Avg gross/trade | Random OOS | B&H OOS | Verdict |
|------|-----------:|-----------:|------:|---:|----------------:|-----------:|--------:|---------|
| GBPUSD_1d_H1_meanrev | +5.00% | 39 | 56.4 | 1.25 | +0.185% | −2.12% | −5.07% | ✅ ADMITTED (0.05% gate) |

In-sample on the new window is positive too — +6.88% (90t, win 51.1%, PF 1.18, gross +0.136%, max DD −6.98%) — so there is **no flip signature**, the thing that killed HMM / 4h / AMZN. OOS max drawdown is −4.1%. Random multi-seed mean is −3.72% (min −7.16%, max −0.59%), so beating random is not a seed fluke. Mean |daily move| is 0.397% — well above the 0.05% cost, unlike round 7 where the move (0.30–0.49%) barely cleared the 0.30% cost. The window spans 2014–15 GBP strength, the 2016 Brexit referendum crash, and the 2017–19 range; the OOS segment is the Brexit-deadline period (2018-03-15 → 2019-12-31).

Framework choices, pre-registered as first-class design decisions: universe = GBPUSD only (the one surviving lead from round 7 — gross +0.247%, 45t, beats random and B&H, but lost in-sample −30.51%); window = 2014–2019, same ~6y length as round 7 for comparable trade counts; rebalance = daily close only, one position at a time; sizing = fixed $10k notional, 1x; costs = 0.05% round-trip stated in advance with the justification above, never moved after seeing numbers; rule = verbatim H1 mean reversion (z ±1.5, exit at 0 or 6 bars). The shared `common.py` / `scorecard.py` were NOT edited — the test's own script implements local metrics/simulator/random baselines mirroring `common.py` exactly except the cost, and applies the gate manually with the gross-edge threshold at 0.05%.

### Round 9 lesson — the cost regime is the edge, and the caveats travel with the admission

- **Verification:** the local 0.05% simulator reproduces shared `common.py` gross per trade exactly in both segments (IS +0.136%, OOS +0.185%); net differs by exactly +0.250pp/trade. The cost change is the only difference.
- **Counterfactual, stated plainly:** at the standard 0.30% cost this same cell is OOS **−4.75%** (net −0.115%/trade) and IS −14.67% — it FAILS the standard gate. The admission is entirely conditional on the 0.05% realistic-FX-cost regime. Do not quote it as a 0.30%-gate pass.
- **Concentration caveat:** OOS total gross +7.23%, top-5 trades +11.21% — top-5 = **155.0%** of gross P&L; the other 34 trades net −3.98%. Largest single trade +3.4%. Framework A has no concentration check, so this is a flag, not a gate failure — but the +5.00% leans on a few trades.
- **Consistency check (arithmetic, not a fresh run):** the round-7 window re-read at 0.05% from its published numbers is OOS +8.71% (−2.54% + 45 × 0.25%), gross +0.247% > 0.05%, beating random at 0.05% (−0.77%) and B&H (+0.96%) — the round-7 cell would also pass the 0.05% gate. Supporting consistency only.
- **Status:** first admission in the arsenal, and the first lead to survive a second window with its in-sample intact. But it is **not a green light for paper trading yet**: a fresh third window at 0.05% is required before any paper use, and the concentration caveat stands. **Do not run it, even on paper, until that validation passes.**

Full per-cell tables: `trend_following/fx_gbpusd_window2/gbpusd_window2.md`, `trend_following/fx_gbpusd_window2/gbpusd_window2.json`, script `trend_following/fx_gbpusd_window2/gbpusd_window2.py`.

Next: round 10 — a fresh third-window validation at 0.05% (e.g. 2008–2013 GBPUSD, pre-registered), and only if that passes does this cell become a paper-trading candidate. If the third window fails, the GBPUSD lead is closed and the next round must be a genuinely different structure, not another verbatim-H1 re-run — H1 rules are 0-for-~60 cells at 0.30% costs, and this admission rests on the cost regime, not on the rule being strong.

## Round 10 results (2026-11-29) — GBPUSD third window at realistic FX costs: the first admission is withdrawn

One test, one cell, GBPUSD only, verbatim H1 mean reversion, $10k, **0.05% round-trip costs (pre-registered, fixed — the conservative top of the realistic retail FX range ~0.02–0.05%)**, 70/30 split, window 2008-01-02 → 2013-12-31 (1,558 bars, split 2012-03-16), entirely non-overlapping with BOTH prior windows (round 7: 2020–2026; round 9: 2014–2019). **INCONCLUSIVE (38t) under the realistic-FX-cost gate — the round-9 admission is withdrawn.**

| Cell | OOS return | OOS trades | Win % | PF | Avg gross/trade | Random OOS | B&H OOS | Verdict |
|------|-----------:|-----------:|------:|---:|----------------:|-----------:|--------:|---------|
| GBPUSD_1d_H1_meanrev | −5.86% | 38 | 50.0 | 0.73 | −0.102% | −7.46% | +5.48% | ❌ INCONCLUSIVE |

In-sample on the new window is strong — +17.14% (92t, win 55.4%, PF 1.37, gross +0.233%, max DD −7.91%) — so the OOS loss is **not** an in-sample contradiction of the round-7 kind; it is a straight sign flip across the split: gross edge +0.233% in-sample, −0.102% out-of-sample. OOS max drawdown is −6.51%. Random multi-seed mean is −0.87% (min −9.11%, max +7.27%), so seed-42 random (−7.46%) is near the worst of the five seeds and beating it is not a strong signal — the cell fails on gross edge and buy-and-hold regardless of seed. Mean |daily move| is 0.484% — well above the 0.05% cost, so cost headroom was not the binding constraint here; the signal itself flipped sign. The window spans the 2008–09 global financial crisis crash and recovery, 2010–12 euro-crisis GBP weakness, and the 2013 range; the OOS segment is 2012-03-16 → 2013-12-31.

Framework choices, pre-registered as first-class design decisions: universe = GBPUSD only (the one admitted cell, pending third-window validation); window = 2008–2013, same ~6y length as rounds 7 and 9 for comparable trade counts; rebalance = daily close only, one position at a time; sizing = fixed $10k notional, 1x; costs = 0.05% round-trip stated in advance with the round-9 justification, never moved after seeing numbers; rule = verbatim H1 mean reversion (z ±1.5, exit at 0 or 6 bars). The shared `common.py` / `scorecard.py` were NOT edited — the test's own script implements local metrics/simulator/random baselines mirroring `common.py` exactly except the cost, and applies the gate manually with the gross-edge threshold at 0.05%.

### Round 10 lesson — two passes were regime luck, and the cost regime was never the edge

- **Counterfactual, stated plainly:** at the standard 0.30% cost this same cell is OOS **−14.42%** (net −0.402%/trade) and in-sample **−6.92%** — at 0.30% even the in-sample segment fails. The round-9 admission was entirely conditional on the 0.05% cost regime, and even inside that regime it does not survive a third window.
- **Concentration flag:** OOS total gross −3.88%; the five best trades contributed +8.41% gross while the other 33 trades netted −12.29%. In-sample was also concentrated: top 5 of 92 trades carried 81.9% of gross P&L.
- **Status:** the arsenal is back to **zero admitted weapons, no provisional leads outstanding, and the conductor has nothing to run yet**. The GBPUSD lead is closed — three windows, three different answers (round 7: IS −30.51% / OOS −2.54% at 0.30%; round 9: IS +6.88% / OOS +5.00% at 0.05%; round 10: IS +17.14% / OOS −5.86% at 0.05%). No version of this rule is stable across windows.

Full per-cell tables: `trend_following/fx_gbpusd_window3/gbpusd_window3.md`, `trend_following/fx_gbpusd_window3/gbpusd_window3.json`, script `trend_following/fx_gbpusd_window3/gbpusd_window3.py`.

Next: round 11 — a genuinely different structure, not another verbatim-H1 re-run. H1 rules are now 0-for-~60 cells at 0.30% costs and 1-for-3 windows at 0.05% on their single best cell, with the one pass withdrawn on the third window. Candidates: a different signal family (not EMA/z), a framework-level design such as cross-sectional selection on stocks, or accepting that no tested edge exists on these assets/windows.

## Round 11 results (2026-11-29) — overnight gap fade, US stocks daily: a genuinely different signal, still nothing

One test, same protocol ($10k, 0.30% costs, 70/30 split). **Admitted: none — 0/6 cells.**

Design (pre-registered, written before running): the first test built on a variable no H1 rule has ever touched — the OVERNIGHT GAP (open vs prior close), traded intraday: gap ≤ −1.0% → long at the open, exit at the close; gap ≥ +1.0% → short at the open, exit at the close. No EMA, SMA, z-score, or ADX anywhere; at most one trade/day, no overnight exposure. Universe = the same six liquid names as rounds 4/8 (AAPL, MSFT, NVDA, SPY, AMZN, GOOGL), window 2020-01-02 → 2026-11-27 (1,736 bars each, Yahoo, split 2024-10-30), costs 0.30% KEPT (real US equity costs ~0.02–0.05% + spread, so a pass would have been a strong pass). Gate: shared scorecard.py, all five checks, per cell. Local simulator mirrors common.py exactly except entry at the open (verified identical on close-to-close trades).

| Cell | OOS return | Trades | Win % | PF | Avg gross/trade | Random OOS | B&H OOS | Verdict |
|------|-----------:|-----------:|------:|---:|----------------:|-----------:|--------:|---------|
| AAPL_1d_gapfade | -0.15% | 89 | 50.6 | 1.02 | 0.318% | -21.75% | 55.82% | INCONCLUSIVE |
| MSFT_1d_gapfade | -11.06% | 116 | 49.1 | 0.87 | 0.212% | -39.81% | 13.95% | INCONCLUSIVE |
| NVDA_1d_gapfade | -48.49% | 257 | 45.9 | 0.80 | 0.083% | -44.44% | 8.00% | NULL |
| SPY_1d_gapfade | -5.10% | 52 | 42.3 | 0.83 | 0.208% | -28.81% | 25.57% | INCONCLUSIVE |
| AMZN_1d_gapfade | -4.33% | 165 | 44.2 | 0.99 | 0.291% | -39.50% | 31.85% | NULL |
| GOOGL_1d_gapfade | -16.56% | 155 | 48.4 | 0.87 | 0.201% | -24.38% | 57.61% | NULL |

Full per-cell tables: `mean_reversion/gap_fade/gap_fade.md`, `mean_reversion/gap_fade/gap_fade.json`, script `mean_reversion/gap_fade/gap_fade.py`.

### Round 11 lesson — the fade is real and still does not pay

- **Data bug caught and fixed before any verdict:** the first run used `adjclose` for close while open is raw. Adjclose sits ~2–10% below the raw OHLC scale (cumulative dividend adjustment), so `open/close − 1` showed a fake ~+1% "gap" on ~85% of days and the short side "earned" it intraday — SPY +2,091.81% OOS, MSFT +428.01% OOS, in-sample +1e10% to +1e28%. Those numbers were impossible and were thrown away, not reported. The fix was data-only (raw quote close, same scale as open); no signal, threshold, or framework choice changed. Sanity anchors on the corrected data: AAPL close 2020-01-02 = $75.09, SPY = $324.87, both matching the actual closes.
- **The signal itself:** mean signed intraday fade return is positive OOS on all six cells (+0.083% NVDA to +0.318% AAPL) but below the 0.30% bar on five of six, and NEGATIVE in-sample on all six (−0.005% to −0.166%) — the opposite of a stable edge. AAPL is the closest cell: gross +0.318% clears the bar, but mean net is only +0.018%/trade and variance drag turns the equity curve negative (−0.15% OOS), and it loses to buy-and-hold (+55.82%) by 55.97pp. AMZN gross +0.291% misses the bar by 0.009pp. At realistic equity costs (~0.05%) the arithmetic would change (AAPL net ~+0.27%/trade), but that is a counterfactual, not a pass — the cost was pre-registered at 0.30% and is not lowered after seeing numbers, and in-sample gross is negative everywhere, so there is no stable edge to re-price.
- **Status:** arsenal back to zero admitted weapons, no provisional leads outstanding, and the conductor has nothing to run yet. A different signal family found the same answer as every H1 re-run: no gross edge above costs that survives the split.

Next: round 13 — the honest possibility that no tested edge exists on these assets/windows is now the leading candidate; any further round needs a genuinely new structure (a new asset class, a new data source such as fundamentals/news, or a new test protocol — see the framework-vs-category note in MEMORY.md), not another price-only rearrangement.

## Round 12 results (2026-11-29) — cross-sectional idiosyncratic-move fade, US stocks daily: the framework-level design, still nothing

One test, same protocol ($10k, 0.30% costs, 70/30 split). **Admitted: none — 0/6 cells.**

Design (pre-registered, written before running): the remaining genuinely different structure from the round-11 brief — a FRAMEWORK-level design, cross-sectional selection, built as a distinct Framework A per-cell test, not a repeat of Framework B's cross-sectional momentum portfolios. Signal: idio_s[i] = r_s[i] − median_j(r_j[i]) on daily close-to-close returns across the 6 names; idio ≤ −1.0pp → long at close[i], exit close[i+1]; idio ≥ +1.0pp → short, exit next close. Hold 1 day, no EMA/SMA/z/ADX, no overnight gap. Distinct from B (stated before running): B's cross-sectional hunts are portfolios (top/bottom N by trailing 126d momentum or trailing 20d return, vol-targeted, held days–weeks, Gate B pooled); this is per-cell under Framework A, a 1-day fade of the same-day deviation from the cross-sectional median. Universe = the same six liquid names as rounds 4/8/11 (AAPL, MSFT, NVDA, SPY, AMZN, GOOGL), window 2020-01-02 → 2026-11-27 (1,736 bars each, cached Yahoo CSVs from round 11, raw close, split 2024-10-30), median recomputed inside each segment, costs 0.30% KEPT. Gate: shared scorecard.py, all five checks, per cell. Shared simulator used directly (close-to-close trades). One protocol detail, enforced by the simulator and counted, not tuned: a signal on the day the previous trade exits cannot re-enter at that same close (entry ≤ last exit is forbidden) — those signals are skipped (IS 27–251 per cell, OOS 7–102 per cell — NVDA fires so often that 251 of its in-sample signals and 102 of its OOS signals are skipped this way, so the traded sample is biased toward isolated signals; even that subset has ~zero gross edge).

| Cell | OOS return | Trades | Win % | PF | Avg gross/trade | Random OOS | B&H OOS | Verdict |
|------|-----------:|-----------:|------:|---:|----------------:|-----------:|--------:|---------|
| AAPL_1d_xsecidiofade | -36.30% | 135 | 40.7 | 0.62 | -0.015% | -36.89% | 55.82% | INCONCLUSIVE |
| MSFT_1d_xsecidiofade | -30.12% | 112 | 41.1 | 0.63 | -0.004% | -19.51% | 13.95% | INCONCLUSIVE |
| NVDA_1d_xsecidiofade | -19.48% | 176 | 49.4 | 0.95 | 0.244% | -14.06% | 8.00% | NULL |
| SPY_1d_xsecidiofade | -2.66% | 31 | 45.2 | 0.84 | 0.224% | 5.10% | 25.57% | INCONCLUSIVE |
| AMZN_1d_xsecidiofade | -33.28% | 126 | 42.1 | 0.73 | 0.016% | -46.56% | 31.85% | INCONCLUSIVE |
| GOOGL_1d_xsecidiofade | -51.52% | 127 | 34.6 | 0.44 | -0.248% | -41.90% | 57.61% | INCONCLUSIVE |

Full per-cell tables: `mean_reversion/xsec_idio_fade/xsec_idio_fade.md`, `mean_reversion/xsec_idio_fade/xsec_idio_fade.json`, script `mean_reversion/xsec_idio_fade/xsec_idio_fade.py`.

### Round 12 lesson — the cross-sectional construction changes nothing; the edge is dead zero

- **The signal itself:** OOS gross per trade is −0.248% (GOOGL) to +0.244% (NVDA) — centred on zero, not merely below the 0.30% bar. The gap fade at least had a positive OOS fade (+0.083% to +0.318%); the idiosyncratic fade does not even have that. In-sample is negative on all six cells too (gross −0.356% AMZN to +0.217% AAPL, returns −19.99% to −83.61%) — there is no window in which this signal worked. Every cell loses to buy-and-hold OOS (by 10.7pp on NVDA to 109.1pp on GOOGL) and three of six lose to seed-42 random as well.
- **Closest cells are not leads:** NVDA gross +0.244% (176t) is the best gross edge, but OOS is −19.48% with PF 0.95 — it loses money outright and loses to random (−14.06%). SPY gross +0.224% rests on only 31 OOS trades (as predicted before running: SPY is itself a basket, so its idiosyncratic moves are small) and OOS is −2.66% vs random +5.10%.
- **The framework-level design did not help:** cross-sectional selection changed the trade list completely relative to every prior stock test (different entry days, 1-day holds, 112–176 OOS trades per cell — the most-traded stock test yet), and the answer is the same: gross edge ≈ 0. Selection, like universe size, holding period, direction, and signal family before it, is a framework choice that cannot create an edge where the underlying price moves carry none. The binding constraint is the same everywhere: single-day idiosyncratic moves do not revert the next day — they are as likely to continue (GOOGL gross −0.248%, win 34.6%) as to fade.
- **Status:** arsenal back to zero admitted weapons, no provisional leads outstanding, and the conductor has nothing to run yet. Both candidates from the round-11 brief are now exhausted: a different signal family (round 11, gap fade) and a framework-level cross-sectional design (round 12). The remaining honest options are a genuinely new structure or accepting that no tested edge exists on these assets/windows.

## Round 13 results (2026-11-29) — commodities daily, a new asset class: one provisional admission (NATGAS mean reversion)

One test, same protocol ($10k, 0.30% costs, 70/30 split). **Admitted: 1/10 cells — NATGAS 1d H1 mean reversion, PROVISIONAL pending second-window validation. Everything else failed — see row verdicts.**

Design (pre-registered, written before running): candidate (1) from the round-13 brief — a genuinely new STRUCTURE via a new asset class, not a new data source (the informational edge — news/funding events — remains untested). Universe = 5 liquid commodity futures, Yahoo continuous front-month contracts, daily bars: gold (GC=F), silver (SI=F), WTI crude (CL=F), copper (HG=F), natural gas (NG=F), window 2020-01-02 → 2026-11-27 (~1,739 bars each, split 2024-10-30), costs 0.30% KEPT (deliberately harsh for futures — real round-trip ~0.01–0.05% + spread — so a pass is a strong pass), rules verbatim H1 (mean reversion z ±1.5 exit at 0 or 6 bars; momentum EMA12>EMA48 long-only exit on cross-down or 12 bars). Gate: shared scorecard.py, all five checks, per cell (10 cells). Data: fetched fresh from Yahoo, 0 dropped. DATA LESSON from round 11 applied: RAW quote close used, never adjclose. Sanity anchors verified: GOLD 1524.50 → 3639.60, SILVER 17.97 → 43.17, OIL 61.18 → 83.08, COPPER 2.83 → 5.52, NATGAS 2.12 → 3.49. Limitation stated before running: continuous futures are roll-adjusted (not a tradeable contract path), and cells are correlated by construction (gold/silver share the real-rate driver; oil/gas the energy driver).

| Cell | OOS return | Trades | Win % | PF | Avg gross/trade | Random OOS | B&H OOS | Verdict |
|------|-----------:|-----------:|------:|---:|----------------:|-----------:|--------:|---------|
| GOLD_1d_H1_meanrev | -33.98% | 40 | 50.0 | 0.52 | -0.656% | -1.66% | 32.38% | INCONCLUSIVE |
| GOLD_1d_H1_momentum | 40.71% | 26 | 65.4 | 2.18 | 1.748% | 3.04% | 32.38% | INCONCLUSIVE |
| SILVER_1d_H1_meanrev | -39.28% | 41 | 43.9 | 0.76 | -0.553% | -1.49% | 32.20% | INCONCLUSIVE |
| SILVER_1d_H1_momentum | 22.54% | 27 | 48.1 | 1.37 | 1.693% | 48.91% | 32.20% | INCONCLUSIVE |
| OIL_1d_H1_meanrev | -13.39% | 39 | 53.8 | 0.96 | 0.199% | -16.29% | 19.95% | INCONCLUSIVE |
| OIL_1d_H1_momentum | -12.72% | 26 | 46.2 | 0.96 | 0.181% | -23.29% | 19.95% | INCONCLUSIVE |
| COPPER_1d_H1_meanrev | 12.37% | 38 | 50.0 | 1.29 | 0.758% | 64.79% | 27.90% | INCONCLUSIVE |
| COPPER_1d_H1_momentum | -12.27% | 33 | 51.5 | 0.94 | 0.158% | 88.35% | 27.90% | INCONCLUSIVE |
| NATGAS_1d_H1_meanrev | 103.30% | 41 | 61.0 | 2.07 | 2.307% | -5.94% | 28.96% | ✅ ADMITTED (provisional) |
| NATGAS_1d_H1_momentum | -53.36% | 26 | 38.5 | 0.54 | -1.957% | -17.54% | 28.96% | INCONCLUSIVE |

Full per-cell tables: `trend_following/commodities/commodities.md`, `trend_following/commodities/commodities.json`, script `trend_following/commodities/commodities.py`, data cached `trend_following/commodities/{gold,silver,oil,copper,natgas}_1d_bars_6y.csv`.

### Round 13 lesson — a new asset class found the biggest gross edge yet, and the weakest baseline

- **NATGAS mean reversion is the strongest single-window cell in the arsenal** (gross +2.307%/trade, PF 2.07, win 61.0%, OOS +103.30%) — and it is also the cell whose baseline is least trustworthy. Mean |daily move| on NG is 3.419% (vs 0.861% gold, 1.212% copper, 2.331% oil), so even random entries make money OOS: multi-seed random mean +33.15%, one seed +208.46%. The cell beats the multi-seed mean by ~70pp and has a positive median trade (+1.70% gross), so it is not purely one spike — but on a series this volatile, one window cannot distinguish edge from regime. In-sample gross (+0.967%) is less than half the OOS gross, same sign but a much smaller edge.
- **The move is NOT the binding constraint here** (unlike FX daily and crypto 1m): mean |daily move| is 0.861–3.419% across the five, all well above the 0.30% cost. The four INCONCLUSIVE mean-reversion cells and all five momentum cells fail on the signal, not the arithmetic — gold/silver/oil mean reversion is negative-gross, and every momentum cell except gold loses outright.
- **GOLD momentum is trade-starved, not falsified:** OOS +40.71% (26t, gross +1.748%, PF 2.18) fails ONLY on trade count (26 < 30). Multi-seed random is also positive on every seed (mean +28.79%, range +3.04% to +54.39%) — gold was in a massive bull run OOS (B&H +32.38%) — so the cell's edge over random is thin. A longer window could reach 30 trades; it is a secondary lead, not an admission.
- **COPPER mean reversion shows why the multi-seed baseline matters:** OOS +12.37% (38t, gross +0.758%) looks positive until you see seed-42 random at +64.79% (multi-seed mean +4.67%, range −55.05% to +64.79%). Random is pure noise at this trade count on these series; the gate's seed-42 check is a weak filter here and the multi-seed read is the honest one.
- **Status:** one provisional admission (NATGAS 1d mean reversion, standard 0.30% gate) — the first admission under the standard gate ever, and the fifth lead to face a second-window validation (HMM, 4h, AMZN, GBPUSD all died there). Do not run it, even on paper, until that validation passes.

Next: round 14 — second-window validation of NATGAS mean reversion (verbatim, non-overlapping window, pre-registered); if it fails, the informational edge (news/funding events) is the remaining genuinely new structure, or accepting that no tested edge exists on these assets/windows.

## Round 14 results (2026-11-29) — NATGAS second window 2014–2019: the provisional admission is withdrawn

One test, same protocol ($10k, 0.30% costs, 70/30 split). **Admitted: none — the round-13 provisional admission is WITHDRAWN. Arsenal back to zero admitted weapons.**

Design (pre-registered, written before running): second-window validation of the round-13 provisional admission. Rule verbatim H1 mean reversion (z ±1.5, exit at 0 or 6 bars), NATGAS only (NG=F, Yahoo continuous front-month futures), window 2014-01-02 → 2019-12-31 (1,508 bars, split 2018-03-15), entirely non-overlapping with the round-13 window (2020–2026), same ~6y length. Costs 0.30% KEPT. Gate: shared scorecard.py, all five checks. Verdict rule fixed in advance (AMZN window-2 rule): a gate fail falsifies the lead and withdraws the provisional admission. Data: fetched fresh from Yahoo, RAW quote close, never adjclose. Sanity anchors verified: NG close 4.32 → 2.19, mean |daily move| 2.103% (round 13: 3.419%) — the move is not the binding constraint; the failure is on the signal. One reporting fix, documented not hidden: the first run printed in-sample top-5 share as None (a line in the script overwrote it in the OOS branch); the script was fixed and re-run on the cached data — numbers identical (OOS −47.41%, 37t, gross −1.259%), IS top-5 now correctly 62.0%. No signal, threshold, or framework choice changed.

| Cell | OOS return | Trades | Win % | PF | Avg gross/trade | Random OOS | B&H OOS | Verdict |
|------|-----------:|-----------:|------:|---:|----------------:|-----------:|--------:|---------|
| NATGAS_1d_H1_meanrev | -47.41% | 37 | 40.5 | 0.44 | -1.259% | 3.84% | -18.35% | ❌ INCONCLUSIVE |

Full per-cell tables: `trend_following/commodities/natgas_window2.md`, `trend_following/commodities/natgas_window2.json`, script `trend_following/commodities/natgas_window2.py`, data cached `trend_following/commodities/natgas_1d_bars_2014_2019.csv`.

### Round 14 lesson — the fifth lead dies the same way, with the largest sign flip yet

- **In-sample +88.02% (88t, gross +1.213%, PF 1.44, win 56.8%) → OOS −47.41% (37t, gross −1.259%, PF 0.44, win 40.5%).** The gross edge flipped sign across the split, a 2.47pp swing — larger than HMM, 4h, AMZN, or GBPUSD. The rule that looked strongest in-sample on this window lost money on every check OOS: it fails beats-random (seed 42 +3.84%; multi-seed mean **+10.72%**, range −38.85% to +65.06%), beats-B&H (−18.35%), gross edge, and positive return. Gate 1 of 5 (trade count only). Max drawdown OOS −53.6%.
- **The round-13 warning signs were all correct.** The multi-seed random baseline was the honest read: on the 2014–2019 window random entries again make money OOS on average (+10.72%), so the "edge" was never distinguishable from NG's volatility — the round-13 cell beat multi-seed random by ~70pp only because its OOS window contained NG's big spikes. The concentration flag also held: IS top-5 62.0% of gross P&L, OOS top-5 −67.4% (i.e. the five best trades could not even offset the rest — the losses are broad, not one bad trade).
- **NATGAS mean reversion fails across two windows (round-14 validation INCONCLUSIVE, 37t)** (round 13: IS +7.50% / OOS +103.30%; round 14: IS +88.02% / OOS −47.41%). Two windows, two in-sample positives, two opposite OOS answers. The first admission under the standard 0.30% gate is withdrawn — the standard gate has now admitted exactly one weapon, and it did not survive its second window.
- **Status:** arsenal back to **zero admitted weapons, no provisional leads outstanding, and the conductor has nothing to run yet**. This is the fifth lead killed by second-window validation (HMM round 1→2, 4h mean reversion round 2→3, AMZN round 4→5, GBPUSD round 9→10, NATGAS round 13→14). Every single-window admission in the arsenal's history has now been withdrawn on a second window — 5 for 5.

Next: round 15 — the informational edge (news/funding events) is the remaining genuinely new structure, or accepting that no tested edge exists on these assets/windows. GOLD momentum (+40.71%, 26t, trade-starved, not falsified in round 13) is a secondary lead, not an admission.

## Round 15 results (2026-11-29) — the informational edge: funding-rate extreme fade, INCONCLUSIVE 0/2 (43/34t)

One test, same protocol ($10k, 0.30% costs, 70/30 split). **Admitted: none. The informational edge is now tested on its funding-events leg — and it fails.**

Design (pre-registered, written before running): a DIFFERENT structure from funding-rate carry (rounds 4/5), not a rescue of it. Carry is delta-neutral (short perp + long spot), holds 72h, harvests the funding yield — price legs cancel by construction. This test is DIRECTIONAL: extreme perpetual funding rates reveal crowded positioning; fade the extreme (short z > +2, long z < −2), hold exactly 24h, one naked position, no hedge. Signal: funding z-score vs trailing 90d (270 settlements), |z| > 2.0, recomputed inside each segment (OOS starts cold — first 90 days of OOS have no signals, per protocol). Entry at the close of settlement bar T (the rate settled at T is published at T), exit at close T+24h (3 bars), one position at a time, re-enter at exit if still extreme. Universe: BTCUSDT + ETHUSDT, window 2021-01-01 → 2026-10-31 (6,389 bars each, split 2025-01-31). Data: Binance public data archive (data.binance.vision, no key) — monthly fundingRate zips + spot 8h klines zips; 0 months skipped, 0 missing funding bars, 1 missing close per asset. Execution price is the spot 8h close (perp-spot premium over 24h is second-order vs the 0.30% cost; stated, not hidden). Binance fapi REST is geo-blocked from this VM, so the archive is the honest route. Gate: shared scorecard.py, all five OOS checks, per cell. Prior stated before running: WEAK-TO-MIXED — funding is largely a consequence of price momentum, so extremes often mark strong trends, not exhaustion; this data source already failed in two different structures (carry rounds 4/5).

**The news leg was probed honestly and is NOT fetchable from public sources on this VM — reported, not forced:** GDELT DOC API returned HTTP 429 three times (including once after a 60-second wait — the shared egress IP is flagged as high-traffic); CryptoPanic API returned HTTP 403 (Cloudflare block); NewsAPI requires a key. Fear & Greed (alternative.me) was reachable but is a sentiment composite, not news, and was NOT substituted silently for a news test. The funding-events leg is the testable one, and that is what ran.

| Cell | OOS return | Trades | Win % | PF | Avg gross/trade | Random OOS | B&H OOS | Verdict |
|------|-----------:|-----------:|------:|---:|----------------:|-----------:|--------:|---------|
| BTC_8h_funding_extreme_fade | -19.03% | 43 | 41.9 | 0.58 | -0.165% | -18.61% | -25.88% | ❌ INCONCLUSIVE |
| ETH_8h_funding_extreme_fade | -19.05% | 34 | 44.1 | 0.74 | -0.216% | -0.26% | -30.69% | ❌ INCONCLUSIVE |

Full per-cell tables: `event_driven/funding_extreme_fade/funding_extreme_fade.md`, `event_driven/funding_extreme_fade/funding_extreme_fade.json`, script `event_driven/funding_extreme_fade/funding_extreme_fade.py`, data cached `event_driven/funding_extreme_fade/data/` (140 monthly zips) + `{btc,eth}_8h_funding_prices.csv`.

### Round 15 lesson — the crowd is usually right for another 24h

- **Both cells fail on the signal, not the arithmetic, and not on trade count.** OOS trades 43 (BTC) and 34 (ETH) clear the 30-trade gate, so the test was genuinely testable — the fade simply has a negative gross edge on both cells (−0.165% BTC, −0.216% ETH). BTC in-sample gross was +0.479% (136t, +16.77%) and flipped to −0.165% OOS — the same sign-flip signature as HMM / 4h / AMZN / GBPUSD / NATGAS. ETH gross was ~zero in-sample (+0.032%, 114t, −33.98%) and negative OOS.
- **Both cells lose to random OOS** (BTC −19.03% vs −18.61% seed 42, multi-seed mean −10.76%; ETH −19.05% vs −0.26% seed 42, multi-seed mean +13.53%, range −8.55% to +62.52%). They beat buy-and-hold only because OOS (Feb 2025–Oct 2026) is a falling market (B&H −25.88% / −30.69%) — losing less than buy-and-hold is not an edge.
- **The "crowd short" side barely exists OOS.** OOS extreme signals: BTC 36 long / 7 short; ETH 35 long / 0 short. In the OOS window funding almost never goes extremely negative — the fade's long leg is nearly untestable there, and the short leg (fading extreme-positive funding) is where all the losses sit. Fading extreme-positive funding is shorting into trends.
- **Data bug caught and fixed before any verdict (data-only, no signal change):** Binance klines CSVs switched open_time/close_time from milliseconds to microseconds from 2025-01 on — the first run died with an out-of-bounds timestamp (year 56971). The parser now detects the unit per file by magnitude. No threshold, rule, or framework choice changed.
- **No duplication with Framework B round 16:** B16 (inductive discovery on funding + sentiment) formalised "funding flipped positive" (a FOLLOW signal, fwd 5d +2.72%) and a fear-bounce forward test (NULL Gate B 6/8). This round fades extreme funding LEVELS (z > 2) directionally with a 24h hold — a different claim on the same data source, and it fails too. Between the two tracks, funding as a signal is now 0-for-3 structures (carry, flip-discovery forward test, extreme fade).
- **Status:** arsenal back to **zero admitted weapons, no provisional leads outstanding, and the conductor has nothing to run yet**. The informational edge — the last abstract edge from the original ordered tests — is now tested on its funding-events leg and fails; its news leg is not fetchable from public sources on this VM.

Next: round 16 — per the user's ground-zero instruction ("if the stricter criteria keep failing, switch things up, go back to ground zero"), the incremental structures are exhausted (timing, regime-switching, gap fade, cross-sectional selection, commodities, informational edge all tested and failed). The next hunt should be a ground-zero proposal (proposal 2: no-signal risk portfolio control; proposal 3: overnight drift under Protocol W costs — the edge in *when*), or accepting that no tested edge exists on these assets/windows. Framework B round 17 is already testing the B16 funding-flip qualifier, so round 16 should not duplicate it. GOLD momentum (+40.71%, 26t, trade-starved, not falsified in round 13) remains a secondary lead, not an admission. Do not re-test funding carry or the funding extreme fade at a different threshold/hold without a new structure, pre-registered as a new test.

## Round 16 results (2026-11-29) — the fitted-model test (the equations round): Kalman trend + fitted OU with tradeability gate, INCONCLUSIVE 0/4 (t < 2.0 all cells)

REDIRECTION, stated plainly: the round-15 "Next" said round 16 should be a ground-zero proposal. Two user instructions changed that on 2026-11-29: (1) "disregard any strategic bounds i might have mentioned and keep testing, use your own intuition and discretion" — the which-family / order / do-not-retest limits are lifted, the honesty rules stay; (2) the equations concern — everything tested so far feels surface level, "they all have names", he wants to see equations, and asked whether they are fine-tuned equations being named. The honest answer was no: the tested rules are named heuristics with fixed, never-fitted parameters (EMA 12/48, z +/-1.5), chosen in advance and never tuned. Round 16 is the other kind: two models whose parameters are ESTIMATED from data by a principled procedure. Ground-zero proposals 2 and 3 ran in parallel on that same day and both failed (Proposal 2: no-signal control, Gate B 2/8, INCONCLUSIVE, 21t; Proposal 3: overnight drift, Gate W 0/6, NULL on NVDA / INCONCLUSIVE on the other five) — see the Ground zero section.

Design (pre-registered, written before running, in each script header and .md): BTC + ETH, 1h bars, window 2025-01-01 -> 2026-11-29, fetched fresh from Binance.US public klines (16,731 bars each; first closes BTC $94,361.03 / ETH $3,360.00; last complete bar 2026-11-29 10:00 UTC — the 11:00 bar was still forming at fetch and is dropped). Primary protocol = Protocol W (initial history 600 bars, 9 OOS blocks of ~1,792 bars, 0.10% round-trip crypto spot costs — Binance.US base taker 0.10%/leg, spread ~1-2 bps, 0.10% assumes roughly half the fills are passive, i.e. the optimistic end of realistic; the 0.30% re-score is the conservative check), Gate W 8 checks, PLUS a pre-registered significance check (t-stat of mean per-trade gross OOS return, require t >= 2.0, reported for every cell). Re-score of the SAME walk-forward trades under Protocol 1 (70/30 split, 0.30%, 5 checks). $10k paper per cell. Shared common.py / scorecard.py NOT edited; local simulator verified to reproduce common.simulate_trades exactly at 0.30%.

DATA HOLE (verified, not filled): Binance.US has no 1h klines for either asset 2026-08-31 04:00-12:00 UTC (9 bars; direct re-query confirms; price barely moved across it, BTC $77,817 -> $77,863). Models run on bar index; the OU gate is defined in bars, so the hole cannot change a verdict.

### Model 1 — Kalman trend (local-linear-trend state-space, MLE)

State x_t = [level_t, drift_t]': level_t = level_{t-1} + drift_{t-1} + eta_t, drift_t = drift_{t-1} + zeta_t, y_t = level_t + eps_t, on log price. (q_level, q_drift, r) estimated by maximum likelihood via the Kalman prediction-error decomposition on the expanding history only, re-estimated at each block start (L-BFGS-B on log-variances, two pre-registered inits, best likelihood wins). Trade: enter at close when |filtered drift| > 0.0002 (0.02%/bar — a sustained 0.02%/bar is 0.48% over 24 bars, ~5x the 0.10% cost), direction = sign(drift); exit when drift flips sign or falls to/below threshold, or held >= 48 bars. Long and short.

**The fits degenerate.** In nearly every block on both assets, q_drift hits its lower bound (1e-12): the MLE says the drift is CONSTANT — a random walk with drift — and r collapses to ~1e-6..1e-9 (almost no observation noise). The filtered drift is a very slow-moving average: mean |drift| BTC 0.0045%/bar, ETH 0.0119%/bar, against a 0.02%/bar threshold. The fitted model itself says trend is too weak to trade at the pre-registered bar.

| Cell | Pooled OOS return | Trades | Win % | PF | Avg gross/trade | Max DD | Top-5 % | +Blocks | t-stat | Random OOS | B&H OOS | Gate W | Old-gate re-score @0.30% |
|------|-----------:|-----------:|------:|---:|----------------:|-------:|--------:|--------:|------:|-----------:|--------:|--------|------------------------|
| BTC_1h_kalman | 0.00% | 0 | — | — | 0.000% | 0.00% | — | 0/9 | — | -18.64% | -44.06% | ❌ 3/8 | ❌ 2/5 (0.00%, gross 0.000%) |
| ETH_1h_kalman | +7.96% | 127 | 33.1 | 1.11 | +0.257% | -26.82% | 197.09% | 3/9 | 0.65 | -37.97% | -51.37% | ❌ 5/8 | ❌ 3/5 (-16.29%, gross +0.257%) |

- **BTC: ZERO pooled OOS trades.** The fitted drift never exceeded the 0.02%/bar threshold in any of the 9 OOS blocks. All 20 full-series trades sit in the initial history (in-sample fit), where they lost -10.29% (gross -0.427%/trade, flip signature TRUE). The 3 Gate W checks it passes are the vacuous ones (beats random, beats B&H, drawdown 0%). Reported, not rescued — the threshold is NOT lowered after seeing this.
- **ETH: the closest fitted-model cell, still INCONCLUSIVE (t = 0.65).** Pooled +7.96% (127t, gross +0.257%, t = 0.65 — not significant) beats random (-37.97%, multi-seed -41.33%) and B&H (-51.37%), passes gross and trade count — Gate W 5/8. It fails on drawdown (-26.82% vs 15%), concentration (top-5 197.09% of gross P&L), and block consistency (3/9 positive; blocks 1 +29.81% and 3 +13.68% carry it, blocks 7-9 produce ZERO trades as the fitted drift collapses). At 0.30% the same trades are -16.29% — the old gate also fails it (3/5).

### Model 2 — fitted OU with tradeability gate

OU on log price, dX = theta*(mu - X)dt + sigma dW, OLS AR(1) estimator (same family as round 1): X_t = a + b*X_{t-1} + e_t, theta = -ln(b), mu = a/(1-b), sigma_X = sigma_e/sqrt(1-b^2), half-life = ln(2)/theta bars. THE GATE: trade ONLY in blocks where the fitted half-life is < 120 bars (5 days); otherwise stand aside entirely. Entry z = (X - mu)/sigma_X, long z < -1.5, short z > +1.5; exit at z crossing 0 or held >= 120 bars.

**The gate is almost always closed — and the fitted half-life grows with history.** Block-1 fits look tradeable (BTC half-life 79.9 bars, ETH 45.3 bars), then the expanding window kills it: BTC half-life 368 -> 473 -> 822 -> 842 -> 1,104 -> 2,016 -> 3,996 -> 2,642 bars; ETH 8,053 -> 740 -> 3,234 -> 2,127 -> 2,040 -> 1,989 -> 2,821 -> 2,175 bars. The "fast reversion" in block 1 was a short-window artefact; the more history the fit sees, the closer to unit root. This generalises round 1 (half-life ~20 days on 120 days of data) — on 22 months of data the fitted half-life is months to years.

| Cell | Pooled OOS return | Trades | Win % | PF | Avg gross/trade | Max DD | Top-5 % | +Blocks | t-stat | Gate open | Random OOS | B&H OOS | Gate W | Old-gate re-score @0.30% |
|------|-----------:|-----------:|------:|---:|----------------:|-------:|--------:|--------:|------:|----------:|-----------:|--------:|--------|------------------------|
| BTC_1h_ou_fitted | -9.03% | 11 | 63.6 | 0.73 | -0.597% | -17.86% | — | 0/9 | -0.34 | 1/9 blocks | -24.17% | -44.06% | ❌ 2/8 | ❌ 2/5 (-11.03%, gross -0.597%) |
| ETH_1h_ou_fitted | -45.93% | 15 | 46.7 | 0.33 | -3.595% | -51.58% | — | 0/9 | -1.71 | 1/9 blocks | -56.90% | -51.37% | ❌ 2/8 | ❌ 2/5 (-47.60%, gross -3.595%) |

- **All trades sit in block 1 — the only open block — and they lose.** BTC 11 trades -9.03% (gross -0.597%); ETH 15 trades -45.93% (gross -3.595%/trade, t = -1.71). The mechanism is visible: the expanding-window mu lags a falling market, z stays negative, longs keep entering into a downtrend that keeps falling (ETH Feb-Mar 2025: $3,300 -> $1,900), exiting at the 120-bar max hold much lower. Fading the trend with a lagging mean loses catastrophically per trade.
- **In-sample flatters, OOS collapses — again.** Initial-history (in-sample by construction): BTC +14.88% (4t, gross +3.747%), ETH +15.01% (2t, gross +7.342%). Tiny in-sample trade counts, opposite OOS answers.

Full per-cell tables: `trend_following/kalman/kalman.md`, `trend_following/kalman/kalman.json`, script `trend_following/kalman/kalman.py`, data `trend_following/kalman/{btc,eth}_1h_bars_2025_2026.csv`; `mean_reversion/ou_fitted/ou_fitted.md`, `mean_reversion/ou_fitted/ou_fitted.json`, script `mean_reversion/ou_fitted/ou_fitted.py`, data `mean_reversion/ou_fitted/{btc,eth}_1h_bars_2025_2026.csv`.

### Round 16 lesson — fitting does not find what fixed rules missed; it measures the absence more precisely

- **The fitted models agree with the fixed rules, more damningly.** The Kalman MLE's own answer is "drift is constant and ~0"; the OU fit's own answer is "half-life is months to years and grows with history". Fitting didn't uncover a hidden edge — it quantified the absence of one. The equations round's sharpest result is a negative one: on this window, the two canonical fitted models both degenerate to "price is a random walk".
- **The significance check earned its place.** ETH Kalman (+7.96%, gross +0.257%) is the only fitted-model cell with a positive pooled return and a positive gross edge — and its t-stat is 0.65. Without the significance check it would have looked like a lead; with it, it is noise. The fitted-pairs test running in parallel is the contrast case: BTC/ETH there passed t (2.06) and still failed Gate W on concentration and blocks.
- **Status:** arsenal back to **zero admitted weapons, no provisional leads outstanding, and the conductor has nothing to run yet**. Neither model meets the paper bar (two protocols + second-window validation) — neither even passes one protocol on one window, and neither is significant.
- **Do not re-test either model at a different threshold / half-life bar / max hold without a new structure.** The Kalman threshold and the OU 120-bar gate were pre-registered; loosening them after seeing 0 trades and a closed gate would be exactly the rescue the protocol forbids. A genuinely different fitted direction — e.g. parameters fit on a TRAILING window so the OU mean tracks regimes instead of lagging them, or a volatility (GARCH) model rather than a level model — is a new pre-registered test, not a continuation of this one.

Next: round 17 — the fitted-model family as tested here is exhausted on this window (both models degenerate to random walk on 22 months of 1h data). Live parallel threads at the time of writing: fitted pairs (completed, NULL/INCONCLUSIVE 0/2), options-data feasibility probe (proposal 5), portfolio-level (three best B hunts as sleeves), sector + international discovery (B lens, 12-asset ETF universe), break-even cost protocol (measurement, not a rescue). Or accept that no tested edge exists on these assets/windows.

## Framework B — second track, dual testing (2026-11-29)

Framework B (`arsenal/framework_b/`) is an independent harness built from
scratch — different code, different decisions, different gate — so it can
cross-check Framework A. **Nothing is admitted unless it survives BOTH
frameworks' gates.** B tests portfolios, not single-asset rules, and is
reliability-first: walk-forward across 3 sequential OOS folds (not one
70/30 split), inverse-vol weights, vol-targeted to 10% ann. (capped 1.0x),
drawdown stand-down built in (halve at −10% DD, cash 20 trading days at
−15% DD, peak re-anchored on resume), and a stricter gate — pooled Sharpe
≥ 0.5, pooled max DD ≤ 20%, and top-5 position-trades ≤ 50% of gross P&L
(no win carried by 1–2 outsized trades). Judged on whether the algo
actually *works* across windows and would be trusted on paper alongside
other algos — a backtest pass is necessary, not sufficient. Phase 1 ends
at paper trading multiple algos together; live trading is not decided and
not recommended. See `framework_b/README_B.md`.

### B hunt 1 — vol-targeted cross-sectional momentum portfolio ❌ INCONCLUSIVE (46t)

Weekly rebalance, top 3 of BTC/ETH/SOL + AAPL/MSFT/NVDA/SPY by trailing
126d momentum (> 0 only), inverse-63d-vol weights, 10% vol target,
0.30% turnover costs, $10k per fold, 2024-01-02 → 2026-11-27.

| Fold | OOS | Return | Trades | Avg gross/trade | Sharpe | Max DD | Random (seed 42) | B&H (eq-wt) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | 2024-09-03–2025-04-30 | +1.56% | 16 | −1.54% | 0.41 | 11.31% | +0.64% | +6.91% |
| 2 | 2025-05-01–2025-12-31 | +5.75% | 12 | +3.37% | 1.08 | 6.30% | +5.69% | +23.99% |
| 3 | 2026-01-02–2026-11-27 | +0.16% | 18 | −0.30% | 0.19 | 7.17% | −6.01% | −14.41% |
| **Pooled** | | **+7.57%** | **46** | **+0.23%** | **0.50** | **11.31%** | **−0.03%** | **+13.46%** |

Gate B: 4 of 8 pass (return positive in all folds ✅, beats random ✅,
trade count ✅, drawdown ✅) — fails beats-B&H ❌, gross > 0.30% ❌
(+0.23%), Sharpe ≥ 0.5 ❌ (0.498), top-5 concentration ❌ (top-5 trades
are 1,056% of gross P&L — the pooled profit is entirely a handful of
trades, the rest net to ~zero). **INCONCLUSIVE under Gate B, not a candidate
for the Phase 1 paper portfolio.**

What it actually shows: the risk system works, the signal does not. The
portfolio stayed positive in all 3 folds with max DD 11.3% — but per-trade
gross is negative in 2 of 3 folds, fold 2 (+5.75%) is indistinguishable
from random (+5.69%), and fold 3 "wins" only by losing less in a falling
market. The positive pooled return came from sizing (small weights on the
big crypto losers, vol-target scaling exposure down), not from picking
winners. A well-behaved coin flip is not a working algo. Source:
`framework_b/results/xsec_momentum_b.md` / `.json`.

### B hunt 2 — inductive: oversold-bounce portfolio ❌ INCONCLUSIVE (Gate B 2/8, 84t)

Redirect per Mr. Dev Ju (2026-11-29): Framework B should be built by
**inductive** reasoning — start from observations in the data, induce a
general rule in plain language, then test it — not just deductive
pre-registered portfolios. Discovery pass (warm-up only, 2024-01-02 to
2024-08-30, pre-OOS for all folds, so no peeking): "after a sharp
one-week selloff, the next week bounces" — pooled forward 5d after
trailing 5d < −5% was **+3.26%** (n=155, win 72%) vs +1.24%
unconditional, every asset positive. Two more patterns documented, not
tested: cross-sectional loser reversal at 20d (worst-of-7 fwd 20d
+7.99% vs best-of-7 +0.10%) and long-run reversal after a 126d run
> +20% (fwd 20d −8.26%, likely one 2024 regime episode — treat with
suspicion). Vol spike/compression showed nothing. Source:
`framework_b/results/discovery_round2.md` / `.json`.

Formalised as: weekly rebalance, hold assets with trailing 5d return
< −5% (max 3, most negative first), else cash; same engine, same Gate B.

| Fold | OOS | Return | Trades | Avg gross/trade | Sharpe | Max DD | Random (seed 42) | B&H (eq-wt) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | 2024-09-03–2025-04-30 | +9.55% | 30 | +3.85% | 1.72 | 5.12% | +0.64% | +6.91% |
| 2 | 2025-05-01–2025-12-31 | +4.90% | 23 | +1.47% | 1.17 | 3.16% | +5.69% | +23.99% |
| 3 | 2026-01-02–2026-11-27 | −9.74% | 31 | −4.05% | −1.07 | 10.81% | −6.01% | −14.41% |
| **Pooled** | | **+3.72%** | **84** | **+0.28%** | **0.40** | **10.81%** | **−0.03%** | **+13.46%** |

Gate B: 2 of 8 pass (trade count ✅, drawdown ✅) — fails return-positive
❌ (fold 3), beats-random ❌ (fold 2: 4.90% vs 5.69% random; fold 3 worse
than random), beats-B&H ❌, gross > 0.30% ❌ (+0.28%, just under the bar),
Sharpe ≥ 0.5 ❌ (0.40), top-5 concentration ❌ (top-5 trades 569% of gross
P&L — pooled profit is a handful of huge winners, fold 1's +37%/+34%/+27%
trades). **INCONCLUSIVE under Gate B, not a candidate for the Phase 1 paper
portfolio. No Framework A cross-validation triggered** — a B rejection is
full stop under the dual-testing rule.

What it actually shows: the bounce is a **real pattern and a
rising-market pattern**. It paid in folds 1–2 (fold 1 looked like a
working algo: +9.55%, Sharpe 1.72) and then caught falling knives in
fold 3 — in a falling market a sharp selloff is not "oversold", it is
the start of more selling. Same regime-dependence as every prior lead.
The inductive step found something real; the walk-forward step showed
it is not something that *works* across regimes. Source:
`framework_b/results/oversold_bounce_b.md` / `.json`.

### B hunt 3 — inductive: cross-sectional loser reversal, 20d (~1-month hold) ❌ INCONCLUSIVE (Gate B 3/8, 46t)

Discovery observation 2: "the worst asset of the week/month comes
back; the best gives it back" — worst of 7 on trailing 20d return →
forward 20d **+7.99%** (n=128, win 64%) vs best of 7 +0.10%. Formalised
as: every 20 trading days, rank by trailing 20d return, hold the bottom
3 (no absolute threshold — the pattern is cross-sectional) for 20
trading days, then re-rank; same engine, same Gate B; random baseline
uses the same 20-day hold structure.

| Fold | OOS | Return | Trades | Avg gross/trade | Sharpe | Max DD | Random (seed 42) | B&H (eq-wt) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | 2024-09-03–2025-04-30 | +3.14% | 15 | +1.60% | 0.56 | 9.96% | +7.42% | +6.91% |
| 2 | 2025-05-01–2025-12-31 | +5.63% | 12 | +3.27% | 1.03 | 8.34% | +3.82% | +23.99% |
| 3 | 2026-01-02–2026-11-27 | −3.76% | 19 | −4.94% | −0.25 | 11.96% | −6.29% | −14.41% |
| **Pooled** | | **+4.85%** | **46** | **−0.67%** | **0.35** | **11.96%** | **+4.50%** | **+13.46%** |

Gate B: 3 of 8 pass (trade count ✅, drawdown ✅, top-5 concentration
✅ — but that last one passes only vacuously: total gross P&L is
negative, so there is no profit to be concentrated in) — fails
return-positive ❌ (fold 3), beats-random ❌ (fold 1: +3.14% vs +7.42%
random), beats-B&H ❌ (pooled +4.85% vs +13.46%, beats B&H in 1/3
folds), gross > 0.30% ❌ (−0.67%), Sharpe ≥ 0.5 ❌ (0.35). **INCONCLUSIVE
under Gate B, not a candidate for the Phase 1 paper portfolio. No
Framework A cross-validation triggered.**

What it actually shows: it wins 63% of trades but the average win is
+10.87% and the average loss is −20.36% (profit factor 0.911) — losers
are ~2× winners. The 20d re-rank is a minimum hold, not a maximum: a
loser that keeps losing stays held (ETH −46.2% Dec 2024–Apr 2025, SOL
−45.6% Jan–Jun 2026). And the pooled return is positive (+4.85%)
while the average gross per trade is negative — sizing saved the
equity curve again, not the signal, same as hunt 1. The 20d loser
reversal is the oversold bounce at a slower speed: a real pattern in
the rising discovery window, a falling-knife trap across regimes.
Source: `framework_b/results/loser_reversal_b.md` / `.json`.

### B hunt 4 — round 4: mean-reversion mirror (126d) ❌ INCONCLUSIVE (Gate B 3/8, 40t)

The deferred candidate from round 1, finally tested: the exact mirror
of hunt 1 — weekly rebalance, bottom 3 by trailing 126d momentum
(< 0 only), rest in cash; same engine, folds, baselines, Gate B.
Distinct from round 3's 20d loser reversal (126d horizon, weekly
re-rank, absolute momentum < 0 condition).

| Fold | OOS | Return | Trades | Avg gross/trade | Sharpe | Max DD | Random (seed 42) | B&H (eq-wt) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | 2024-09-03–2025-04-30 | +10.32% | 19 | +5.49% | 1.60 | 9.42% | +0.64% | +6.91% |
| 2 | 2025-05-01–2025-12-31 | +7.20% | 10 | +12.78% | 1.41 | 4.44% | +5.69% | +23.99% |
| 3 | 2026-01-02–2026-11-27 | −11.04% | 11 | −9.63% | −1.43 | 12.70% | −6.01% | −14.41% |
| **Pooled** | | **+5.21%** | **40** | **+3.15%** | **0.38** | **12.70%** | **−0.03%** | **+13.46%** |

Gate B: 3 of 8 pass (gross > 0.30% ✅, trade count ✅, drawdown ✅) —
fails return-positive ❌ (fold 3), beats-random ❌ (fold 3: −11.04% vs
−6.01% random), beats-B&H ❌ (pooled +5.21% vs +13.46%, beats B&H in
1/3 folds), Sharpe ≥ 0.5 ❌ (0.38), top-5 concentration ❌ (top-5
trades 159.88% of gross P&L — one ETH trade alone is +103.99%).
**INCONCLUSIVE under Gate B. No Framework A cross-validation triggered.**

What it actually shows: the mirror is the strongest B hunt yet on
folds 1–2 (+10.32% / +7.20%, Sharpes 1.60 / 1.41) — and then fold 3
takes it all back (−11.04%, gross −9.63%/trade). A 6-month loser in a
falling market is a structural loser, not an oversold one, same trap
as rounds 2–3 at a slower speed. The pooled gross (+3.15%) looks
healthy only because positions are held for months and a handful of
huge trades dominate; the Sharpe (0.38) says the return is lumpy, not
reliable. Source: `framework_b/results/mirror_b.md` / `.json`.

### B hunt 5 — round 4: defensive minimum-variance portfolio ❌ INCONCLUSIVE (Gate B 3/8, 39t)

Question: does risk control alone — no ranking, no signal of any kind —
earn a place in a paper conductor? Weekly rebalance, all 7 assets at
long-only minimum-variance weights from trailing 126d log returns
(covariance shrunk 50% to diagonal, each weight capped 0.50, SLSQP;
inverse-vol fallback). Same vol target, drawdown rules, costs, folds
and Gate B. Random baseline: fresh Dirichlet(1) weights each rebalance
(the no-skill allocation). Engine extended with an optional `weight_fn`
hook (`common_b.run_portfolio_fold`); hunt 1 re-run after the change
reproduces its pooled +7.5675% exactly, so prior hunts are unaffected.

| Fold | OOS | Return | Trades | Avg gross/trade | Sharpe | Max DD | Random (seed 42) | B&H (eq-wt) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | 2024-09-03–2025-04-30 | −1.22% | 15 | +4.15% | −0.06 | 14.32% | −0.12% | +6.91% |
| 2 | 2025-05-01–2025-12-31 | +3.98% | 13 | +12.00% | 0.79 | 7.23% | +9.14% | +23.99% |
| 3 | 2026-01-02–2026-11-27 | −1.68% | 11 | −6.44% | −0.08 | 11.67% | −12.02% | −14.41% |
| **Pooled** | | **+0.98%** | **39** | **+3.78%** | **0.14** | **14.32%** | **−4.09%** | **+13.46%** |

Gate B: 3 of 8 pass (gross > 0.30% ✅, trade count ✅, drawdown ✅) —
fails return-positive ❌ (folds 1 and 3 negative), beats-random ❌
(loses to random in folds 1 and 2; fold 2: +3.98% vs +9.14% random),
beats-B&H ❌ (pooled +0.98% vs +13.46%, beats B&H in 1/3 folds),
Sharpe ≥ 0.5 ❌ (0.14), top-5 concentration ❌ (194.57% of gross P&L).
**INCONCLUSIVE under Gate B. No Framework A cross-validation triggered.**

What it actually shows: risk control alone does NOT earn its place.
Min-variance loses to random in 2 of 3 folds and to buy-and-hold
pooled by 12.5pp, with a pooled Sharpe of 0.14 — it is a
lower-volatility way to go nowhere. It also does not exit losers:
its worst position is ETH −46.77% held for the whole of fold 3 —
min-variance shrinks losers, it does not remove them. (Pre-registered
expectation that the trade-count checks would fail structurally was
wrong: 39 trades, because zero-weight assignments and drawdown-cash
episodes open/close positions — so the rejection is not a trade-count
artefact.) Source: `framework_b/results/minvar_b.md` / `.json`.

### B hunt 6 — round 4: fresh inductive discovery, up-moves lens — NO PATTERN FORMALISED

New discovery pass (`discovery_round4.py`), warm-up only
2024-01-02–2024-08-30, asking the opposite question to rounds 2–3:
what preceded the biggest UP-moves? Twelve pre-defined setups,
forward 5d/20d, unconditional fwd 5d baseline +1.24% in this rising
window. Strength does show a small positive tilt — sharp rallies,
strong months, above-trend and breakouts all beat the baseline on
forward 5d — but nothing cleared the pre-registered formalisation
rule (fwd-5d excess > +1.5pp, t > 2, positive in ≥ 6 of 7 assets,
≥ 20 distinct dates). Closest was the 20d-high breakout: fwd 5d
+2.60% (win 68.9%, t 5.39, all 7 assets positive, 85 distinct dates)
— excess +1.37pp, missing the bar by 0.13pp. It was NOT formalised:
lowering the bar after seeing the numbers would be a post-hoc rescue.
Other findings: vol compression predicts nothing (fwd 5d +0.53%,
below baseline); cross-sectional best-of-7 on 20d gives fwd 20d
+0.10% — the mirror of the loser reversal's +7.99%, so at the 20d
horizon losers reverse and winners do nothing; long-run winners
(126d > +20%) reproduce round 2's observation 3 exactly (fwd 20d
−8.26%), same window, same single-episode suspicion. A null discovery
is a result: the up-move lens finds no working pattern to test.
Source: `framework_b/results/discovery_round4.md` / `.json`.

### B hunt 7 — round 5: 20d-high breakout portfolio ❌ INCONCLUSIVE (Gate B 3/8, 90t)

Round 4's closest pattern, tested as its own pre-registered hunt with
a stated weak prior: discovery fwd 5d +2.60% vs unconditional +1.24%,
excess +1.37pp — 0.13pp short of the +1.5pp formalisation bar, bar NOT
lowered. Formalised as: weekly rebalance, hold up to 3 assets whose
close is the trailing-20d high, ranked by trailing 5d return, else
cash; same engine, folds, baselines, Gate B.

| Fold | OOS | Return | Trades | Avg gross/trade | Sharpe | Max DD | Random (seed 42) | B&H (eq-wt) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | 2024-09-03–2025-04-30 | −11.18% | 25 | −2.31% | −2.24 | 11.67% | +0.64% | +6.91% |
| 2 | 2025-05-01–2025-12-31 | −5.09% | 35 | +1.12% | −0.56 | 10.87% | +5.69% | +23.99% |
| 3 | 2026-01-02–2026-11-27 | −3.66% | 30 | −0.45% | −0.21 | 7.25% | −6.01% | −14.41% |
| **Pooled** | | **−18.78%** | **90** | **−0.36%** | **−0.92** | **11.67%** | **−0.03%** | **+13.46%** |

Gate B: 3 of 8 pass (trade count ✅, drawdown ✅, top-5 concentration
✅ — but that last one passes only vacuously: total gross P&L is
negative, so there is no profit to be concentrated in) — fails
return-positive ❌ (all 3 folds negative), beats-random ❌ (folds 1–2
lose to random), beats-B&H ❌ (pooled −18.78% vs +13.46%, beats B&H in
1/3 folds), gross > 0.30% ❌ (−0.36%), Sharpe ≥ 0.5 ❌ (−0.92).
**INCONCLUSIVE under Gate B — the worst pooled result of any B hunt, and
the only one negative in every fold. No Framework A cross-validation
triggered.**

What it actually shows: the discovery pattern (+2.60% forward 5d)
was measured from the breakout day itself; the portfolio only enters
at the next weekly rebalance, up to 4 trading days later — after
most of the 5-day move — and then holds a week. It buys the top after
the move and rides the reversal (win rate 41.1%, profit factor 0.82).
That timing mismatch is a post-hoc interpretation, not a tested claim,
and it is not a rescue: a daily-entry version would be a new
pre-registered test, not an edit to this one. Source:
`framework_b/results/breakout_b.md` / `.json`.

### B hunt 8 — round 5: fresh inductive discovery, falling-regime window (2026 H1) — NO PATTERN FORMALISED

New discovery pass (`discovery_round5.py`), this time on a FALLING
window — 2026-01-02–2026-06-30, eq-wt B&H −18.09%, unconditional fwd
5d −0.91% (win 46.7%), fwd 20d −3.03%. Fourteen pre-defined setups
(round 4's 12 up-move setups plus round 2's 2 selloff setups),
forward returns truncated at the window end so the forward-test
segment (2026-07-01 onward) stays clean. Same formalisation rule
(fwd-5d excess > +1.5pp, t > 2, positive in ≥ 6 of 7 assets, ≥ 20
distinct dates). **Qualifiers: NONE.** The best setup by forward 5d
is above-trend (dist from 20d MA > +2%) at −0.09% — still negative in
absolute terms, excess +0.82pp, per-asset mixed (SOL −3.09%). The
regime flip is the finding: in the falling window, the round-2/4
patterns invert — oversold (trailing 5d < −5%) gives fwd 5d **−2.16%**
(t −3.13) vs +3.26% in the rising warm-up, so a selloff continues
instead of bouncing; the 20d-high breakout gives fwd 5d −0.27% (crypto
ETH −5.06%, SOL −4.52%) vs +2.60% rising; sharp rallies fade (fwd 5d
−1.49%, t −2.52); rally-on-expanding-vol is the worst setup in the
window (fwd 5d −5.16%, fwd 20d −18.14%, win 0%). Long-run winner
(126d > +20%) never fires once (n=0) — no asset had a 126d run above
+20% in H1 2026. No forward test was run, because there was nothing
to formalise. A null discovery is a result: **no setup in either
regime — rising or falling — produces a forward-5d excess that clears
the bar.** The inductive lens has now been run on both regimes and
found nothing formalisable in the falling one. Source:
`framework_b/results/discovery_round5.md` / `.json`.

### B hunt 9 — round 6: daily-entry 20d-high breakout portfolio ❌ NULL (Gate B 5/8, 277t)

A NEW pre-registered test of the one concrete mechanism round 5
produced — not an edit to the weekly hunt. Same rule, same universe,
same folds, same Gate B, but rebalancing EVERY trading day
(`rebalance_every=1`, the only engine change; hunt 1 re-run after the
change reproduces its pooled +7.5675% exactly), entering at the close
on the breakout day itself, and a position persisting only while it
still qualifies each day. The random baseline uses the same daily
rebalance.

| Fold | OOS | Return | Trades | Avg gross/trade | Sharpe | Max DD | Random (seed 42) | B&H (eq-wt) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | 2024-09-03–2025-04-30 | −4.30% | 69 | +0.17% | 0.13 | 8.75% | −10.63% | +6.91% |
| 2 | 2025-05-01–2025-12-31 | −1.87% | 99 | +1.08% | 1.46 | 7.99% | −5.98% | +23.99% |
| 3 | 2026-01-02–2026-11-27 | −7.50% | 109 | +0.25% | 0.22 | 7.52% | −14.21% | −14.41% |
| **Pooled** | | **−13.14%** | **277** | **+0.53%** | **0.54** | **8.75%** | **−27.91%** | **+13.46%** |

Gate B: 5 of 8 — the best Gate B score of any B hunt — passes
beats-random ✅ (every fold, and pooled −13.14% vs 5-seed median
−24.11%), gross ✅ (+0.53%), trade count ✅, drawdown ✅, Sharpe ✅
(0.54, the first B hunt to pass the Sharpe bar). Fails
return-positive ❌ (negative in every fold), beats-B&H ❌ (pooled
−13.14% vs +13.46%, beats B&H in 1/3 folds), concentration ❌
(top-5 = 63.14% of gross P&L). **NULL under Gate B. No Framework
A cross-validation triggered.**

What it actually shows: daily entry DID fix the signal — gross per
trade went from −0.36% (weekly) to +0.53%, and the portfolio beats
random in every fold. But the implementation cost of daily entry ate
it: turnover costs were $470 / $840 / $851 across the three $10k
folds (~$2,161 total), because daily rebalancing churns weights on
every weight change — vol-target rescaling and inverse-vol drift —
even when the chosen assets do not change. A positive gross edge per
position-trade and a negative equity return at the same time is the
signature of an edge that costs more to harvest than it pays. The
timing mechanism was real; the tradeable version of it is not.
Source: `framework_b/results/breakout_daily_b.md` / `.json`.

### B hunt 10 — round 6: cross-sectional momentum, diversifier ETFs ❌ INCONCLUSIVE (Gate B 4/8, 33t)

Hunt 1's rule verbatim (weekly, top 3 by trailing 126d momentum > 0,
inverse-63d-vol weights, 10% vol target) on a DIFFERENT asset class:
GLD, SLV, USO, TLT, HYG, EEM, VNQ (Yahoo daily adjusted closes,
2024-01-02 → 2026-11-27). No crypto, no single-name stocks. The
question was whether hunt 1's failure was universe-specific or
rule-specific.

| Fold | OOS | Return | Trades | Avg gross/trade | Sharpe | Max DD | Random (seed 42) | B&H (eq-wt) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 2024-09-03–2025-04-30 | +1.35% | 19 | +0.82% | 0.50 | 7.88% | +3.43% | +4.91% |
| 2 | 2025-05-01–2025-12-31 | +31.74% | 6 | +28.63% | 3.74 | 4.58% | +10.95% | +28.38% |
| 3 | 2026-01-02–2026-11-27 | +4.56% | 8 | +7.67% | 0.56 | 9.01% | −2.49% | +8.02% |
| **Pooled** | | **+39.60%** | **33** | **+7.53%** | **1.47** | **9.01%** | **+11.89%** | **+45.48%** |

Gate B: 4 of 8 pass (return-positive ✅ in all folds, gross ✅
+7.53%, drawdown ✅, Sharpe ✅ 1.47) — fails beats-random ❌ (fold 1:
+1.35% vs +3.43% seed 42), beats-B&H ❌ (pooled +39.60% vs +45.48%,
beats B&H in 1/3 folds), trade count ❌ (fold 2 has only 6 trades),
concentration ❌ (top-5 = 98.97% of gross P&L). **INCONCLUSIVE under
Gate B. No Framework A cross-validation triggered.**

What it actually shows: the pooled +39.60% is essentially "held
silver through 2025" — one SLV position gained +117.56% over 158
days in fold 2, GLD +33.23% alongside it, and those two trades are
the pooled return. Momentum on diversifiers did not find an edge;
it found the 2025 precious-metals run and rode it with 6 trades in
the fold. It still loses to simply holding all seven diversifiers
(+45.48%), and to a random portfolio in fold 1. The failure was
rule-specific, not universe-specific: the same rule, on a calmer
asset class, still cannot beat buy-and-hold without concentrating
everything in one episode. Source:
`framework_b/results/momentum_diversifiers_b.md` / `.json`.

### B hunt 11 — round 7: 4h cross-sectional momentum, crypto-only ❌ INCONCLUSIVE (Gate B 6/8, 104t)

A different timeframe for B — 4h panels, portfolio-level, NEW design
(not a rescale of a daily hunt). It does not duplicate Framework A
Round 6 (single-asset 1m order-flow microstructure). The 7-asset
universe CANNOT be carried to 4h honestly — Yahoo intraday history
covers ~60 days and US stocks (6.5h/day) cannot sit on a 4h UTC grid;
forward-filling daily stock closes onto 4h timestamps would fabricate
flat intraday bars, so it was not built. The honest panel is crypto-only:
BTC, ETH, SOL (Binance.US 4h klines, 6,371 bars, 2024-01-01 →
2026-11-28). Windows re-derived in calendar days first, then bars
(6 bars/day, 2190 bars/year): momentum trailing 30 days = 180 bars
(new, faster horizon — the daily flagship used 126 days; 126 bars
would be 21 days and appears nowhere here), vol trailing 14 days =
84 bars, rebalance every 1 day = 6 bars at the 00:00 UTC close
(every-bar rebalancing rejected before running, on the round-6 cost
lesson), drawdown stand-down 20 days = 120 bars. Rule: top 2 of 3 by
trailing-30d momentum (ratio > 1.0), else cash; inverse-14d-vol
weights, vol target 10% ann (2190-bar basis), cap 1.0x. Engine gained
optional round-7 parameters (mom_window, vol_window, bars_per_year,
dd_resume_bars) with daily defaults — hunt 1 re-run reproduces pooled
+7.5675% exactly. Caveat stated before running: check 3 is measured
against crypto-only B&H (deeply negative pooled), so it is EASIER than
in the 7-asset hunts.

| Fold | OOS | Return | Trades | Avg gross/trade | Sharpe | Max DD | Random (seed 42) | B&H (eq-wt crypto) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 2024-09-03–2025-04-30 | +3.56% | 38 | +1.56% | 0.99 | 7.44% | −0.11% | +13.20% |
| 2 | 2025-05-01–2025-12-31 | +8.82% | 27 | +2.97% | 1.74 | 7.56% | −0.76% | +13.44% |
| 3 | 2026-01-02–2026-11-27 | +2.07% | 39 | +0.84% | 0.60 | 8.58% | −12.35% | −40.66% |
| **Pooled** | | **+15.02%** | **104** | **+1.66%** | **1.06** | **8.58%** | **−13.10%** | **−23.80%** |

Gate B: 6 of 8 pass — the best Gate B score of any B hunt — passes
return-positive ✅ (pooled +15.02%, positive in every fold), beats-random
✅ (every fold, pooled vs 5-seed median −10.91%), gross ✅ (+1.66%,
the highest of any B hunt), trade count ✅ (104t), drawdown ✅
(8.58%), Sharpe ✅ (1.06, first B hunt above 1.0). Fails beats-B&H ❌
(pooled beats B&H, but only 1/3 folds: +3.56% vs +13.20% and +8.82%
vs +13.44% in the rising folds) and concentration ❌ (top-5 = 124.5%
of gross P&L). **INCONCLUSIVE under Gate B. No Framework A
cross-validation triggered.**

What it actually shows: the timeframe move DID change the numbers —
first pooled return above +10%, first Sharpe above 1.0, gross edge
+1.66%/trade — but it did not change the verdict, and the two failures
are structural, not marginal. (a) It loses to B&H in both rising folds
even against the "easier" crypto-only baseline: the 10%-vol-targeted
portfolio cannot keep up with a fully-invested rising crypto market,
and wins only by not losing in the falling fold (+2.07% vs −40.66%).
(b) Concentration is the same disease as diversifier momentum in a
different episode: total gross +172.17%, top-5 +214.35% — the other
99 trades net −42.18%. One ETH trade gained +79.12% over 68 days
(Jul–Sep 2025) and one SOL +46.10% (Sep–Nov 2024); the pooled return
is those long rides. Costs did NOT kill it this time ($545.69 total
turnover across three folds vs ~$2,161 for the daily breakout — the
daily 6-bar rebalance with persistent holdings churns little), so the
round-6 cost lesson held and the failure moved elsewhere: the edge, if
any, lives in a handful of long holds, not in the rule. Win rate
44.23%, profit factor 1.86. Source:
`framework_b/results/momentum_4h_b.md` / `.json`.

### B discovery round 8 — fresh inductive discovery on the 4h panel: NO PATTERN FORMALISED

Pre-fold warm-up window 2024-05-01–2024-08-31 (123 decision days at
00:00 UTC; eq-wt B&H −2.78%, unconditional fwd 5d +0.15%, win 50.0%),
BTC/ETH/SOL 4h panel, 17 pre-registered setups, forward 5d = 30 bars /
20d = 120 bars, forward returns truncated at the window end so the
fold-1 OOS segment stays clean. Formalisation bar (adapted for 3
assets, stated before running): fwd-5d excess > +1.5pp, t > 2,
positive in ALL 3 assets, ≥ 20 distinct dates. **Qualifiers: NONE.**
No forward test run — nothing to formalise, none invented.

Closest misses, all correctly NOT formalised (bar not lowered):
oversold 5d < −5% — fwd 5d +1.77% (excess +1.63pp, all 3 assets
positive, 46 dates) but t 1.86, just short of 2; fwd 20d +5.63%.
Vol-spike 1d (vol ratio > 2.0) — fwd 5d +7.80%, t 2.47, all 3
positive, but only 4 distinct dates (n=8): one episode, not a
pattern. Steady-climb (20+ up bars in 30) — fwd 5d +7.26%, t 6.15,
win 100%, but n=8, 7 dates, never fired for ETH, and fwd 20d
−2.33% (the gain reverses). The strongest *negative* signal:
20d momentum is a reversal on this panel — strong month > +10%
fwd 5d −2.13% (t −2.54), fwd 20d −10.58% (win 5.06%); very strong
month > +20% fwd 20d −11.29% (win 0.0%). Winners keep falling over
the next 20 days. That inversion is an observation, not a
formalised short — a short-side test would be a new pre-registered
design, not a rescue of this one. The 4h lens, like the daily lens
on both regimes, yields nothing formalisable. Source:
`framework_b/results/discovery_round8.md` / `.json`, script
`framework_b/discovery_round8.py`.

### B hunt 12 — round 9: 4h momentum with a hard 20-day max-hold ❌ INCONCLUSIVE (Gate B 5/8, 104t)

Round 7 verbatim with ONE pre-registered change: a hard maximum hold
of 20 calendar days = 120 bars, force-closing at the rebalance close,
plus a re-entry ban (asset stays out until a rebalance where the raw
rule does not select it — without the ban the cap would just split
long rides into short trades plus extra cost). The cap was chosen from
round 7's own ledger before running: median hold 18 bars (3 days),
13 trades held > 120 bars contributed +245.09% gross while the other
91 netted −72.92%; the long rides were ETH +79.12% over 68 days and
SOL +46.10% over 60 days. Prior: weak-to-negative — if the long rides
were the whole edge, gross should go negative.

| Fold | OOS | Return | Trades | Avg gross/trade | Sharpe | Max DD | Random (seed 42) | B&H (eq-wt crypto) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | 2024-09-03–2025-04-30 | +2.05% | 38 | +0.66% | 0.76 | 6.83% | −0.11% | +13.20% |
| 2 | 2025-05-01–2025-12-31 | +5.54% | 27 | +2.36% | 1.34 | 6.22% | −0.76% | +13.44% |
| 3 | 2026-01-02–2026-11-27 | −0.10% | 39 | +0.67% | 0.36 | 8.58% | −12.35% | −40.66% |
| **Pooled** | | **+7.60%** | **104** | **+1.11%** | **0.76** | **8.58%** | **−13.10%** | **−23.80%** |

Gate B: 5 of 8 pass — beats-random ✅, gross ✅ (+1.11%),
trade count ✅ (104, identical to round 7), drawdown ✅ (8.58%),
Sharpe ✅ (0.76). Fails return-positive ❌ (fold 3 −0.10%),
beats-B&H ❌ (1/3 folds), concentration ❌ — and concentration got
WORSE: top-5 = 137.37% of gross P&L (round 7: 124.5%). The cap
fired verifiably (max hold exactly 120 bars, zero trades longer),
but the ETH Jul 2025 ride truncated to its first 20 days still made
+48.99% (vs +79.12% over 68 days) — the edge is in the FIRST 20 days
of the big runs, not days 21–68. The top 5 are all 120-bar capped
trades. Total gross fell +172.17% → +115.11% without buying
diversification; pooled return halved (+15.02% → +7.60%), Sharpe
1.06 → 0.76. Lesson: with only 3 crypto assets, capping hold length
reshapes which 20 days you own, it does not spread the edge across
trades — the concentration failure is structural to the selection,
not the holding period. Costs barely moved ($571.95 total turnover
vs $545.69). Engine gained optional `max_hold_bars` (default None);
hunt 1 re-run reproduces pooled +7.5675% exactly. **INCONCLUSIVE under
Gate B. No Framework A cross-validation triggered.** Source:
`framework_b/results/momentum_4h_maxhold_b.md` / `.json`, script
`framework_b/test_momentum_4h_maxhold_b.py`.

### B hunt 13 — round 10: short-side test of the 20d-momentum reversal, 4h ❌ INCONCLUSIVE (Gate B 3/8, 81t)

NEW pre-registered design, not a rescue of round 8: SHORT the top 2 of 3
cryptos by trailing-20d momentum (120 bars, ratio > 1.10 — round 8's
"strong month"; the >+20% threshold was NOT also tested, its fwd-20d mean
−11.29% is nearly identical to the >+10% mean −10.58% while halving the
sample, and its set is a subset — testing both would be two bites at the
same signal). Daily rebalance (6 bars, 00:00 UTC), positions persist while
still qualifying, hard max-hold 20 calendar days = 120 bars with the
round-9 re-entry ban (the cap is part of the design: the discovery number
is a 20-day forward return). Inverse-14d-vol weights, 10% vol target,
same folds, same Gate B. Engine gained an optional `short` flag (default
False, sign-aware trade accounting: gross on close is entry/exit − 1);
hunt 1 re-run reproduces pooled +7.5675% exactly, so the long path is
untouched. Prior stated before running: mixed-to-weak — the discovery
came from one 4-month flat-to-down warm-up window (B&H −2.78%), and Gate B
needs positive return in every fold plus beats-B&H in ≥2/3 while folds 1–2
are rising (B&H +13.20%/+13.44%).

| Fold | OOS | Return | Trades | Avg gross/trade | Sharpe | Max DD | Random (seed 42) | B&H (eq-wt crypto) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | 2024-09-03–2025-04-30 | −6.06% | 32 | −0.42% | −1.11 | 8.89% | −10.51% | +13.20% |
| 2 | 2025-05-01–2025-12-31 | −10.87% | 17 | −4.46% | −3.00 | 12.80% | −10.52% | +13.44% |
| 3 | 2026-01-02–2026-11-27 | −1.07% | 32 | −0.08% | 0.18 | 5.63% | −2.78% | −40.66% |
| **Pooled** | | **−17.17%** | **81** | **−1.13%** | **−1.18** | **12.80%** | **−22.15%** | **−23.80%** |

Gate B: 3 of 8 pass — trade count ✅ (81; 32/17/32), drawdown ✅
(12.80%), check 8 ✅ only vacuously (total gross negative, top-5 share
reported 0.0%). Fails return-positive ❌ (negative in every fold),
beats-random ❌ (fold 2 −10.87% vs −10.52% seed 42, though pooled beats
the 5-seed median −21.80%), beats-B&H ❌ (1/3 folds), gross ❌ (−1.13%),
Sharpe ❌ (−1.18). **Negative gross, not costs:** total gross −91.88%
over 81 trades, win rate 54.32% but profit factor 0.60 — wins small,
losses big; turnover costs only $364.83. Fold 2 is the killer: the two
worst trades are ETH shorts held the full 120-bar cap, −29.54% (May
2025) and −27.40% (Jul 2025), shorting straight into the ETH run that
made round 7's +79.12% long — the short's losses concentrate in long
holds, the exact mirror of the long's gains. And it did not even pay in
the falling fold: fold 3 (B&H −40.66%) still lost −1.07%, gross −0.08%.
The round-8 signal was a warm-up-window artefact in two senses — regime
(it only ever showed up flat-to-down) and measurement (discovery holds
the full 20 days; the portfolio closes early on deselection, and its
worst trades are the ones held to the cap). The 4h panel's momentum
family is now exhausted on both sides: the long fails on concentration
and B&H, the short fails on gross edge outright. Max-hold fired
verifiably (max hold exactly 120 bars, median 18, mean 32.1); all 81
trades direction −1; 23 BTC / 25 ETH / 33 SOL. Venue caveat (not a gate
factor): short crypto is not directly tradeable on Alpaca spot;
perpetuals would be the venue — a Phase 2 question. **INCONCLUSIVE under
Gate B. No Framework A cross-validation triggered.** Source:
`framework_b/results/momentum_4h_short_b.md` / `.json`, script
`framework_b/test_momentum_4h_short_b.py`.

### B hunt 14 — round 11: 4h momentum, EXPANDED 10-asset crypto panel ❌ NULL (Gate B 6/8, 260t)

A SELECTION change, not another holding-period or direction tweak: rounds
7–10 exhausted the 4h momentum family on 3 assets (long fails on
concentration + B&H; max-hold makes concentration worse; short fails on
gross edge outright), so the remaining lever was the universe — 3 assets
cannot spread an edge across trades. Pre-registered inclusion rule, fixed
before running: top 10 non-stablecoin, non-exchange-token cryptos by market
cap in January 2024 with a Binance.US USDT pair and a COMPLETE 4h history
2024-01-01 to 2026-11-28 (6,371 bars each, verified by direct klines probe
before running). Excluded by the history rule: TRX (first Binance.US bar
2026-04-16), TON (not listed), MATIC (series ends 2025-01-10, 2,251 bars —
delisted in the POL migration). LTC is the 10th eligible asset. Universe:
BTC, ETH, SOL, XRP, ADA, AVAX, DOGE, DOT, LINK, LTC. Round 7 verbatim
otherwise (trailing-30d momentum 180 bars, inverse-14d-vol weights,
10% vol target, daily rebalance at 00:00 UTC, DD halve −10% / cash 20 days
at −15%), except top 3 of 10 (ratio > 1.0) instead of top 2 of 3 — top 2 of
10 would keep the portfolio at 2 names, the same concentration shape round
7 already failed on. No max-hold (one variable changes at a time). No engine
change was needed; hunt 1 re-run reproduces pooled +7.5675% exactly.

| Fold | OOS | Return | Trades | Avg gross/trade | Sharpe | Max DD | Random (seed 42) | B&H (eq-wt 10 crypto) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | 2024-09-03–2025-04-30 | +6.91% | 85 | +5.09% | 1.35 | 10.41% | −2.13% | +55.20% |
| 2 | 2025-05-01–2025-12-31 | +3.70% | 71 | +0.33% | 0.91 | 10.17% | −6.99% | −18.04% |
| 3 | 2026-01-02–2026-11-27 | −6.79% | 104 | −0.91% | −0.55 | 10.84% | −16.80% | −47.59% |
| **Pooled** | | **+3.34%** | **260** | **+1.39%** | **0.53** | **10.84%** | **−24.26%** | **−33.34%** |

Gate B: 6 of 8 pass — beats-random ✅ (every fold; pooled vs 5-seed median
−21.12%), beats-B&H ✅ (pooled +3.34% vs −33.34%, 2/3 folds), gross ✅
(+1.39%), trade count ✅ (260; 85/71/104), drawdown ✅ (10.84%), Sharpe ✅
(0.53, barely). Fails return-positive ❌ (fold 3 −6.79%, gross −0.91%) and
concentration ❌. **Concentration got WORSE, not better: top-5 = 180.71% of
gross P&L (round 7: 124.5%, round 9: 137.37%).** Total gross +360.53%, top-5
+651.52% — the other 255 trades net −290.99%. All five top trades are
fold-1 Nov–Dec 2024 alt-season rides: DOGE +247.77% (17 Oct–5 Dec 2024, the
post-election DOGE run), XRP +156.33%, ADA +154.41%. Per-asset gross: DOGE
+175.44% (19t), XRP +129.37% (22t), ETH +96.75% (20t), ADA +63.83% (27t),
BTC +35.17% (36t), LINK +31.50% (27t), SOL −1.20% (29t), AVAX −10.63%
(18t), LTC −70.83% (35t), DOT −88.86% (27t). Expanding the universe did not
spread the edge — it added a BIGGER, more concentrated episode (the Nov
2024 alt-season) and two persistent drags (DOT, LTC). Costs did not kill it
($663.76 total turnover). Fold 1's B&H (+55.20%) is the same story from the
other side: the 10-asset B&H rode XRP/ADA/DOGE exploding while the
vol-targeted portfolio made +6.91% holding the same names — capital
protection, not an edge. Check-3 caveat, as flagged before running: the
expanded B&H includes weaker alts that drag it down, so beating B&H pooled
is easier here; the concentration check is the honest one, and it failed
harder. **The selection change did not fix concentration; it moved the
concentration into a different episode. NULL under Gate B. No Framework
A cross-validation triggered.** Source:
`framework_b/results/momentum_4h_expanded_b.md` / `.json`, script
`framework_b/test_momentum_4h_expanded_b.py`.

### B hunt 15 — round 12: volatility-expansion bounce, expanded 10-asset 4h panel ❌ INCONCLUSIVE (Gate B 6/8, 103t)

A DIFFERENT signal altogether — the first non-momentum B hunt on the
4h panel. Round 12 discovery (pre-fold warm-up 2024-05-01–2024-08-31,
10-asset 4h panel, 24 pre-registered setups, 00:00 UTC decision
points, forward returns truncated at the window end) formalised THREE
patterns under the pre-registered bar (fwd-5d excess > +1.5pp, t > 2,
positive in ≥ 8 of 10 assets, ≥ 20 distinct dates) — the first
discovery round ever to formalise anything on 4h (round 8 formalised
nothing on 3 assets). The strongest, and the only one tested here:
**vol expansion** (trailing-30-bar vol / trailing-378-bar vol > 1.5):
fwd 5d **+4.19%** (excess +4.62pp over unconditional −0.43%), win
72.7%, t **6.24**, positive in **all 10 assets**, 26 distinct dates,
fwd 20d +8.93%. Episode check before testing: it fires in THREE
clusters (May 21–25, Jul 5–21, Aug 5–12) — not one episode — and
forward 5d ex-August is +4.64% vs +1.90% for August only, so the Aug
5 crash does NOT drive it. The other two qualifiers (oversold 5d <
−5%, fwd 5d +1.46%, t 2.83, 9/10, 64 dates; deep below trend, fwd 5d
+1.48%, t 3.29, 9/10, 66 dates) are documented leads for later
rounds, NOT tested here — testing all three would be three bites at
one discovery window. Test design (pre-registered): top 3 assets by
vol ratio > 1.5 at the daily 00:00 UTC rebalance, fixed 5-day hold
(max_hold_bars=30 with the round-9 re-entry ban — the faithful
portfolio translation of the discovery's forward-5d measurement),
inverse-14d-vol weights, 10% vol target, same folds, same Gate B.
One honest mismatch, stated before running: discovery counts
overlapping forward windows; the portfolio cannot buy the same asset
twice overlapping, so the tradeable version is strictly weaker than
the discovery average. Engine gained optional vol-ratio window
parameters (vol_ratio_short/long) so the test uses the exact
discovery ratio (30/378); hunt 1 re-run reproduces pooled +7.5675%
exactly. (The old sig vol-ratio had mixed annualisation bases; no
prior hunt selector ever read it, so no prior result changes.)

| Fold | OOS | Return | Trades | Avg gross/trade | Sharpe | Max DD | Random (seed 42) | B&H (eq-wt 10 crypto) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | 2024-09-03–2025-04-30 | +13.85% | 41 | +4.83% | 3.51 | 1.94% | −2.12% | +55.20% |
| 2 | 2025-05-01–2025-12-31 | +1.01% | 19 | −0.25% | 0.70 | 2.88% | −7.05% | −18.04% |
| 3 | 2026-01-02–2026-11-27 | −1.62% | 43 | −0.49% | −0.05 | 4.11% | −16.98% | −47.59% |
| **Pooled** | | **+13.14%** | **103** | **+1.67%** | **1.37** | **4.11%** | **−24.47%** | **−33.34%** |

Gate B: 6 of 8 pass — beats-random ✅ (every fold; pooled vs 5-seed
median −23.40%), beats-B&H ✅ (pooled +13.14% vs −33.34%, 2/3 folds),
gross ✅ (+1.67%), trade count ✅ (103; 41/19/43), drawdown ✅
(4.11%, the lowest of any B hunt), Sharpe ✅ (1.37). Fails
return-positive ❌ (fold 3 −1.62%, gross −0.49%) and concentration ❌
(**top-5 = 105.22% of gross P&L**). Fold 1 carries the whole hunt:
+13.85% at gross +4.83%/trade and Sharpe 3.51, while folds 2–3 have
NEGATIVE gross (−0.25% / −0.49%) — the discovery edge does not
survive outside fold 1. And the top 5 trades are the SAME Nov–Dec
2024 alt-season rides round 11 found, reached by a different route:
DOT +50.60% (21–26 Nov), DOGE +38.81%, ADA +33.21%, XRP +31.05%,
LINK +27.66% — all 5-day holds, all in fold 1. Total gross
+172.32%, top-5 +181.32% — the other 98 trades net −9.00%. Fold
gross sums tell the same story: fold 1 +197.96%, fold 2 −4.72%,
fold 3 −20.93%. Costs did NOT kill it ($259.34 total turnover —
the 5-day hold and sparse signal keep turnover low). The max-hold
fired verifiably (top trades all hold_days = 30). **The different
signal found the same episode.** Vol expansion is a real discovery
signal (multi-episode, all 10 assets, t 6.24) whose tradeable version
is a falling-market / alt-season bounce that does not repeat in
folds 2–3 — the same regime-dependence as every B pattern before it,
now with the best Sharpe (1.37) and lowest drawdown (4.11%) of any
B hunt, which makes the rejection sharper, not softer: even a
genuinely strong discovery signal, cleanly formalised, does not
survive walk-forward. **INCONCLUSIVE under Gate B. No Framework A
cross-validation triggered.** Source:
`framework_b/results/vol_expansion_b.md` / `.json`, script
`framework_b/test_vol_expansion_b.py`, discovery
`framework_b/results/discovery_round12.md` / `.json`, script
`framework_b/discovery_round12.py`.

### B hunt 16 — round 13: deep-below-trend bounce, expanded 10-asset 4h panel ❌ NULL (Gate B 4/8, 266t)

The second of the three round-12 qualifiers, tested as its own
pre-registered hunt — one bite per hunt. **Deep below trend**
(close < trailing-120-bar MA by > 5%): discovery fwd 5d **+1.48%**
(excess +1.91pp over unconditional −0.43%), win 55.0%, t **3.29**,
positive in **9/10 assets** (DOT −0.69%), 66 distinct dates, 400
observations, fwd 20d +3.70%. Why this one and not oversold (stated
before running): stronger discovery on every leg (t 3.29 vs 2.83,
400 vs 303 observations, fwd 20d +3.70% vs +2.51%); oversold bounce
already failed in Framework B round 2 on the daily panel (Gate B
2/8, caught falling knives in the falling fold); deep-below-trend
is trend-anchored, the least-retested variant of the two. The
strongest qualifier (vol expansion) was already tested in round 12
and INCONCLUSIVE Gate B 6/8. Test design (pre-registered): top 3
qualifying assets, ranked deepest-below-trend first, at the daily
00:00 UTC rebalance, fixed 5-day hold (max_hold_bars=30 with the
round-9 re-entry ban), inverse-14d-vol weights, 10% vol target,
same folds, same Gate B. Engine gained an optional `ma_window`
parameter so the test uses the exact discovery MA (120 bars) via
sig["dist_ma_win"]; default 20 reproduces sig["dist_ma20"]
exactly, and hunt-1 fold-1 re-run reproduces +1.5604% (16t, gross
−1.5353%), so the daily path is untouched.

| Fold | OOS | Return | Trades | Avg gross/trade | Sharpe | Max DD | Random (seed 42) | B&H (eq-wt 10 crypto) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | 2024-09-03–2025-04-30 | −7.53% | 84 | −0.79% | −1.13 | 11.43% | −2.12% | +55.20% |
| 2 | 2025-05-01–2025-12-31 | −6.65% | 86 | −0.40% | −0.80 | 8.54% | −7.05% | −18.04% |
| 3 | 2026-01-02–2026-11-27 | −10.93% | 96 | −1.46% | −1.39 | 12.42% | −16.98% | −47.59% |
| **Pooled** | | **−23.11%** | **266** | **−0.90%** | **−1.12** | **12.42%** | **−24.47%** | **−33.34%** |

Gate B: 4 of 8 pass — beats-B&H ✅ (pooled −23.11% vs −33.34%, 2/3
folds), trade count ✅ (266; 84/86/96), drawdown ✅ (12.42%),
concentration ✅ only **vacuously** (total gross negative, top-5
share reported 0.0%). Fails return-positive ❌ (negative in every
fold), beats-random ❌ (fold 1 −7.53% vs −2.12% seed 42, though
pooled beats the 5-seed median −23.40% by 0.29pp), gross ❌
(−0.90%), Sharpe ❌ (−1.12). **This is a signal failure, not a
cost failure:** total gross −240.52% over 266 trades; turnover
costs only $684.69. Win rate 51.5% but profit factor 0.67 — wins
small, losses big, the same signature as round 3's loser reversal.
Per-asset gross: only XRP positive (+51.62%, 23t); the other 9 all
negative — DOT −81.87% (43 trades, the most-traded AND the worst),
ETH −51.13%, AVAX −42.73%. The worst trades are full 30-bar holds
still falling at exit (ADA −29.58% Jun 2026, ETH −22.40% Feb
2026, DOT −20.55% Dec 2024). Fold 1 is the tell: in the rising
fold the rule buys the deepest losers while the market rises and
owns the names the rally leaves behind. Contrast with vol
expansion: the sibling signal found the Nov–Dec 2024 episode and
rode it to +13.14%; this one found NO episode at all. The
discovery was a falling-window artefact — in May–Aug 2024 assets
5%+ below trend bounced +1.48% on average, but walk-forward they
keep falling. **The "price fell a lot" family is now 0-for-3 as a
tradeable portfolio on Framework B** (round 2 oversold daily,
round 12 vol expansion on concentration/regime, round 13
deep-below-trend on gross edge outright). **NULL under Gate B.
No Framework A cross-validation triggered.** Round-12 qualifiers:
2 of 3 tested, both failed — only oversold 5d < −5% remains, the
weakest on discovery (t 2.83) and the variant that already failed
once. Source: `framework_b/results/deep_below_trend_b.md` / `.json`,
script `framework_b/test_deep_below_trend_b.py`.

### B hunt 17 — round 14: oversold bounce, expanded 10-asset 4h panel ❌ NULL (Gate B 4/8, 470t)

The third and LAST of the three round-12 qualifiers, tested as its
own pre-registered hunt — one bite per hunt, completing the set.
**Oversold 5d < −5%** (trailing 30-bar return < −5%): discovery
fwd 5d **+1.46%** (excess +1.89pp over unconditional −0.43%), win
55.78%, t **2.83**, positive in **9/10 assets** (AVAX −0.56%), 64
distinct dates, 303 observations, fwd 20d +2.51%. Prior stated
before running: WEAK — weakest of the three qualifiers on every
discovery leg (t 2.83 vs 6.24 and 3.29), and the variant that
already failed once (round 2, daily panel, Gate B 2/8, catching
falling knives in the falling fold). The other two qualifiers had
both failed forward. Test design (pre-registered): top 3
qualifying assets, ranked most-oversold first, at the daily 00:00
UTC rebalance, fixed 5-day hold (max_hold_bars=30 with the
round-9 re-entry ban), inverse-14d-vol weights, 10% vol target,
same folds, same Gate B. Engine gained an optional `ret5d_bars`
parameter (default 30) so the test uses the exact discovery
trailing-5d return via sig["ret5d"]; sig["ret5"] (5 bars = 20
hours) is NOT the signal. No prior hunt reads sig["ret5d"], so no
prior result changes — hunt 1 re-run reproduces pooled +7.5675%
exactly.

| Fold | OOS | Return | Trades | Avg gross/trade | Sharpe | Max DD | Random (seed 42) | B&H (eq-wt 10 crypto) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | 2024-09-03–2025-04-30 | +2.79% | 140 | +0.57% | 1.01 | 5.54% | −2.12% | +55.20% |
| 2 | 2025-05-01–2025-12-31 | −2.70% | 140 | +0.08% | 0.03 | 7.52% | −7.05% | −18.04% |
| 3 | 2026-01-02–2026-11-27 | −9.22% | 190 | −0.37% | −0.73 | 10.82% | −16.98% | −47.59% |
| **Pooled** | | **−9.21%** | **470** | **+0.04%** | **0.03** | **10.82%** | **−24.47%** | **−33.34%** |

Gate B: 4 of 8 pass — beats-random ✅ (every fold, pooled vs
5-seed median −23.40%), beats-B&H ✅ (pooled −9.21% vs −33.34%,
2/3 folds), trade count ✅ (470 — the most of any B hunt;
140/140/190), drawdown ✅ (10.82%). Fails return-positive ❌
(folds 2–3 negative), gross ❌ (+0.04% vs the 0.30% bar — dead
zero; win 55.96% but profit factor 1.02), Sharpe ❌ (0.03),
concentration ❌ (top-5 = 328.88% of gross P&L, arithmetically:
total gross only +20.38% over 470 trades, top-5 +67.03% — no
episode, best trade +14.44%). **Signal failure, not costs:**
turnover $953.32 is the highest of any B hunt, but even at zero
cost the pooled return would be roughly flat. The falling fold is
the killer, exactly as in round 2 (fold 3 −9.22%, gross −0.37%);
the worst trades are full 30-bar holds still falling at exit
(ETH −22.40% Feb 2026, ADA −21.93% Jun 2026), the same signature
as round 13. Per-asset gross is mixed (LINK +33.08%, DOGE
+24.33% vs SOL −42.48%, XRP −25.73%) — noise at the portfolio
level. **The round-12 qualifiers are now 0-for-3, and the "price
fell a lot" family is 0-for-4 as a tradeable portfolio on
Framework B** (round 2 oversold daily, round 12 vol expansion on
concentration/regime, round 13 deep-below-trend on gross edge
outright, round 14 oversold on a dead-zero gross edge). All three
discovery qualifiers were falling-window artefacts of the same
choppy May–Aug 2024 window. **NULL under Gate B. No Framework
A cross-validation triggered.** Source:
`framework_b/results/oversold_bounce_4h_b.md` / `.json`, script
`framework_b/test_oversold_bounce_4h_b.py`.

### B hunt 18 — round 15: fresh inductive discovery, COMMODITIES daily panel — NO pattern formalised

A lens Framework B had never mined: 5 liquid commodity futures
(GOLD, SILVER, WTI crude, COPPER, NATGAS — Yahoo continuous
front-month, raw closes, reused A round 13's cached CSVs, subset
2024-01-02 → 2026-11-27, 732 bars), pre-fold warm-up discovery
window 2024-01-02–2024-08-30 (168 decision days), forward returns
truncated at the window end so fold 1 OOS stays clean. 26
pre-registered setups (round 12's 24 re-derived in trading days,
PLUS overnight-gap setups using the open — a variable no B
discovery had ever mined). Formalisation bar stated before
computing, adapted for 5 assets: fwd-5d excess > +1.5pp, t > 2,
positive in ≥ 4 of 5 assets, ≥ 20 distinct dates.
**Qualifiers: NONE — no pattern formalised, no walk-forward test
run, bar not lowered.** Discovery window is mixed regime (eq-wt
B&H +7.49%: GOLD +21.91%, SILVER +21.06%, OIL +4.50%, COPPER
+7.13%, NATGAS −17.17%); unconditional fwd 5d +0.31% (n=815, win
54.5%), fwd 20d +1.42%. Closest misses, correctly rejected:
cross-sectional best-of-5 on 20d — fwd 5d +1.19% (excess +0.88pp,
short of 1.5), t 2.50, positive in ALL 5, 143 dates; rally on
expanding vol — fwd 5d +4.72% (t 2.11) but only 9 dates and only
3 assets ever fire (NATGAS +10.08% drives it); very strong month
— fwd 5d +3.00% but t 1.67 and only NATGAS/SILVER fire. The
mean-reversion family does NOT generalise across commodities in
this window: oversold 5d < −5% fwd 5d −0.19% (NATGAS itself
−1.00%), deep below trend +0.56% (t 0.60) — the provisional
NATGAS lead from A round 13 was asset- and window-specific, not a
cross-asset commodities pattern (and it has since been withdrawn
anyway, A round 14). Overnight gaps CONTINUE on commodities, they
do not fade: gap down < −1% fwd 5d −1.42%, gap up −0.31% — the
opposite of A round 11's stock gap fade. Long-run winners reverse
(fwd 5d −1.36%, t −2.60). Narrow range is the one fwd-20d
curiosity (+3.64%, win 83.5%) but fwd 5d is only +0.46% (t 1.6)
and the fwd-20d t is inflated by overlapping windows — not
formalised. **No Framework A cross-validation triggered — there
is nothing to cross-validate.** The commodities lens, like the
daily lens on both regimes and the 4h lens, yields nothing
formalisable for Framework B. Source:
`framework_b/results/discovery_round15.md` / `.json`, script
`framework_b/discovery_round15.py`.

### B hunt 19 — round 16: inductive discovery on FUNDING RATES + SENTIMENT (the informational edge) + fear-bounce forward test ❌ NULL (Gate B 6/8, 260t)

The first discovery on a DIFFERENT data source — the informational
edge, the one lens never mined by either track. Data availability
assessed honestly FIRST: Binance global USDT-perp funding rates
from the public data archive data.binance.vision (the futures REST
API is geo-blocked from this VM; the archive serves the same
series) — 10 symbols x Jan 2024–Oct 2026, 3,105 settlements each
(Nov 2026 file 404, series ends 2026-10-31); Crypto Fear & Greed
index, alternative.me public API, 3,220 days. NOT used: news-text
sentiment (no free public news API without a key), SEC EDGAR
fundamentals (only 3 B names are US stocks; the crypto panel has no
filings), FRED macro (monthly, too coarse). Discovery window:
pre-fold warm-up 2024-05-01–2024-08-31 (123 decision days at 00:00
UTC), forward returns truncated at the window end. 26 pre-registered
setups, formalisation bar same as round 12 (fwd-5d excess > +1.5pp,
t > 2, positive in ≥ 8 of 10 assets, ≥ 20 distinct dates).
**Qualifiers: TWO — the first discovery round ever to formalise
more than one pattern on the informational lens.** (1) Fear
(F&G < 40): fwd 5d **+4.37%** (excess +4.80pp), win 68.1%, t **9.6**,
positive in **all 10 assets**, 31 dates, fwd 20d +9.74% — the
strongest discovery signal of any B round. (2) Funding flipped
positive (funding-rate sign change − to +): fwd 5d **+2.72%**
(excess +3.15pp), t 3.38, 9/10 (DOGE −1.92%), 55 dates. The funding
LEVEL setups never fired once in the window (funding never exceeded
+0.05%/8h at a 00:00 UTC decision point in May–Aug 2024 — the same
quiet-funding fact as A round 4). Greed is a real NEGATIVE signal
(fg > 60: fwd 5d −2.25%, t −7.57; fwd 20d −9.78%) — an observation,
not a formalised short. Publication-timing diagnostic: fear survives
a 1-day lag (fwd 5d +3.96%, t 8.4, all 10 positive); extreme fear
(fg < 25) does NOT survive the lag (fwd 5d −0.77%, 2 dates) — a
2-date artefact, correctly rejected. Episode check: lagged fear
fires on 34 dates in three clusters (Jun 26–30, Jul 6–15, Aug 4–31)
— two episodes dominate, August most of all.
Forward test (`test_fear_bounce_b.py`, only the strongest
qualifier — one bite per hunt; funding-flip is a documented lead):
lagged-1d F&G < 40 at the daily 00:00 UTC rebalance, hold ALL 10
assets (market-wide signal, no per-asset ranking), fixed 5-day hold
(max_hold_bars=30) with the round-9 re-entry ban, inverse-14d-vol,
10% vol target, same folds, same Gate B. **NULL, Gate B 6/8 —
tied for the best B score (rounds 7, 11, 12).** Pooled **+1.74%**
(260t, gross **+0.58%**, Sharpe 0.41, max DD 3.59%), positive in
EVERY fold (+0.39% / +0.68% / +0.66%), beats random everywhere
(pooled vs −24.47%) and beats B&H pooled (2/3 folds). Passes checks
1–6. Fails Sharpe (0.41 vs 0.5) and concentration (**top-5 =
97.3%** of gross P&L; total gross +151.11%, top-5 +147.02%, the
other 255 trades net +4.08%). The signal's per-trade edge is real
(gross +0.58%, win 51.9%, PF 1.29) but the portfolio barely moves:
fear days are rare, so exposure is sparse and the 10%-vol-targeted
equity curve gains +1.74% pooled. Top trades are spread across all
three folds (ADA +55.05% Feb 26–Mar 3 2025, DOT +26.80% and LTC
+24.19% Nov 5–10 2025, XRP +20.01% Jan 2–7 2026) — not one episode,
but still five trades carrying everything. Random-baseline mismatch
stated: the real rule holds 10 assets, the random baseline holds 3
(established convention); B&H (10 assets) is the more like-for-like
comparator. Engine: `common_b.py` gained an optional `fear_greed`
parameter (sig["fg_lag1"]); hunt 1 re-run reproduces pooled
+7.5675% exactly. **No Framework A cross-validation triggered — B
rejection is full stop.** The informational edge, like every lens
before it, produces a real discovery signal that does not survive
as a tradeable portfolio: fear is the sentiment label on the same
"buy the dip" family that has now failed forward 0-for-5 on B.
Source: `framework_b/results/discovery_round16.md` / `.json`,
script `framework_b/discovery_round16.py`, forward test
`framework_b/results/fear_bounce_b.md` / `.json`, script
`framework_b/test_fear_bounce_b.py`, data
`framework_b/data/funding/{BTC,ETH,SOL,XRP,ADA,AVAX,DOGE,DOT,LINK,LTC}USDT_funding.csv`
+ `fear_greed.csv`, fetcher `framework_b/fetch_funding.py`.

### B hunt 20 — round 17: funding-flip portfolio, expanded 10-asset 4h panel ❌ NULL (Gate B 4/8, 744t)

The remaining qualifier from round 16, tested as its own
pre-registered hunt (one bite per hunt): at each daily 00:00 UTC
rebalance, hold ALL assets whose funding flipped negative →
positive at the most recent settlement ≤ 00:00 UTC — the exact
discovery definition (fwd 5d +2.72%, t 3.38, 9/10, 55 dates).
Tradeable as defined: the trade executes at the close of the
00:00 bar (04:00 UTC), after the 00:00 settlement publishes, so
no publication lag was needed. Fixed 5-day hold
(max_hold_bars=30) with the round-9 re-entry ban, inverse-14d-vol,
10% vol target, same folds, same Gate B. Flip fires per fold:
212 / 240 / 414 asset-flips (fold 3 Jan–Oct 2026; November has no
funding data — series ends 2026-10-31 — so no new positions open
in November, fold dates unchanged). **NULL, Gate B 4/8.**
Pooled **−13.30%** (744t — the most of any B hunt — gross
**−0.090%**, Sharpe 0.14, max DD 14.60%) vs random −24.47%
(5-seed median −23.40%) and B&H −33.34%. Folds: +2.18% (185t,
gross +0.009%, Sharpe 1.36) / −2.96% (208t, +0.051%) / −12.56%
(351t, gross −0.226%, Sharpe −1.07). Passes beats-random (every
fold), beats-B&H (pooled, 2/3 folds), trade count, drawdown; check
8 passes only vacuously (total gross negative, top-5 share
reported 0.0%). Fails return-positive, gross, Sharpe. **The
failure is on the signal, not costs or sparsity:** even the best
fold's gross is +0.009%/trade — dead zero — and fold 3, with the
most trades (351), has the worst gross (−0.226%). The discovery's
+2.72% fwd-5d did not survive the overlapping-to-tradeable
translation, and per-asset gross is mixed with no consistency
(BTC +19.00% total, LINK +28.31% vs ADA −59.36%, ETH −30.22%,
DOT −28.98%). A flip is a sign change of a tiny number —
funding oscillates around zero, so flips are noise crossings, not
regime changes. Both round-16 qualifiers are now 0-for-2 forward,
and funding as a signal is 0-for-3 structures across both tracks
(carry, flip, extreme-level fade). Engine: `common_b.py` gained an
optional `funding_flip` parameter (sig["flip_up"]); hunt 1 re-run
reproduces pooled +7.5675% exactly. Diagnostic bug caught and
fixed data-only: the pre-run diagnostic repeated the last flip
state for all November days (no new settlements arrive, so the
last flip stuck), overcounting fold 3 as 441 flips on 222 days;
the test series correctly ends 2026-10-31 (414 flips, 195 days)
and the test itself was unaffected. **No Framework A
cross-validation triggered — B rejection is full stop.**
Source: `framework_b/results/funding_flip_b.md` / `.json`, script
`framework_b/test_funding_flip_b.py`.
- Next B candidates, in order: (1) the portfolio-level test and
  the break-even-cost protocol, running in parallel under the
  user's broadened scope; (2) accepting that no tested edge exists
  on these assets/windows and the conductor has nothing to run yet.

### B hunt 21 — sector + international discovery, 12-asset ETF panel — NO pattern formalised

A lens B had never mined: 9 SPDR sector ETFs (XLB, XLE, XLF, XLI,
XLK, XLP, XLU, XLV, XLY) + EFA (developed international), EEM
(emerging markets), IWM (small cap) — daily bars, Yahoo chart API
raw quote closes + opens (never adjclose), 2024-01-02 → 2026-11-27,
730 bars, pre-fold warm-up discovery window 2024-01-02–2024-08-30
(168 decision days), forward returns truncated at the window end
so fold 1 OOS stays clean. 26 pre-registered setups (round 15's
set re-derived for 12 assets, cross-sectional best/worst now
best/worst-of-12). Formalisation bar stated before computing:
fwd-5d excess > +1.5pp, t > 2, positive in ≥ 8 of 12 assets, ≥ 20
distinct dates. **Qualifiers: NONE — no pattern formalised, no
walk-forward test run, bar not lowered.** Discovery window is a
RISING window (eq-wt B&H +12.92%: every asset positive, XLF
+21.13%, XLU +18.74%, XLK +17.55%); unconditional fwd 5d +0.39%
(n=1956, win 60.79%), fwd 20d +1.40% — the high baseline is what
kills the mean-reversion family: oversold 5d < −5% fwd 5d +1.83%
(win 78.57%, t 3.56, fwd 20d +4.24%, win 90.91%) but excess only
+1.44pp (0.06pp short of the bar) and only 13 distinct dates;
deep below trend fwd 5d +1.92% (excess +1.53pp, t 2.51) but only 6
assets positive and 15 dates; below trend < −2% fails ONLY on
excess (+0.68pp, t 5.27, all 12 positive, 61 dates); steady slide
(4+ down days) fails ONLY on excess (+0.51pp, t 6.78, all 12
positive, 84 dates). So the "price fell a lot" family is positive
in absolute terms on this panel — unlike commodities, where
oversold was −0.19% — but it cannot beat a rising market's own
drift by 1.5pp. Momentum reverses again: strong month fwd 5d
−1.09% (fwd 20d −2.17%, win 16.67%), long-run winner fwd 20d
−10.98% (win 10.0%), sharp rally fwd 20d −0.60% — the same
20d-momentum reversal seen on the 4h crypto panel. Cross-sectional
best/worst-of-12 both ~+0.48% fwd 5d (excess ~+0.09pp): sector
rotation carries no signal beyond the market drift. Gap down fwd
5d +0.51% (t 2.21) but excess +0.12pp — gaps neither fade nor
continue decisively here, unlike stocks (fade, A round 11) and
commodities (continue, B round 15). **No Framework A
cross-validation triggered — there is nothing to cross-validate.**
The sector + international lens yields nothing formalisable for
Framework B. Source: `framework_b/results/discovery_sectors_b.md`
/ `.json`, script `framework_b/discovery_sectors_b.py`, data cached
`framework_b/data/{ticker}_1d_bars_sectors.csv`.

### B hunt 22 — portfolio-level test: three failed hunts as sleeves ❌ NULL (Gate B 7/8, 467t — closest any B test has come)

The Phase 1 endgame in miniature. Every B hunt so far tested ONE signal
alone; this tests whether three individually-failed signals work
TOGETHER as sleeves of one portfolio. Diversification, not selection, is
the hypothesis. **Pre-registered design (written before running):** three
sleeves, each run EXACTLY as originally tested, no retuning. Sleeve A: B
round 7 4h momentum — top 2 of 3 by trailing-30d momentum (ratio > 1.0),
else cash, inverse-14d-vol, daily 00:00 UTC rebalance, 3-asset crypto
panel (BTC/ETH/SOL 4h). Sleeve B: B round 12 vol-expansion bounce — top 3
assets by vol ratio > 1.5, fixed 5-day hold + round-9 re-entry ban,
inverse-14d-vol, 10-asset 4h panel. Sleeve C: B round 16 fear bounce —
lagged-1d F&G < 40, hold ALL 10 assets, fixed 5-day hold + re-entry ban,
inverse-14d-vol, 10-asset 4h panel. Each sleeve gets EQUAL CAPITAL (one
third of the $10k per fold); sleeve-level vol targeting applies INSIDE its
own third (each sleeve targets 10% ann. within its third — no
portfolio-level vol target or drawdown rule). Positions MAY overlap across
sleeves (same asset in two sleeves is fine — reported, not netted away).
Costs 0.30% turnover per sleeve trade. Same 3 OOS folds as every B hunt,
same Gate B 8 checks applied to the COMBINED portfolio; benchmark for
check 3 (beats B&H), pre-registered: equal-weight buy-and-hold of the
10-asset 4h panel, pooled + ≥ 2/3 folds. **Pre-registered verdict rule:**
the portfolio passes only on the full Gate B (all 8 checks). **Engine:**
no change to `common_b.py` — the combination happens at the equity-curve /
trade-list level, outside the engine, so every prior hunt is untouched by
construction. Hunt-1 re-run reproduces pooled +7.5675% exactly.

| Portfolio | Pooled OOS return | Trades | Win % | PF | Avg gross/trade | Sharpe | Max DD | Top-5 % | Random OOS (seed 42 / 5-seed median) | B&H10 OOS | Gate B |
|------|-----------:|-----------:|------:|---:|----------------:|-------:|-------:|--------:|-----------:|--------:|--------|
| Combined (A+B+C, equal thirds) | +10.05% | 467 | 51.6 | 1.50 | 1.061% | 1.10 | −4.15% | 54.67% | −20.79% / −18.60% | −33.34% | NULL (7/8) |
| Sleeve A (round 7, standalone) | +15.02% | 104 | — | — | 1.656% | 1.06 | −8.58% | 124.5% | — | — | INCONCLUSIVE (6/8) |
| Sleeve B (round 12, standalone) | +13.14% | 103 | — | — | 1.673% | 1.37 | −4.11% | 105.22% | — | — | INCONCLUSIVE (6/8) |
| Sleeve C (round 16, standalone) | +1.74% | 260 | — | — | 0.581% | 0.41 | −3.59% | 97.3% | — | — | NULL (6/8) |

Combined walk-forward per fold (each fold restarts at $10k; pooled
return is the product of the three fold returns): **Fold 1 +5.93%** (189t,
gross +1.68%, Sharpe 2.04, DD −2.30%) — sleeves A +3.56 / B +13.85 / C
+0.39, random −1.45%, B&H +55.20%. **Fold 2 +3.50%** (96t, gross +1.43%,
Sharpe 1.42, DD −2.71%) — A +8.82 / B +1.01 / C +0.68, random −4.95%,
B&H −18.04%. **Fold 3 +0.37%** (182t, gross +0.23%, Sharpe 0.12, DD
−4.15%) — A +2.07 / B −1.62 / C +0.66, random −15.44%, B&H −47.59%.
Combined turnover $321.34 across the three folds. **Gate B passes checks
1–7 and fails ONLY check 8 (concentration 54.67% vs the 50% bar), by
4.67pp** — the best Gate B score of any B test (previous best 6/8, four
times). Each sleeve's standalone numbers re-run inside this run reproduce
the published originals exactly (asserted in script).

**Overlap:** only 141 / 2,093 asset-days held by ≥ 2 sleeves (6.74%),
**0 triple-sleeve days** — the sleeves genuinely hold different things at
different times; the "same episode counted twice" prior was wrong. Longest
overlapping episode: BTC, fold 3, Jan 13–25 2026, 13 days. **Top-5
combined trades:** ETH (A) +79.12% (Jul 6–Sep 12 2025, 408 bars), ADA
(C) +55.05%, DOT (B) +50.60%, SOL (A) +46.10%, ETH (A) +40.10%; total
gross 495.59%, top-5 270.96% — the same episodes still dominate, now
spread across all three sleeves.

**Does diversification fix what selection could not? Partially, and not
enough.** It smoothed the ride (combined DD −4.15% vs −8.58% for sleeve A
alone) and pulled concentration down hard (54.67% vs 124.5% / 105.22% /
97.3% for the sleeves) — but it did NOT create a better risk-adjusted
return than the best sleeve: combined Sharpe 1.10 vs sleeve B's 1.37, and
combined return +10.05% sits BELOW A +15.02% and B +13.14% because
averaging in C +1.74% drags it down. The whole is roughly the average of
the parts on Sharpe, better on drawdown — and 4.67pp of concentration away
from a Gate B pass. The verdict rule was pre-registered as all 8 checks,
so this is a NULL, not an admission and not a provisional lead: no
paper, no conductor use. But it is the first B test to fail on a single
check, and the failing check is the one diversification was supposed to
fix — which means the next step is a fourth sleeve with a genuinely
different edge (not another 4h crypto signal), or a concentration-aware
sleeve rule, pre-registered as a new test.

**MEASUREMENT CORRECTION (caught before finalising, documented not
hidden):** the first version of the combination keyed sleeve equity curves
by calendar DATE, collapsing each day's 6 bars to the last bar — the
combined returns became DAILY returns while the metrics still annualised
with bars_per_year 2190, inflating Sharpe by ~sqrt(6) (pooled Sharpe
printed 2.5211, fold Sharpes 4.88 / 3.09 / 0.29) and inflating annualised
returns. Caught by inspection (pooled n_days was 818, not ~4,900), fixed
to bar-index combination, and the script re-run from scratch. Same trades,
same returns, same verdict — only Sharpe and annualised-return figures
changed. The Gate B verdict was 7/8 (only check 8 failing) under both
versions. Source: `framework_b/results/portfolio_sleeves_b.md` / `.json`,
script `framework_b/test_portfolio_sleeves_b.py`.

### B hunt 23 — portfolio-level test #72: two sleeves, fear dropped ❌ NULL (Gate B 7/8, 207t — concentration again, worse)

**Design (pre-registered before running):** B22 verbatim except the fear
sleeve is dropped: sleeve A = B7 4h momentum (top 2 of 3, 3-asset panel),
sleeve B = B12 vol-expansion bounce (top 3 by vol ratio > 1.5, 5-day
hold, 10-asset panel), each run exactly as originally tested, fixed
halves ($5,000 each of $10k per fold), same 3 folds, Gate B on the
combined portfolio, benchmark equal-weight B&H of the 10-asset 4h panel.
Sleeve standalone numbers re-run inside this run and asserted to
reproduce the published originals exactly — they do (A +15.02% / 104t,
B +13.14% / 103t).

**Results OOS:** pooled **+14.30%** (207t, gross +1.6642%, Sharpe 1.1423,
DD −5.77%, win 51.2%, PF 1.75) vs random seed-42 −18.91% (5-seed median
−16.62%) and B&H10 −33.34%. Folds: +8.71% / +4.91% / +0.22%, all
positive. **Gate B 7/8 — fails ONLY check 8, concentration: top-5 =
73.94% of gross P&L** (top-5 gross 254.72% vs total gross 344.49%),
worse than B22's 54.67%. Return (+14.30% vs +10.05%) and Sharpe (1.14
vs 1.10) both improved on B22, and PF improved (1.75 vs 1.50) — the
drag is real — but the dilution hypothesis was right: C's 260 small
trades were diluting the top-5 share, and removing them shrank the
gross denominator while the top trades stayed. Top-5 are the same
names as ever: A ETH +79.12% (Jul–Sep 2025 ride), B DOT +50.6%
(Nov 2024 alt-season), A SOL +46.1%, A ETH +40.1% (Aug–Sep 2026),
B DOGE +38.81%. Overlap is thin (33/1,241 asset-days held by both
sleeves, 2.66%) — the sleeves genuinely trade different episodes, and
it still doesn't fix concentration, because concentration here is
within-sleeve, not overlap. **The portfolio-level fix is not removing
the weak sleeve; it is a concentration-aware sleeve rule, or a fourth
sleeve with a genuinely different edge.** Source:
`framework_b/portfolio_sleeves_2way_b_design.md`,
`framework_b/results/portfolio_sleeves_2way_b.md` / `.json`, script
`framework_b/test_portfolio_sleeves_2way_b.py`.

## Framework W — a genuinely different test protocol (2026-11-29)

Terminology note (2026-11-29): the user confirmed these are **protocols** — "Framework W" is the working name for Protocol W. The dashboard tab should be "Protocols", with an algo × protocol matrix. Nothing here is labelled deductive or inductive: those are categories (how an idea was generated), not frameworks.

**Framework W definition (pre-registered before running).** It differs from Framework A (single 70/30 split, flat 0.30% costs, five-check per-cell gate) in four first-class dimensions: (1) **validation** — expanding-window walk-forward instead of one split: initial history = first 600 bars (~28 months), then **9 successive OOS blocks of ~6 months** (8 × 126 bars + a final 128-bar block), verdict per-block and pooled; (2) **costs** — a realistic per-asset-class cost, not flat 0.30%: for US equities **0.05% round-trip** (commission-free liquid large caps; conservative top of the realistic ~0.02–0.05% range, same reasoning as round 9's FX 0.05%); (3) **gate** — Gate W has **eight** checks (pooled OOS unless stated): return > 0%, beats random (seed 42, matched count, hold=1, 0.05%), beats buy-and-hold, avg gross/trade > 0.05%, ≥ 30 pooled trades, **max drawdown ≤ 15%**, **top-5 trades ≤ 50% of gross P&L**, and **net return > 0 in ≥ 5 of 9 blocks**; (4) **verdict rule** — a Gate W pass with a contradictory initial history (return < 0 and gross ≤ 0 over the first 600 bars) is PROVISIONAL, not a clean admission. Shared `common.py` / `scorecard.py` were NOT edited; the test's own script mirrors them exactly except the cost parameter (verified identical to `common.simulate_trades` at 0.30%).

### W test 1 — overnight gap fade, US stocks daily ❌ NULL (5 cells) / INCONCLUSIVE (SPY, 110t) — 0/6

First test under Framework W: the round-11 gap fade verbatim (gap ≤ −1.0% long at the open, gap ≥ +1.0% short, exit at the close, no EMA/SMA/z/ADX), same six names, same window 2020-01-02 → 2026-11-27, cached corrected raw-close data (sanity anchors AAPL $75.09, SPY $324.87 on 2020-01-02). Pooled OOS window is 2022-05-19 → 2026-11-27 (bars 600–1736). Source: `framework_w/gap_fade_w.py`, `framework_w/gap_fade_w.md`, `framework_w/gap_fade_w.json`.

| Cell | Pooled OOS return | Trades | Win % | PF | Avg gross/trade | Max DD | Top-5 % | +Blocks | Random OOS | B&H OOS | Gate W |
|------|-----------:|-----------:|------:|---:|----------------:|-------:|--------:|--------:|-----------:|--------:|--------|
| AAPL_1d_gapfade | +27.58% | 205 | 52.2 | 1.22 | 0.186% | −17.47% | 78.18% | 6/9 | −4.81% | 161.04% | NULL (5/8) |
| MSFT_1d_gapfade | +27.91% | 240 | 53.8 | 1.21 | 0.165% | −16.67% | 56.10% | 7/9 | +18.12% | 94.69% | NULL (5/8) |
| NVDA_1d_gapfade | −22.32% | 566 | 49.1 | 0.99 | 0.044% | −41.43% | 212.40% | 5/9 | +116.13% | 778.83% | NULL (2/8) |
| SPY_1d_gapfade | +7.09% | 110 | 49.1 | 1.16 | 0.120% | −8.27% | 134.75% | 4/9 | +7.65% | 87.01% | INCONCLUSIVE (4/8) |
| AMZN_1d_gapfade | +41.69% | 361 | 48.2 | 1.17 | 0.165% | −19.95% | 58.71% | 5/9 | +29.54% | 136.79% | NULL (5/8) |
| GOOGL_1d_gapfade | +26.01% | 310 | 54.8 | 1.14 | 0.140% | −23.81% | 68.07% | 6/9 | +7.19% | 149.09% | NULL (5/8) |

**Old-gate re-score (same pooled run at 0.30% costs, old five checks): NULL (5 cells) / INCONCLUSIVE (SPY) — 0/6.** AAPL −23.59% (gross 0.186%), MSFT −29.82% (0.165%), NVDA −81.18% (0.044%), SPY −18.67% (0.120%), AMZN −42.56% (0.165%), GOOGL −41.98% (0.140%). Every cell fails gross > 0.30%, beats-B&H, and positive return; NVDA and SPY also fail beats-random at 0.30%.

### W test 2 — NATGAS 1d mean reversion, the live lead ❌ INCONCLUSIVE (Gate W 6/8, 95t)

Second test under Protocol W: the round-13 provisional admission verbatim (H1 mean reversion, z ±1.5, exit at 0 or 6 bars), same window as round 13 (2020-01-02 → 2026-11-27, NATGAS daily, Yahoo continuous front-month NG=F, cached CSV from round 13 — sanity anchors first close $2.12, last $3.49, mean |daily move| 3.419%), run under Protocol W ONLY so it does not duplicate round 14's second-window validation on a non-overlapping window. Cost pre-registered at **0.05% round-trip for NG futures** (liquid front-month; one tick ~0.03% of notional + fees ~0.01% — 0.05% is the conservative top of the realistic range). Walk-forward adaptation, pre-registered: mean reversion holds up to 6 bars so trades can span block boundaries — z is computed on the full series with trailing-only windows (no look-ahead), the full trade list is generated once, each trade is assigned to the OOS block containing its ENTRY bar and counted exactly once in pooled OOS; initial history = first 600 bars; 9 blocks (8×126 + 131 bars, 2022-05-19 → 2026-11-27). Source: `framework_w/natgas_w.py`, `framework_w/natgas_w.md`, `framework_w/natgas_w.json`.

| Cell | Pooled OOS return | Trades | Win % | PF | Avg gross/trade | Max DD | Top-5 % | +Blocks | Random OOS | B&H OOS | Gate W |
|------|-----------:|-----------:|------:|---:|----------------:|-------:|--------:|--------:|-----------:|--------:|--------|
| NATGAS_1d_meanrev | +113.11% | 95 | 57.9 | 1.38 | 1.332% | −54.59% | 92.87% | 6/9 | −59.71% | −57.98% | INCONCLUSIVE (6/8) |

Per-block OOS (each block from $10k): block 1 −20.44% (12t, gross −1.223%, DD −41.87%), block 2 +18.39% (11t, +2.707%), block 3 +16.67% (8t, +2.378%), block 4 −11.73% (12t, −0.234%), block 5 +3.25% (10t, +0.592%), block 6 −1.16% (10t, +0.210%), block 7 +19.87% (10t, +2.130%), block 8 +52.94% (11t, gross +4.411%), block 9 +17.43% (11t, +1.578%). Initial history (first 600 bars): +35.56% (52t, gross +1.165%, DD −45.33%) — positive, no flip signature. Random multi-seed mean −25.37% (min −59.71%, max +15.99%) — beating seed-42 random (−59.71%) is weak evidence on NG, but the cell also beats the multi-seed mean by ~138pp. **Gate W passes 6/8** (return, beats-random, beats-B&H, gross, trades, block consistency 6/9) and **fails only W6 drawdown (−54.59% vs ≤15%) and W7 concentration (top-5 = 92.87% of gross P&L)**. **Old-gate re-score on the SAME pooled trades at 0.30%: ADMITTED 5/5** (+68.13%, gross +1.332%, beats random −68.36% seed 42 / multi-seed mean −41.28% and B&H −57.98%). **The protocol changed the answer this time:** same trades, same window — the old gate admits, Gate W rejects, and the deciding checks are the two the old gate does not have (drawdown, concentration). Cross-check: the same trade list through the old 70/30 split at 0.30% reproduces round 13's in-sample EXACTLY (+7.50%, 104t, gross +0.967%) and OOS at +86.16% (43t, gross +2.014%) vs round 13's +103.30% (41t, +2.307%) — the entire difference is the warm-up zone (2 extra trades in the first 25 OOS bars that the cold-start run cannot take, grossing −8.00pp combined); the full-series version uses legitimate trailing information. Context, recorded after the run: round 14 has since withdrawn the round-13 provisional admission on a second window (2014–2019: OOS −47.41%, gross −1.259%) — so this test re-judges a lead that is already dead under the old protocol, and its walk-forward blocks agree with that verdict's direction: the edge lives in blocks 8–9 (the same late-window spikes as round 13's OOS), blocks 1 and 4 are negative, and the pooled drawdown (−54.59%) is inherent to NG's 3.419% daily moves, not a protocol artefact. Design question for the next W test, not a reason to move this verdict: Gate W's 15% drawdown limit may be too tight for an asset with 3.4% mean daily moves — the limit was pre-registered and is not moved after seeing numbers.

### W test 3 — GOLD 1d momentum, the secondary lead ❌ INCONCLUSIVE (Gate W 5/8, 67t)

Third test under Protocol W: GOLD 1d H1 momentum verbatim (long-only, enter EMA12 > EMA48, exit on cross-down or held ≥ 12 bars), same window as round 13 (2020-01-02 → 2026-11-27, GOLD daily, Yahoo continuous front-month GC=F, cached CSV from round 13 — sanity anchors first close $1524.50, last $3639.60, mean |daily move| 0.861%), run under Protocol W. Cost pre-registered at **0.05% round-trip for gold futures** (liquid COMEX front-month; one tick $0.10/oz on ~$3,600/oz is ~0.003% of notional, spread 1–2 ticks plus fees ~0.01% — realistic round-trip ~0.01–0.02%, 0.05% is the conservative top). Choice stated before running: Framework A round 15 (informational edge) has NOT landed yet — no round-15 files exist — so this test uses the secondary lead instead. GOLD momentum failed the old gate on ONE check only in round 13 (trade count 26 < 30) while passing the other four (OOS +40.71%, gross +1.748%, beats random +3.04% and B&H +32.38%) — a window-length artefact of the single 70/30 split, which Protocol W's ~4.5-year pooled OOS window is the honest way to test. Do NOT re-test NATGAS under Protocol W. Source: `framework_w/gold_w.py`, `framework_w/gold_w.md`, `framework_w/gold_w.json`.

| Cell | Pooled OOS return | Trades | Win % | PF | Avg gross/trade | Max DD | Top-5 % | +Blocks | Random OOS | B&H OOS | Gate W |
|------|-----------:|-----------:|------:|---:|----------------:|-------:|--------:|--------:|-----------:|--------:|--------|
| GOLD_1d_momentum | +77.82% | 67 | 52.2 | 1.90 | 0.984% | −13.18% | 70.85% | 6/9 | +145.58% | +97.68% | INCONCLUSIVE (5/8) |

Per-block OOS (each block from $10k): block 1 −3.83% (2t, gross −1.881%), block 2 +0.18% (9t, +0.104%), block 3 −0.93% (6t, −0.099%), block 4 +13.81% (10t, +1.421%), block 5 +7.10% (10t, +0.787%), block 6 +13.81% (11t, +1.278%), block 7 +20.95% (9t, +2.302%), block 8 +11.90% (7t, +1.847%), block 9 −0.78% (3t, −0.145%). Initial history (first 600 bars): +0.40% (31t, gross +0.134%, DD −21.33%) — positive, no flip signature; the rule is consistently mediocre, not flipping. Random multi-seed mean +79.52% (min +17.55%, max +145.58%) — every seed positive in the gold bull run. **Gate W passes 5/8** (return, gross, trades, drawdown −13.18%, block consistency 6/9) and **fails beats-random (+77.82% vs seed-42 +145.58%), beats-B&H (+77.82% vs +97.68%), and concentration (top-5 = 70.85% of gross P&L)**. **Old-gate re-score on the SAME pooled trades at 0.30%: INCONCLUSIVE 3/5** (+50.56%, gross +0.984%, beats neither random +108.09% nor B&H +97.68%). **The protocol did NOT change the answer this time** — both gates reject, for the same reason. But Protocol W DID fix the trade-count artefact: pooled 67 trades ≥ 30, so the old gate's single failing check is gone on the longer window. What killed it under both protocols is the gold bull run itself: random long entries make +145.58% (seed 42) / multi-seed mean +79.52%, B&H +97.68% — the momentum rule (+77.82%, just below the multi-seed random mean) is worse than just holding gold and worse than random long exposure. The "edge" in round 13 was the bull market, not the EMA rule: blocks 1–3 are flat-to-negative (−3.83% / +0.18% / −0.93%) and the rule only "works" in blocks 4–8, when gold is already rising — it is a bull-market passenger. Cross-check: the same trade list through the old 70/30 split at 0.30% gives IS +4.09% (67t, gross +0.415%) / OOS +34.37% (31t, gross +1.363%) vs round 13's +6.86% (66t, +0.456%) / +40.71% (26t, +1.748%) — diagnosis verified after running: all 30 differing EMA signal bars sit within the first 51 bars of the OOS segment (the EMA warm-up zone), and re-running with cold-start per-segment EMAs reproduces round 13's 26 OOS trades exactly; the 5 extra trades all enter at bars 1222–1264, inside the warm-up zone. The full-series version uses legitimate trailing information and is the more honest one; the difference does not change any verdict.

### Framework W lesson — the framework changed the numbers, not the verdict

- **The cost change did flip one check:** avg gross/trade (0.044–0.186%) clears the 0.05% bar on 5/6 cells but the 0.30% bar on 0/6 — the gross edge sits *between* the two cost regimes, so the cost assumption decides that check outright. At 0.05% the pooled returns are positive on 5/6 (+7% to +42%) versus negative on all six in round 11 — but that is small net per trade (+0.07% to +0.14%) compounding over 110–566 trades, not a bigger edge: pooled gross is actually *lower* than round 11's OOS gross on most cells.
- **The new gates bind instead:** beats-B&H fails 6/6 — the pooled OOS window (2022-05 → 2026-11) is a bull run, B&H +87% to +779%, a far harder bar than round 11's OOS window; concentration fails 6/6 (top-5 = 56–212% of gross P&L, worst NVDA 212% on only +25.01pp total gross); drawdown fails 5/6 (only SPY passes, −8.27%). MSFT is closest on the new gates (top-5 56.1%, DD −16.67% — both just over their limits).
- **The flip signature persists:** initial-history (first 600 bars) gross is negative on all six cells (−0.065% to −0.389%) while pooled OOS gross is positive — the same instability that killed HMM / 4h / AMZN / GBPUSD. The pooled wins are episode-driven: AMZN block 6 (2024-11-20 → 2025-05-23) alone is +33.78% (52t, gross 0.635%), AAPL block 6 +21.86% (gross 0.662%) — the concentration the W7 check was built to catch.
- **Random baseline caveat:** random is long-only close-to-close, so in this rising pooled window it is a high bar — NVDA random seed 42 is +116.13% (multi-seed mean +160.31%), SPY random +7.65% edges out the algo's +7.09%.
- **Block-construction bug, fixed before any verdict was used:** the first run's block loop produced a 10th block of 2 bars, contradicting the pre-registered 9-block design; fixed to exactly 9 blocks (8×126 + 128) and re-run once — no cost, threshold, gate, or rule value changed.
- **Status:** Framework W's first test admits nothing. The gap fade now fails under two protocols (Framework A 0/6, Framework W 0/6) — the algo, not either framework alone, is the problem: a ~+0.15%/trade gross edge that is regime-unstable, concentrated in a few episodes, and dwarfed by buy-and-hold in a bull market.

Next: W test 4 should test a FRESH algo under Protocol W — ideally the round-15 informational edge (news/funding events), the one structure never tested by either track, once it exists under the old protocol — so the protocol comparison is made on an algo that has not already failed. Do not re-test the gap fade under a fourth protocol without a new structure, and do not re-test NATGAS or GOLD momentum under Protocol W: NATGAS is INCONCLUSIVE under two protocols (95t) on this window (old gate on the walk-forward pooled run admits, Gate W rejects on drawdown + concentration) and withdrawn on a second window under the old protocol — the lead is closed; GOLD momentum is now INCONCLUSIVE under both gates (67t) on the walk-forward pooled run (Gate W 5/8, old gate 3/5) and its round-13 edge was the bull market, not the EMA rule.

### Break-even cost protocol — NATGAS mean reversion + AAPL gap fade (MEASUREMENT ONLY, 2026-11-29)

Question: at what round-trip cost do the two closest historical leads break even? Each lead re-run VERBATIM (same rule, same window, same cached data), trade list generated ONCE per lead at zero cost and re-priced at 0.02% / 0.05% / 0.10% / 0.15% / 0.30% / 0.60% round-trip, under BOTH the old 70/30 split and the Protocol W 9-block walk-forward. Break-even = cost at which OOS net total return is exactly 0%, linear interpolation between the bracketing grid costs (bisection on the same fixed trade list if not bracketed). Cost-robust iff break-even > 2× realistic cost (0.05% → > 0.10%). **Nothing is re-admitted on the basis of this test under any circumstance** — NATGAS stays CLOSED, the gap fade stays failed. (Re-running these two was previously forbidden; the bounds were explicitly lifted by the user, and this is a new protocol asking a new question, not a rescue.)

| Lead | Split | Trades | Avg gross/trade | Break-even | Method | Cost-robust (>0.10%) | OOS return at 0.05% | OOS return at 0.30% | B&H OOS |
|------|-------|-------:|----------------:|-----------:|--------|:---------------------:|--------------------:|--------------------:|--------:|
| NATGAS 1d meanrev | Old 70/30 | 43 | +2.014% | **1.752%** | bisection (above grid) | ✅ | +107.00% | +86.16% | +28.96% |
| NATGAS 1d meanrev | W pooled | 95 | +1.332% | **0.846%** | bisection (above grid) | ✅ | +113.11% | +68.13% | −57.98% |
| AAPL gap fade | Old 70/30 | 89 | +0.318% | **0.298%** | interpolation (0.15%→0.30%) | ✅ | +24.70% | −0.15% | +55.82% |
| AAPL gap fade | W pooled | 207 | +0.194% | **0.180%** | interpolation (0.15%→0.30%) | ✅ | +29.93% | −22.57% | +161.04% |

Cross-checks all pass: simulator verification local @0.30% == shared common.py; NATGAS old 70/30 @0.30% IS +7.50% (104t, +0.967%) / OOS +86.16% (43t, +2.014%) — exact match to natgas_w.py (round 13 reported OOS +103.30% / 41t / +2.307%, warm-up zone only); NATGAS W pooled @0.05% +113.11% (95t, +1.332%) — exact match to W test 2; AAPL old 70/30 @0.30% OOS −0.15% (89t, +0.318%) — exact match to round 11; AAPL W pooled @0.05% +29.93% (207t, +0.194%) vs W test 1 +27.58% (205t, +0.186%) — the known, pre-stated method difference (one trade list on the full series vs per-block cold generation: 2 extra block-boundary trades).

Classification — cost decision or signal decision?
- **NATGAS: SIGNAL decision, not cost.** Break-even 1.752% / 0.846% vs judged costs 0.30% / 0.05% and realistic 0.05% — cost never came close to deciding anything; returns at the judged costs were +86.16% / +113.11%. The old gate admitted on the signal; Gate W failed it on drawdown (−54.59%) and concentration (top-5 92.87%); round 14 withdrew on a second-window sign flip. The edge is huge relative to costs — it died on regime + concentration, not costs.
- **AAPL gap fade: MIXED, split-dependent.** Old 70/30: break-even 0.298% vs judged 0.30% — cost decided the return SIGN by 0.002pp (−0.15% at 0.30%, +14.10% at 0.15%). But cost did NOT decide the VERDICT: even at 0.02% the return is only +28.07% vs B&H +55.82%. W pooled: break-even 0.180% vs judged 0.05% — cost decided neither sign (+29.93% at 0.05%) nor verdict (B&H +161.04% vs best possible +38.24% at 0.02%). Buy-and-hold decided the verdict on both splits.
- **Overall lesson:** both leads are "cost-robust" by the rule, which shows the rule's limit — cost-robustness is necessary, not sufficient. Cost was the binding constraint on NEITHER verdict except AAPL's old-split sign flip. Contrast with the cases where cost really was the verdict: GBPUSD (fails 0.30%, passes 0.05%) and Proposal 3's overnight drift (break-even 0.0482% vs the 0.05% cost). The break-even protocol separates those two cases cleanly. Source: `framework_w/breakeven_cost_w.py`, `framework_w/breakeven_cost_w.md`, `framework_w/breakeven_cost_w.json`.

## Ground zero — audit + rethink (2026-11-29)

Per Mr. Dev Ju: "in the case your overarching stricter criteria keeps
failing switch things up. go back to ground zero. go back to ground
negative 1." Full audit + 5 proposals: `arsenal/ground_zero.md`.
Thirteen assumptions challenged, each with our own evidence — the
sharpest: price-only public OHLC shows white-noise spectra, ~0 lag-1
cross-correlation and ~0 gross edges everywhere; concentration
(top-5 = 105–181% of gross P&L) is the recurring killer; the 0.30%
flat cost *is* the verdict for several cells; beats-B&H rules out any
hedged strategy by construction; 5-for-5 second-window withdrawals
prove single-split passes are regime luck. Proposals: (1) market-neutral
cross-sectional momentum — TESTED, see below; (2) no-signal risk
portfolio (control) — TESTED, see below; (3) overnight drift (edge in *when*, Protocol W
costs) — TESTED, see below; (4) carry / roll-yield (blocked on rate/curve data);
(5) execution edge + vol premium — vol half UNBLOCKED 2026-11-29
(feasibility probe: historical EOD chains verified for SPY/QQQ/IWM, design
ready — see probe section below); maker half still blocked on tick data.

### Ground-zero probe — options data feasibility (proposal 5, vol half) ✅ DATA EXISTS

Research probe only — no trading test run. Question: can a vol-premium
backtest be built from public data on this VM? Answer: YES. Yahoo Finance
gives a current snapshot only (SPY 31 expirations, full bid/ask/IV, no
history — the v7 endpoint has no date parameter). CBOE delayed-quotes API
is Cloudflare 403 from this VM; Nasdaq options API returns rCode 400
"Symbol not exists" for SPY. DoltHub `post-no-preference/options` (public
SQL, no key) works but is thin (SPY 2024-06-21: 128 rows; full-table
aggregates time out). The source that works: GitHub mirror
`anahatsingh-ui/options-dataset-hist` (MIT) — SPY 2008–2025 (24.7M rows),
QQQ 2011–2025, IWM 2008–2025, yearly Parquet + underlying prices.
Downloaded and validated on this VM: SPY 2008 (515,605 rows, 253 days) and
SPY 2024 (2,292,800 rows, 253 days) — bid/ask zero nulls, 2024-06-21 has
8,596 contracts / 35 expirations / 348 strikes, 28 candidate 30-delta calls
in the 30–45 DTE window; underlying closes match Yahoo to the cent on all
three sampled dates (2020-03-12: 248.11; 2024-01-02: 472.65; 2024-06-21:
544.51). Junk quotes exist on illiquid contracts (IV > 1.0 on ~2.3% of 2024
rows; bid ≤ 0 on ~4.7%) — mandatory filters: bid > 0, ask > bid, IV ≤ 1.0.
Pre-registered design for the next round (DESIGN ONLY): systematic short
30-delta SPY strangle, hold to expiry, monthly entry targeting 30–45 DTE,
1 strangle per $10k, sell at bid, expiry payoff = intrinsic, commissions
$0.65/leg, window 2015-01-02 → 2024-12-31, Protocol W primary (history
2015–2016, 9 OOS blocks over 2017–2024), Gate W with check 3 (beats B&H)
NON-BINDING (short-vol benchmark is cash — same precedent as
market-neutral) and the pre-registered significance check (t ≥ 2.0).
Second-window validation (QQQ/IWM or SPY 2008–2014) still required before
paper. Maker spread capture (proposal 5a) remains blocked: no public tick
bid/ask history. Full findings + design:
`research/options_data_feasibility.md`; cached data:
`research/options_data/spy_options_2008.parquet`,
`spy_options_2024.parquet`, `spy_underlying_prices.parquet`.

### Ground-zero test 1 — market-neutral momentum, 10-asset 4h ❌ NULL (binding 3/7, full Gate B 4/8, 573t)

Long top 3 / short bottom 3 by trailing-30d momentum, dollar-neutral,
inverse-14d-vol, 10% vol target, daily 00:00 UTC rebalance, 5-day
max-hold + re-entry ban, 0.30% costs, same 3 folds as B11/12.
Pre-registered Gate B adaptation: check 3 (beats B&H) NON-BINDING for
a market-neutral portfolio (benchmark is cash); binding checks are the
other 7. Pooled **−6.64%** (573t, gross **+0.20%**, Sharpe 0.33, DD
−4.77%) vs random −29.50% (5-seed median −25.62%) and B&H −29.67%.
Passes beats-random (every fold, by ~19–23pp), beats-B&H, trade count,
drawdown. Fails return-positive (negative every fold), gross (+0.20%
vs 0.30%), Sharpe, concentration (top-5 134.97%). Fold 2 clears the
gross bar (+0.62%); folds 1 (+0.10%) and 3 (−0.00%) do not. The hedge
worked as risk control (DD −4.77% vs −10.84% long-only) but not as an
edge: ranking carries *some* information but not enough to pay 0.30%
— the edge sits between cost regimes, same as the gap fade. Turnover
$1,014.27 (both legs, daily). Caveats (pre-registered): short crypto
not tradeable on Alpaca spot (perps venue); no borrow/funding cost
modelled. A pass would have been a ranking result, not a tradeable
admission. Next: proposal 3 (overnight drift), or the honest possibility restated — no directional,
relative, or hedged price-based edge has shown a gross edge above
costs on any lens tried. Source:
`framework_b/results/market_neutral_momentum_b.md` / `.json`, script
`framework_b/test_market_neutral_momentum_b.py`.

### Ground-zero test 2 — no-signal risk control, 7-asset daily ❌ INCONCLUSIVE (Gate B 2/8; binding 7-check FAIL, 21t)

The CONTROL for the whole B track: hold ALL 7 assets every weekly
rebalance, no ranking, no filter, no signal — engine-default weights
(inverse trailing-63d vol), vol target 10% ann capped 1.0x, DD halve
at −10% / cash 20 days at −15%, 0.30% costs, same 3 folds as B hunts
1–6. Pre-registered Gate B exception: check 3 (beats B&H)
NON-BINDING — this portfolio IS a risk-managed buy-and-hold;
binding checks are the other 7. Pooled **+4.69%** (21t, gross
+5.50%/trade, Sharpe **0.27**, DD 13.71%) vs random −4.09% (5-seed
median −5.11%) and B&H +13.46%. Folds: −0.27% (Sharpe 0.05, DD
13.71%), +8.64% (Sharpe 1.38, DD 6.37%), −3.37% (Sharpe −0.24, DD
11.18%). Gate B 2/8 — passes only gross (vacuous: trades are
months-long positions) and drawdown. Fails return-positive (folds 1
and 3 negative), beats-random (fold 1 loses to random −0.12%),
beats-B&H (non-binding), trade count (21 pooled, 7/fold),
Sharpe (0.27 vs 0.5), concentration (top-5 219.5% — also vacuous:
7 positions per fold). Pre-registered verdict rule: signal adds
nothing iff pooled Sharpe ≥ 0.5 AND pooled return within 5pp of the
best signal hunt (+15.02%, B round 7) — **NO**: Sharpe 0.27 and
return 10.32pp short. But the clean comparison is hunt 1 (same
universe, same folds): control +4.69% / Sharpe 0.27 vs hunt 1
+7.57% / Sharpe 0.50 — the signal's edge over zero-signal risk
control is only +2.87pp of return and +0.23 of Sharpe, and the
control beats the min-variance risk portfolio (+0.98% / Sharpe
0.14). Sanity identity: avg gross/trade equals the fold's B&H
return exactly — the 7 positions are held the whole fold, so each
trade's gross is its asset's fold price return. Risk control alone
is a lower-vol way to hold the market, not an edge — and the best
signal hunt's margin over it is thin. Next: proposal 3 (overnight
drift under Protocol W costs). Source:
`framework_b/results/nosignal_control_b.md` / `.json`, script
`framework_b/test_nosignal_control_b.py`. No engine change was
needed (default weights already inverse-63d-vol), so no hunt-1
re-run was required.

### Ground-zero test 3 — overnight drift, US stocks daily, Protocol W ❌ NULL (NVDA, t = 2.57; portfolio line) / INCONCLUSIVE (other 5 cells) — 0/6

Long at every close, exit at the next open, flat intraday — the
opposite of round 11's gap fade, which traded the overnight gap
intraday and never held overnight. Same 6 names, same 2020-01-02 →
2026-11-27 window, cached raw-close CSVs, Protocol W (initial
history 600 bars, 9 OOS blocks, 0.05% costs, Gate W). Random
baseline: same nights, random direction — it keeps the nights and
the moves and randomises only the direction. Prior stated before
running: WEAK — drift ~0.03–0.05%/night is marginal at 0.05%
costs by construction. Pooled OOS @0.05%: AAPL **−62.22%** (1,127t,
gross **−0.030%**, break-even **−0.036%**, 1/9 blocks, DD −66.39%,
Gate W 1/8) — no drift at all, loses even to random direction
(−50.73%); MSFT −14.03% (gross +0.043%, break-even 0.0366%, 2/8);
NVDA **+212.12%** (gross +0.176%, t 2.57, break-even 0.151%, 6/9
blocks, Gate W 6/8 — fails ONLY B&H +778.83% and DD −54.20%);
SPY −19.55% (gross +0.033%, break-even 0.0307%, 3/8); AMZN
+24.64% (gross +0.083%, t 1.72, break-even 0.0695%, 5/8 — fails
B&H, DD −33.85%, top-5 57.64%); GOOGL −38.91% (gross +0.017%,
t 0.40, break-even 0.0063%, 2/8). Portfolio equal-weight: **−1.99%**
(1,127 nights, gross +0.054%/night, break-even **0.0482%** —
0.002pp BELOW the 0.05% cost; zero-cost compounded +72.17%),
Gate W 5/8 (passes random, gross, trades, 5/9 blocks,
concentration 48.99%; fails return, B&H +234.57%, DD −33.17%).
Old-gate re-score @0.30%: all 6 cells −81% to −98%, portfolio
−94.17% — the protocol did NOT change the answer, but the cost
regime decides the SIGN of the portfolio (−1.99% at 0.05% vs
−94% at 0.30%). Decomposition (diagnostic, not gated): the return
does NOT live overnight as a general claim — AAPL intraday
+0.130%/day (t 3.01) vs overnight −0.031% (t −0.97); GOOGL
intraday +0.085% (t 1.82) vs overnight +0.017% (t 0.40); only
NVDA/AMZN are overnight-dominant. Drawdown kills every name
(−28% to −66% vs the 15% limit): an always-long overnight
strategy rides every overnight crash with no risk control.
In-sample break-evens were positive on all six (0.033–0.180%)
and shrank OOS on 5/6 — the drift itself is regime-dependent.
Verdict: the drift is real but marginal and name-specific — an
arithmetic artefact of the cost regime at the portfolio level
(break-even 0.0482% vs 0.05% cost) and a bull-market passenger
on NVDA. Do not chase NVDA overnight without a new structure.
Next: proposals 4–5 remain blocked on data (rate/curve data,
tick/options data); the remaining live directions are the fitted
pairs and options-feasibility probe running in parallel, and
round 16 (fitted-model test). Source:
`framework_w/overnight_drift_w.md` / `.json`, script
`framework_w/overnight_drift_w.py`.

### Ground-zero test 4 — short 30-delta SPY strangle, corrected pre-registration (v2): INCONCLUSIVE Gate W 5/7, t = 0.23

**v1: NOT RUN (see below). v2 (corrected pre-registration): RUN, INCONCLUSIVE (t = 0.23) — see the v2 paragraph at the end of this section.** The probe's design, run as written, cannot execute: monthly
expiries sit 28 days apart (34–35 in a few months), entry is the first
trading day after the prior expiry (~3 days after the Friday), so DTE to
the NEXT monthly expiry is 25 days after a 28-day gap and 31–32 after a
34–35-day gap. Only the ~4 months a year following a 34–35-day gap land in
the 30–45 DTE band — computed exactly, 42 of 120 months, expected entries
8 in history (2015–2016) and 34 OOS (2017–2024), not the pre-registered
24 / 96. The 9 OOS blocks of 11/8 cannot be filled and Gate W W5 (≥30
pooled, ≥8 per block) cannot be satisfied per-block. Data validation
PASSED (underlying closes vs Yahoo < $0.00002 on 13 dates; BS delta
recompute median |diff| 0.0047, p90 0.0446; 17.9M rows 2015–2024) — the
blocker is the design's arithmetic, not the data. A literal run would have
produced a verdict about the design, not about short vol, so the test was
stopped per the validation stop rule instead of being silently
reinterpreted. Corrected pre-registration (v2, run 2026-11-29 — one change:
enter on the first trading day on which the NEXT monthly expiry is ≤ 45
DTE, the standard program, entry ~1 week BEFORE the prior expiry;
everything else identical; holiday third Fridays (2019-04-19, 2022-04-15)
expire the preceding Thursday). Calendar assertion PASSED before any
trading numbers: 24 history entries (2015–2016) and 96 OOS entries
(2017–2024), 12 per expiry-year. 4 of 120 months skipped and recorded
(all genuine data gaps, verified by direct query: 2015-01-16 expiry
absent entirely; 2015-12-18 chain starts 2015-11-23; one-day snapshot
gaps on 2018-11-06 and 2019-09-03) → 22 history trades, 94 OOS trades.
**v2 result — INCONCLUSIVE, Gate W 5/7 binding, t = 0.23.** Pooled OOS
**+27.59%** (94t, avg net **+$29.35**/trade, win 61.7%, PF 1.08) vs random
seed-42 −52.90% (5-seed median +16.46%) and B&H +166.64% (check 3
non-binding). Passes return, beats-random, gross, trade count, blocks
(5/9: +12.76 / +2.52 / −2.87 / −48.57 / +58.41 / −50.60 / +69.08 /
−32.83 / +19.71). Fails drawdown **−124.73%** (2020-03-23) and
concentration (top-5 **240.16%**); significance **t = 0.23, fails t ≥
2.0**. The Mar-2020 trade (entered 2020-02-04, 337C/320P, premium $635)
lost **−$8,486.30 — 84.86% of capital on ONE trade** (S at expiry 228.80
vs put strike 320); the equity curve (intrinsic marking, a lower bound)
went NEGATIVE on 2020-03-23 — the account would have been margin-called
long before expiry, and the test's no-margin accounting is generous to
the strategy. The Feb-2020 trade survived (+$96.70); the Apr-2020 trade,
entered Mar 3 at the bottom, kept its full $1,234 premium. Random
strangles median +16.46%: the variance risk premium is visible in the
data, but the 30-delta rule does not capture it reliably enough to
survive the tail that comes with it (mean +$29.35/trade vs per-trade SD
~$1,240). No second-window validation triggered. Next vol question (NEW
test, not a patch): a tail-managed variant (exit at 200% of premium or 21
DTE), a delta-hedged strangle, or put-write only. Ground-zero proposals
1–4 tested and failed; proposal 5's vol half now tested and failed
too. Full record: `volatility/short_strangle/short_strangle_v2.md` /
`.json`, script `short_strangle_v2.py`; v1 record
`volatility/short_strangle/short_strangle.md` / `.json`,
`validation.json`, `validate_options_data.py`.

### Ground-zero test 4 v3 — short 30-delta SPY strangle with a 200% loss cap: INCONCLUSIVE Gate W 2/7, t = −0.04

NEW pre-registered test (not a patch of v2): same rule, one change — exit
at the first daily close where the buy-back cost (both legs at ask) is ≥
3× the premium collected (down ≥ 2× premium), else hold to expiry.
Cross-check asserted in-script: the selected trade set is IDENTICAL to
v2's (116 trades, 22 history / 94 OOS, same 4 skips) — the cap changes
exits, not selection. **Results — INCONCLUSIVE (t = −0.04).** Pooled OOS **−3.90%** (94t,
avg net −$4.15/trade, win 56.4%, PF 0.99, best +$1,423.70, worst
−$2,972.30) vs random seed-42 −52.90% (5-seed median **+16.46%** — the
signal now LOSES to the random median, where v2 beat it) and B&H +166.64%
(check 3 non-binding). History +11.64% (22t, t 0.55). Blocks: +12.76 /
−20.79 / −25.78 / −24.31 / +58.41 / −44.13 / +69.08 / −24.48 / −4.64 —
3/9 positive. **Gate W 2/7 binding** (passes only beats-random and trade
count); fails return, gross, drawdown, concentration (pooled net
negative, fails by construction), blocks; significance **t = −0.04**.
Drawdown (ASK mark-to-market, stricter than v2's intrinsic lower bound):
**−100.82% on 2020-06-08**; intrinsic-marked −93.97% (v2: −124.73%) —
the cap improved the worst drawdown ~31pp and the account still went
negative. **Capped exits: 11 OOS (2 history).** Capped net −$18,317.30
vs uncapped −$15,168.30 on the same 11 trades — the cap cost $3,149.00
net: it saved $8,161.50 on the 6 losers rescued (uncapped −$18,530.80 →
capped −$10,369.30) and gave back $11,310.50 on the 5 winners killed
(uncapped +$3,362.50 → capped −$7,948.00). Mar-2020 trade: capped
2020-02-27 (buy-back $2,489 vs $1,905 trigger), net **−$1,855.30** vs
uncapped −$8,486.30 — $6,631 saved, verified by independent day-by-day
ask queries. Apr-2020 trade: entered Mar 3 at the bottom, would have
kept its full $1,234 premium — capped out Mar 12 at **−$2,972.30**, and
the buy-back gapped $503 through the trigger ($4,205 vs $3,702), so the
realised capped loss exceeded the designed maximum (−$2,469) — the cap
is a close-based rule, not a guaranteed stop. Feb-2020 trade untouched
(+$96.70). **Why it failed:** the cap fires in ordinary volatility (5
of the 11 in 2018 alone, −$5,115), leaving the account at $5,624
entering COVID vs v2's ~$10,117 — the cap trades one catastrophe for a
steady bleed, and the bleed kills the account before the tail arrives.
Equity (ask-marked, independently recomputed — reproduces −100.82%
exactly): $5,624 on 2020-02-03, $764 on 2020-03-12, $422 on 2020-04-29,
−$96 on 2020-06-08; the later recovery is accounting fiction after a
margin call. Missing marking days: 2 in total, no impact. **Strangle
family now 0-for-2 structures (uncapped, capped).** No second-window
validation triggered. Next vol variants (NEW pre-registered tests): 21-DTE
exit (cut time exposure, not price — the more interesting next variant,
since the problem is firing frequency in normal vol, not the cap level),
delta-hedged strangle, put-write only. Full record:
`volatility/short_strangle/short_strangle_v3_loss_cap.md` / `.json`,
script `short_strangle_v3_loss_cap.py`. Arsenal: zero admitted weapons,
no provisional leads outstanding, and the conductor has nothing to run
yet.

### Ground-zero test 4 v4 — short 30-delta SPY strangle with a 21-DTE exit: INCONCLUSIVE Gate W 2/7, t = −0.61

NEW pre-registered test (not a patch of v2/v3): same rule, one change —
close each strangle at the first trading day on which the expiry is ≤ 21
calendar days away (buy back both legs at ask at that close) instead of
holding to expiry. Cross-check asserted in-script: the selected trade set
is IDENTICAL to v2's (116 trades, 22 history / 94 OOS, same 4 skips) —
the exit changes exits, not selection. **Results — INCONCLUSIVE (t = −0.61), and the
worst of the three structures out of sample.** Pooled OOS **−33.05%**
(94t, avg net −$35.16/trade, win 63.8%, PF 0.83, best +$830.70, worst
−$2,128.30) vs random seed-42 −52.90% (5-seed median **+16.46%** — the
managed rule now loses to the random median by 49.5pp) and B&H +166.64%
(check 3 non-binding). History +21.70% (22t, t 2.50 — the only t ≥ 2.0
anywhere in the strangle family, and it is in-sample) vs OOS t −0.61: a
flip signature — the exit rule looked significant on 2015–2016 and lost
money on 2017–2024. Blocks: +6.78 / −5.60 / −21.79 / −36.85 / +35.05 /
−12.49 / +26.35 / −20.83 / −3.65 — 3/9 positive. **Gate W 2/7 binding**
(passes only beats-random and trade count); fails return, gross,
drawdown **−92.40% on 2020-03-23** (intrinsic −90.43%; v2 −124.73%,
v3 −100.82%), concentration (pooled net negative, fails by
construction), blocks; significance **t = −0.61**. **Early-exit ledger:
all 94 OOS trades exited early** (exit DTE 18–21, holds 23–27 calendar
days, zero missing-quote days) — early net −$3,305.20 vs uncapped
+$2,758.80 on the same trades, so the exit cost **$6,064.00**: it saved
$27,257.00 on the 36 losers cut and gave back $33,321.00 on the 58
winners cut — the final ~3 weeks are when theta decays fastest, so
cutting at 21 DTE leaves most of the money on the table, and there are
more winners than losers. Mar-2020 trade: exited 2020-02-28 at 21 DTE
(buy-back $2,512, verified by independent direct query), net
**−$1,878.30** vs uncapped −$8,486.30 — $6,608 saved, the exit working
as designed. Apr-2020 trade: entered Mar 3 at the bottom, would have
kept its full $1,234 premium — exited Mar 27 mid-crash (buy-back
$3,361, verified), net **−$2,128.30, the worst trade of the test** —
the exit turned v2's best crisis trade into v4's worst. Feb-2020 trade
untouched in kind (+$72.70 vs +$96.70). **Why it failed:** every
tail-management variant makes the pooled return worse (v2 +27.59% →
v3 −3.90% → v4 −33.05%) while the worst trade and drawdown improve
monotonically — the premium that pays for the tail is earned exactly in
the states the exit rules cut. **Strangle family now 0-for-3
structures** (uncapped, capped, 21-DTE exit). No second-window
validation triggered. Remaining untested vol variants: delta-hedged
short strangle and put-write only — listed, not recommended next, per
the user's direction (2026-11-29) to pause broad basic-algo testing and
focus on tailored algos plus new protocols/gate frameworks. Full record:
`volatility/short_strangle/short_strangle_v4_21dte.md` / `.json`,
script `short_strangle_v4_21dte.py`. Arsenal: zero admitted weapons,
no provisional leads outstanding, and the conductor has nothing to run
yet.

## Fitted models — fitted pairs: Johansen cointegration + error-correction (2026-11-29)

Fitted-pairs test, sibling of round 16 (not round 16 itself): Johansen cointegration on log prices (statsmodels `coint_johansen`, det_order=0, k_ar_diff=1), rank by the standard sequential trace test at 95%, β from the first cointegrating vector, re-estimated at the start of each OOS block on all bars strictly before the block; spread z on a trailing 100 bars, enter |z| > 2.0, exit on z crossing 0 or max-hold 20 bars; $10k notional, $5k per leg. Two universes, same model: BTC/ETH 1h Jan 2025–Nov 2026 (16,731 aligned bars, reused round-16 kalman CSVs) and AAPL/MSFT daily 2020-01-02 → 2026-11-27 (1,736 bars, Yahoo raw close only). Protocol W primary (9 blocks, 0.10% crypto / 0.05% equities, Gate W) + old-gate re-score at 0.30% + pre-registered significance check (t ≥ 2.0). **PREMISE CORRECTION:** the brief described round 1 as a fixed 1:1 spread — wrong. Round 1 fitted β by OLS in-sample (≈0.798, frozen OOS) and the spread was still non-stationary (ADF −1.62/−1.76). This test changes the estimator (Johansen + per-block re-estimation + rank test), not a fixed ratio. **Results — NULL (BTC/ETH, t = 2.06) / INCONCLUSIVE (AAPL/MSFT, 0 trades) — 0/2.** Full-sample Johansen rank is 0 for BOTH pairs (BTC/ETH trace 6.82, AAPL/MSFT 11.40 vs cv 15.49). BTC/ETH cointegrated in only 3/9 blocks (Sep 2025–Apr 2026, β ≈ 0.21–0.25 — 4× away from round 1's OLS β ≈ 0.80, so the hedge ratio is estimator-dependent, not a stable property); pooled OOS **+2.99%** (94t, gross **+0.133%**, t **2.06** ✓, DD −6.66%) vs random −12.66% and B&H −47.11% — **Gate W 6/8, fails ONLY concentration (top-5 68.48%) and block consistency (1/9 positive; block 5 +6.92% is the only positive block)**. Old-gate re-score at 0.30%: −14.68%, NULL 3/5. Median hold is 20 bars = the max-hold cap: at least half the trades exit on time, not on reversion. AAPL/MSFT: rank 0 in all 9 blocks, IS, and full sample (block 8 trace 15.37 vs cv 15.49 — within 0.12 and still fails) → **0 trades in the entire test**; pooled 0.00%, Gate W 2/8 (both passes vacuous). The stand-aside rule worked as designed — it refused a non-cointegrated spread instead of forcing a loss. **Does the estimated hedge ratio fix what OLS-frozen-once could not? No:** (1) the relationship does not exist most of the time; (2) β is not stable across estimators; (3) even where cointegration exists, the edge dies on concentration + consistency, the same two killers as every near-miss. **Pairs family now 0-for-2 structures.** Do not re-test BTC–ETH or AAPL–MSFT pairs at a different lag order, z window, or threshold without a new structure. BUG FIX (transparent, before any verdict was used): the first run counted rank as the number of trace stats above their cvs, which can return rank 1 when the r=0 test fails to reject (BTC/ETH block 7: trace 9.43 < 15.49, counted rank 1) — fixed to the standard sequential procedure; no cost/threshold/gate changed, re-run once. The buggy run had BTC/ETH at −2.64% (126t, gross +0.081%, t=1.39, Gate W 4/8); the corrected run is +2.99% (94t, +0.133%, t=2.06, Gate W 6/8). Verdict unchanged (a failure either way). Source: `pairs_relative_value/fitted_pairs/fitted_pairs.md` / `.json`, script `pairs_relative_value/fitted_pairs/fitted_pairs.py`. Arsenal: zero admitted weapons, no provisional leads outstanding, and the conductor has nothing to run yet. Next: round 16 (Kalman trend + fitted OU) running in parallel; options-feasibility probe (proposal 5) is the remaining live direction.

## Pending weapons

*(Round 15 complete: the informational edge — funding-rate extreme fade — REJECTED 0/2. Pre-registered deductive test, distinct from funding carry (rounds 4/5, delta-neutral yield harvest): fade extreme funding levels directionally (short z > +2, long z < -2, trailing-90d z, hold 24h), BTC/ETH 8h, window 2021-01-01 → 2026-10-31 (6,389 bars each), 0.30% costs, 70/30 split. OOS BTC -19.03% (43t, gross -0.165%, PF 0.58) vs random -18.61% (multi-seed mean -10.76%) and B&H -25.88%; ETH -19.05% (34t, gross -0.216%, PF 0.74) vs random -0.26% (multi-seed mean +13.53%) and B&H -30.69%. Gate 2/5 both cells (beats B&H + trade count only). BTC in-sample gross +0.479% flipped to -0.165% OOS — the same sign-flip signature. The crowd is usually right for another 24h; fading extreme-positive funding is shorting into trends. OOS extreme signals: BTC 36 long / 7 short, ETH 35 long / 0 short — the crowd-short side barely exists OOS. NEWS LEG NOT FETCHABLE: GDELT HTTP 429 x3 (shared egress IP flagged, incl. after 60s wait), CryptoPanic HTTP 403 (Cloudflare), NewsAPI needs a key — reported, not forced; Fear & Greed reachable but is sentiment, not news, and was not substituted. Data bug fixed data-only: Binance klines switched open_time to microseconds from 2025-01 (first run died on year 56971); parser now detects units per file. No duplication with B16: B16 formalised "funding flipped positive" (a FOLLOW signal) and its fear-bounce forward test was REJECTED Gate B 6/8; this round fades extreme LEVELS and fails too — funding as a signal is now 0-for-3 structures (carry, flip forward test, extreme fade). Arsenal: zero admitted weapons, no provisional leads outstanding, and the conductor has nothing to run yet. Next: round 16, a ground-zero proposal (no-signal control or overnight drift) per the user's ground-zero instruction — incremental structures are exhausted; B17 is already testing the funding-flip qualifier, so round 16 should not duplicate it. Framework B round 16 complete: inductive discovery on FUNDING RATES + SENTIMENT (the informational edge, the one lens never mined by either track) formalised TWO patterns — fear (F&G < 40): fwd 5d +4.37% (excess +4.80pp), t 9.6, all 10 positive, 31 dates, strongest discovery of any B round; funding flipped positive: fwd 5d +2.72%, t 3.38, 9/10, 55 dates. Funding levels never fired in the window. Forward test of the strongest (lagged-1d F&G < 40, hold all 10, 5-day hold) REJECTED Gate B 6/8 — pooled +1.74% (260t, gross +0.58%, Sharpe 0.41, DD 3.59%), positive every fold, beats random everywhere and B&H pooled, but fails Sharpe and concentration (top-5 97.3%). The per-trade edge is real but the portfolio barely moves — fear days are rare. Funding-flip is a documented lead. No Framework A cross-validation triggered. Arsenal: zero admitted weapons, no provisional leads outstanding, and the conductor has nothing to run yet. Next B candidates: (1) the funding-flip qualifier as a NEW pre-registered hunt, or a fresh discovery on a lens not yet mined (ground-zero proposals live alternative); (2) accepting that no tested edge exists on these assets/windows. *(Ground-zero test 1 complete: market-neutral momentum REJECTED, binding 3/7 (full Gate B 4/8) — pooled −6.64% (573t, gross +0.20%, Sharpe 0.33, DD −4.77%), beats random everywhere and B&H pooled, but gross below the 0.30% bar, Sharpe below 0.5, concentration 134.97%. Hedging worked as risk control, not as an edge. Next: proposal 2 (no-signal risk portfolio control), then proposal 3 (overnight drift under Protocol W costs). Protocol W test 3 complete: GOLD 1d momentum, the secondary lead — REJECTED Gate W 5/8. Pooled +77.82% (67t, gross +0.984%, DD -13.18%), 6/9 blocks positive, but fails beats-random (+77.82% vs seed-42 +145.58%, multi-seed mean +79.52%), beats-B&H (+77.82% vs +97.68%), and concentration (top-5 70.85%). Old-gate re-score on the SAME pooled trades at 0.30% also REJECTED 3/5 (+50.56%) — the protocol did NOT change the answer this time, but it did fix the trade-count artefact (67 pooled trades vs 26 in round 13's single split). The round-13 edge was the gold bull market, not the EMA rule: blocks 1-3 flat-to-negative, blocks 4-8 positive only while gold was already rising. Framework A round 15 (informational edge) has not landed yet — no round-15 files exist — so GOLD was tested instead. Do not re-test NATGAS or GOLD under Protocol W. Arsenal: zero admitted weapons, no provisional leads outstanding. Next W test: a FRESH algo, ideally the round-15 informational edge once it exists. Framework B round 15 complete: fresh inductive discovery on the COMMODITIES daily panel (GOLD, SILVER, OIL, COPPER, NATGAS, pre-fold warm-up 2024-01-02–2024-08-30, 26 pre-registered setups incl. overnight-gap setups using the open) formalised NOTHING — closest was cross-sectional best-of-5 on 20d (fwd 5d +1.19%, excess +0.88pp short of the 1.5pp bar, t 2.50, all 5 positive, 143 dates); rally-on-expanding-vol (+4.72%, t 2.11) fired on only 9 dates. Mean reversion does NOT generalise across commodities (oversold 5d fwd 5d -0.19%, NATGAS itself -1.00%) — the round-13 NATGAS lead was asset- and window-specific. Overnight gaps CONTINUE on commodities (gap down fwd 5d -1.42%), the opposite of A round 11's stock gap fade. No forward test run, bar not lowered, no Framework A cross-validation triggered. Arsenal: zero admitted weapons, no provisional leads outstanding, and the conductor has nothing to run yet. Next B candidates: (1) a fresh inductive discovery on a different data source (fundamentals/news — the informational edge, the one lens never mined by either track); (2) accepting that no tested edge exists on these assets/windows. Round 14 complete: NATGAS mean reversion second-window validation (2014-2019, pre-registered, 0.30%) — REJECTED, and the round-13 provisional admission is WITHDRAWN. OOS -47.41% (37t, gross -1.259%, PF 0.44) vs random +3.84% (multi-seed mean +10.72%) and B&H -18.35%, while in-sample was +88.02% (88t, gross +1.213%) — the gross edge flipped sign across the split (+1.213% → -1.259%), a 2.47pp swing, the largest of any second-window validation. NATGAS is rejected across two windows (round 13 IS +7.50% / OOS +103.30%; round 14 IS +88.02% / OOS -47.41%). The first admission under the standard 0.30% gate is withdrawn — the standard gate has admitted exactly one weapon and it did not survive its second window. Fifth lead killed the same way (HMM, 4h, AMZN, GBPUSD, NATGAS); every single-window admission in the arsenal's history has now been withdrawn on a second window, 5 for 5. Arsenal: back to ZERO admitted weapons, no provisional leads outstanding, and the conductor has nothing to run yet. Next: round 15, the informational edge (news/funding events) as the remaining genuinely new structure, or accepting that no tested edge exists. Round 13 complete: commodities daily 6y — a NEW asset class (gold, silver, WTI, copper, natural gas, Yahoo continuous futures, verbatim H1, 0.30% costs) — 1/10 cells ADMITTED under the standard gate, PROVISIONAL: NATGAS 1d mean reversion OOS +103.30% (41t, gross +2.307% — largest gross edge anywhere, PF 2.07, win 61.0%) vs random -5.94% and B&H +28.96%, in-sample positive too (+7.50%, gross +0.967%). Caveats: multi-seed random mean is +33.15% (one seed +208.46%) — NG's 3.419% mean |daily move| makes even random entries profitable, so beating seed-42 random is weak evidence; top-5 = 85.2% of OOS gross; OOS is ~14x in-sample return. Second-window validation required before any paper use — the fifth lead to face that test (HMM, 4h, AMZN, GBPUSD all died there). Other 9 cells rejected: GOLD momentum closest (+40.71%, 26t, gross +1.748%) but trade-starved, not falsified; COPPER meanrev +12.37% loses to random +64.79% (multi-seed noise). The move is NOT the binding constraint here (mean |daily move| 0.861-3.419%, all above cost) — failures are on the signal. Arsenal: ONE provisional admission (NATGAS), no other leads. Next: round 14, second-window validation of NATGAS mean reversion; if it fails, the informational edge (news/funding events) is the remaining genuinely new structure. Framework B round 14 complete: oversold bounce on the expanded 10-asset 4h panel — the LAST round-12 qualifier, completing the set — REJECTED Gate B 4/8. Pooled −9.21% (470t, the most of any B hunt, gross +0.04%, Sharpe 0.03), folds +2.79% / −2.70% / −9.22% (fold 3 gross −0.37%, 190t); the gross edge is dead zero (win 55.96%, profit factor 1.02), so this is a signal failure, not costs — even at zero cost the pooled return would be roughly flat. Prior was stated WEAK before running (weakest qualifier on discovery, t 2.83, and the variant that already failed once in round 2 daily) and it held. The round-12 qualifiers are now 0-for-3 and the "price fell a lot" family is 0-for-4 as a tradeable portfolio on Framework B; all three qualifiers were falling-window artefacts of the same choppy May–Aug 2024 window. No Framework A cross-validation triggered (B rejection is full stop). Arsenal: zero admitted weapons, no provisional leads outstanding, and the conductor has nothing to run yet. Next B candidates (updated after round 15): (1) a fresh inductive discovery on a different data source (fundamentals/news — the informational edge, the one lens never mined by either track); (2) accepting that no tested edge exists on these assets/windows. Framework B round 13 complete: deep-below-trend bounce on the expanded 10-asset 4h panel — REJECTED Gate B 4/8. Pooled −23.11% (266t, gross −0.90%, Sharpe −1.12), negative in every fold (−7.53% / −6.65% / −10.93%); only XRP positive per-asset (+51.62%), DOT −81.87% (43t, most-traded and worst). Signal failure, not costs (total gross −240.52%, turnover $684.69). The "price fell a lot" family is now 0-for-3 on Framework B. Round-12 qualifiers 2 of 3 tested, both rejected — only oversold remains. Arsenal: zero admitted weapons, no provisional leads outstanding, and the conductor has nothing to run yet. Next B candidates: (1) the last round-12 qualifier (oversold bounce on the 10-asset 4h panel) as a NEW pre-registered hunt, or a fresh inductive discovery on a lens not yet mined; (2) accepting that no tested edge exists on these assets/windows. Round 11 complete: overnight gap fade on US stocks daily — REJECTED 0/6. A genuinely different signal family (no EMA/z — fade a >=1% overnight gap at the open, exit at the close): OOS gross +0.083% to +0.318%/trade, positive on all six cells but below the 0.30% bar on five of six and negative in-sample on all six; AAPL is closest (gross +0.318%) but OOS -0.15% and loses to B&H +55.82%. A data bug was caught first (adjclose vs raw open fabricated a fake gap — SPY +2,091% OOS, thrown away, fixed data-only). Arsenal: zero admitted weapons, no provisional leads outstanding. Round 12 complete: cross-sectional idiosyncratic-move fade on US stocks daily — REJECTED 0/6. A framework-level design, distinct Framework A per-cell test (fade a >=1.0pp same-day deviation from the cross-sectional median return, 1-day hold, no EMA/z/gap): OOS gross -0.248% to +0.244%/trade, centred on zero — dead zero, not even positive like the gap fade; in-sample negative on all six cells too; every cell loses to B&H OOS. Both candidates from the round-11 brief are now exhausted (different signal family round 11, framework-level cross-sectional design round 12). Next: a genuinely new structure (new asset class, new data source such as fundamentals/news, or a new test protocol) or accepting that no tested edge exists on these assets/windows. Framework B round 12 complete: fresh inductive discovery on the EXPANDED 10-asset 4h panel (24 pre-registered setups, pre-fold warm-up 2024-05-01–2024-08-31) formalised THREE patterns under the bar (fwd-5d excess > +1.5pp, t > 2, positive in ≥ 8 of 10 assets, ≥ 20 dates) — the first discovery round ever to formalise anything on 4h. Strongest: vol expansion (trailing-30-bar vol / trailing-378-bar vol > 1.5), fwd 5d +4.19% (excess +4.62pp), t 6.24, all 10 assets positive, 26 dates in 3 clusters (May, Jul, Aug — ex-Aug fwd5 +4.64%, so the Aug 5 crash does NOT drive it). Forward test of vol expansion only (top 3 by vol ratio, fixed 5-day hold) — REJECTED Gate B 6/8: pooled +13.14% (103t, gross +1.67%, Sharpe 1.37, max DD 4.11% — best Sharpe and lowest drawdown of any B hunt), beats random everywhere and beats B&H pooled, but fails return-positive (fold 3 −1.62%, gross −0.49%) and concentration (top-5 105.22% of gross P&L; fold 1 gross +197.96% vs fold 2 −4.72% and fold 3 −20.93%). The top 5 are the SAME Nov–Dec 2024 alt-season rides round 11 found (DOT +50.60%, DOGE +38.81%, ADA +33.21%, XRP +31.05%, LINK +27.66%) — the different signal found the same episode. Costs did not kill it ($259.34 turnover). The other two qualifiers (oversold 5d < −5%, deep below trend) are documented leads, not tested. Framework B round 11 complete: 4h momentum on an EXPANDED 10-asset crypto panel (top 10 by Jan-2024 market cap with a complete Binance.US 4h history — BTC, ETH, SOL, XRP, ADA, AVAX, DOGE, DOT, LINK, LTC; TRX/TON/MATIC excluded by the history rule) — REJECTED Gate B 6/8. Pooled +3.34% (260t, gross +1.39%, Sharpe 0.53), beats random everywhere and beats B&H pooled (2/3 folds), but fails return-positive (fold 3 −6.79%, gross −0.91%) and concentration got WORSE, not better (top-5 = 180.71% of gross P&L vs 124.5% round 7; all five top trades are Nov–Dec 2024 alt-season rides — DOGE +247.77%, XRP +156.33%, ADA +154.41%; the other 255 trades net −290.99%). Expanding the universe did not spread the edge; it added a bigger, more concentrated episode plus two persistent drags (DOT −88.86%, LTC −70.83%). Round 8 complete: US stocks intraday 1h — REJECTED 0/12. Same 6 names as round 4 daily, verbatim H1 rules on 1h bars (Yahoo chart API, 2024-11-29 → 2026-11-27, ~3,455 bars each, 0 dropped). Every OOS cell negative (−9.20% to −25.32%), gross below 0.30% in all 12 (best NVDA mean reversion +0.225%, 84t); in-sample negative in 11/12, GOOGL momentum the only IS positive (+8.86%, gross +0.394%) and it flips to −19.41% OOS. The daily gross edges were small-sample artefacts: AAPL momentum +2.033% (14t) → +0.109% (60t) at 1h, AMZN mean reversion +1.299% (41t) → +0.109% (83t). H1 rules are now 0-for-~60 cells across crypto, stocks daily, stocks 1h, and FX. Round 9 complete: GBPUSD mean reversion on a second, non-overlapping window (2014-2019) at pre-registered realistic FX costs (0.05%) — ADMITTED under the realistic-FX-cost gate, the FIRST admission in the arsenal: OOS +5.00% (39t, gross +0.185%, PF 1.25, win 56.4%) vs random -2.12% (multi-seed mean -3.72%) and B&H -5.07%, in-sample positive too (+6.88%, gross +0.136%) so no flip signature; round-7 window re-read at 0.05% (arithmetic, not a fresh run) also passes (+8.71% implied). NOT a 0.30%-gate pass — at 0.30% the same cell is OOS -4.75%. Caveats: top-5 trades are 155.0% of OOS gross P&L. Round 10 complete: third-window validation (2008-2013, pre-registered, 0.05%) — REJECTED, and the round-9 admission is WITHDRAWN. OOS -5.86% (38t, gross -0.102%, PF 0.73) vs random -7.46% (multi-seed mean -0.87%) and B&H +5.48%, while in-sample was +17.14% (92t, gross +0.233%) — the gross edge flipped sign across the split, the same instability that killed HMM / 4h / AMZN. At 0.30% the third window is OOS -14.42% and even in-sample fails (-6.92%). GBPUSD 1d mean reversion is rejected across three windows; two passes at 0.05% were regime luck. Arsenal: back to ZERO admitted weapons, no provisional leads outstanding, and the conductor has nothing to run yet. Next: round 11, a genuinely different structure, not another verbatim-H1 re-run, or accepting that no tested edge exists on these assets/windows. Round 7 complete: FX majors daily — REJECTED 0/12. Round 6 complete: intraday microstructure — signed trade-flow imbalance (OFI) REJECTED 0/2, gross edge dead zero IS and OOS, equity wiped out by costs; the 1-minute scale is now closed for this arsenal. Arsenal: zero admitted weapons, no provisional leads outstanding, and the conductor has nothing to run yet. Framework B round 10 complete: pre-registered short-side test of the 20d-momentum reversal (round 8's strongest negative signal) — REJECTED Gate B 3/8. Pooled −17.17% (81t, gross −1.13%, Sharpe −1.18), negative in every fold, worse than random in fold 2, beats-B&H 1/3 folds; fold 2's two worst trades are ETH shorts held the full 120-bar cap (−29.54%, −27.40%) shorting into the Jul 2025 ETH run, and it did not even pay in the falling fold 3 (B&H −40.66%, short −1.07%, gross −0.08%) — the round-8 signal was a warm-up-window artefact, regime and measurement both. The 4h momentum family is exhausted on both sides. Framework B round 9 complete: round 7 verbatim plus a hard 20-day (120-bar) max-hold with a re-entry ban — REJECTED Gate B 5/8. Pooled +7.60% (104t, gross +1.11%, Sharpe 0.76), fold 3 flipped negative (−0.10%), beats-B&H 1/3 folds, and concentration got WORSE (top-5 = 137.37% of gross P&L vs 124.5% in round 7): the cap fired verifiably (max hold exactly 120 bars) but the ETH Jul 2025 ride truncated to its first 20 days still made +48.99% — the edge lives in the first 20 days of the big runs, not days 21–68, so capping hold length reshapes which 20 days you own without spreading the edge. Framework B round 8 complete: fresh inductive discovery on the 4h panel itself (pre-fold warm-up 2024-05-01–2024-08-31, 17 pre-registered setups at 00:00 UTC decision points, formalisation bar adapted for 3 assets: fwd-5d excess > +1.5pp, t > 2, positive in ALL 3 assets, ≥ 20 distinct dates) formalised NOTHING — closest was the oversold 5d bounce (fwd 5d +1.77%, excess +1.63pp, all 3 assets positive) missing only on t (1.86 < 2); vol-spike and steady-climb showed large fwd-5d means on 4–7 dates only (one episode each). Strongest negative signal: 20d momentum reverses on the 4h panel (strong month fwd 20d −10.58%, win 5%; very strong month −11.29%, win 0%) — an observation, not a formalised short. The 4h lens, like the daily lens on both regimes, yields nothing formalisable. Framework B round 7 (4h momentum) REJECTED Gate B 6/8 — best B score yet: pooled +15.02% (104t, gross +1.66%, Sharpe 1.06), positive in every fold, beats random everywhere — but fails beats-B&H (only 1/3 folds) and concentration (top-5 = 124.5% of gross P&L; one ETH trade +79.12% over 68 days, the other 99 trades net −42.18%). The B hunts have now covered: momentum, mirror, min-variance, oversold bounce, loser reversal, weekly breakout, daily breakout, momentum on a different asset class, momentum on 4h panels, max-hold momentum, short-side 20d-momentum reversal, momentum on an expanded 10-asset 4h panel, and inductive discovery on daily (both regimes) and 4h — none works across regimes. The selection change has now been tried and did not fix concentration (top-5 180.71%, worse than the 3-asset version). Next candidates: a different signal altogether (not another momentum variant — the 4h momentum family is exhausted on both sides and both universe sizes), or accepting that no tested edge exists on these assets/windows and the conductor has nothing to run yet. Do not re-test AMZN mean reversion or funding carry at a lower threshold without a new structure, pre-registered as a new test.)*

## Failed weapons — the baseline to beat

Every failed weapon below was tested on the same protocol ($10k, 0.30%
costs, 70/30 split). A new weapon must clear the gate above, not merely
beat these numbers. OOS = out-of-sample, 120-day window (2026-08-01 →
2026-11-29, split 2026-10-24) unless noted as 30-day (2026-10-29 → 2026-11-29).

### Trend-following

| Weapon | Cell | OOS return | OOS trades | Avg gross/trade | Random OOS | B&H OOS | Source |
|--------|------|-----------:|-----------:|----------------:|-----------:|--------:|--------|
| H1 momentum (EMA12>EMA48, long-only) | BTC 15m | −37.66% | 127 | −0.069% | −43.47% | −27.11% | `backtest_regime_switching.json` |
| H1 momentum | ETH 15m | −42.27% | 136 | −0.099% | −52.68% | −31.29% | `backtest_regime_switching.json` |
| H1 momentum | BTC 1m (30-day) | −84.56% | 599 | −0.011% | −83.27% | −5.31% | `backtest_h1_timeframes.json` |
| H1 momentum | ETH 1m (30-day) | −83.40% | 593 | −0.002% | −82.81% | −7.52% | `backtest_h1_timeframes.json` |
| H1 momentum | BTC 5m (30-day) | −32.88% | 117 | −0.039% | −29.87% | −5.33% | `backtest_h1_timeframes.json` |
| H2 momentum, trending-up only | BTC 15m | −14.88% | 45 | −0.055% | −43.47% | −27.11% | `backtest_regime_switching.json` |
| H2 momentum, trending-up only | ETH 15m | −13.84% | 48 | −0.005% | −52.68% | −31.29% | `backtest_regime_switching.json` |
| H2 momentum, trending-up only | BTC 15m (30-day, best prior cell) | −1.29% | 16 | +0.22% | −4.51% | −5.46% | `backtest_h2_results.json` |

Verdict: momentum has no gross edge (best +0.22%/trade < 0.30% costs).
Filtering (H2) helps only by trading less. 1m is catastrophic.

### Mean-reversion

| Weapon | Cell | OOS return | OOS trades | Avg gross/trade | Random OOS | B&H OOS | Source |
|--------|------|-----------:|-----------:|----------------:|-----------:|--------:|--------|
| H1 mean reversion (z ±1.5) | BTC 15m | −58.11% | 257 | −0.036% | −43.47% | −27.11% | `backtest_regime_switching.json` |
| H1 mean reversion (z ±1.5) | ETH 15m | −55.70% | 259 | −0.010% | −52.68% | −31.29% | `backtest_regime_switching.json` |
| H1 mean reversion (z ±1.5) | BTC 1m (30-day) | −95.23% | 1032 | +0.006% | −83.27% | −5.31% | `backtest_h1_timeframes.json` |
| 1h mean reversion, long window | BTC 1h | −11.12% | 64 | +0.124% | −33.42% | −27.24% | `backtest_1h_meanrev_long.json` |
| 1h mean reversion, long window | ETH 1h | −20.42% | 64 | −0.040% | −36.01% | −31.55% | `backtest_1h_meanrev_long.json` |
| 1h mean reversion (30-day — the false lead) | BTC 1h | +3.02% | 15 | +0.507% | −6.64% | −4.61% | `backtest_h1_timeframes.json` |
| 1h mean reversion (30-day — the false lead) | ETH 1h | +1.84% | 17 | +0.415% | −8.54% | −6.51% | `backtest_h1_timeframes.json` |
| H2 mean reversion, ranging only | BTC 15m | −21.29% | 71 | −0.035% | −43.47% | −27.11% | `backtest_regime_switching.json` |
| H2 mean reversion, ranging only | ETH 15m | −20.96% | 76 | −0.006% | −52.68% | −31.29% | `backtest_regime_switching.json` |

Verdict: the simple z-rule fails everywhere. The 30-day 1h "lead" (+3.0%/+1.8%
on 15/17 trades) did not hold on the long window (64 trades) — the reason
for the >= 30-trade rule.

### Event-driven / timing / switching

| Weapon | Cell | OOS return | OOS trades | Avg gross/trade | Random OOS | B&H OOS | Source |
|--------|------|-----------:|-----------:|----------------:|-----------:|--------:|--------|
| US-session-only H2 momentum (13:30–20:00 UTC) | BTC 15m | −4.96% | 12 | −0.117% | −43.47% | −27.11% | `backtest_abstract_timing.json` |
| US-session-only H2 momentum | ETH 15m | −6.58% | 18 | −0.067% | −52.68% | −31.29% | `backtest_abstract_timing.json` |
| Regime-switching (regime chooses rule/direction/size) | BTC 15m | −48.32% | 249 | −0.007% | −43.47% | −27.11% | `backtest_regime_switching.json` |
| Regime-switching | ETH 15m | −51.00% | 251 | −0.024% | −52.68% | −31.29% | `backtest_regime_switching.json` |
| Regime-switching | BTC 1h | −23.91% | 63 | −0.165% | −33.42% | −27.23% | `backtest_regime_switching.json` |
| Regime-switching | ETH 1h | −22.35% | 65 | −0.112% | −36.01% | −31.56% | `backtest_regime_switching.json` |

Verdict: timing "wins" on total return only by trading less — per-trade gross
edge is WORSE in-session (−0.117% vs −0.055% unrestricted BTC) and BTC rests
on 12 trades. Do not scan other hours. Switching is worse than filtering in
0/4 cells: it trades far more (249 vs 45 trades BTC 15m) against a ~0% gross
edge, and regime labels are wrong at turning points. Lesson:
the binding constraint is zero gross edge, not which rule runs when.

### Volatility — Hidden Markov model (round 1)

| Weapon | Cell | OOS return | OOS trades | Avg gross/trade | Random OOS | B&H OOS | Source |
|--------|------|-----------:|-----------:|----------------:|-----------:|--------:|--------|
| HMM 3-state, log returns | BTC 15m | −70.68% | 342 | −0.056% | −72.08% | −27.11% | `volatility/hmm/hmm.json` |
| HMM 3-state, log returns | BTC 1h | +3.04% | 97 | +0.339% | −31.10% | −27.23% | `volatility/hmm/hmm.json` |
| HMM 3-state, log returns | ETH 15m | −75.33% | 365 | −0.079% | −77.96% | −31.29% | `volatility/hmm/hmm.json` |
| HMM 3-state, log returns | ETH 1h | −49.10% | 94 | −0.400% | −29.75% | −31.56% | `volatility/hmm/hmm.json` |

Verdict: NULL on 15m (342/365t), INCONCLUSIVE on 1h (97/94t); BTC 1h passes the gate mechanically
but is NOT admitted (see the ⚠️ note above — fitted drift ≈ 0, in-sample sign
flip, margin t ≈ 0.3). The HMM finds real persistent volatility regimes
(0.83–0.85 persistence) but they carry no directional drift.

### Mean-reversion — Ornstein-Uhlenbeck (round 1)

| Weapon | Cell | OOS return | OOS trades | Avg gross/trade | Random OOS | B&H OOS | Source |
|--------|------|-----------:|-----------:|----------------:|-----------:|--------:|--------|
| OU, \|z\| ≥ 2.5, vol-scaled | BTC 15m | −12.43% | 15 | −0.659% | −29.69% | −27.11% | `mean_reversion/ou/ou.json` |
| OU, \|z\| ≥ 2.5, vol-scaled | BTC 1h | −14.76% | 4 | −3.682% | −13.61% | −27.23% | `mean_reversion/ou/ou.json` |
| OU, \|z\| ≥ 2.5, vol-scaled | ETH 15m | −18.20% | 17 | −0.920% | −32.07% | −31.29% | `mean_reversion/ou/ou.json` |
| OU, \|z\| ≥ 2.5, vol-scaled | ETH 1h | −15.01% | 5 | −2.978% | −21.91% | −31.56% | `mean_reversion/ou/ou.json` |

Verdict: INCONCLUSIVE in all 4 cells (4–17t). Fitted OU half-life ≈ 1,895 bars (15m,
~20 days) / 468 bars (1h, ~19 days) — log price is essentially a unit root,
so the "mean" is a frozen in-sample level price never returns to. Every OOS
trade was a long into a falling market; median hold hit the 96-bar cap.
Vs multi-seed random the OU has no edge at all.

### Breakout — volatility breakout with ATR stops (round 1)

| Weapon | Cell | OOS return | OOS trades | Avg gross/trade | Random OOS | B&H OOS | Source |
|--------|------|-----------:|-----------:|----------------:|-----------:|--------:|--------|
| Donchian-20 + ATR stop | BTC 15m | −22.17% | 92 | +0.033% | −36.09% | −27.11% | `breakout/vol_breakout/vol_breakout.json` |
| Donchian-20 + ATR stop | BTC 1h | −4.42% | 12 | −0.059% | −15.18% | −27.23% | `breakout/vol_breakout/vol_breakout.json` |
| Donchian-20 + ATR stop | ETH 15m | −28.49% | 76 | −0.134% | −30.71% | −31.29% | `breakout/vol_breakout/vol_breakout.json` |
| Donchian-20 + ATR stop | ETH 1h | −4.20% | 17 | +0.070% | −22.28% | −31.56% | `breakout/vol_breakout/vol_breakout.json` |

Verdict: INCONCLUSIVE in all 4 cells (12–92t). Beats random and B&H everywhere, but only
by losing less in a falling market; gross edge best +0.070%, 1h cells also
fail ≥30 trades. In-sample was already terrible (BTC 15m −55.46%, 220t) —
compressed-range breaks mostly fail immediately in this window.

### Pairs / relative-value — BTC–ETH cointegration (round 1)

| Weapon | Cell | OOS return | OOS trades | Avg gross/trade | Random OOS | B&H OOS | Source |
|--------|------|-----------:|-----------:|----------------:|-----------:|--------:|--------|
| BTC–ETH spread, \|z\| ≥ 2.0 | 15m | −24.67% | 130 | +0.083% | −25.70% | −27.11% / −31.29% | `pairs_relative_value/btc_eth_cointegration/btc_eth_cointegration.json` |
| BTC–ETH spread, \|z\| ≥ 2.0 | 1h | −1.81% | 28 | +0.238% | −5.71% | −27.23% / −31.56% | `pairs_relative_value/btc_eth_cointegration/btc_eth_cointegration.json` |

Verdict: INCONCLUSIVE in both cells (130/28t). Spread not stationary in-sample (ADF −1.62 /
−1.76 vs −2.86 critical; half-life 759 bars 15m / 223 bars 1h) — same
near-unit-root disease as OU. 1h gross +0.238% is the closest any failed
weapon has come to the 0.30% bar, but still below it, on 28 trades, with
negative OOS return. At a literal two-leg 0.60% cost it would be far worse.
Fails even in-sample (−55.58% 15m) — a model failure, not overfitting.

### Round 2 failures — HMM window 2, spectral, Hurst, slow timeframe, lead-lag/flow

| Weapon | Cell | OOS return | OOS trades | Avg gross/trade | Random OOS | B&H OOS | Source |
|--------|------|-----------:|-----------:|----------------:|-----------:|--------:|--------|
| HMM 3-state, window 2 | BTC 1h | −27.32% | 86 | −0.065% | −22.64% | +5.46% | `volatility/hmm/hmm_window2.json` |
| HMM 3-state, window 2 | ETH 1h | −27.03% | 94 | −0.026% | −8.69% | +19.23% | `volatility/hmm/hmm_window2.json` |
| HMM 3-state, window 2 | BTC 15m | −53.90% | 274 | +0.019% | −60.06% | +5.15% | `volatility/hmm/hmm_window2.json` |
| HMM 3-state, window 2 | ETH 15m | −66.51% | 325 | −0.034% | −67.08% | +18.69% | `volatility/hmm/hmm_window2.json` |
| Spectral dominant-cycle | BTC 15m | −87.79% | 652 | −0.020% | −88.93% | −27.11% | `trend_following/spectral_hurst/spectral_hurst.json` |
| Spectral dominant-cycle | BTC 1h | −22.09% | 110 | +0.083% | −49.93% | −27.23% | `trend_following/spectral_hurst/spectral_hurst.json` |
| Spectral dominant-cycle | ETH 15m | −85.27% | 626 | −0.003% | −88.95% | −31.29% | `trend_following/spectral_hurst/spectral_hurst.json` |
| Spectral dominant-cycle | ETH 1h | −24.73% | 110 | +0.061% | −53.33% | −31.56% | `trend_following/spectral_hurst/spectral_hurst.json` |
| Hurst-regime-gated | BTC 15m | −57.06% | 246 | −0.038% | −75.62% | −27.11% | `trend_following/spectral_hurst/spectral_hurst.json` |
| Hurst-regime-gated | BTC 1h | −2.77% | 46 | +0.257% | −21.55% | −27.23% | `trend_following/spectral_hurst/spectral_hurst.json` |
| Hurst-regime-gated | ETH 15m | −58.82% | 246 | −0.052% | −79.05% | −31.29% | `trend_following/spectral_hurst/spectral_hurst.json` |
| Hurst-regime-gated | ETH 1h | +3.18% | 46 | +0.391% | −20.25% | −31.56% | `trend_following/spectral_hurst/spectral_hurst.json` |
| H2 momentum 4h | BTC/ETH/SOL 4h | −0.34% / −5.31% / +7.90% | 6 / 5 / 6 | +0.292% / −0.683% / +1.651% | −20.13% / −20.94% / −22.07% | −23.30% / −33.58% / −32.53% | `trend_following/slow_tf/slow_tf.json` |
| H1 mean reversion daily | BTC/ETH/SOL 1d | 0% to −28.5% | 0–6 | −2.6% to −7.8% | — | −26.6% to −37.4% | `trend_following/slow_tf/slow_tf.json` |
| Lead-lag ETH→BTC | 15m | −97.24% | 1,149 | −0.011% | −97.30% | −27.11% | `pairs_relative_value/leadlag_flow/leadlag_flow.json` |
| Lead-lag BTC→ETH | 1h | −68.82% | 288 | −0.097% | −66.64% | −31.56% | `pairs_relative_value/leadlag_flow/leadlag_flow.json` |
| Order-flow proxy | BTC 15m | −77.27% | 542 | +0.028% | −84.04% | −27.11% | `pairs_relative_value/leadlag_flow/leadlag_flow.json` |
| Order-flow proxy | ETH 15m | −78.72% | 533 | +0.012% | −85.48% | −31.29% | `pairs_relative_value/leadlag_flow/leadlag_flow.json` |
| Order-flow proxy | BTC 1h | −43.40% | 127 | −0.142% | −37.82% | −27.23% | `pairs_relative_value/leadlag_flow/leadlag_flow.json` |
| Order-flow proxy | ETH 1h | −43.28% | 123 | −0.152% | −52.54% | −31.56% | `pairs_relative_value/leadlag_flow/leadlag_flow.json` |

Verdict: HMM fails on the second window — the window-1 pass was the market direction, not the model. No Fourier cycle exists in these returns. Hurst on price level is meaningless (H≈1 always). Daily is too slow to trade; 4h momentum is starved. Lead-lag is zero because BTC/ETH move together within the bar. The bars-only order-flow proxy is anti-predictive.

### Round 2 lesson

The first real admissions came from the simplest rule, on the slowest frame tested (4h mean reversion) — not from the fanciest math. But they carry the same in-sample/out-of-sample flip that killed the HMM, so they stay provisional until a second, rising-regime window confirms them. The creative ideas (lead-lag, flow) failed the same way everything else has: zero gross edge is still the binding constraint at 15m/1h.

### Round 3 failures — 4h window 2, corrected Hurst, vol-of-vol, stocks

| Weapon | Cell | OOS return | OOS trades | Avg gross/trade | Random OOS | B&H OOS | Source |
|--------|------|-----------:|-----------:|----------------:|-----------:|--------:|--------|
| 4h H1 meanrev, rising window | BTC 4h | −16.24% | 33 | −0.216% | +22.96% | +34.91% | `mean_reversion/slow_tf_window2/meanrev_4h_window2.json` |
| 4h H1 meanrev, rising window | ETH 4h | −14.74% | 30 | −0.176% | +29.73% | +53.36% | `mean_reversion/slow_tf_window2/meanrev_4h_window2.json` |
| 4h H1 meanrev, rising window | SOL 4h | −19.10% | 32 | −0.314% | +13.47% | +54.47% | `mean_reversion/slow_tf_window2/meanrev_4h_window2.json` |
| Hurst R/S on returns | BTC 1h w1 | −4.72% | 36 | +0.179% | −27.98% | −27.23% | `trend_following/hurst_corrected/hurst_corrected_rs.json` |
| Hurst R/S on returns | ETH 1h w1 | −19.84% | 31 | −0.392% | −39.86% | −31.56% | `trend_following/hurst_corrected/hurst_corrected_rs.json` |
| Hurst R/S on returns | BTC 15m w1 | −33.64% | 116 | −0.048% | −32.16% | −27.11% | `trend_following/hurst_corrected/hurst_corrected_rs.json` |
| Hurst DFA on returns | BTC 1h w1 | −0.85% | 15 | +0.253% | −6.78% | −27.23% | `trend_following/hurst_corrected/hurst_corrected_dfa.json` |
| Hurst DFA on returns | ETH 1h w2 | −1.81% | 23 | +0.228% | −2.25% | +19.23% | `trend_following/hurst_corrected/hurst_corrected_dfa.json` |
| VoV-gated meanrev (stable) | BTC 15m | −27.19% | 130 | +0.058% | −44.99% | −27.11% | `volatility/volofvol/volofvol.json` |
| VoV-gated meanrev (stable) | BTC 1h | −14.01% | 29 | −0.214% | −16.24% | −27.23% | `volatility/volofvol/volofvol.json` |
| VoV-gated meanrev (stable) | ETH 15m | −26.32% | 145 | +0.092% | −48.12% | −31.29% | `volatility/volofvol/volofvol.json` |
| VoV-gated meanrev (stable) | ETH 1h | −18.47% | 32 | −0.323% | −18.79% | −31.56% | `volatility/volofvol/volofvol.json` |
| Stocks daily meanrev | AAPL 1d | +15.35% | 19 | +1.130% | +19.55% | +38.40% | `trend_following/stocks/stocks.json` |
| Stocks daily momentum | AAPL 1d | +24.62% | 14 | +2.033% | +61.34% | +38.40% | `trend_following/stocks/stocks.json` |
| Stocks daily meanrev | MSFT 1d | −11.78% | 14 | −0.421% | +33.59% | +8.18% | `trend_following/stocks/stocks.json` |
| Stocks daily momentum | MSFT 1d | −11.02% | 11 | −0.605% | +31.56% | +8.18% | `trend_following/stocks/stocks.json` |
| Stocks daily meanrev | NVDA 1d | −15.77% | 16 | −0.589% | −16.88% | −17.64% | `trend_following/stocks/stocks.json` |
| Stocks daily momentum | NVDA 1d | −14.63% | 14 | −0.639% | −63.08% | −17.64% | `trend_following/stocks/stocks.json` |
| Stocks daily meanrev | SPY 1d | −0.21% | 19 | +0.312% | +9.58% | +6.32% | `trend_following/stocks/stocks.json` |
| Stocks daily momentum | SPY 1d | −4.15% | 14 | +0.015% | −4.91% | +6.32% | `trend_following/stocks/stocks.json` |

Verdict: 4h mean reversion is INCONCLUSIVE (33/30/32t) on a rising window (gross edge flips sign on all three assets). Corrected Hurst: 15/16 INCONCLUSIVE, 1/16 NULL (BTC 15m w1 DFA, 154t) — the two estimators disagree about the regime (R/S H ≈ 0.58, DFA H ≈ 0.47), so the "regime" is estimator noise. VoV gate is noise (stable leg better on 15m, worse on 1h). Stocks fail on trade count (11–19 OOS trades) — AAPL's gross edges are the largest in the arsenal but unjudgeable at this gate; the asset class is open, not falsified.

### Round 4 failures — stocks 6y, funding carry, rotation, vol term structure

| Weapon | Cell | OOS return | OOS trades | Avg gross/trade | Random OOS | B&H OOS | Source |
|--------|------|-----------:|-----------:|----------------:|-----------:|--------:|--------|
| Stocks 6y meanrev | AAPL 1d | −19.39% | 41 | −0.155% | +11.89% | +57.24% | `trend_following/stocks_long/stocks_long.json` |
| Stocks 6y momentum | AAPL 1d | +7.80% | 29 | +0.664% | +29.34% | +57.24% | `trend_following/stocks_long/stocks_long.json` |
| Stocks 6y meanrev | MSFT 1d | −22.06% | 40 | −0.218% | +22.09% | +15.97% | `trend_following/stocks_long/stocks_long.json` |
| Stocks 6y momentum | MSFT 1d | −2.41% | 24 | +0.299% | +64.32% | +15.97% | `trend_following/stocks_long/stocks_long.json` |
| Stocks 6y meanrev | NVDA 1d | −16.88% | 40 | +0.032% | −9.02% | +8.29% | `trend_following/stocks_long/stocks_long.json` |
| Stocks 6y momentum | NVDA 1d | −44.61% | 31 | −1.346% | +14.87% | +8.29% | `trend_following/stocks_long/stocks_long.json` |
| Stocks 6y meanrev | SPY 1d | −7.99% | 44 | +0.131% | −7.70% | +28.47% | `trend_following/stocks_long/stocks_long.json` |
| Stocks 6y momentum | SPY 1d | +13.27% | 34 | +0.682% | +18.23% | +28.47% | `trend_following/stocks_long/stocks_long.json` |
| Stocks 6y meanrev | AMZN 1d | +38.89% | 41 | +1.299% | +33.52% | +31.85% | `trend_following/stocks_long/stocks_long.json` |
| Stocks 6y momentum | AMZN 1d | −20.48% | 30 | −0.365% | +12.52% | +31.85% | `trend_following/stocks_long/stocks_long.json` |
| Stocks 6y meanrev | GOOGL 1d | −27.48% | 41 | −0.353% | +53.53% | +58.71% | `trend_following/stocks_long/stocks_long.json` |
| Stocks 6y momentum | GOOGL 1d | +37.76% | 27 | +1.651% | +49.57% | +58.71% | `trend_following/stocks_long/stocks_long.json` |
| Funding carry > +50% ann., 72h | BTC perp | 0.00% | 0 | n/a | n/a | +19.82% | `pairs_relative_value/funding_carry/funding_carry.json` |
| Funding carry > +50% ann., 72h | ETH perp | 0.00% | 0 | n/a | n/a | +20.31% | `pairs_relative_value/funding_carry/funding_carry.json` |
| BTC-dominance rotation | daily | −27.78% | 36 | −0.864% | −32.01% | −27.23% | `pairs_relative_value/rotation/rotation.json` |
| BTC-dominance rotation | 4h | −27.94% | 216 | −0.145% | −47.97% | −27.23% | `pairs_relative_value/rotation/rotation.json` |
| Vol term-structure fade | BTC 15m | −4.90% | 49 | +0.202% | −17.74% | −27.11% | `volatility/vol_term_structure/vol_term_structure.json` |
| Vol term-structure fade | BTC 1h | +0.60% | 10 | +0.368% | +2.78% | −27.23% | `volatility/vol_term_structure/vol_term_structure.json` |
| Vol term-structure fade | ETH 15m | −22.46% | 45 | −0.255% | −19.90% | −31.29% | `volatility/vol_term_structure/vol_term_structure.json` |
| Vol term-structure fade | ETH 1h | −3.56% | 10 | −0.054% | +1.89% | −31.56% | `volatility/vol_term_structure/vol_term_structure.json` |

Verdict: AMZN 1d mean reversion is the only mechanical gate pass in round 4 and is recorded as provisional (see ⚠️ note above), not as an admission — in-sample −56.59% on 96 trades, 1 of 12 cells. Everything else fails the gate outright. Funding carry is untestable at the pre-registered +50% threshold (0 triggers in 1,095 settlements per asset); it is not falsified on edge, but the threshold as specified is a non-event in this window — do not lower it post-hoc, re-test it as a new pre-registered test in a bull-market window or at a lower threshold. Rotation is effectively buy-and-hold with one switch. Vol term structure has no predictive tail in either direction (complacency diagnostic gross ≈ 0 everywhere).

### Round 5 failures — AMZN window 2, funding carry v2

| Weapon | Cell | OOS return | OOS trades | Avg gross/trade | Random OOS | B&H OOS | Source |
|--------|------|-----------:|-----------:|----------------:|-----------:|--------:|--------|
| AMZN 1d meanrev, window 2 (2014–2019) | AMZN 1d | −1.45% | 33 | +0.346% | −5.32% | +16.78% | `trend_following/stocks_long_window2/amzn_window2.json` |
| Funding carry v2, +30% ann., 72h | BTC perp | +0.24% | 11 | +0.322% | −2.06% | +52.07% | `pairs_relative_value/funding_carry_v2/funding_carry_v2.json` |
| Funding carry v2, +30% ann., 72h | ETH perp | +0.12% | 12 | +0.310% | −2.13% | +39.33% | `pairs_relative_value/funding_carry_v2/funding_carry_v2.json` |

Verdict: AMZN is INCONCLUSIVE (33t) on a second window — provisional withdrawn, third lead killed by the second-window rule. Funding carry v2 passes 3/5 gate checks on both cells (beats random, gross just above costs, positive return) but fails beats-B&H and ≥30 trades, and at the honest 0.60% two-leg cost both cells lose −3.0%/−3.4% OOS. The edge, if any, is ~0.02pp above protocol costs on 23 pooled trades from a single March 2024 episode — noise, not a working weapon.

### Round 6 failures — signed trade-flow imbalance (OFI, 30-day window)

| Weapon | Cell | OOS return | OOS trades | Avg gross/trade | Random OOS | B&H OOS | Source |
|--------|------|-----------:|-----------:|----------------:|-----------:|--------:|--------|
| Signed OFI (OFI5 ≥ 0.30, 5-min hold) | BTC 1m | −92.89% | 859 | −0.007% | −91.84% | −5.31% | `microstructure/order_flow_imbalance/order_flow_imbalance.json` |
| Signed OFI (OFI5 ≥ 0.30, 5-min hold) | ETH 1m | −97.24% | 1,199 | +0.001% | −97.02% | −7.52% | `microstructure/order_flow_imbalance/order_flow_imbalance.json` |

Verdict: NULL in both cells (859/1,199t), 1 of 5 gate checks each (trade count
only). Gross edge is dead zero in-sample (+0.002% / +0.006%) and
out-of-sample (−0.007% / +0.001%); forward 5-min returns after signals
are within ±0.008% of zero in every segment. The mean |5-min move|
(0.10–0.15%) is less than half the 0.30% cost, and the signal fires on
46–51% of bars — equity wiped out in-sample (−100.0% both assets) and
out-of-sample, indistinguishable from random with the same trade count.
Historical order-book depth is not available from any public endpoint
(live snapshots only); tick trades are available and were fetched in
full (BTC 942,509 / ETH 636,232 trades). 30-day window is reference-only
per common.py — a pass here would have been provisional only.

### Round 1 lesson

Four Renaissance-grade candidates, zero admissions. The common thread:
**near-unit-root prices.** OU half-life ~20 days, pairs spread half-life
759 bars, HMM states with no drift — on this 120-day window, BTC/ETH prices
do not revert, do not trend with a tradeable drift, and do not break out
reliably at 15m/1h. Every "win" in this round was losing less than a
baseline, not making money. Next candidates should attack a different
assumption: spectral/Fourier or Hurst (a different lens on the same series),
slower timeframes (4h/daily, where moves can clear costs), a different asset
class, or a second-window validation of the one untrusted HMM cell.

---

## Design package — new protocols, new gates, one tailored algo (2026-11-29, DESIGN ONLY)

**Status: design, not run.** Broad basic-algo testing is paused on the
user's direction (2026-11-29) after 69 tests with zero admitted weapons;
the focus is tailored algos. This package is the pause-and-focus step:
two new test protocols, two new gates, and one super-complex tailored
algo (ARGUS), all fully specified with frozen thresholds and equations
before any test runs. No test has been run under these specs, no
parameter has been fit or tuned on data.

**Why:** the user's permutations point — the gate × protocol
combination space is too large to test every algo on every combination,
so intuition picks which permutation to test. These specs are the
bounded answer: a SMALL, FIXED variation set, chosen because each
dimension in it has already decided a past verdict (cost regime,
drawdown limit, concentration bar, random-seed noise, block
granularity). And the gates answer what actually killed the
near-misses: concentration (top-5 105–240% in every near-miss) and
tails (Mar-2020 strangle −84.86% of capital on one trade; strangle
family 0-for-3 across uncapped, loss-cap, and 21-DTE-exit structures),
not gross edge.

**Files:**

- `design/new_protocols_gates.md` — Protocol R (robustness: base
  Protocol W run + a fixed 6-variation set + a fragility readout F;
  robust pass = base pass AND F = 0, fragile pass is not an admission),
  Protocol L (long-horizon: three non-overlapping windows
  2008–2013 / 2014–2019 / 2020–2026, each its own walk-forward,
  pooled + per-window + no-sign-flip verdict), Gate R (10 checks:
  Gate W's 8 + binding t ≥ 2.0 + fragility F = 0), Gate C
  (10 checks: Gate W's 8 + Herfindahl HHI ≤ 0.08 on winning-trade
  gross shares + max episode share ≤ 25%, where an episode is a
  connected component of the trade-overlap graph). Plus the
  re-scoring queue (QUEUED, not run): portfolio sleeves B22 first,
  then strangles v2/v3/v4, market-neutral, B7/B12/B16, NATGAS W2, and
  the no-signal control as the NEGATIVE control (it must FAIL both new
  gates, or the gates are vacuous). Nothing re-admits a closed lead.
- `design/tailored_algo.md` — **ARGUS (Adaptive Regime-Governed
  Unified Sleeves).** Inductive: built from eight observed findings
  (E1–E8 — ranking carries weak information, vol regimes persist,
  tails dominate, level models degenerate to random walk, costs decide
  verdicts, the risk system is half the game, fear has a real but
  sparse edge, the vol premium exists but no rule captures it).
  Structure: 3 sleeves (M — risk-adjusted cross-sectional momentum,
  market-neutral; F — fear bounce, B16 verbatim; V — short 30-delta
  strangle, v2 rule, vol-scaled by 3σ worst-case loss, vol-triggered
  exit with 3-day confirmation) + a 3-state HMM regime governor on
  Yang–Zhang vol / dispersion / trend-strength features (predicts VOL
  regime, never direction — the surviving value of round 1's HMM) +
  Sharpe-based meta-allocator + quarter-Kelly caps (shrunk mean) +
  portfolio vol targeting (12%/10%/6% by regime) + drawdown stand-down
  + hard caps. Test capital $100k (one SPY strangle's 3σ loss ≈
  $9.5k — at $10k the vol sleeve is untestable). Prior: pooled gross
  +0.3–0.6%/trade, Sharpe 0.6–1.0, DD ≤ 15%, subjective P(pass Gate R)
  ≈ 15–25% (deliberately low). Falsification: pooled gross ≤ 0, or
  the no-regime ablation matches the full version, or it fails Gate
  C's concentration checks, or it fails Protocol L, or DD > 15%.
  Primary test: Protocols R + L, Gates R + C; comparison Protocols
  2/W + Gates B/W; ablations A0–A4 included in the design.

**Next step (not done here):** the user reviews the design package;
then ARGUS is built and run once under its pre-registered test plan,
and the re-scoring queue runs in order. The paper bar is unchanged:
pass under at least two protocols AND survive second-window (or
Protocol L) validation. Nothing has cleared it.

### Ground-zero test 4 v5 — delta-hedged short 30-delta SPY strangle: INCONCLUSIVE Gate W 2/7, t = −0.69 (test #71)

**Question:** v2 +27.59% but DD −124.73%; v3 loss cap −3.90%; v4
21-DTE exit −33.05%. Does daily delta-hedging tame the tail without
giving back the premium the way the loss cap and early exit did?
**Design (pre-registered before running):** v2 entry/selection
verbatim (first trading day the NEXT monthly expiry is ≤ 45 DTE,
nearest 30-delta call/put, 1 strangle per $10k, hold to expiry).
THE ONE CHANGE: hedge to zero delta daily with SPY shares at the
close — H_t = 100 × (call_delta_t + put_delta_t), fractional shares,
0.05% on hedge turnover, no P&L stop. Window 2015–2024, history
2015–2016, OOS 2017–2024, Protocol W + Gate W (W3 non-binding) +
t-stat + old-gate re-score at 0.30%. Cross-check PASSED: trade set
identical to v2's (22 hist / 94 OOS, same 4 skips). **Results OOS:
pooled −32.96% (94t, avg −$35.06/trade, win 59.6%, PF 0.79, DD
−77.75% ask-marked / −69.50% intrinsic vs v2's −124.73%, 4/9 blocks
positive). Gate W 2/7** (only W2 beats random −52.90% and W5 trade
count pass); **old-gate re-score 2/5; t = −0.69.** **Hedging DID save
the Mar-2020 trade: −$8,486.30 → −$2,334.95** (hedge +$6,212.75,
hedge to −92.26 shares short into the fall) — **but it destroyed the
Apr-2020 trade: v2's best (+$1,232.70) became v5's worst (−$2,547.23)**
as the short hedge bled −$3,709.63 into the recovery rally. OOS
decomposition: strangle net +$2,758.80 (identical to v2) + hedge P&L
**+$100.94** − hedge costs **$6,155.37** on $12.31M turnover =
−$3,295.63. Delta-hedging is zero-sum before costs; the hedge churns
~$131k turnover per trade to defend a ~$600 premium. **Strangle
family now 0-for-4 structures** (uncapped, loss cap, 21-DTE exit,
delta-hedged); only put-write only remains listed, not scheduled.
Note for the ARGUS builder: the design package's vol sleeve (V) uses
the v2 strangle rule with vol-scaled sizing and a vol-triggered exit —
v3/v4/v5 now show every risk-managed form of it loses money, which
bears on that sleeve's prior. Files:
`volatility/short_strangle/short_strangle_v5_delta_hedged_design.md` /
`.md` / `.json`, script `short_strangle_v5_delta_hedged.py`. Arsenal:
zero admitted weapons, no provisional leads outstanding.

## Ground-zero test 4 v6 — put-write only (test #73): INCONCLUSIVE Gate W 6/7, t = 1.53

Pre-registered in `volatility/short_strangle/put_write_design.md`, run
once, no tuning. SPY short 30-delta puts only, 1 put per $10k, hold to
expiry, 2015–2024, Protocol W primary. Entry set identical to v2's
calendar (24 history / 96 OOS entries; same 4 skips). Cross-check
correction recorded: first-coded check compared v2's TRADED pairs
(94) to this test's CALENDAR pairs (96) and failed on exactly v2's 2
OOS skips; fixed to the correct comparison before any run, no trading
numbers computed before the fix.

Pooled OOS **+172.63%** (94t, avg +$183.65/trade, win 89.4%, PF 1.81)
vs random seed-42 +112.43% (5-seed median +150.24%) and B&H +166.64%.
Blocks 7/9 positive. **Gate W 6/7 — fails ONLY drawdown −80.94%**
(2020-03-23); **t = 1.53, fails significance.** Old-gate re-score
**5/5 PASS** — same split verdict as NATGAS (old gate admits, Gate W
rejects), and the verdict follows the primary gate: INCONCLUSIVE (t = 1.53, 94t). No
second-window validation triggered.

Leg decomposition (verified vs v2 JSON, all 94 trades): put leg
collected $45,531, paid $28,207 (net +$17,262.90); call leg collected
$30,082, paid $44,525 (net −$14,443). **The call leg was the entire
drag on the strangle** — short 30-delta calls in a +166% bull market
bled for eight years. But the put leg carries all of the tail:
Mar-2020 put-write −$8,736.65 vs v2 strangle −$8,486.30 (call expired
worthless, put kept $384 premium against a $9,120 payoff). First vol
test to pass concentration (top-5 25.57%) and to beat B&H (+5.99pp) —
but the random median (+150.24%) shows the bulk of the return is
"short puts in a bull market," a leveraged long, not a vol edge; the
2022 bear block was −54.35%. **Vol family now 0-for-5 structures**
(v2, v3, v4, v5, put-write). Note for ARGUS: the vol sleeve's value
is the directional premium in rising markets, not a harvestable vol
premium — its 3σ sizing and vol-triggered exit must survive a −87%
single-trade tail. Files:
`volatility/short_strangle/put_write_design.md` / `put_write.py` /
`put_write.md` / `put_write.json`.

### Trailing-window OU mean reversion — NULL (ETH, t = −2.96) / INCONCLUSIVE (BTC, t = −1.92), Gate W 1/8 (test #75)

**Design (pre-registered before running):** round-16 fitted OU verbatim except ONE change: OU parameters (OLS AR(1)) estimated on a TRAILING 252-bar window (~10.5 days) instead of the expanding history, re-estimated at the start of each OOS block on the 252 bars strictly before the block; insufficient-history rule (gate closed if < 252 bars exist — never triggered, first block starts at bar 600). Same tradeability gate (half-life < 120 bars), same z ±1.5 entry, same exit (z crosses 0 or 120-bar max hold), same window/data (BTC+ETH 1h, 2025-01-01 → 2026-11-29, cached round-16 CSVs), Protocol W + Gate W + t ≥ 2.0, old-gate 70/30 re-score at 0.30%.

**Results OOS:** BTC pooled −69.80% (108t, win 51.9%, PF 0.54, gross −0.883%, DD −71.61%, 1/9 blocks positive, t −1.92) vs random seed-42 +29.79% (multi-seed mean −31.22%) and B&H −44.06%. ETH pooled −94.97% (103t, win 38.8%, PF 0.42, gross −2.396%, DD −95.34%, 0/9 blocks positive, t −2.96) vs random +8.95% (multi-seed mean −38.75%) and B&H −51.37%. **Gate W 1/8 both cells** (only the ≥30-trades check passes); **old-gate re-score: INCONCLUSIVE (BTC) / NULL (ETH)** (BTC −75.74%, ETH −95.93%). Initial history flattered both (BTC +24.58%, 7t; ETH +45.50%, 11t) — flip signature again. Seed-42 random is the max of the 5 seeds in both cells; the multi-seed mean is the honest baseline and the pooled result loses to it too.

**The half-life question, answered:** the trailing window DID fix the gate — gate open 8/9 blocks both cells (vs 1/9 in round 16), half-lives stayed short (BTC 8.9–243.7 bars, ETH 5.9–111.4 with one non-stationary block, vs round-16 expanding 79.9–3,995.6 / 45.3–8,053.3). But the trades got much WORSE: 108/103 trades vs 11/15, gross −0.883%/−2.396%, returns −69.8%/−95.0% vs −9.0%/−45.9%. Median hold 120 bars both cells — at least half the trades exit on the max-hold cap, never seeing z cross 0 in their favour: the trailing mean chases price, so the "reversion" never arrives. **The failure is the signal, not the estimation window.** ETH's t = −2.96 is significantly negative — the edge is reliably negative. Trailing-window OU is closed; do not re-test OU at a different window/threshold without a new structure. Files: `mean_reversion/ou_trailing/design.md` / `ou_trailing.md` / `.json`, script `ou_trailing.py`. Arsenal: zero admitted weapons, no provisional leads outstanding.

### GARCH vol-regime filter on H1 momentum — INCONCLUSIVE Gate W 1/8 pooled, t = −0.28 (test #74)

**Design (pre-registered before running):** the fitted direction named
after round 16 — do not fit price drift (Kalman q_drift → 1e-12, OU
half-life growing with history), fit VOL. GARCH(1,1) on daily log
returns (`arch` 9.0.0, mean='Constant', dist='Normal'), trailing 252
returns, refit first day of each month (first fit bar 252), 1-day-ahead
vol forecast by iterating the fitted recursion with observed residuals
(verified against `arch`'s own 1-step forecast at each refit). Filter:
take verbatim H1 momentum (EMA12 > EMA48, 12-bar max hold, $10k, long
only) ONLY when the forecast is below its trailing-252d median;
entries only, never an exit. BTC+ETH daily, Binance.US closes,
2024-01-02 → 2026-11-27 (1061 bars), Protocol W primary (600-bar
initial history, 9 OOS blocks of 51 bars), costs **0.30% round-trip
pre-registered** (differs from W's usual 0.10% crypto — stated before
running), Gate W 8 checks, old-gate 70/30 re-score at the same 0.30%
(isolates validation, not cost), t-stat on gross per-trade returns.

**Bug fix (found on the first run, before any verdict was used):** the
first run completed with all 54 fits falling through to the
realized-vol fallback (`'numpy.ndarray' object has no attribute
'iloc'` — the fit input was a numpy array, so `arch` 9.0.0 returns
`conditional_volatility` as an ndarray, not a Series). The fits had
run; only the result access failed. That run was discarded in full —
it measured a realized-vol filter, not the GARCH filter — and the
accessor was fixed (Series input + `np.asarray` reads), no parameter,
threshold, gate, or rule changed. Re-run once. One genuine fallback
remains in the valid run: ETH June 2025, where the recursion check
tripped on a 3.8e-6 relative mismatch (tolerance 1e-6) — realized vol
for that month only, recorded in the fit log. BTC: 27/27 GARCH fits,
α+β 0.700–0.980; ETH: 26/27, α+β up to 0.989.

**Results pooled OOS (461 bars):** filtered **−25.74% (26t, gross
−0.491%, DD −48.94%, 3/9 blocks, t −0.28, Sharpe −0.36)** vs
unfiltered **−38.38% (31t, gross −0.915%, DD −53.98%, 3/9 blocks,
t −0.59, Sharpe −0.61)**. Random (mean of per-cell seed 42) +11.81%
filtered / +21.34% unfiltered; B&H (mean) −56.23%. **Gate W 1/8
pooled** (only beats-B&H passes); per-cell 1/8 both (BTC filtered
−15.96%, 13t, gross −0.876%, t −0.54; ETH filtered −11.63%, 13t,
gross −0.106%, t −0.03). Old-gate re-score 3/5 pooled filtered
(+5.97%, gross +0.921% — fails beats-random +48.13% and trade count
21 < 30). No flip signature (pooled IS mean +8.79% / gross −0.42%).

**The filter's footprint, and why it fails the way it does:** the
filter blocked 20.0% of BTC's and 43.8% of ETH's unfiltered entry days
(high-vol state on 38.6% / 27.5% of OOS days) and cut the trade count
31 → 26. Gross/trade improved −0.915% → −0.491% and return −38.38% →
−25.74% — the filter removed losing trades, exactly as hoped — but
the gross edge stays NEGATIVE: the filtered trades lose money before
costs. A filter that only cuts trades against a ~0/negative gross edge
is the known failure mode, and this is it in pure form: momentum on
daily bars is trade-starved (26 pooled trades, two whole 51-bar blocks
with zero trades) and directionless (t −0.28, indistinguishable from
zero). Vol regimes are real (GARCH α+β 0.70–0.99, forecasts well
defined) and the vol forecast is not the problem — there is no
directional edge for it to gate. **GARCH-filtered momentum is
INCONCLUSIVE (t = −0.28); do not re-test a vol filter on H1 momentum at a different
threshold/window without a new structure.** Files:
`trend_following/garch_filter/design.md` / `garch_filter.py` /
`garch_filter.md` / `garch_filter.json`. Arsenal: zero admitted
weapons, no provisional leads outstanding.

### B hunt 24 — FX majors discovery, 6-pair panel — NO pattern formalised (test #77)

A lens B had never mined: round 7 tested FX majors daily with FIXED
H1 rules and failed 0/12, but no inductive discovery had ever been
run on FX. 6 majors vs USD (EURUSD, GBPUSD, USDJPY, AUDUSD, USDCAD,
USDCHF), daily bars, Yahoo chart API raw quote closes + opens (never
adjclose), 2024-01-02 → 2026-11-27, 754 bars, pre-fold warm-up
discovery window 2024-01-02–2024-08-30 (174 decision days), forward
returns truncated at the window end so fold 1 OOS stays clean. 26
pre-registered setups (round 15's set re-derived for 6 pairs,
cross-sectional best/worst now best/worst-of-6; thresholds IDENTICAL
to rounds 15/19, not re-tuned for FX's smaller daily moves).
Formalisation bar stated before computing: fwd-5d excess > +1.5pp,
t > 2, positive in ≥ 5 of 6 pairs, ≥ 20 distinct dates.
**Qualifiers: NONE — no pattern formalised, no walk-forward test
run, bar not lowered.** Discovery window is a FLAT window (eq-wt
B&H +1.46%: GBPUSD +3.44%, USDJPY +2.67%, USDCAD +1.87%, USDCHF
+0.60%, EURUSD +0.38%, AUDUSD −0.22%); unconditional fwd 5d
+0.0437% (n=1014, win 54.14%), fwd 20d +0.1236%. Closest misses:
oversold 5d < −5% fwd 5d +1.122% (win 100%, t 6.27) but n=3, 3
dates, 1 pair — the identical 3 USDJPY decision days as deep below
trend (also +1.122%), 2024-08-04/05/06, the yen carry-trade unwind
(fwd 5d +1.00% / +0.82% / +1.55%): one episode on one pair, not a
pattern; steady climb (4+ up days in 5) fails ONLY on excess
(+0.1741%, excess +0.13pp, t 3.15, 5 of 6 positive, 128 dates) —
momentum persists a little but the magnitude is ~0.13pp over 5
days, far below any cost; breakout 20d-high fails on excess and
per-asset (+0.1634%, t 2.20, 4 of 6 positive, fwd 20d −0.51% — the
5d bounce reverses by 20d); narrow range fails ONLY on excess
(+0.0693%, t 2.21, 5 of 6 positive, 150 dates). 10 of 26 setups
NEVER fired once in 174 days (sharp rally 5d > +5%, strong month
20d > +10%, very strong month, well above trend, rally on
expanding vol, long-run winner/loser, intraday ±3%, intraday
reversal) — as predicted in the design, the stock/crypto threshold
scale does not transfer to FX, where mean |daily move| is only
0.237–0.419%. Cross-sectional ranking carries NO signal on FX:
best-of-6 fwd 5d −0.0034% (t −0.04), worst-of-6 −0.0596% — contrast
with crypto, where ranking carried weak real information. MA-distance
trend signals REVERSE: above trend fwd 5d −0.526% (fwd 20d −0.82%),
below trend fwd 5d −0.5953% (fwd 20d −1.4225%). Gaps neither fade
nor continue decisively (gap up fwd 5d −0.3759%, n=13; gap down
−0.2214%, n=23). **No Framework A cross-validation triggered —
there is nothing to cross-validate. The FX lens is exhausted for
B's inductive track as well as for fixed rules.** Data note: Yahoo
FX daily bars are date-shifted — Friday sessions are mostly labelled
Sunday (weekday counts Mon 151 / Tue 152 / Wed 151 / Thu 149 / Fri
62 / Sun 89, Sat 0; the independent round-7 cache shows the same
property, so it is the Yahoo FX series, not a fetch glitch) — so
2024-08-30 has no bar label and the truncation used the last bar on
or before it (2024-08-29); bars are sequential trading sessions, so
all bar-index maths is unaffected. Source:
`framework_b/discovery_fx_b_design.md` (pre-registration),
`framework_b/results/discovery_fx_b.md` / `.json`, script
`framework_b/discovery_fx_b.py`, data cached
`framework_b/data/{pair}_1d_bars_fx.csv`. Test #77 of batch 70–79;
zero admitted weapons, no provisional leads outstanding.

### B hunt 25 — portfolio-level test #76: two sleeves + 30% take-profit per position ❌ NULL (Gate B 6/8, 207t — the cap costs return and barely dents concentration)

**Design (pre-registered before running):** test #72 restated exactly
(two sleeves B7 momentum + B12 vol-expansion, fixed halves, same 3
folds, Gate B on the combined portfolio) with ONE change: every sleeve
position exits (take-profit) once its unrealised price gain from entry
reaches +30%, checked at each daily 00:00 UTC rebalance on the close,
with the existing forced_out re-entry ban applying after the exit
(same machinery as the round-9 max-hold ban; sleeve A has no ban in
its original rule — the ban on a cap exit is part of the cap's
definition). +30% fixed in advance from the diagnosed failure (top
trades ran +40–79%). Random baselines run under the same cap. Engine:
one optional `take_profit_pct` kwarg on `common_b.run_portfolio_fold`
(default None = cap never fires); verified behaviour-preserving by
hunt-1 re-run (+7.5675% exact), #72 script re-run (+14.3025% exact,
files byte-identical), and this script's own uncapped cross-check,
which reproduced #72 exactly (asserted — a mismatch would have
stopped the run before the capped leg).

**Results OOS:** pooled **+11.32%** (207t, gross +1.3156%, Sharpe
0.9514, DD −5.77%, win 51.2%, PF 1.59) vs random seed-42 −18.89%
(5-seed median −16.70%) and B&H10 −33.34%. Folds: +8.03% / +3.58% /
**−0.51%**. **Gate B 6/8 — fails check 1 (fold 3 went negative) and
check 8 (top-5 66.93%).** The cap fired only 8 times pooled (A 4, B
4) and caught the rides it was aimed at — B ADA +39.50%, B XRP
+36.12%, B LINK +34.30%, A ETH +33.56%, A SOL +32.48% (the +79.12%
ETH ride exits at +32.31% on 2025-07-17) — but concentration fell
only 73.94% → 66.93%, while return fell 2.98pp, gross/trade fell
+1.6642% → +1.3156%, and Sharpe fell 1.14 → 0.95. Trade count is
identical to uncapped (207, same 79/46/82 per fold): the cap changed
exit prices, not the trade list. Sleeve A standalone got WORSE on
concentration with the cap (top-5 141.23% vs 124.5% uncapped) — the
cap shrank A's gross denominator faster than its top trades. **The
take-profit family is closed: the rides were the edge, not the
problem, and an exit rule cannot fix concentration that lives in
selection.** Do not re-test a profit cap at a different level without
a new structure. Files:
`framework_b/portfolio_sleeves_2way_capped_b_design.md` (pre-registration),
`framework_b/test_portfolio_sleeves_2way_capped_b.py`,
`framework_b/results/portfolio_sleeves_2way_capped_b.md` / `.json`.
Test #76 of batch 70–79; zero admitted weapons, no provisional leads
outstanding.

### B hunt 26 — Commodity backwardation / roll yield — BLOCKED, no data (test #79)

**Design (pre-registered in form, no run):** ground-zero proposal 4,
commodity half (FX carry is #78). Long top 2 backwardated / short
bottom 2 contangoed of GC/SI/CL/HG/NG, roll = (front − next)/front on
settlement closes, monthly rebalance on the first trading day,
1-month hold, dollar-neutral, $10k/fold, 0.30% costs, same 3 B folds,
Gate B with check 3 pre-registered NON-BINDING (benchmark cash 0%,
hedged carry portfolio). Unmodelled: short borrow, storage, roll
execution, margin. Prior weak: roll yield is a documented premium but
the universe is 2+2 of 5.

**Data probe — BLOCKED, not run, not rejected.** Eight sources
actually fetched 2026-11-29, all failed: Yahoo chart API — every
expired contract 404 ("symbol may be delisted"); only live contracts
plus one stale Dec-2025 contract per metal survive, and one contract
is not a curve. Nasdaq Data Link CHRIS — 403 without an API key.
Stooq — timeout/proxy error, front-month only anyway. CME (settle
FTP, settlements WS, FTP listing) — 403, IP blocked for suspected
scraping. Barchart — 403. Investing.com — Cloudflare 403.
TurtleTrader archive — downloads fine but ends Dec 1999. Hugging
Face commodity-futures sample — downloads fine but only 4 commodities
(only gold overlaps), 38–60% flat bars with zero volume, rows dated
into 2027, full catalog paid. Keyed/account sources (Quantiacs,
QuantConnect, Databento, EODHD/Polygon/Tiingo, CME DataMine) need a
human signup/key — none exists on this VM. Nothing fabricated,
nothing proxied. The roll-yield family remains untested, not rejected;
what unblocks it is a keyed source or the paper engine with a live
feed. Files: `framework_b/results/commodity_backwardation_b.md` /
`.json`. Test #79 of batch 70–79; zero admitted weapons, no
provisional leads outstanding.

### B hunt 27 — FX carry, ground-zero proposal 4 ❌ INCONCLUSIVE (Gate B binding 4/7, full 5/8, 90t) (test #78)

**Design (pre-registered before running):** ground-zero proposal 4, FX
half — the last untested structural family, BLOCKED on data since ground
zero until this run resolved it: rate differentials ARE obtainable free
(FRED OECD MEI 3-month rates, monthly, no key; all 7 currencies fetched
2026-11-29; only EUR stops early at 2026-01-01, pre-registered
carry-forward — EUR sensitivity check: recomputing all 35 months'
selections with EUR = ECB deposit facility rate changes 0 of 35). Monthly
rebalance on the first trading day, rank 7 currencies by lagged 3m rate
(2-month publication lag), long top-2 foreign / short bottom-2 foreign vs
USD, equal weight 25% per leg, 1-month hold as a monthly roll (all legs
closed and reopened), carry accrues daily at (i_f − i_USD)/360 ACT/360,
0.30% turnover on net weight change (B standard), $10k/fold, same 3 B
folds, Gate B with check 3 pre-registered NON-BINDING (benchmark cash 0%,
hedged carry portfolio). No vol targeting, no DD stand-down
(pre-registered). Pre-run correction, recorded in the design: the first
draft wrongly claimed the monthly roll pays 0.30% on full notional every
month — under the B turnover formula a leg that stays selected costs ~0
extra, so roll vs persistent accounting differ only in trade definition.
Unmodelled: 3m rates proxy 1m funding, CIP assumed, no swap costs beyond
turnover, no borrow/funding costs.

**Results OOS:** pooled **+5.81%** (90t, gross +0.2858%, Sharpe 0.87, DD
−3.26%) vs random seed-42 −2.19% (5-seed median −4.58%) and cash 0%.
Folds: +1.40% / +2.32% / +1.99%, all positive. **Gate B binding 4/7 —
fails check 2 (fold 1: +1.40% vs random +2.57%), check 4 (avg gross
+0.2858% vs 0.30% bar, short by 0.014pp — the bar is the bar), and check
8 (top-5 95.86% of gross; fold 1 top-5 330%).** The decomposition is the
finding: carry component **+4.50pp** pooled (+0.2004%/trade, positive in
every leg-month) vs spot +1.81pp — the carry EXISTS, but at ~0.20%/trade
it is dwarfed by FX spot noise (±3–6% per leg-month), and the top 5
trades (+24.66pp of +25.73pp total gross) are all spot moves (yen-weakness
months, CHF weakness, an AUD rally). Per leg-type: short JPY +16.25pp
(27t), short CHF +7.72pp (27t), long GBP +2.87pp (26t), long AUD −1.11pp
(10t). Costs did NOT decide this one (turnover $54.66 total; rankings
change only 4 times in 34 months) — and check 4 measures gross, so even
realistic FX costs would not change the verdict. **FX carry as a
standalone B-protocol strategy is INCONCLUSIVE (90t). Do not re-test at a different
lag, threshold, or leg count without a new structure.** Files:
`framework_b/results/fx_carry_b_design.md` (pre-registration),
`framework_b/test_fx_carry_b.py`,
`framework_b/results/fx_carry_b.md` / `.json`,
`framework_b/data/fx_carry_rates.csv` (+ `ecb_dfr.csv`). Test #78 of batch
70–79; zero admitted weapons, no provisional leads outstanding.

## Test #70 — ARGUS (Adaptive Regime-Governed Unified Sleeves): INCONCLUSIVE, Gate W 4/8, t = −1.10 (150t)

**Design (pre-registered in `design/tailored_algo.md` §3–§4, run once, no tuning):** the first tailored algo — 3 sleeves from 3 different return sources + HMM regime governor + Sharpe meta-allocator + quarter-Kelly caps + portfolio vol targeting + drawdown stand-down + hard caps. Sleeve M: risk-adjusted cross-sectional momentum (score = (r_30d − r̄_mkt)/σ_30d, long top 3 / short bottom 3, inverse-14d-vol, 5-day max-hold + re-entry ban). Sleeve F: fear bounce verbatim B16 (F&G lagged 1d < 40, hold all 10, 5-day hold). Sleeve V: short 30-delta strangle, v2 entry/selection verbatim, vol-trigger exit, 3σ worst-case sizing. HMM: 3-state, Gaussian diagonal-covariance emissions on [ln σ_YZ, dispersion, trend strength], monthly refits, 5-day hysteresis; predicts VOL regime only, never direction. Meta-allocator monthly, Sharpe-based, 0.10 floor / 0.50 cap; quarter-Kelly (shrunk mean 0.677·μ̂, clamp [0, 0.50]); vol targets 12%/10%/6% LOW/NORMAL/HIGH; stand-down halve at −10%, cash 20 days at −15%; hard caps position ≤ 10%, sleeve ≤ 50%, gross ≤ 150%. **Test capital $100k** (one strangle's 3σ loss ≈ $9.5k makes the vol sleeve untestable at $10k). Window 2024-01-02 → 2026-11-27 (1,061 calendar days), warm-up to 2024-08-30, folds F1 2024-09-03 → 2025-04-30, F2 2025-05-01 → 2025-12-31, F3 2026-01-02 → 2026-11-27. **Primary verdict under existing Protocol W + Gate W** (9-block expanding walk-forward, realistic costs) with Protocol 2 + Gate B as comparison, t-stat ≥ 2.0 reported; Gates R/C as diagnostics only. ARGUS-LONG (Protocol L) NOT run — validation for a passer. Prior: pooled gross +0.3–0.6%/trade, Sharpe 0.6–1.0, DD ≤ 15%, t ≥ 2.0; subjective P(pass Gate R) 15–25%.

**Results — INCONCLUSIVE (Gate W 4/8, Gate B 3/8).** A0 pooled **−1.49%** (folds −2.65% / −0.31% / +1.51%), **150 OOS trades — all 150 are the F sleeve (M 0, V 0)**, avg gross **−0.0039%/trade** (total gross −$583.52, total net −$1,453.93, total cost $870.41), Sharpe −0.21, DD −3.12%, top-5 undefined (total gross ≤ 0), **t = −1.10 (n = 150)**, HHI 0.0269, max episode share **142.76%**. Gate W: fails W1 return, W4 gross vs cost, W7 top-5, W8 blocks (1/9 positive — five blocks exactly 0.00%, portfolio in cash); passes W2 beats random (−1.49% vs seed-42 −11.60%, 5-seed median −6.28%), W3 beats B&H (−1.49% vs eq-wt Panel C −33.34%), W5 trade count, W6 drawdown. Gate B 3/8 (beats-B&H, trade count, drawdown only). Gate R 5/10, fragility F = 0 — robust failure (V1 2× costs −2.34%, V2 0.5× −1.06%, rest unchanged). Gate C 5/10: C9 HHI passes, **C10 episode 142.76% fails**. Random baselines (full re-runs, same sizing stack): all 8 seeds negative (−0.19% to −11.60%); A0 beats 7 of 8 — by losing less, not by winning. **Label INCONCLUSIVE** per the amended relabel rule (t computed, |t| = 1.10 < 2.0 — the sample cannot separate a −0.0039%/trade edge from zero; same logic as #73 put-write).

**Ablations (the pre-registered diagnosis):** A1 no-regime **−1.49%** — matches A0 to 0.003pp, the HMM governor is a null component. A2 equal-weight −0.52% (best variant — the Sharpe allocator is worse than equal weights). A3 no-Kelly **−26.53% (987t, Sharpe −2.11, DD −12.97%)** — the Kelly cap is the only thing standing between the portfolio and the momentum sleeve. A4-M 0.00% (0t), A4-F −0.80% (150t), A4-V 0.00% (0t). **Falsification: F1 FIRED** (pooled gross ≤ 0), **F2 FIRED** (A1 ≈ A0), **F3 FIRED** (C10 142.76%); F4 not run; F5 not fired.

**Decomposition — the combination machinery, not the sleeves, is what fails.** Standalones (pure, no allocator/Kelly/λ): M **−66.36%** (Sharpe −2.81, DD −67.04%) — the B8 reversal with risk-adjusted scores and 5-day holds (traced: the max-hold + until-deselection ban catches the first 5 days of a move then sits banned while leaders keep rising; XRP entered Nov 15, exited Nov 20, never re-entered in December); F **+4.07%** (Sharpe 0.33, DD −5.29%); V **+2.13%** (Sharpe 0.60, DD −1.04%). Two sleeves standalone-positive, portfolio loses anyway: (1) **Kelly zeroes M and V outright** — f_M = 0.5 Mar–Aug 2024 then 0.0 every month Sep 2024 → Nov 2026 (eff_M = 0 on 100% of OOS days); eff_F = 0 on 44%, eff_V = 0 on 85% of OOS days; all three zero on 41% of OOS days, 100% in blocks 8–9 (Jun–Nov 2026, portfolio entirely in cash). (2) **Kelly is systematically wrong-footed on F** — in the 15 months F was ON (f_F > 0) its standalone return summed to −0.87%; in the 12 months OFF, +4.84%. The two biggest F wins (Mar 2025 +4.28%, Oct 2024 +1.73%) were OFF months; the biggest loss (Apr 2025 −3.37%) was ON. f_F is set from the trailing 126d mean, so it switches F on after good trailing performance and off after bad — F's returns mean-revert monthly. A4-F: gross +$226.50, cost $956.07, net −$729.57. (3) **V never trades OOS, two independent causes** — of 11 in-window V trades only one was taken in A0 (Jul-2-2024 entry, warm-up, vol-trigger exit −$1,220.30 at n = 1); Jun-4 and Aug-6 blocked by the HIGH-regime governor; Sep-3/Oct-1/Nov-5 skipped on eff_V = 0; pre-open Jan trade skipped (no trailing history). **Data limitation:** cached SPY chains end 2024-12-31 — no 2025–2026 chains, so folds 2–3 have no vol trades regardless. (4) **Episode concentration is the real C10 failure:** every F trigger fires all 10 assets at once for 5 days, so there are only 15 episodes in the test, each 10 trades — Apr 4–9, 2025 (Liberation Day crash) net −$2,075.62 (142.76%), Jan 2–7, 2026 +$1,685.48 (115.93%), Oct 31–Nov 4, 2025 −$1,379.96 (94.91%), Nov 5–10, 2025 +$1,245.36 (85.65%). The F sleeve's entire P&L is four 5-day clusters.

**Validation:** F sleeve reproduces B16 exactly (skeleton trades 110/50/100 per fold; pooled +4.07% vs B16 +1.74%, gap is 00:00 vs 04:00 entry and daily- vs 4h-vol). V cross-check vs v2 PASSED (entry terms 12/12, exit nets 11/11 expiry exits; 1 vol-trigger differs by design). HMM works mechanically (32 refits, persistence 0.937–0.982, regimes LOW 347 / NORMAL 494 / HIGH 220). Construction check passes (warm-up correlations −0.059 / +0.051 / +0.216, all < 0.30). **Measurement correction (transparent, same saved trade list, no re-run):** the first `hhi_episode` unioned only same-asset trades and reported max episode 24.27% (pass) — contradicting the design doc's C10 (connected components, no same-asset restriction; calibration example is five trades on different assets) and the cross-ticker rule. Corrected to pooled components over all overlapping trades → 142.76%; Gate C 6/10 → 5/10, F3 now fires. Code fixed in `argus_full.py` (verified reproduces 0.0269 / 142.76% / 15 episodes on the saved list); JSON derived fields patched with a note. Primary verdict and all other numbers unchanged. **No ARGUS variants** (no Kelly-cap, governor, vol-target, or four-sleeve variations — tuning to clear the bar, not a new hypothesis). The diagnosis feeds the existing queue: put-write #84 (defined-risk sizing for the vol leg), text/informational edge, trend/carry at 30–50+ breadth. Files: `tailored/argus/argus_full.py` (run log `run7.log`), `tailored/argus/argus_full.md` / `.json`, design `design/tailored_algo.md`. Test #70 of batch 70–79; zero admitted weapons, no provisional leads outstanding.

---

## Test #80 — H1 rules on sector/international ETFs daily

Batch 80 backfill. The gap: B19 ran inductive discovery on these 12 ETFs
(NULL — no pattern formalised) but the fixed H1 rules were never run on them
as per-cell Protocol 1 tests. Design pre-registered first
(`framework_b/sector_h1_design.md`); run once; no tuning.

Rules verbatim from `common.py` (`run_momentum` / `run_meanrev`): momentum =
EMA12 > EMA48, long-only, exit on cross down or 12-bar max hold; mean
reversion = z = (price − SMA20)/σ20, long z < −1.5, **short z > +1.5 — the
original H1 rule HAS a short leg, reproduced verbatim**, exit when z crosses
zero in the trade's direction or 6-bar max hold. Universe: XLB, XLE, XLF,
XLI, XLK, XLP, XLU, XLV, XLY, EFA, EEM, IWM daily, 2024-01-02 →
2026-11-27, cached B19 sector bars reused (730 bars each, date arrays
verified identical across all 12 files). Protocol 1: single 70/30 split
(510/220 bars), $10k, 0.30% round-trip, 5-check gate per cell, 24 cells.
Trade-list implementation asserted equal to the legacy runners on every
segment before any gate was applied. Random baseline seed 42 matched to
each cell's OOS trade count and median holding period.

**Results: INCONCLUSIVE 0/24 (all cells 10–21t) — no cell admitted.** Pooled (descriptive only):
mean OOS return −3.01%, mean avg gross/trade +0.081% (near zero, the usual
signature), 372 OOS trades. Every single cell fails the ≥30 OOS trades
check (10–21 trades) — structural to a 220-bar OOS window with max holds
of 12/6 bars, not a bar to lower. Closest cells pass everything except
trade count: XLI mean reversion +19.75% OOS (21t, gross +1.192%) and XLY
mean reversion +10.08% (19t, gross +0.85%) — but both were in-sample
LOSERS (XLI −17.49%, XLY −27.40%), the same sign-flip signature that
killed HMM, 4h mean reversion and AMZN. XLE momentum +13.44% (15t, gross
+1.279%) also fails beats-B&H (+28.32%). The only closest cell with a
positive in-sample is XLV momentum (+10.20% IS → +14.64% OOS, gross
+1.726%) — on 10 OOS trades. No second-window candidate: the trade-count
failure is structural and the best cells carry the flip signature.
**Fixed H1 rules are 0-for-24 on sector/international ETFs daily.**
Files: `framework_b/sector_h1_design.md` (pre-registration),
`framework_b/sector_h1.py`,
`framework_b/results/sector_h1.md` / `.json`. Zero admitted weapons, no
provisional leads outstanding.

## Test #83 — Sector cross-sectional momentum portfolio

B19's discovery on the 12 sector/international ETFs was NULL for single
patterns, but ranking + portfolio construction was never tested on that
universe. Rule (pre-registered): monthly rebalance on the first trading day
of each month, score = trailing-20-trading-day return, long the top 3 equal
weight, hold 1 month, no momentum > 0 filter. $10k/fold, 0.30% turnover,
same 3 B folds as B19, Gate B, benchmark = equal-weight B&H of the same 12
ETFs. Data: cached B19 sector bars (Yahoo RAW closes), 730 bars
2024-01-02 → 2026-11-27. Engine note: calendar-month rebalancing required
one optional kwarg (`rebalance_on`) on `run_portfolio_fold`; hunt 1 re-run
reproduced pooled +7.5675% exactly after the change.

**Results OOS:** pooled **+16.26%** (59t, gross +1.6825%, Sharpe 0.80, DD
−14.08%) vs random seed-42 +0.52% (5-seed median +15.52%) and B&H +26.20%.
Folds: −1.57% / +5.71% / +11.74% (17t / 19t / 23t; 8 / 8 / 11 monthly
rebalances). **Gate B 4/8 — fails check 1 (fold 1 negative), check 2
(fold 2 +5.71% vs random +10.50%), check 3 (pooled +16.26% vs B&H
+26.20%, only 1/3 folds beaten), and check 8 (top-5 94.49% of gross;
top trades +24.14%, +21.94%, +17.58%, +15.46%, +14.67%).** Passes gross
(+1.6825% > 0.30%), trade count (59 pooled, ≥10 per fold), drawdown and
Sharpe. The pattern is the familiar one: the ranking carries real
information — gross +1.68%/trade is the strongest sector gross ever, and
the rule beats the random median — but the return is concentrated in a
handful of sector rides (the top 5 trades are 94.49% of gross), it loses
to simply holding the 12 ETFs, and the random baseline nearly matches it
pooled (+15.52% vs +16.26%). **Sector ranking-as-a-portfolio is INCONCLUSIVE (t = 1.94, 59t).
Sectors behave like crypto on concentration and like FX on the random
baseline — ranking alone does not survive Gate B here.** Files:
`framework_b/sector_momentum_portfolio_b_design.md` (pre-registration),
`framework_b/test_sector_momentum_portfolio_b.py`,
`framework_b/results/sector_momentum_portfolio_b.md` / `.json`. Test #83
of batch 80 backfill; zero admitted weapons, no provisional leads
outstanding.

## Test #82 — SPY/TLT flight-to-safety rotation

Cross-asset rotation combo never tested: hold equities when they are
rising, hide in bonds when they are not. Distinct from the round-4
BTC-dominance rotation (different signal, different assets, different
mechanism). Rule (pre-registered): daily closes, SPY trailing-20d log
return > 0 → hold SPY for the next day, else hold TLT; rebalance daily
at the close; trades are contiguous runs of the same asset. Costs 0.05%
per rebalance (pre-registered, realistic for ETFs). Long-only, one asset
at a time, fully invested. Window 2020-01-02 → 2026-11-27, Protocol W
(600-bar initial history, 9 OOS blocks), Gate W + t-stat, benchmark
buy-and-hold SPY, $10k. Data: SPY from the cached round-11 file (RAW
closes, anchor 2020-01-02 $324.87); TLT fetched from the Yahoo chart
API, RAW quote closes only — the cached framework_b TLT file (2024–2026)
turned out to be ADJUSTED closes (common_b.fetch_yahoo_daily prefers
adjclose), 0.8849x the raw closes at 2024-01-02 converging to exactly
1.0x at 2026-11-27, the signature of dividend adjustment; the fetched
raw series is the correct one and the cached file was NOT used. Sanity
checks passed: date sets identical (1,736 bars each), TLT Mar-2020 max
close $171.29, Oct-2023 min $82.77.

**Results OOS:** pooled **+8.87%** (94t, gross +0.205%, win 39.4%, PF
1.17, DD −19.82%) vs random seed-42 −1.16% (5-seed mean −3.29%) and B&H
SPY **+87.01%**. Per-block: −15.87% / +5.89% / +8.26% / +2.42% /
+10.81% / +3.85% / +3.86% / +6.59% / −13.49% (7/9 positive). Median hold
4 bars; 75 trades holding SPY, 76 holding TLT. **Gate W 5/8 — fails
check 3 (pooled +8.87% vs B&H +87.01%), check 6 (DD −19.82% > 15%),
check 8 (top-5 268.17% of gross P&L), and significance (t-stat 0.55 <
2.0).** Old-gate re-score at 0.30%: −13.95% (gross +0.205%), also
fails. The story is 2022: block 1 lost −15.87% with the pooled
drawdown, because the year stocks and bonds fell together — the
flight-to-safety leg failed exactly when it was needed, TLT falling
with SPY as rates rose. Block 9 (−13.49%, 23 trades) is the other
failure mode: whipsaw in a choppy 2026, median hold 4 days. The rotation
beats random and is positive pooled, but its gross edge (+0.205%/trade)
is noise (t 0.55), it captures a tenth of simply holding SPY, and the
gross is concentrated beyond any reading (top-5 268% — the rest of the
trades net deeply negative). **Daily SPY/TLT rotation is INCONCLUSIVE (t = 0.55, 94t).
Do not re-test at a different lookback/threshold without a new
structure.** Files: `framework_w/rotation_spy_tlt_design.md`
(pre-registration), `framework_w/rotation_spy_tlt.py`,
`framework_w/tlt_1d_bars_6y.csv`,
`framework_w/results/rotation_spy_tlt.md` / `.json`. Test #82 of batch
80 backfill; zero admitted weapons, no provisional leads outstanding.

## Test #81 — B discovery on US stocks 1h

**Verdict: NULL — zero qualifiers under the pre-registered bar. No forward test run, bar not lowered.** Zero admitted weapons, no provisional leads outstanding.

Panel: AAPL, MSFT, NVDA, SPY, AMZN, GOOGL 1h bars, Yahoo raw closes + opens. Fresh Yahoo 1h fetch failed for all six (HTTP 422 — the requested period start 2024-11-01 exceeds Yahoo's ~2-year 1h limit); fell back to the round-8 cache, 2024-11-29 14:30 UTC → 2026-11-27 18:00 UTC, 3,451 bars after the inner join. Actual 6.93 bars/trading day (the pre-registered conversion uses 6, so the 30/120-bar horizons are ~4.3/~17.3 trading days in wall-clock terms). Warm-up: first 756 bars (round-12 precedent, so the 126d setups are computable). Discovery: bars 756..1193, 2025-05-08 → 2025-08-08, 438 decision bars, one decision per bar.

Regime: a strongly RISING window — eq-wt B&H +24.99% (NVDA +55.66%, GOOGL +30.66%, MSFT +19.10%, AAPL +15.92%, AMZN +15.77%, SPY +12.81%). Unconditional forward 30 bars +1.1733% (n=2448, win 71.16%), forward 120 bars +4.977%. The baseline itself is large: most "positive" setups are just the drift.

Closest misses:
- **Oversold 30b < -5%**: fwd30 +5.1007% (win 100%, t 13.43) — but n=46, only 9 distinct dates, and only 3 names with data (AAPL +4.01%, AMZN +3.63%, GOOGL +6.37%). Fails dates (9 < 20) and per-asset (3 < 5). A handful of clustered dip days in a rising market, not a pattern.
- **Below trend < -2%**: fwd30 +4.2691% (win 94.51%, t 12.92), n=91, 16 dates, 3 names with data — fails dates and per-asset.
- **Steady slide (20+ down bars in 30)**: fwd30 +3.0839% (t 3.76), excess +1.91pp, positive in 5/6 — fails ONLY on dates (10 < 20). Closest miss by number of failed criteria.
- **Deep below trend < -5%**: +4.5767% (win 100%, t 9.95), n=13, 3 dates, 2 names.
- **Intraday oversold 6b < -3%**: +3.3077% (t 7.6), 9 dates, 4 names.
- **Cross-sectional best 120b**: +1.9692% (t 15.23) but excess only +0.80pp — fails the excess bar; ranking carries no tradable signal here.
- Momentum REVERSES on 1h: sharp rally 30b > +5% fwd30 +0.1661% (below the +1.17% baseline); steady climb +0.5565% — below baseline.
- Vol compression +1.1713% ≈ the baseline exactly; narrow range +0.5361% — no signal. Rally on expanding vol fired twice (1 date) — the threshold scale barely transfers to 1h.

Reading: the big oversold/below-trend numbers are the same "price fell a lot" family that failed forward everywhere else, here concentrated in a few dates of a rising window — and it does not even clear the discovery bar. **1h US stocks join the exhausted lenses for B's inductive track as well as for fixed H1 rules (round 8, 0/12).** Files: `framework_b/discovery_stocks_1h_b_design.md` (pre-registration), `framework_b/discovery_stocks_1h_b.py`, `framework_b/results/discovery_stocks_1h_b.md` / `.json`. Test #81 of batch 80 backfill; zero admitted weapons, no provisional leads outstanding.

---

## Ruler v2 — the ruler changes (2026-11-29)

**Why:** an external review (Claude Sonnet 5.5, from our notes) found three ruler flaws, substantially right: (1) per-cell verdicts on 26–100 trades cannot detect a 0.3% edge — the 5-for-5 second-window "sign flips" are better explained as small-sample noise, and the t-stat came late; (2) the top-5 ≤ 50% hard fail punishes exactly the positively-skewed payoffs trend/momentum strategies are supposed to have — it killed the two closest portfolios ever (B22, #72, both 7/8 on that check alone); (3) beats-buy-and-hold penalises hedged/defensive strategies. Full spec: `design/ruler_v2.md`. This is design + diagnostic work, not a trading test.

**What changed:** t-stat ≥ 2.0 on mean per-trade NET OOS return is BINDING and primary, with a bootstrap 95% CI (10,000 resamples, seed 42) reported alongside. Top-5 hard fail REMOVED — replaced by Gate C's HHI ≤ 0.08 + max episode share ≤ 25% (top-5 stays as a diagnostic). Beats-buy-and-hold NON-BINDING in all cases, benchmark chosen per strategy type in pre-registration. Episode definition AMENDED (design doc's transitive connected components chain indefinitely — put-write's max "episode" spanned five years; amended to maximal simultaneously-open sets, half-open [entry, exit) intervals) before any test runs under it. Power rule: detecting a 0.30% edge at ~2% per-trade vol needs ~350 trades at 80% power; any verdict on < 150 pooled trades is flagged UNDERPOWERED. Verdict labels going forward: powered fail (≥150 trades) = **NULL** (no edge found at this power); thin fail (<150) = **INCONCLUSIVE** (underpowered, never written as a flat "rejected"). Protocol R V4 is now tighter concentration (HHI ≤ 0.06, episode ≤ 20%) instead of top-5 40%. Kept: return > 0%, beats random, gross > cost, ≥ 30 trades, DD ≤ 15% (W) / 20% (B), block/fold consistency, fragility F = 0 for a robust pass. Paper bar unchanged.

**Diagnostic re-scores under the new ruler (same saved trade lists, no re-runs — no past verdict changes, all four still fail):**

| Near-miss | n | Old failing check | New failing checks | Label |
|---|---|---|---|---|
| B22 three-sleeve | 467 | top-5 54.67% only | C10 episode only: 68.7% components / 29.8% simultaneous (Sep–Dec 2024 alt-season cluster, 62 trades) | NULL |
| #72 two-sleeve | 207 | top-5 73.94% only | C10 episode only: 84.4% / 42.1% (same Sep–Dec 2024 window) | NULL |
| #73 put-write | 94 | DD −80.94% only (t = 1.53) | DD −80.94%; t = 1.53; C10 episode 64.9% / 48.8% (Mar-2020 crash, 2 puts open) | INCONCLUSIVE |
| #83 sector momentum | 59 | fold-1 return, random fold 2, B&H, concentration | Fold 1 −1.57%; t = 1.94; C10 episode 53.5% / 38.3% | INCONCLUSIVE |

**What the diagnostics teach:** the concentration story was wrong in the detail and right in the substance. HHI passes for all four (worst top-1 winning share 13.8%, #83) — no single trade dominates anything. The real failure is TIME-clustering, which C10 catches and top-5 could not: one three-month window is 69–84% of B22/#72's pooled P&L, one crash is 49% of put-write's, one month is 38% of #83's. And the power story is now explicit: the two portfolios are NULL (the sample was big enough to say no edge), the put-write and sector portfolio are INCONCLUSIVE (94 and 59 trades; #83's t = 1.94 is what a real edge looks like at n = 59). Fragility F = 0 over computable variations for all four — robust failures. Data notes: B lists carry gross_pct only, so t/bootstrap are on gross with cost drag bounded (net-t estimates B22 ~2.4, #72 ~2.0, #83 ~1.6–1.7); #73 is exact on net $. Episode shares for B are on gross pct-points. Next test under this ruler: #84 put-write retest with defined-risk sizing — its pre-registration must state the sizing rule before the new drawdown number is seen.

---

## Test #84 — Put-write retest with defined-risk sizing (put spreads, SPY+QQQ+IWM pooled): NULL, Ruler v2 6/9, t = 2.20

**First test judged under Ruler v2. Step 1, second half (fix the ruler + retest put-write). Guardrail:** if positive, it rules out that the vol premium needs naked sizing to show up — #73 becomes a real candidate or a powered null. If negative, the vol-premium failure is a signal failure, not a sizing artifact. **Answer: negative — and specific.** The sizing fix worked mechanically and the strategy still fails on three binding checks, including beats-random, which sizing cannot touch.

**Design (pre-registered in `volatility/short_strangle/put_write_defined_risk_design.md` before any trading numbers):** vertical put spreads — short 30-delta / long 10-delta put, same expiry; same monthly calendar as v2/#73 (first trading day the NEXT monthly expiry is ≤ 45 DTE, OCC holiday rule); 1 spread per $10k per underlying (same unit as #73's 1 put per $10k — the ONLY change from #73 is the defined-risk structure); sell short at bid, buy long at ask, hold to expiry; commissions $0.65/leg, 2 legs, entry + exit = $2.60/spread; max loss per spread = width − net credit, recorded per trade. Universe SPY+QQQ+IWM, 2015–2024, each on its own $10k book, pooled (~282 trades expected) to fix the power problem that left #73 at t = 1.53.

**Validation (QQQ/IWM, before any verdict):** V1 closes vs Yahoo PASS (max diff $0.00001); V4 calendar identical to SPY (2,516 days), all third-Friday expiries present except 2015-01-16 (missing for ALL THREE incl. SPY — dataset coverage starts after that expiry; recorded skip). Schema: same 21 substantive columns as SPY plus housekeeping `id`/`created_at`. V2 delta recompute: the check as implemented is NOT reproducible, documented not hidden — run 1 QQQ PASS / IWM FAIL (p90 0.0518), run 2 QQQ FAIL / IWM PASS (p90 0.0455), same script, same seed; DuckDB `ORDER BY random()` with `setseed` is non-deterministic under parallelism. Stable statistics all pass by wide margins (median |diff| 0.003–0.008 on every draw, bar 0.02; 500-row diagnostic p90 0.0394); tail rows are long-dated LEAPS (T 146–847d), a convention artifact outside the traded 30–45 DTE band; SPY's own passing reference has the same shape (p90 0.0446, max 0.1495). Both runs preserved (`validation_qqq_iwm_run1.json`, `validation_qqq_iwm.json`). Calendar assertion PASSED (24 history + 96 OOS entries per underlying, identical across underlyings, SPY matches v2's calendar exactly). Skips: 10 (Jan-2015 ×3, Dec-2015 SPY, Nov-2018 ×3, Sep-2019 ×3 — one-day snapshot gaps, 0 filtered puts). Traded: 68 history, 282 OOS (94 per underlying).

**Results — NULL (powered, 282 trades):** pooled OOS **+73.23%** (+$21,969.80 on $30k), avg net **+$77.91/trade (+0.78%)**, win 86.0%, PF 1.50, best +$694.40, worst **−$3,067.60**. Per-underlying OOS: SPY +105.31% (t 1.66), QQQ +97.28% (t 1.52), IWM +17.12% (t 0.39 — the weak leg; its Apr-2020 trade hit max loss while SPY/QQQ's Apr trades won). History +5.83% (68t, t 0.84). Blocks 8/9 positive; block 6 (expiries 2021-10 → 2022-08, the 2022 bear) −61.69%, the only negative block. Random spreads (matched): seed 42 **+74.35%**, 5-seed median **+79.16%** — random beats the selection. B&H eq-wt +191.76%. Bootstrap 95% CI on mean per-trade net **[+0.04%, +1.44%]**.

**Gate Ruler v2 — 6/9 binding:** W1 return ✓ (+73.23%); W2 beats random ✗ (+73.23 vs +74.35%); W3 cash NON-BINDING ✓; W4 avg net ✓ (+$77.91); W5 trades ✓ (282); W6 DD ✗ (**−50.63%**, 2022-06-16); W7a HHI ✓ (**0.0053**); W7b episode ✗ (**59.45%**); W8 blocks ✓ (8/9); W9 t ✓ (**2.20** — first vol structure ever to pass significance; it does not save the verdict, because random spreads made more). Fragility **F = 0** — no variation flips the verdict (V1 cost stress also kills the t-stat; V3 DD 25% still fails at −50.63%). Old-gate re-score **3/5** (fails random + B&H; unlike #73's 5/5 pass).

**Episode (pooled cross-ticker, per the clarification — confirmed in the result file):** largest episode **2022-05-03: 6 trades open — May-20 + Jun-17 expiries × SPY/QQQ/IWM — net −$13,061.60, 59.45% of pooled net P&L.** Two consecutive monthly entries, three tickers, one bear-market move — one episode wearing three costumes. Pooled trades fall into **186 distinct calendar episodes**; read t = 2.20 with that discount. HHI 0.0053, top-5 14.25% — no single trade dominates; the failure is time-clustering, same as B22/#72/#73/#83.

**Mar-2020 — the sizing fix, working:** all three Mar-2020 spreads hit max loss exactly; SPY −$1,743.60 vs #73's −$8,736.65 (80% cut). 10 of 282 trades hit max loss. Median max loss $1,593 vs median credit $273.50 — the typical trade risks ~5.8× what it collects, which is why an 86% win rate is worth only +$77.91/trade. The five worst trades are all Jan–Jun 2022, not Mar-2020: the spread caps the crash tail and replaces it with a grinding bear-market tail.

**vs #73 (same signal, different sizing):** return +73.23% vs +172.63%; SPY +105.31% vs +172.63%; avg net +$77.91 vs +$183.65; worst −$3,067.60 vs −$8,736.65; DD −50.63% vs −80.94%; t 2.20 (282t) vs 1.53 (94t); beats random seed 42 ✓→✗; episode 59.45% (2022 cluster, 6 spreads) vs 48.8% (Mar-2020, 2 puts); old gate 3/5 vs 5/5. Every sizing number improved and the verdict got worse where it matters: #73 at least beat seed-42 random; #84 loses to random on seed 42 and median. The long leg costs ~67pp of SPY return and ~58% of mean per-trade net, and buys a cap the 2022 bear walks around — slowly, across two expiries and three tickers, instead of all at once in a crash.

**Interpretation:** (1) No selection edge — random put spreads beat the 30/10 selection; the mean (+$77.91, t = 2.20) is vol premium + bull-market drift any short spread harvests. (2) The tail is structural, not a sizing choice — naked it is a crash, defined-risk it is a bear market; capping loss per trade does not cap loss per episode, because the strategy re-enters monthly into the same falling market across three correlated tickers. (3) The premium is thin against the width — 86% win rate is the arithmetic of a 5.8:1 risk/reward ratio, not skill. **Vol-premium family now 0-for-6 structures as a standalone weapon** (v2, v3, v4, v5, put-write, defined-risk spreads). The remaining vol question is ARGUS's sleeve, not a standalone weapon. **No second-window validation triggered** — NULL under the primary gate. Files: `volatility/short_strangle/put_write_defined_risk_design.md` (pre-registration), `put_write_defined_risk.py`, `put_write_defined_risk.md` / `.json` (all 282 OOS trades with net $), `validate_qqq_iwm.py` + `validation_qqq_iwm.json` / `validation_qqq_iwm_run1.json`. Test #84 of the arsenal; zero admitted weapons, no provisional leads outstanding.

## Test #85 — Text/informational edge (dictionary-only LM scorer, S&P 100 8-K filings): FAIL — NULL, Ruler v2 3/9, t = −2.36

**Step 2 of the new direction (text/informational edge). Guardrail:** if positive, it rules out that public text carries no tradeable signal beyond price — that the informational edge was only ever blocked by data access. If negative with power, the informational lens is 0-for-4 structures and closed as a lens, not just as a data problem. **Answer: negative — powered, and the loss is structural, not signal-driven.** The strategy loses −51.93% while a shuffled-score placebo loses −46.74%: the words add almost nothing to a loss the design builds in by itself.

**Design (pre-registered in `design/text_edge_preregistration.md` before any run; dictionary-only per user decision — LLM leg, transcript leg, strict-reading model deferred; 6-name smoke test skipped):** S&P 100 (101 tickers, Wikipedia 2026-11-29); every 8-K, all items, 2020-01-01 → 2026-10-31 by `acceptanceDateTime`; scored text = 8-K main document PLUS Exhibit 99.1 when attached; Loughran–McDonald dictionary (negative 2,355 / positive 354, sha256 `e946d646…`); S = (P−N)/(P+N); trade only |S| ≥ 0.25, direction = sign; entry next open strictly after acceptance; exit close of 5th trading day; $1,000/position, max 10 concurrent, $10k capital; 0.05% costs; raw Yahoo Open/Close, never adjclose; SEC User-Agent contact devmoose@muse.ai. Judged under Protocol W + Ruler v2, OOS = entry bar ≥ 600 (2022-04-20 → 2026-11-13).

**Run log — two material data events, both before any analysis:** (1) Step-1 mapping fixes, verified live against EDGAR: BRK.B normalised (`.` → `-`) to CIK 1067983 (54 8-Ks); XOM covered by BOTH CIKs — 34088 (EXXON MOBIL CORP, 107 8-Ks) and 2115436 (holdings co, 6 8-Ks), a mid-2026 registrant handoff. Inventory 9,297 8-Ks. (2) Step-2 exhibit bug — first pass discarded, re-run from scratch: the index URL used the accession WITHOUT dashes and 404'd on every filing, so pass 1 scored main-document-only and found 0 exhibits; corrected URL (`{accession}-index.htm`, `.html` fallback) verified on samples (FDX → `fdx-ex991_6.htm`, DE → `de-20200821xex99d1.htm`); corrected pass 9,297/9,297 scored, 0 failures, **4,778 (51%) with an Exhibit 99.1**. Pass 1 was also SIGTERMed at 8,050/9,297 and resumed; its 10 transient SEC timeouts all scored on retry. Step 3: SPY is not an S&P 100 constituent — downloaded separately as master calendar + anchor source; CAT bulk flake retried individually; anchors verified (SPY 324.87, AAPL 75.09, 2020-01-02 closes).

**Results — FAIL, NULL (powered, 1,994 OOS trades):** pooled OOS **−51.93%** (−$5,192.89), avg net **−$2.60/trade (−0.26%)**, avg gross −0.21%, win 47.5%, PF 0.87, best +$240.55, worst −$370.11. History (1,061t) **−54.16%, t −2.77** — same shape, no sign flip. Qualifying filings 5,803 of 9,297 — **1,526 long / 4,277 short (74% short)**; OOS trades 539 long / 1,455 short. Skips: dedup 152, pyramiding 470, **concurrency 2,124** (the 10-concurrent cap binds hard on earnings days). All 9,297 filings scored; 2,863 Item 2.02.

**Gate Ruler v2 — 3/9 binding:** W1 return ✗ (−51.93%); W2 beats random ✗ (seed-42 −37.77%, median −17.36% — random loses less); W3 B&H NON-BINDING (+70.34%); W4 avg gross ✗ (−0.21%); W5 trades ✓ (1,994); W6 DD ✗ (**−61.28%**); W7a HHI ✓ (**0.0019**); W7b episode ✓ (**18.81%**); W8 blocks ✗ (**1/9** — only block 1, the 2022 bear, +17.26%); W9 t ✗ (**−2.36**; bootstrap CI **[−0.476%, −0.044%]**). Fragility **F = 0**. Temporal spread all pass: largest month 21.18% (2022-06, a win), earnings-season share 33.1%, 56 distinct months, Item 2.02 share 39.11%; largest episode 2022-06-10 (10 trades, +$976.96) was a win; top-5 3.09%. **Placebo (200 perms): median −46.74%, t ≥ 2.0 in 0.0%, no void** — the shuffled-score strategy loses nearly as much as the real one.

**Interpretation:** (1) No edge — worse than random and barely worse than its own placebo; nothing for the LLM leg to corroborate, and per §6.3 it could not rescue a failed dictionary leg anyway. (2) The loss is the design's own short bias: 8-K language skews negative by construction, so a symmetric |S| ≥ 0.25 rule fires short three times as often as long, and the OOS window is a bull market (+70.34%); the rule wins only in the 2022 bear block. (3) Powered NULL, not an underpowered shrug: 1,994 trades, t = −2.36, CI excludes zero. (4) Concentration and clustering are not the story — HHI, episode, and all three temporal bars pass. **The informational lens is now 0-for-4 structures (funding carry, funding flip, funding extreme fade, text) and closed as a lens.** **No second-window validation triggered.** Disclosure: the long-only eq-wt-index random diagnostic in the result file (+1,502.33%) compounds overlapping 5-day returns and is arithmetically meaningless; disregarded — the valid benchmark is eq-wt B&H +70.34%. Files: `event_driven/text_edge/text_edge_85.md` / `.json` / `text_edge_85_trades.csv` (all 1,994 OOS trades with net $), plus `scores.jsonl`, `texts.jsonl.gz`, `step1–4` scripts and run logs (v1 main-only outputs archived as `*_v1_mainonly.*`). Test #85 of the arsenal; zero admitted weapons, no provisional leads outstanding.

## Test #87 — Step 3 Phase A: pooled trend (40 markets, 252d) + FX carry (11 currencies, 3+3): FAIL — NULL in all three risk-split variants

**Step 3 of the new direction (pooled trend + carry at breadth). Guardrail:** if positive, it rules out that trend's failures at 3–12 assets and carry's failure at 2 pairs were signal/premium problems rather than breadth problems — the first test of either at real breadth. **Answer: negative — powered, in all three splits.** Breadth does not rescue either leg.

**Design (pre-registered in `design/step3_preregistration.md`; §8 resolved by the user 2026-11-29):** Leg 1 trend — trailing 252-trading-day price return on raw closes at month-end close, sign → long/short, monthly rebalance first trading day, inverse-63d-vol sizing, sleeve vol target 10% ann, no max-hold; bonds/rates P&L on total return (adjclose ratios), signal on price. Leg 2a FX carry — FRED OECD MEI 3m rates, 2-month lag, long top 3 / short bottom 3 foreign vs USD, monthly roll, carry accrues daily at (i_f − i_USD)/360; 11 qualifying currencies (SEK excluded before any P&L — series ends 2020-10-01; EUR carried forward from 2026-01, NZD from 2024-12). Leg 2b commodities BLOCKED (user: skip for now — not probed, not rejected). Three pre-registered risk splits, each a separate algo, each judged independently: **87a 50/50, 87b 60/40 trend-heavy, 87c 40/60 carry-heavy** — every trade row and gate record carries its `risk_split` tag. $10k single book; window 2010-01-01 → 2026-11-27, OOS from 2012-04-19 (600-bar history); crypto under inception+252 (BTC 2015-05-26, ETH 2018-07-18, SOL 2020-12-17). No performance-based sizing anywhere (no Kelly, no trailing-mean scaling, no Sharpe allocator — ARGUS lessons); portfolio vol target 10% via trailing-63d realised-vol scalar; portfolio-level drawdown stand-down only (halve at −10%, cash 20 calendar days at −15%, latched to fire only on a new crossing below −15%). Costs 0.05% ETF/FX, 0.10% crypto, on net weight change. Judged under Protocol W + Ruler v2.

**Results — FAIL, NULL (powered) in all three variants:**

| Variant | Gate | t (net) | Return | DD | HHI | Episode | F |
|---|---|---|---|---|---|---|---|
| 87a 50/50 | 7/9 | 2.45 | +51.94% | −15.61% | 0.0066 | 98.71% | 0 |
| 87b 60/40 trend | 6/9 | 1.15 | +31.96% | −16.33% | 0.0055 | 85.17% | 0 |
| 87c 40/60 carry | 8/9 | 2.07 | +48.35% | −14.85% | 0.0057 | 91.35% | 0 |

Pooled OOS trades 1,951 (87a/87c), 2,135 (87b — the stand-down manufactures trades, see below). All beat random decisively (seed 42 −12% to −15%; 5-seed medians −13% to −21%) and pass trade count, avg gross > cost, HHI, blocks (6/9, 5/9, 5/9). Failing checks: episode (all three), DD (87a, 87b), t (87b only); beats-B&H fails for all three (non-binding; eq-wt B&H of the trend panel +237.36%). Fragility **F = 0** in all three — robust failures. Bootstrap 95% CI on mean per-trade net: 87a [0.11%, 1.01%], 87b [−0.14%, 0.57%], 87c [0.02%, 0.97%].

**Per-leg decomposition:** Trend leg — 87a +99.25% (t 2.35, DD −23.78%, 901t), 87b +52.24% (t 1.10, DD −23.31%, 1,139t), 87c +111.89% (t 1.95, DD −26.68%, 901t); fails DD + episode in all three, t in 87b/87c. Per-market (87a): BTC-USD +$725.88 (9t), USO +$661.31, QQQ +$495.12 at the top; VNQ −$522.49, XLU −$221.95 at the bottom; only 35% of trend trades win — positively skewed, which is why HHI passes (0.0066) while episode fails. FX carry leg — 87a +4.64% (t 0.91, 1,050t), 87b +1.53% (t 0.47, 996t), 87c +5.99% (t 0.96, 1,050t); fails t + episode in all three. Carry-vs-spot (87a): **carry +$529.49, spot −$264.51, net +$231.90** — the #78 finding reproduces at breadth: the premium exists, spot noise eats half of it, and the mean per-trade net cannot be separated from zero. Per currency (87a): JPY +$324.37, EUR +$177.46 carry it; NZD −$208.91, AUD −$166.50 drag it.

**Why it fails — the episode check, structural:** C10 as defined (Ruler v2 §2.1, applied literally) sums each open trade's FULL net P&L on the episode date. The trend leg holds ~40 positions at once with a mean hold of 157 days, so the open set on any 2015 date contains ~43 trades whose combined full P&L is 85–99% of the pooled total (87a: 2015-06-01, 43 trades, +$5,127.55 of $5,194.40). A monthly-rebalanced, always-invested system with overlapping multi-month holds has its entire eventual P&L riding on positions open at the same time — by construction. §5 temporal bars fail alongside: largest month 48–75% (2026-11 in all three), largest quarter 48–75%, largest asset class 34–53% (US equities incl. sectors 53.22% in 87a); months with trades 165–174 (passes). **Window-end artifact, disclosed:** 46 trades force-close on 2026-11-27, carrying 48–73% of pooled net into the final month. Diagnostic (not a re-score): excluding window-end exits, the largest month is still 28.27% (87a), 87.23% (87b), 26.38% (87c) — all still above the 25% bar. The temporal failure is real, not only the artifact. Carry-leg episode shares (36–83%) are partly a small-denominator artifact (87b's carry pooled net is only +$61.19), but the leg fails t anyway.

**Shuffle placebo (trend leg, unit scale, 200 shuffles): real +64.05% vs shuffle median +53.43% (p5 +7.23%, p95 +137.45%). Void condition (real ≤ median) does NOT fire — but the margin is thin and the real return sits inside the shuffle distribution.** 61% of active OOS trend signals are long (bull-market long bias), and shuffling preserves that long fraction, so shuffled signals earn +53% in a market whose eq-wt B&H is +237%. The placebo tests timing only, not the long bias: the timing adds ~+10.6pp over the shuffle median across 14.5 years. A1 no-signal ablation (fresh random ±1, no long bias) returns −12% to −31% — the sizing stack alone is not the edge; the long bias does most of the work the signal is credited for.

**The 87b anomaly — the stand-down manufactures trades:** 87b has 2,135 pooled trades vs 1,951 in the other variants on identical signals, because its deeper DD triggers the −15% cash rule more often, and every trigger closes all positions at a rebalance and re-opens them on recovery, splitting one economic position into two near-zero-mean trades. That churn dilutes the mean per-trade return — 87b's combined t falls to 1.15 (vs 2.45 / 2.07) on the same signals. The stand-down is a risk control that costs significance; recorded, not tuned.

**Disclosures:** (1) EUR sensitivity (#78-style): replacing the carried-forward EUR rate with the ECB deposit facility rate changes the carry selection in **49 of 203 months** (mostly 2010–2015 and 2022–2026) — at breadth the EUR treatment matters; the carry leg fails on t regardless. (2) V1 cost stress (×6: 0.30% ETF/FX, 0.60% crypto — stricter than flat 0.30% for crypto): 6/9, 6/9, 5/9, still FAIL; V2 half costs: 8/9, 6/9, 8/9, still FAIL (episode). (3) Two engine bugs were found and fixed in smoke testing before the run: a stand-down rescale that zeroed ledger notionals orphaned open trades (fixed: the factor scales daily P&L, notionals are untouched), and a cash-rule latch that could strand the portfolio in cash permanently (fixed: the cash trigger fires only on a new crossing below −15%, then falls back to the halve rule). Both fixes are pre-numbers, documented in the script. (4) Data: 40/40 markets qualified, 11/12 currencies; FRED fetched via curl after Python `requests` timed out on all 12 series (same URLs, <1s each); anchors verified (SPY 324.87, AAPL 75.09, 2020-01-02). Reconciliation: sum of trade net $ vs equity − capital = −$0.09 / −$0.08 / +$0.06.

**Interpretation:** (1) Trend at 40 markets, 2010–2026: NULL — the canonical 12-month momentum rule cannot be separated from the bull market's drift at breadth; the breadth hypothesis does not survive. (2) FX carry at 10 currencies, 3+3 legs: NULL — the premium exists and is unharvestable at this scale, same as #78. (3) No split rescues the combined portfolio — 87c comes closest (8/9, fails only episode among the nine, plus temporal bars). The risk-split question is answered in the negative: the split changes which checks fail, not whether it passes. **Trend + carry at breadth are closed as lenses; no second-window validation triggered.** Files: `step3_test87/run_test87.py`, `step3_test87/fetch_data.py`, `step3_test87/data_verification_log.md`, `step3_test87/results/test87.md` / `test87.json` / `test87_{87a,87b,87c}_trades_{pooled,trend,carry}.csv` (every row tagged `risk_split`), `step3_test87/prices/`, `step3_test87/data/`. Test #87 of the arsenal; zero admitted weapons, no provisional leads outstanding.

## Positive Control — Variant B: MOP 12-month trend, Yahoo front-month futures, 2010–2026: FAIL — NULL, Ruler v2 4/9, t = 0.0068; §5.3 reading VOID

**The positive control, variant B (Control A stays BLOCKED on data).** User authorized "Run B now" 2026-11-29, overriding the §8 item 2 wait-for-A default. Pre-registered in `design/positive_control.md` (including §9 amendments). Run once, no tuning after seeing numbers.

**Design:** Universe — 26 Yahoo front-month `=F` series; **25 qualify, PASS exactly at the §3 minimum.** RTY=F excluded pre-P&L (first bar 2017-07-10, no complete 2010–2026 record). All other 25: first bar 2009-12-01, last 2026-11-27, max in-window gap ≤ 5d; anchors PASS (SPY 324.87, AAPL 75.09, 2020-01-02; ES=F vs ^GSPC median ratio 0.9994). Data verification log written BEFORE any signal was computed. Signal — trailing 252-trading-day return sign on raw closes at month-end, monthly rebalance first trading day, **HOLD-UNTIL-FLIP** exit; costs 0.05% on net weight change. Sizing — #87's stack exactly (no performance-based sizing, inverse-63d-vol, 10% ann vol target, hard caps 10% single / 150% gross, stand-down halve at −10% / cash 20 days at −15%, latched on new crossings). $10k, window 2010-01-01 → 2026-11-27, OOS from 2012-04-19, 9 blocks. Judged under Protocol W + Ruler v2 + fragility V1–V6 + bootstrap 95% CI (10,000 resamples, seed 42).

**Results — FAIL, NULL (powered), 4/9, t = 0.0068, F = 0:** pooled **+1.04% (+$104.36)**, **704 trades**, avg net **+$0.15/trade (+0.002%)**, bootstrap CI **[−0.58%, +0.60%]**, DD **−30.11%**, HHI **0.009** (pass), episode **2,397%** (fail), blocks **3/9** (+2.82, −3.34, −5.79, −3.14, −7.45, +14.57, −0.26, −0.11, +6.35). Passing: return > 0, avg gross +0.092% > cost, trade count, HHI. Failing: beats random (seed 42 **+6.06%** vs real +1.04%; 5-seed median −22.52%), DD, episode, blocks, t. Beats-B&H fails (non-binding; eq-wt B&H +66.05%). Reconciliation $0.01. Per-market: NQ=F +$611.70 (16t), LE=F +$399.53, CL=F +$378.15 at the top; HE=F −$989.71 (48t), ZW=F −$672.70, ZC=F −$601.91 at the bottom. Per class: Equities +$895.28, Bonds +$170.19, FX +$208.45, Commodities −$1,169.55.

**§5.3 reading — VOID: B calibrates NOTHING about the gate.** The row "Fail on return or t (replication shows no edge)" applies — t = 0.0068 is a clean zero on 704 trades. The control was designed to prove the gate can say "yes" to a known-good strategy; this replication produced no "yes" to test the gate against. §1.2 anticipated this: B's window is one where the premium is known to have been weak, so a B fail cannot distinguish decay from bar strictness. **Timing void, independently:** the §6.4 return-timing void check FIRED — real +1.04% vs single-month-shuffle median **+10.81%** (p5 −20.71%, p95 +83.50%, 200 shuffles). Random timing with the same long bias beats the real 12-month signal by ~10pp. Random-selection placebo / no-signal ablation (§6.5): random signals through the identical sizing stack, seed 42 +6.06%, 5-seed median −22.52% — the sizing stack alone is not the edge.

**Concentration rows — NOT adjudicated.** Literal C10 fail (episode 2,397%) + month/quarter fail would read "clustering real, gate vindicated" under the plain table, but the §9 amendment routes (b)/(c) through the block-shuffle anchor, and that comparison is itself denominator-dominated: WITHOUT window-end shares sit WITHIN the 12m anchor (month 2.88 vs p95 3.14; quarter 2.85 vs p95 3.35) and within the 24m anchor (p95 7.16 / 6.40) — the "consistent with persistence, goes to review" reading — while WITH shares sit far ABOVE both p95s (20.76 vs 3.14 / 7.16). WITH and WITHOUT disagree because the DENOMINATOR changes (pooled +$104 vs −$752), not the clustering (numerator identical: Jan 2022 +$2,166). Since the control is void on t, no concentration conclusion about the gate is licensed either way. **The question Claude raised on #87 — whether the episode/temporal bars are passable by an always-invested multi-hold book — remains open; B does not answer it.**

**Temporal spread (§5), WITH and WITHOUT window-end exits:** largest month 2022-01 +$2,166.29 — 2,076% WITH / 288% WITHOUT (bar ≤ 25%); largest quarter 2022-Q1 +$2,142.06 — 2,052% / 285% (bar ≤ 40%); largest asset class Commodities −$1,169.55 — 1,121% / 231% (bar ≤ 50%); months with trades 158 (passes ≥ 24). **Denominator note (measurement finding, not a re-score):** when pooled net is ~$0, every ratio-based concentration measure explodes — the ruler has no denominator guard. Shares against |pooled net| are uninterpretable when |pooled net| is small relative to monthly swings; a future ruler revision needs one (e.g. shares against gross P&L or capital). **Window-end note:** the pooled return's SIGN flips on the window-end convention — with the 25 force-closes (net +$856.43 on 2026-11-27) pooled is +$104.36 (+1.04%); excluding them it is −$752.07 (−7.52%). Check 1 passes ONLY because of the final forced close. **Episode detail:** 2021-03-01, 24 trades open, net +$2,501.96 — a broad diversified open set (NQ +$281, CL +$220, CT +$215, …), the same always-invested structural shape as #87, but as a "share" meaningless against a $104 pooled total.

**Supplementary diagnostics (§6.5): SG Trend Index — BLOCKED on access** (web search: no downloadable series; SG's own indices page offers Methodology/Constituents PDFs and single-day "View" values only — full daily data requires contacting the Capital Consulting team or requesting access via the SG Markets platform, a human step; page values stale, Apr 2015). Never approximated; no SG numbers used. **AQR TSMOM factors — FETCHED and verified** (AQR Data Library, MOP 2012, direct Excel download, HTTP 200, 497 monthly rows 1985-01-31 → 2026-05-29; copy at `control_b/results/aqr_tsmom_monthly.csv`). Aggregate monthly factor returns only — directional evidence, not a verdict; gross of transaction costs. 1985–2009: cum +5,402.77%, Sharpe 1.41, max DD −15.15% (the documented premium is real in the paper window). **2010-01 → 2026-05: cum +105.92%, Sharpe 0.40, max DD −27.91%** (2012-04 → 2026-05: +88.37%, Sharpe 0.40). By class 2010–2026: FI +340.76% (Sharpe 0.45) carries it; FX +34.94%, CM +30.77%; **EQ −18.48% (Sharpe 0.09, DD −80.46%)**. The premium DID earn in the B window as AQR constructs it (1-month holds, 58 instruments, vol-scaled) — weaker, not dead. **B's construction captured ~none of it (+1.04%). The gap is construction, not (only) decay.**

**Disclosures:** (1) Realised max gross exposure **508.08%** — far above the design's stated 150% gross cap, which #87's engine states but does not enforce in code (only the 10% single-position cap is enforced). B mirrors #87 exactly, so B inherits it: 25 markets × 10% caps × vol scalar up to 2.0. The −30.11% DD must be read with that leverage in mind. Disclosed, not a bug introduced by B; a future engine revision should enforce the cap it states. (2) Stand-down churn as in 87b (the −15% cash rule closes and re-opens the whole book). (3) No engine bug found in the B run; the judging functions are #87's verbatim. (4) Control A was BLOCKED on data when B landed; the mirror hunt has since found a verified free source (`trendfollowing` 1.4.0, Sepp & Lucic — 84 back-adjusted continuous futures, 1959–2026, returns verified vs Yahoo) and a design amendment is being written. The truncated Yahoo 2000–2009 fallback is no longer needed. A re-run of B after A lands only if A's results change B's design.

**Interpretation:** (1) B is a void control, not a failed gate test — the replication earned t = 0.0068 and its timing underperforms random timing by ~10pp; there is no "yes" for the gate to be tested against. (2) The premium persisted in AQR's construction (+105.92%, Sharpe 0.40) but not in B's — the difference between A1 (1-month holds) and B (hold-until-flip) is now a live, untested question; only Control A (1985–2009, blocked on data) or an A1-on-B-window replication would answer it. (3) Two measurement findings survive the void: the ruler's ratio-based concentration measures have no denominator guard and explode when pooled net ≈ 0; and the pooled return's sign flips on the window-end convention when the edge is ~zero — both belong in a future ruler revision, not in a re-score. (4) The concentration question from #87 stays open. **No second-window validation triggered. No contributor-bar case arises (no book exists).** Files: `control_b/run_control_b.py`, `control_b/fetch_data.py`, `control_b/data_verification_log.md`, `control_b/data/data_verification.json`, `control_b/fetch.log`, `control_b/results/control_b.md` / `control_b.json` / `control_b_trades_B.csv` (all 704 OOS trades, tagged B), `control_b/results/aqr_tsmom_monthly.csv`, `control_b/data/`, `control_b/run.log`, `control_b/PROGRESS.md`. Positive control, variant B, of the arsenal; zero admitted weapons, no provisional leads outstanding.

## Positive Control — Variant A: MOP 12-month trend, trendfollowing 1.4.0 back-adjusted futures, 1985–2009: A1-Hurst FAIL 5/9 NULL, §5.3 VOID; A2-Hurst FAIL 8/9 NULL, §5.3 miscalibration-review row

**The positive control, variant A (Control A unblocked 2026-11-30 via the free public `trendfollowing` 1.4.0 package — 84 back-adjusted continuous futures, 1959–2026, Bloomberg-sourced, MIT; returns verified vs Yahoo).** User authorized "run A in parallel hursts costs and with flat cost" 2026-11-29; flat full runs REDACTED by the parent's call (user delegated: "you can redact the flat cost if you dont see it necessary") — two Hurst variants only, A1-Hurst (verbatim MOP, 1-month holds) and A2-Hurst (hold-until-flip), with the flat-0.05% gate score retained as one extra non-binding line per variant per §4.1.1. Pre-registered in `design/positive_control.md` (incl. §9 amendments). Run once, no tuning after seeing numbers.

**Design:** Universe — **49 mapped of MOP's verified 55 (58 claimed)**. Discrepancy resolved branch (b): the AQR construction tabs contain NO instrument list at all (Definitions cites the MOP 2012 paper only; Data Sources empty of instrument content) — they neither identify the 3 phantom instruments nor contradict Table 1 / Appendix A, which enumerate 55. Per the §3.3 pre-commitment the control runs on the verified 55 as a labelled §6.4 deviation; no agent picked a list. 6 confirmed missing from the package (FTSE/MIB, IBEX 35, Australia 3y, Aluminum, Nickel, Zinc). Minimum ≥40 all classes: PASS (49) — Equities 7, Bonds 12, Commodities 21, FX 9. Data verification log written BEFORE any signal was computed. Panel-entry rule (§3.4): genuine futures launch only, never backfilled; FX minors pinned from CFTC records (AUD 1986-12-02, NZD 1997-04-16, SEK/NOK 2002-03-22). Energy leg absent Jan 1985–Jun 1986 (HO1 first panel data 1986-07-02). Signal — trailing 252-trading-day return sign on raw closes at month-end, monthly rebalance first trading day. Costs — Hurst, Ooi & Pedersen (2017) Exhibit B1 schedule from the package's cost panel (pre-1993 equities 34 bp / bonds 6 bp / FX 18 bp / commodities 58 bp; 1993–2002 11/2/6/19 bp; from 2003 6/1/3/10 bp). Sizing — #87's stack exactly, **with the gross cap ENFORCED in code** (B/#87 stated it but did not enforce it — B realised 508.08% gross; A binds at ~every rebalance, realised max gross 159.28%). $10k, window 1985-01-01 → 2009-12-31, OOS from 1987-04-21, 9 blocks. Judged under Protocol W + Ruler v2 + fragility V1–V6 + bootstrap 95% CI (10,000 resamples, seed 42).

**Results — A1-Hurst: FAIL 5/9, NULL, −38.11% (−$3,811.37), 11,146 trades, t = −1.9462, CI [−0.1233%, +0.0004%], DD −67.48%, HHI 0.0005, episode 0.1444, blocks 6/9, F = 0.** Checks: 1 return ✗, 2 beats-random ✓ (seed 42 −105.63%; median −110.71%), 3 beats-B&H ✗ (non-binding; B&H +136.03%), 4 avg gross ✗ (+0.2325%/trade vs cost bar 0.3295%), 5 trades ✓, 6 DD ✗, 7a HHI ✓, 7b episode ✓, 8 blocks ✓, 9 t ✗. Costs $13,416.35. Per class: Equities +$59.71, Bonds +$364.98, Commodities −$3,966.22, FX −$270.33. **§5.3 reading — VOID:** fail on return/t; the verbatim MOP construction does not reproduce the premium under period-correct costs, so A1 calibrates NOTHING about the gate. Timing is NOT voided (real −38.11% vs single-month-shuffle median −102.63%). **The cost basis decides A1:** the flat-0.05% line **PASSES 9/9 (+170.80%, t 6.7092, DD −7.67%, episode 0.0565)** — at modern costs the verbatim construction passes everything; at the costs it actually paid it loses 38%. The monthly roll is the mechanism: 11,146 rolls at a 0.33% mean round-trip cost.

**Results — A2-Hurst: FAIL 8/9, NULL, +172.29% (+$17,229.23), 1,170 trades, t = 6.2743, CI [+2.98%, +5.63%], DD −8.46%, HHI 0.0059, episode 0.3080 (the ONLY failing binding check), blocks 9/9, F = 0.** Checks: 1 ✓, 2 ✓ (seed 42 −53.15%; median −77.65%), 3 ✓ (beats B&H +136.03%), 4 ✓ (avg gross +4.6446% vs cost bar 0.3674%), 5 ✓, 6 ✓, 7a ✓, **7b ✗**, 8 ✓, 9 ✓. Fragility V1–V6 all 8/9. Costs $1,893.69. Per class: Commodities +$10,827.87, Equities +$3,282.50, Bonds +$1,675.03, FX +$1,444.03 — all positive; top markets CL1 +$1,193.62, HO1 +$1,123.71, LH1 +$1,065.39, CO1 +$1,041.38, QS1 +$1,004.29. Flat line also FAIL 8/9 (+188.62%, t 6.7327, episode 0.2839) — costs do NOT drive the A2 verdict. Timing is real: real +172.29% vs shuffle median −49.33% (p95 −24.07%) — the 12-month timing adds ~221pp over random timing; random-selection placebo −53.15% / −77.65% — the sizing stack alone is not the edge.

**§5.3 reading — A2 lands on the miscalibration-review row.** Literal C10 fails alone (0.3080), all other binding checks pass, AND (b)/(c) pass against the §5.4 anchor: real largest month 0.1059 / largest quarter 0.1291 WITH window-end exits (0.0697 / 0.1026 WITHOUT) vs the 12m block-shuffle anchor median 0.3921 / 0.4367, p95 2.821 / 3.2714 (200 shuffles); the 24m sensitivity agrees (median 0.436 / 0.4889, p95 3.4547 / 4.6523). The real shares sit BELOW the anchor median — the archetype's own persistence produces MORE month/quarter lumpiness than the real run. The episode itself (2001-01-01, 44 trades, +$5,305.90) is a broad cross-market set, not a single-market bet; HHI 0.0059 passes easily — the same split #87 showed. This licenses a **RULER REVIEW of C10's definition/bar for always-invested multi-hold systems** — not a verdict change, not a re-score of #87 or any past verdict. The review is the user's decision (§8 item 3). Caveat for the review: the §5 temporal bars fail on one dimension — largest asset-class share, Commodities 62.85% vs the 50% bar (all four classes positive, but the book's P&L is commodity-carried). The §5.3 rows are written in terms of (b)/(c) and the literal C10, so the row applies as written — the review should weigh the asset-class concentration alongside it.

**Supplementary diagnostics (§6.5): SG Trend Index — FETCHED from the package, 1999–2009 only** (ships from 1999-12-31; never extrapolated). Total +120.4%, largest month Dec 2000 +14.41% (share 0.1197), largest quarter Q4 2000 +33.0% (share 0.2741) — the live index is as lumpy or lumpier than the control (A2: 0.1059 / 0.1291); directional evidence trend-following is lumpy by nature. **AQR TSMOM factors — FETCHED and verified** (300 months 1985–2009): cum +5,402.77%, Sharpe 1.41, max DD −15.15%, t 7.06, blocks 9/9; by class EQ +12,302.29%, FI +5,954.45%, CM +2,513.77%, FX +2,299.28%. Applicable checks: 1 ✓, 2 ✓ (random-sign placebo median −26.71%), 6 ✗ (DD −15.15% vs 15% bar, marginal by 0.15pp), 8 ✓, 9 ✓; checks 4, 5, 7 NOT APPLICABLE. Original-paper-data cross-check +5,660.79%. The documented premium is real in its own window; the DD fail is the §5.3 DD/block partial reading; it says NOTHING about the concentration half.

**Disclosures:** (1) Gross cap enforced (A) vs B's 508.08% realised — A runs at materially lower leverage; A2 still earned +172%. (2) Random baselines below −100% (A1 randoms −102% to −140%): the engine sizes targets on starting capital with no bankruptcy stop, so a losing random book can go negative — same mechanics for real and random, like-for-like. (3) Denominator caveats (F-12 family): A1's asset-class share is 104.05% (pooled −$3,811 with positive classes), and A1's block-anchor comparison is not robust (shuffled |pooled| 2.7× the real's); A2's anchor comparison is conservative in the opposite direction (shuffled |pooled| ~3.5× smaller) and the conclusion survives it. (4) No engine bug found in the A run; judging functions are #87's verbatim, with the rate-array, gross-cap and roll adaptations documented in the script. One pre-run fix: AQR diagnostic header offsets and check 2's null (random-sign, not time-shuffle — a time-shuffle is degenerate for cum returns).

**Interpretation:** (1) A2 answers the question Control A was built for — the gate CAN say yes to 8 of 9 checks on a real, documented premium in its own window, failing only the literal C10 while the cleaner measures pass and sit below the block-shuffle median: the miscalibration-review row. #87's NULLs stand under the ruler as written. (2) A1 is void, and its void is informative — verbatim MOP reproduces at modern costs (flat line 9/9) but not at the costs it actually paid; the premium reproduces under hold-until-flip (+172%) but not under monthly rolls (−38%) on identical signals, sizing and costs. (3) The A1/A2 gap is NOT the B question: B (hold-until-flip, 2010–2026) was VOID on t = 0.0068; A2 (hold-until-flip, 1985–2009) is a strong non-void replication (t 6.27, timing +221pp) — the premium was real in the paper window and weak in B's window; the gap is window/decay, not construction. (4) The concentration question from #87 is answered in one direction: the episode/temporal bars ARE the binding constraint on an always-invested multi-hold book even when everything else passes — but the block-shuffle anchor says the lumpiness is the archetype's own persistence, not excess clustering. Whether the bar or the archetype gives way is the review's question. **No second-window validation triggered. No contributor-bar case arises (no book exists).** Files: `control_a/run_control_a.py`, `control_a/verify_data.py`, `control_a/data_verification_log.md`, `control_a/data/data_verification.json`, `control_a/data/aqr_tsmom_monthly.xlsx`, `control_a/data/aqr_tsmom_original.xlsx`, `control_a/results/control_a.md` / `control_a.json` / `control_a_trades_A1-Hurst.csv` (11,146 OOS trades, tagged A1-Hurst) / `control_a_trades_A2-Hurst.csv` (1,170 OOS trades, tagged A2-Hurst), `control_a/run.log`, `control_a/PROGRESS.md`. Positive control, variant A, of the arsenal; zero admitted weapons, no provisional leads outstanding.

## Test #86 — Text/informational edge: LLM leg (Muse Spark 1.3, S&P 100 8-K filings): VOID — placebo, Gate W 9/9, t = 2.71

**The LLM leg, pre-designed in §4.2 before any numbers existed; run by user decision 2026-11-29 ("Run the full leg with Muse tokens") after the dictionary leg #85 landed FAIL — NULL.** Design §8 amendment (written before any scoring): Meta Model API path NOT used — full leg on Muse tokens, Muse Spark 1.3 scored by the run agent's own tokens, $0 cash, ~60M tokens. Same 9,297 filings, same verbatim §4.2 prompt, same anonymisation (v3, residuals 0), same rule (|LLM| ≥ 0.25, 5-day hold, $1,000 notional, max 10 concurrent, 0.05% costs), same judging (Protocol W + Ruler v2), same placebos, plus the stratified recognizability check (cut committed in `test86/run_log.md` before any analysis). Scoring: 9,219 unique texts in 185 batches of 50, every batch verified on disk (count/order/range); merged into `llm_scores.jsonl` (9,297 rows; 78 GOOG/GOOGL duplicates share one text/score each). Mean LLM +0.0971; 2,691 filings with |LLM| ≥ 0.25 — **2,204 long / 487 short (82% long)**, the mirror image of the dictionary leg (mean −0.1674, 74% short).

**Results — VOID, placebo (1,267 OOS trades):** pooled OOS **+55.45%** (+$5,545.15), avg net +$4.38 (+0.438%), avg gross +0.488%, win 53.0%, PF 1.23, best +$301.95, worst −$313.26, t **2.71**, bootstrap CI [+0.124%, +0.749%], DD −11.30%, Sharpe 0.93 (diagnostic). Initial history (741 trades) **−14.11%, t −0.82** — the same rule loses in 2020–2022-04. Trades all window 2,008; skips dedup 22, pyramiding 71, concurrency 589. OOS trades 1,070 long / 197 short (84% long). **Gate 9/9 binding** (return, beats random seed-42 −29.65% / 5-seed median −11.06%, gross > cost, trades, DD, HHI 0.0028, episode 13.77%, blocks 7/9, t) — but B&H +70.34% (non-binding) is NOT beaten, and fragility **F = 1** (V1 0.30% costs flips the verdict: +23.78%, t 1.16). Temporal all pass: largest month 16.78% (2022-10), earnings-season share **49.69%** (under the 50% bar by 0.31pp), 55 distinct months, Item 2.02 share **91.38%**. **Placebo voids it on BOTH triggers:** median placebo **+28.53%** (51.5% of true; bar 50%) and placebo t ≥ 2.0 in **27.0%** of perms (bar 5%). Stratified check survives both cuts (primary remainder +57.84%, t 3.16, excess 33.73% vs full 26.92%; secondary +55.21%, excess 27.96%) — the excess is not carried by the most distinctive filings, but the void rule has no excess escape clause.

**Interpretation:** (1) First test in the arsenal to pass the gate 9/9 and be voided by its own placebo — the gate pass is real arithmetic and it does not matter. (2) The mechanism mirrors #85 in reverse: the LLM scores skew positive and the rule fires long 82–84% of the time into a bull market; the shuffle preserves the long bias and real entry dates, so it banks +28.53% on market direction alone. (3) The initial-history window is the tell — the rule wins when the market rises, loses when it doesn't: market-direction carry wearing a filing-sentiment costume. (4) Per §6.3 a VOID is not a pass, so no second-window validation with a different model is triggered and nothing is admitted. **The informational lens stays closed as #85 left it (0-for-4 structures); #86 is VOID — placebo, not a fifth structure fail and not a pass.** Disclosure: the long-only eq-wt-index random diagnostic in the result file (+1,502.33%) compounds overlapping 5-day returns and is arithmetically meaningless; disregarded — the valid benchmark is eq-wt B&H +70.34%. Files: `test86/text_edge_86.md` / `.json` / `text_edge_86_trades.csv` (all 1,267 OOS trades with net $, CIK, Items, dict + LLM scores), `llm_scores.jsonl`, `step4_llm.py`, `run_log.md`, `PROGRESS.md`, `manifest.json`, `batches/` + `scores/` (185 verified). Test #86 of the arsenal; zero admitted weapons, no provisional leads outstanding.

## Test #88 — Factor premia at breadth (value B/M, quality ROE, low-vol; S&P 500, 2010–2026): FAIL — NULL in both variants (F-a 8/9, F-b 6/9); low-vol leg passes 9/9 but is market beta

**Pre-registered in `design/factor_breadth_preregistration.md` (§8 user-approved 2026-11-29, "Approve all as recommended — run it"). Run once, no tuning after seeing numbers.**

**Design:** Universe — S&P 500 as of 2010-01-01, membership frozen, reconstructed from the Wikipedia revision 335120317 (2009-12-31) with 6 boundary corrections (roster 500). Signals — value = book-to-market (EDGAR `StockholdersEquity` / shares × price), long top decile / short bottom decile; quality = ROE (`NetIncomeLoss` / book equity), long top / short bottom decile; low-vol = trailing-63d realised vol, LONG-ONLY lowest decile. Monthly rebalance (first trading day, on the close), 1-month holds, 0.05% costs on net weight change, equal weight within deciles. Point-in-time: only EDGAR facts with `filed` date strictly before the rebalance; 10-K must be filed within 15 months. Sizing — no performance-based sizing (ARGUS ban); per-sleeve 10% vol target + portfolio 10% vol target (both clamped [0.25, 2.0]); hard caps (single-name ≤10% of sleeve, sleeve ≤50% of risk budget, portfolio gross ≤150% enforced at the rebalance); stand-down halve at −10% / cash 20 days at −15% (portfolio level only). Variants — F-a equal-risk thirds (value 1/3, quality 1/3, low-vol 1/3); F-b 50/50 value/quality. $10k, window 2010-01-01 → 2026-11-27, OOS from 2012-05, 9 blocks. Judged under Protocol W + Ruler v2 + §5 temporal bars + §5.1 block-shuffle anchor + §6.5 placebos. Data verification log written BEFORE any signal was computed.

**Data (the hard part of this test):** Prices — Yahoo chart API, 335/500 names with valid bars (165 failed, almost all acquired/delisted tickers Yahoo dropped; 118/335 have ≥1 split). Facts — EDGAR companyfacts, 3 tags, 495/500 CIKs (5 fail, all 404: ACS, BDK, MIL, JAVA, RX). Qualifying panel at entry: **317 names** (≥ 300 minimum — NOT blocked). Mean qualifying names/month: value 257, quality 251, low-vol 298. Three entry-filter corrections, all pre-signal and documented in the engine and the verification log: (1) shares from the latest filing (10-K or 10-Q) before 2010-12-31, not a 10-K before 2010-07-01 (which excluded ~104 names on tagging/timing artifacts); (2) the market-cap price is the ACTUAL traded price — Yahoo's close is split-adjusted, so it is multiplied by the cumulative split factor after 2010-01-04 (NVDA: 40x — a $10B company read as $262M without this); (3) 39 names re-resolved to their 2010 CIK via efts display-name matching (the SEC ticker files give the CURRENT CIK, but Google 1288776 → Alphabet 1652044, Alcoa 4281 → Alcoa Corp 1675149, DuPont 30554 → DuPont de Nemours 1666700, plus wrong-CIK picks BBT, CPWR, EP, KG, SII, XOM, XRX corrected) — facts merged across the 2010 CIK + current CIK. Fama-French benchmark: HML cum −19.53% (2010–2026), RMW cum +26.55%.

**Results — FAIL, NULL (powered), both variants:**
- **F-a: 8/9, +55.04% (+$5,505), t = 3.76, 24,145 trades.** Fails check 2 (beats random seed-42: real +55.04% vs random +56.31% — a random decile selection through the identical sizing stack earned MORE) and the §5 sector bar (Financials 63.5% > 50%). Passes t, DD −8.33%, HHI 0.0002, episode 12.67%, blocks 8/9. Fragility F=1 (V6 random-median flips it to 9/9 PASS — fragile on the random seed). Month (12.67%) and quarter (16.24%) shares sit WITHIN the 12-month block-shuffle distribution (median 0.120 / p95 0.151; quarter median 0.148 / p95 0.184) and the 24-month sensitivity agrees — the month/quarter lumpiness is consistent with the archetype's persistence, not a clustering finding. The §5 failure is the SECTOR bar, which the block-shuffle does not anchor.
- **F-b: 6/9, +11.59% (+$1,159), t = 0.76, 18,720 trades.** Fails check 2 (beats random: real +11.59% vs random seed-42 +11.98%), check 7b (episode 48.67% — the largest episode is 2020-04-01, +$564, driven by APA +$226 in the COVID-crash month), check 9 (t=0.76, CI [−0.08, 0.19]), and the §5 bars (month 48.67%, quarter 53.6%, sector 299% — a denominator artifact of the $1,159 pooled total). Month/quarter shares sit within the block-shuffle p95 (month 0.487 vs p95 0.885; quarter 0.536 vs p95 1.025), so per §5.1 the clustering goes to review, not vindication — but the literal C10 and the t-stat fail on their own terms. Fragility F=0 (robustly a fail).
- **Per-leg:** value FAIL NULL 6/9, +15.13%, t=0.74, 9,514t, DD −19.59%, episode 37.06% — carried entirely by Financials (+$6,136 of +$1,317 pooled; every other sector loses); VOID on the time-shuffle placebo (real +15.13% < shuffle median +16.84%). Quality FAIL NULL 3/9, −4.16%, t=−0.80, 9,206t, DD −24.46%, episode 258% — loses money outright; VOID on the placebo (real −4.16% < shuffle median −2.80%). Low-vol PASS 9/9, +147.98%, t=10.04, 5,425t, DD −14.80%, episode 9.45%, blocks 9/9 — BUT its return is IDENTICAL to the time-shuffle median (+147.98% = +147.98%) and it underperforms the equal-weight benchmark by 259pp (+148% vs +407%): the low-vol selection adds ~0 over a random long-only decile; the leg is a low-beta market proxy, not a premium. It does NOT earn paper.
- **A1 ablation:** random signals through the identical sizing stack MATCH or BEAT the real portfolio in both variants on seed 42 — the sizing stack, not the signal, is doing the work (the ARGUS outcome, in factor form).
- **FF divergence:** HML was −19.53% in-window while the value leg was +15.13% (construction + Financials concentration); RMW was +26.55% while the quality leg (ROE) was −4.16% (ROE is not a substitute for operating profitability). Neither divergence overturns the gate verdict.

**Interpretation:** (1) Value (B/M) at breadth does not work in this window — it fails DD, episode, and t-stat, is VOID on the placebo, and its return is a Financials bet. (2) Quality (ROE) at breadth does not work — it loses money and fails 6 of 9 checks. (3) Low-vol at breadth is market beta, not a premium — it passes the ruler 9/9 but the signal adds nothing and it lags the benchmark by 259pp. (4) The combined factor portfolio does not beat random selection in either variant. (5) Breadth does not fix time-clustering: even with 317 names and 24,145 trades, returns concentrate in Financials (F-a 63.5%) and in single months (F-b April 2020, 48.7%). **The factor-premia lens (value, quality, low-vol at breadth, 2010–2026) is closed as tested.** A different construction (operating profitability instead of ROE; a different universe or weighting) is a new hypothesis, not a re-test of this one. **No second-window validation triggered. No contributor-bar case arises (no book exists).** Files: `factor_breadth/run_factor_breadth.py` (engine), `factor_breadth/fetch_prices.py`, `factor_breadth/fetch_facts.py`, `factor_breadth/data_verification_log.md`, `factor_breadth/results/report.md` / `numbers.json` / `trades_F-a.csv` (24,145 trades) / `trades_F-b.csv` (18,720 trades), `factor_breadth/data/` (roster, CIK maps, facts, prices, splits, FF data), `factor_breadth/PROGRESS.md`. Test #88 of the arsenal; zero admitted weapons, no provisional leads outstanding.

## Test #89 — Two-sleeve portfolio: MOP trend (A2) + defined-risk put-write (#84 × 1/6), one $10k book, 2015–2024: FAIL — NULL, 6/8; vol sleeve is the first CONTRIBUTOR, trend sleeve is NOT A CONTRIBUTOR

**Pre-registered in `design/portfolio_test89_preregistration.md` (frozen 2026-11-30). Run once, no tuning after seeing numbers.** **Design:** $10,000 split 50/50 — sleeve T: Control A2 construction verbatim (MOP 12-month trend, hold-until-flip, Hurst costs, 10% vol target, 150% gross cap enforced, stand-down on the sleeve's own equity) on the 49 mapped futures, window 2015–2024 with warm-up 2013–2014; sleeve V: test #84 construction verbatim (vertical put spreads, short 30-delta / long 10-delta, SPY+QQQ+IWM, #73 calendar, $0.65/leg commissions) with Deviation D-1 — 1/6 spread per underlying per month, preserving #84's spreads-per-dollar density exactly on its $5k half (the literal 1-spread reading would have put −261% of the sleeve on the 2022-05 episode and is rejected in the design). Combined gross cap 150% ($15,000) enforced at rebalance (vol fixed by calendar, trend scaled); 9 blocks [14,14,14,13,13,13,13,13,13]; judged under Protocol W + Ruler v2 with the frozen portfolio adaptations; contributor bar (§7, first use) — trade-level sign-flip bootstrap, 1,000 flips, seed 42, pass iff real book t > p95 of flipped. Timing placebo diagnostic only (no void rule). Data verification log written BEFORE any signal was computed.

**Data (verification passed, no deviations):** 49/49 mapped, all in-panel from 2015-01-01, Hurst post-2003 tier exact (6/1/3/10bp), warm-up 2013–2014 available; SPY/QQQ/IWM Parquet 2015–2024 + underlying prices present; calendar assertion 120 pairs/underlying, identical across underlyings and identical to #84's (282 OOS + 68 history + 10 skips = 360). Vol sleeve cross-check: the 282 OOS full-spread nets match #84's saved trades to the cent — verbatim replication.

**Results — FAIL, NULL (powered, 1,229 trades):** pooled **+40.24%** (+$4,024.21), **t = 2.3084** (bootstrap CI [+0.0043%, +0.0601%]), **1,229 trades** (879 trend + 350 vol), **DD −30.30%** (2022-06-16), HHI 0.0033, episode 43.27% diagnostic, blocks 7/9, fragility **F = 0** (all six variations also FAIL — a robust fail). **Passes:** return, beats random (+40.24% vs seed-42 +35.27%; 5-seed median +35.71%), check 4 both sleeves (trend avg gross 0.1995% > bar 0.1220%; vol avg net +$11.29/trade > 0), trades, blocks, t. **Fails:** check 6 DD −30.30% vs 15%; check 7 concentration — largest month **35.49%** (2022-05, −$1,238.00), largest quarter **55.91%** (2022-Q2, −$1,950.53), ex window-end. Check 3 non-binding passes both lines (cash 0%; eq-wt B&H +38.43%, beaten by 1.81pp). §5 temporal bars: 119 months with trades; top-3 months combined share 97.05% ex window-end (2022-05, 2022-02, 2022-06 — all losses, all vol); largest asset class **Options 113.31%** ex window-end — FAILS the 50% bar (Options +$3,953.09 of $3,488.71 pooled ex window-end; trend ex window-end −$464.38).
- **Per-sleeve:** trend +1.42% on $5k (879t, t = 0.208, DD −18.27%) — A2's construction is flat in the fresh window, and its entire +$71.20 rides on the 49 window-end force-closes (+$535.58; the other 830 trades net −$464.38). Vol +79.06% on $5k (350t, t = 2.3227, DD −49.15%, episode 55.07%) — #84's % economics reproduced exactly at 1/6 scale, same 2022-05 episode (6 trades, −$2,176.94).
- **Concentration adjudication (§2.3):** anchor ran (12m + 24m, 200 shuffles each, 0 excluded by guard). Both exceedances are > 5pp (month +10.49pp, quarter +15.91pp), so they fail regardless of the anchor — yet both shares sit WITHIN the anchor distribution (12m month median 30.23%/p95 36.93%; quarter median 46.53%/p95 56.67%; 24m agrees). The anchor medians sit above the fixed bars: the lumpiness is archetype-typical, the exceedance is too large — a review input for the ruler, not a verdict change.
- **Contributor bar (§7, first use):** correlations recorded before the gate verdict — trend-vs-book 0.0607, vol-vs-book 0.9702, trend-vs-vol −0.1828. Sign-flip bootstrap: **trend NOT A CONTRIBUTOR** (real t 2.3084 vs flipped p95 2.6008; flipped median 2.28 — flipping trend trades barely moves the book's t); **vol CONTRIBUTOR — portfolio-only, never alone** (real t 2.3084 vs flipped p95 1.7661; flipped median 0.07 — flipping vol signs destroys the t). Leave-one-out: without vol +0.71%, t = 0.208, DD −9.61%, 6/8; without trend +39.53%, t = 2.3227, DD −32.70%, 5/8 (fails beats-random — vol alone +39.53% vs random vol +43.66% — DD, concentration).
- **Timing placebo:** real +40.24% vs shuffle median +39.89% (p5 +32.76%, p95 +50.09%) — flag does not fire; timing adds 0.35pp, i.e. essentially nothing. The return is the vol sleeve's carry.
- **Fragility:** V1 (0.30% one-way trend costs; vol +$30/full spread) 3/8, +15.00%, t = 0.86; V2 6/8, +41.32%, t = 2.37; V3–V6 all 6/8. F = 0. Combined gross cap bound at 0 rebalances (max combined gross $10,707.32, 2024-09-19); sleeve cap bound at 116.

**Interpretation:** (1) The rescue hypothesis is ruled out in the strong form: the portfolio did not fix what the standalone bar caught, because the standalone failures were not diversification failures — #84's DD and episode are the same 2022 event, which survives pooling intact at 1/6 scale, and A2's construction has no edge in this window (t = 0.21, flat in two fresh windows running). (2) The beats-random pass is carried by the trend sleeve losing less than random trend (+0.71% vs −8.39%) while the vol sleeve LOSES to its own random (+39.53% vs +43.66%) — the #84 pattern, unchanged by pooling. (3) The §5.3 reading is COMPOUND — DD and concentration fail together (blocks pass 7/9), read dimension by dimension. (4) The contributor bar's first use draws the cleanest line: the vol sleeve is a contributor and the trend sleeve is not — any future portfolio on these two sleeves would be a vol-premium book with a trend passenger. **No second-window validation triggered.** The vol sleeve's CONTRIBUTOR label earns nothing on its own — portfolio-only deployment, never alone. Files: `portfolio_test89/run_portfolio_test89.py` (engine), `portfolio_test89/verify_data.py`, `portfolio_test89/data_verification_log.md` (+ `data/data_verification.json`), `portfolio_test89/results/report.md` / `numbers.json` / `contributor_correlations.json` / `trades_pooled.csv` (1,229 trades) / `trades_trend.csv` (879) / `trades_vol.csv` (350), `portfolio_test89/run.log`, `portfolio_test89/PROGRESS.md`. Test #89 of the arsenal; zero admitted weapons, one CONTRIBUTOR (vol sleeve, portfolio-only), no provisional leads outstanding.

## Test #90 — Post-earnings announcement drift (PEAD): long top-quintile / short bottom-quintile day-0 reactions, 20-day hold, S&P 100 8-K Item 2.02: VOID — placebo, Gate W 7/9, t = 1.54

**The first event-driven PRICE test in the arsenal (the #85/#86 work tested filing TEXT). Pre-registered in `design/pead_test90_preregistration.md` (frozen 2026-11-30). Run once, no tuning after seeing numbers.** **Design:** Universe — S&P 100, same list as #85/#86 (101 tickers). Events — 8-K Item 2.02 filings from the existing corpus index (no new EDGAR fetch, no earnings-calendar API, no price-inferred dates). Surprise — market-adjusted day-0 return vs SPY, day 0 = first trading day on/after the acceptance datetime (ET); entry at the open of the next trading day; quintile thresholds = trailing-12-month 20th/80th percentiles of Item 2.02 surprises (min 40 events), long ≥ 80th / short ≤ 20th. Hold 20 trading days (exit close of E+19), $1,000 notional per position, max 10 concurrent (rank by |surprise| if slots bind), 0.05% round-trip costs, dedupe same-CIK < 30 days (keep earliest), no pyramiding. Warm-up 2020 (no trades), trading 2021-01-01 → 2026-10-31, last tradable event 2026-10-01. Judged under Protocol W + Ruler v2 (9 binding checks + §6.1 month breadth ≥ 12), fragility V1–V6, bootstrap 95% CI (10,000 resamples, seed 42), surprise-shuffle placebo (200 perms, seed 42, void rule §7.5). The earnings-season-week bar is NOT applied (§6 — inapplicable by construction). Data verification log written BEFORE any signal was computed.

**Data (verification passed, no block):** 9,297 filings, 2,875 Item 2.02 (per year 417/410/420/415/414/414/385 — exact match to design), 101 tickers / 101 CIKs, dedupe load 162 (exact), 43.3% accepted after 20:00Z (design stated 42.8% approx). Prices: 102 CSVs, SPY 2019-12-02 → 2026-11-13, 1,748 sessions, no internal gaps, no missing OHLC; short-coverage files confirmed genuine launches (GEV 2024-03-27, PLTR 2020-09-30, SNDK 2025-02-13). Split spot-checks clean: AAPL 2020-08-31 +3.39%, NVDA 2024-06-10 +0.75% (no split-jump anomaly). Quirks recorded, not blocking: XOM listed twice in universe.json with two CIKs; GOOG/GOOGL share CIK 1652044 (dedupe per CIK applies across both classes, as written).

**Results — VOID, placebo (417 OOS trades):** pooled OOS **+28.50%** (+$2,849.90), avg net +0.683%/trade, avg gross +0.733%, t **1.54**, bootstrap CI [−0.168%, +1.557%], DD −11.42%, Sharpe 1.54 (diagnostic). **Gate 7/9** — passes return, beats random (seed-42 −13.79%; 5-seed median +10.92%, though seed 2024 random reaches +38.90%, t 2.13), gross > cost, trades, DD, blocks 5/9, month breadth 67; **fails check 7 concentration** (HHI 0.0095 passes, but largest month-close share 37.28% vs 25% and largest quarter-close share 46.88% vs 40% — exceedances +12.28pp and +6.88pp, both > 5pp, so not marginal and the §2.3 anchor is correctly not run; the lumpiness is Q2 2025, $1,336.04 of $2,849.90, and May 2025, $1,062.49) and **check 9 t = 1.54**. Episode 40.79% (diagnostic), top-5 13.13%. Fragility **F = 0** (all six variations also fail the gate — a robust non-pass). Blocks: B1 −1.57%, B2 +2.80%, B3 +12.26%, B4 −6.24%, B5 −3.23%, B6 +7.27%, B7 +8.76%, B8 −1.48%, B9 +9.93%. After-close split (diagnostic): before 16:00 ET 341 trades +$2,669.19; after 76 trades +$180.71 — the after-close (pre-news-noise) leg contributes almost nothing. Skips: below quintile 1,328, no slot 514 (slot cap binds hard), warm-up 349, after last tradable 66, trailing < 40 39, deduped 162. **Placebo voids it on BOTH triggers:** median placebo **+17.40%** (61% of true; bar 50%) and placebo t ≥ 2.0 in **11.5%** of perms (bar 5%).

**Interpretation:** (1) Second test in the arsenal to be voided by its own placebo after passing most of the gate (#86 was the first) — the gate outcome is real arithmetic and it does not matter: per §7.5 a void is neither a pass nor a fail, so PEAD is NOT closed as a lens by this run and no NULL finding is licensed. (2) The mechanism is visible in the saved trade list: the traded events' 20-day post-earnings windows drift UP on average (mean +1.44% if long, −0.65% if short); longs made +$3,572.65, shorts lost −$722.66, and an all-long version of the same events would make +$5,791.24. The surprise ranking helps both legs only modestly (longs +1.74% vs +1.44% all-long; shorts −0.30% vs −0.65% all-short) — the bulk of the return is the long leg riding the event set's upward drift, which the shuffle preserves and therefore reproduces. Event-direction carry wearing a surprise-rank costume, the #86 shape in price form. (3) A redesign would have to separate ranking from drift — e.g. a market-neutral construction that removes the event set's mean drift, or a surprise measure that is not confounded with it — that is a new pre-registration, not a re-run of this one. **No second-window validation triggered (void, not a pass). No contributor-bar case arises (no book exists).** Files: `pead_test90/run_pead_test90.py` (engine), `pead_test90/data_verification_log.md`, `pead_test90/results/report.md` / `numbers.json` / `trades.csv` (417 trades, per-trade net $ and net %) / `events.csv` (all 2,875 Item 2.02 events with surprise, thresholds, traded/skipped status and reason), `pead_test90/PROGRESS.md`. Test #90 of the arsenal; zero admitted weapons, no provisional leads outstanding.

## Test #91 — PEAD redesign: drift separation by cross-sectional demeaning: FAIL — NULL, Gate W 6/9, t = 0.51

**The redesign of #90 (VOID — placebo), same base, ONE variable changed: the drift separation. Pre-registered in `design/pead_test91_preregistration.md` (frozen 2026-11-30). Run once, no tuning after seeing numbers.** **Design:** Universe — S&P 100, same list as #85/#86/#90. Events — reuse `pead_test90/results/events.csv` (all 2,875 Item 2.02 events with surprise and thresholds); no new EDGAR fetch. Surprise, quintiles, hold, sizing, slot cap, costs, dedupe, blocks — #90 verbatim (trailing-12-month 20th/80th percentiles, min 40; 20-trading-day hold; $1,000 notional, max 10 concurrent; 0.05% costs; $10k capital; 30-day dedupe; no pyramiding; trading 2021-01-01 → 2026-10-31; 9 fixed blocks). **Drift separation (mechanism chosen, §2): (a) cross-sectional demeaning — CHOSEN; (b) market-hedging with SPY — REJECTED** (removes only market beta while the event set's drift may exceed the market's drift over the same windows, so a fail under (b) would not rule out the confound). Cohort = all deduped-kept events announced in a calendar month of day0 with a computable 20-day long return (entry open → exit close); cohort mean m = mean of those returns. Per-trade gross demeaned % = direction × (r − m), net = gross − 0.05% costs; pooled P&L is the sum; t-stat on mean per-trade net demeaned return; max drawdown on the demeaned MTM equity curve. With equal-weighted legs the demeaned pooled P&L equals the long/short spread P&L a balanced book would earn — the demeaning enforces the neutrality the #90 slot cap broke. Demeaning is a judging-time measurement adjustment, not a signal input (no trade decision depends on any cohort mean). Judged under Protocol W + Ruler v2 (revised C10 in force), fragility V1–V6, bootstrap 95% CI (10,000 resamples, seed 42), surprise-shuffle placebo on the DEMEANED returns (200 perms, seed 42, both void triggers). A pass earns Protocol L second-window validation only; paper only after that. A fail or void here closes PEAD as a lens.

**Data (verification passed, no block):** events.csv re-verified from disk — 2,875 rows, 2,713 kept, 162 deduped, 417 traded, skip reasons identical to #90. Price files: 102 CSVs, SPY calendar intact (2019-12-02 → 2026-11-13). 20-day-return computability: 2,663 / 2,713 kept events computable; the 50 that are not are all late-October-2026 events whose exits fall past the price data (no missing bars). All 82 cohort months (2020-01 → 2026-10) non-empty; smallest cohorts 6 events (June months, earnings seasonality); all 417 traded events computable. Cohort means range −15.58% to +10.68% (mean of monthly means +1.51%); mean cohort mean over traded events +1.30%.

**Results — FAIL, NULL (417 OOS trades, trade set identical to #90's):** pooled OOS demeaned **+8.90%** (+$890.12), avg net +0.213%/trade, avg gross demeaned +0.263%, t **0.51**, bootstrap CI [−0.606%, +1.035%], DD −21.40%, Sharpe 0.51 (diagnostic). **Gate 6/9** — passes return, beats random (seed-42 −30.77%; 5-seed median +2.07%), gross > cost, trades, blocks 6/9, month breadth 67, benchmark vs cash 0% (+8.90% > 0%); **fails check 6 max DD −21.40%** (bar ≤ 15%), **check 7 concentration** (HHI 0.0099 passes, but largest month-close share 77.32% vs 25% and largest quarter-close share 106.52% vs 40% — exceedances far above 5pp, so not marginal and the §2.3 anchor is correctly not run; the shares exceed 100% / sit far above the bars because the demeaned pooled total is small, $890.12, so one quarter, Q4 2021 ($948.15), and one month, May 2025 ($688.23), dominate it — the denominator guard does not bind, |pooled| $890 ≥ $500, so the check is read as written) and **check 9 t = 0.51**. Episode 93.97% (diagnostic), top-5 13.84%. Fragility **F = 0** (all six variations also fail the gate — a robust non-pass). Blocks (demeaned): B1 −4.86%, B2 +2.95%, B3 +5.10%, B4 −7.14%, B5 −3.23%, B6 +4.73%, B7 +1.87%, B8 +0.00%, B9 +9.48%. After-close split (diagnostic, demeaned): before 16:00 ET 341 trades +$1,075.59; after 76 trades −$185.47. Long/short split (demeaned): longs 211 trades +$727.07; shorts 206 trades +$163.05. Raw-return context: mean 20-day long return r is +1.74% for long-traded events and +1.13% for short-traded events — the ranking separates the legs by only 0.61pp of raw return against a 1.30% mean drift. **Placebo is NOT void:** median placebo demeaned return −1.85% (vs true +8.90%) and placebo t ≥ 2.0 in only 2.5% of perms (bar 5%) — the separation worked as a control (in #90 the median placebo was +17.40%, 61% of true); there is no drift artefact left for the placebo to reproduce, and the ranking still does not clear the bar. (Landing correction 2026-11-30: numbers.json said 5/9, counting binding passes only; the report table counts all nine ruler rows including the benchmark-cash pass, so 6/9 — verdict unchanged.)

**Interpretation:** (1) Powered fail (n = 417 ≥ 150): NULL — the surprise ranking carries no tradeable 20-day drift once the event set's mean drift is removed, at this power, on this design. The guardrail question is answered: #90's failure was NOT (only) the drift confound — removing the drift leaves t = 0.51, a return of +8.90% that is one quarter's worth of P&L (Q4 2021 is 106.52% of the pooled total), and a 21.40% drawdown. **PEAD closes as a lens.** (2) The demeaning did what it was built to do — the placebo went clean and the pooled return fell from +28.50% to +8.90% as the drift came out — which makes the negative sharper, not softer: with the confound removed there is no edge left to find. (3) Caveat recorded, not a re-score: the frozen design's short leg is the linearised −(r − m); the true short return (entry/exit − 1) exceeds −r by a mean of 0.83pp per short trade (short-return convexity), so the linearised leg understates true short P&L — the verdict stands as run under the frozen design, which the spread identity requires. **No second-window validation triggered (fail, not a pass). No contributor-bar case arises (no book exists).** Files: `design/pead_test91_preregistration.md` (frozen design), `pead_test91/run_pead_test91.py` (engine), `pead_test91/verify_data.py`, `pead_test91/data_verification_log.md`, `pead_test91/results/report.md` / `numbers.json` / `trades.csv` (417 trades, per-trade net demeaned $ and net %) / `events.csv` / `cohorts.csv` (82 months, n and mean per month), `pead_test91/PROGRESS.md`. Test #91 of the arsenal; zero admitted weapons, no provisional leads outstanding.

## Test #92 — Pairs trading at breadth (up to 50 disjoint cointegrated pairs, S&P 500 317-name panel): VOID — placebo, Gate W 2/9, t = −0.47

**The breadth answer to the fitted-pairs 0-for-2 (Johansen + error-correction: BTC/ETH t = 2.06 but fails concentration and block consistency; AAPL/MSFT 0 trades; hedge ratio estimator-dependent — Johansen ~0.21–0.25 vs OLS ~0.80). Pre-registered in `design/pairs_breadth_test92_preregistration.md` (frozen 2026-11-30). Run once, no tuning after seeing numbers.** **Design:** Universe — #88's 317-name qualified set (S&P 500 as of 2010-01-01, prices + entry market cap ≥ $1B), reproduced by re-running #88's entry filter on its saved data; prices are #88's cached Yahoo closes, no new fetch. Pair formation — walk-forward at each of 9 OOS-block starts, trailing 504-bar window: (1) Engle–Granger ADF pre-screen on all 50,086 unordered pairs (more-negative orientation, t < −3.34, cap 500 most negative — computational screen only); (2) Johansen sequential trace at 99% (rank 1 only, β from first cointegrating vector, leg 1 = alphabetically-first ticker); (3) dual-estimator agreement screen |β_J − β_OLS|/max ≤ 0.50 — the direct answer to the hedge-ratio finding (Johansen 0.21 vs OLS 0.80 is a ratio of ~0.26 and fails this screen); (4) greedy disjoint book by trace stat, cap 50 pairs. No sector matching (policed by the §5 sector bar instead). Trading — spread log P1 − β log P2, β frozen per block; z on trailing 100 bars, enter |z| > 2.0, exit z-cross-0 or max hold 20 bars, force-close at block ends; per-pair notional $10,000/N_formed with hedge-ratio-weighted dollars (w1 = N/(1+β), w2 = Nβ/(1+β)) — a deliberate change from the fitted pairs' 50/50 split; costs 0.05% round-trip; gross ≤ 100% by construction. Window 2010–2026, OOS from 2012-04-19 (600-bar initial history), 9 blocks, $10k capital. Judged under Protocol W + Ruler v2 (revised C10 in force: literal C10 diagnostic only; binding concentration HHI + month/quarter close shares, denominator guard, §2.3 marginal-exceedance adjudication; §5 temporal bars; §5.4 block-shuffle anchor; §5.3 compound rule; fragility V1–V6) PLUS a pair-assignment-shuffle placebo (200 shuffles, void if real ≤ placebo median). A pass earns Protocol L second-window validation only; paper only after that.

**Data (verification passed, no block):** 317-name set reproduced exactly (317/335 with prices; the same 18 excluded by the entry market-cap filter as #88 §5); 336 price files; anchors SPY 2020-01-02 = 324.87, AAPL = 75.09 verified; vectorised EG-ADF matches `statsmodels.adfuller` to 0.0000 on synthetic pairs; Johansen sequential rank-99 returns rank 1/0/2 on known cointegrated/independent/stationary synthetic pairs with β ≈ 1.43 recovered. Panel 317 ≥ 300. One bug fixed before any verdict was delivered: an operator-precedence error in the HHI line crashed the run at the first metrics call (formations and trades unaffected); fixed and re-run once from the top, deterministic (identical formations, 3,225 trades).

**Results — VOID, placebo (3,225 OOS trades):** pooled OOS **−2.87% (−$287.18)**, avg gross +0.0126%/trade (cost bar 0.05%), avg net −0.0004%/trade, t **−0.47**, bootstrap CI [−0.20%, +0.12%], DD −11.00%, HHI 0.0010. **Gate 2/9** — passes trade count (3,225), drawdown; fails return, beats-random (seed-42 +3.03%, 5-seed median +2.95%), gross > cost, blocks 3/9, benchmark vs cash 0% (−2.87% < 0%); concentration not adjudicable (|pooled| $287 < $500 denominator guard — (b) 1.872, (c) 1.572, literal C10 episode 2.888, sector 1.458 are all denominator artifacts, reported as diagnostics only; the §5.4 anchor correctly not run; HHI 0.0010 passes its component bar but the check as a whole is not read). (Landing correction 2026-11-30: the report's 4/9 splits concentration into HHI + shares as two slots and counts the guarded shares as a pass; per design §6.2 check 7 is one check and is not read when the guard binds — verdict VOID unchanged.) Months with trades 175 (passes). Fragility **F = 0** (all six variations also fail — a robust non-pass). Blocks: only 1, 2, 5 positive (+$95.62, +$34.37, +$169.89). Formations: ADF-pass hits the 500 cap every block (screen saturated); Johansen rank-1 182–440; agreement screen removes only 4–33% (it was NOT the binding constraint); books 37–50 pairs, no block stood aside. Exit reasons: max-hold 2,543 (79%), z-cross 536 (17%) — the same shape as fitted pairs (spreads rarely revert to z = 0 within 20 bars), now at 3,225 trades instead of 94. **Placebo VOID:** pair-assignment shuffle median +0.66%, p95 +7.59%; real −2.87% at the 21st percentile. A1 seed-42 shuffle +3.05% vs real −2.87%.

**Interpretation:** (1) Third test in the arsenal to be voided by its own placebo (#86, #90) — a void is neither a pass nor a fail, so pairs at breadth is NOT closed as a lens by this run and no NULL finding is licensed. (2) The mechanism is the sharp part: the identical machinery on randomly paired names makes +0.66% (median) and on random entries +3.03%, while the cointegration-screened pairs lose −2.87% — in-sample cointegration selects pairs that mean-revert LESS out-of-sample than random pairs. The screen is anti-informative at this construction, not merely uninformative. (3) The guardrail question is answered in the negative direction but not as a NULL: the failure was not single-pair idiosyncrasy (it reproduces at breadth, 3,225 trades, same exit signature), yet the void bars the powered-NULL reading — a redesign would have to change the screen (persistence across consecutive formations, a spread half-life filter, a different cointegration concept), not the z-threshold or hold. That is a new pre-registration, not a re-run of this one. **No second-window validation triggered (void, not a pass). No contributor-bar case arises (no book exists).** Files: `design/pairs_breadth_test92_preregistration.md` (frozen design), `pairs_test92/scripts/run_pairs_test92.py` (engine), `pairs_test92/scripts/pairs_lib.py`, `pairs_test92/scripts/verify_data.py`, `pairs_test92/data_verification_log.md`, `pairs_test92/results/report.md` / `numbers.json` / `trades.csv` (3,225 trades, per-trade net $ and net %) / `formations.csv` / `books.csv` (430 formed pairs) / `equity_curve.csv`, `pairs_test92/PROGRESS.md`. Test #92 of the arsenal; zero admitted weapons, no provisional leads outstanding.

## Test #93 — Turn-of-month calendar effect (SPY, long-only, last trading day + first 3 trading days, 1993–2026): VOID — placebo, Gate W 8/9, t = 2.43

**The first calendar/seasonality test in the arsenal — no calendar test existed in the 99-entry index or ARSENAL.md (verified before building). Pre-registered in `design/turn_of_month_test93_preregistration.md` (frozen 2026-11-30). Run once, no tuning after seeing numbers.** **Design:** Universe — SPY only, full history 1993-01-29 → 2026-11-27 (the canonical index-level anomaly; the long window, not breadth, answers the power problem — ~300 same-window trades would share one market move and inflate the per-trade t). Window — canonical Lakonishok & Smidt: entry at the close of the second-to-last trading day of month m, exit at the close of the 3rd trading day of month m+1; 4-day hold, long-only, full $10,000 notional per trade, cash otherwise; costs 0.05% round-trip ($5/trade); gross 100% by construction (windows never overlap), inside the 150% cap. Protocol W: 600-bar initial history (OOS from ≈ 1995-06), 9 equal OOS blocks by entry date, $10k capital. Power stated pre-signal: expected ≈ 377 OOS trades vs ≈ 349 needed for 80% power at a 0.30% per-trade edge (σ ≈ 2.0%) — powered, above the 150-trade flag line. Judged under Protocol W + Ruler v2 (revised C10 in force: literal C10 diagnostic only; binding concentration HHI + month/quarter close shares, denominator guard, §2.3 marginal-exceedance adjudication; §5 temporal bars; §5.4 block-shuffle anchor; §5.3 compound rule; fragility V1–V6) PLUS a within-month time-shuffle placebo (200 shuffles, same sizing/costs/blocks, randomising only timing) with pre-registered void triggers V-1 (real ≤ placebo median), V-2 (median ≥ 50% of true), V-3 (placebo t ≥ 2.0 in ≥ 5% of perms). Sector bar not applicable (single instrument). A pass earns Protocol L second-window validation (pre-registered as the same rule on QQQ 1999-03-10 → 2026-11-27) only; paper only after that.

**Data (verification passed, no block):** SPY fetched fresh from the Yahoo v8 chart API, 8,516 bars 1993-01-29 → 2026-11-27, 0 null closes, raw Close only; anchors SPY 2020-01-02 = 324.87 exact, first bar 1993-01-29; overlap vs cached `factor_breadth/prices/SPY.csv` exact (4,274 bars, max |close diff| = 0.0); the 3 gaps > 4 days are legitimate closures (9/11, 2006 New Year weekend, Hurricane Sandy). Calendar-determined expected OOS trades 377 — realised exactly 377, no deviation. Skipped months (2, both at the edges, as pre-registered): 1993-01 (1 bar in the month) and 2026-11 (no December data).

**Results — VOID, placebo (377 OOS trades):** pooled OOS **+102.00% (+$10,199.93)**, avg gross +0.321%/trade, avg net +0.271%/trade, t **2.43**, bootstrap CI [+0.055%, +0.488%], DD −13.52%, HHI 0.0075, month-close share 7.78% (2002-08), quarter-close share 15.32% (2002-Q3), episode 7.78% (diagnostic; windows never overlap), top-5 gross 7.63%, months with trades 377. **Gate 8/9** — all eight binding checks pass (return, beats-random seed-42 −1.42% / 5-seed median +4.16%, gross > cost, 377 trades, DD, concentration as ONE check, blocks 9/9, t); check 3 benchmark fails (B&H SPY +1,245.63% vs strategy +102.00%), non-binding. Denominator guard does not bind (|pooled| $10,199.93 ≥ $500); the §5.4 anchor correctly not run (concentration passes outright). Fragility **F = 1** (V1 cost stress 0.30% flips to FAIL: pooled +7.75%, t = 0.18, DD −26.37%, blocks 4/9 — the edge is thin at 0.321% gross/trade; V2–V6 pass). Blocks all positive (B1 +$1,854.77 … B6 +$8.00 … B9 +$850.35). **Placebo VOID:** time-shuffle median +39.47%, p95 +100.75%; real +102.00% at the 95th percentile; A1 seed-42 +7.93%, t = 0.19. V-1 not triggered, V-2 not triggered (median is 38.7% of true, bar 50%), **V-3 TRIGGERED — placebo t ≥ 2.0 in 13.0% of permutations (bar 5%)**. (Landing correction 2026-11-30: the engine's first run printed 7/9 — the tally line counted only the eight binding checks and used `v is True`, which misses numpy bool_ values; fixed per the #92 precedent and re-run once from the top, deterministic — identical trades, random baselines and placebo, only `gate_score` 7/9 → 8/9 and `gate_checks` changed. Verdict VOID unchanged.)

**Interpretation:** (1) Fourth test in the arsenal to be voided by its own placebo (#86, #90, #92) — a void is neither a pass nor a fail, so calendar is NOT closed as a lens by this run and no NULL finding is licensed; the guardrail question (is the anomaly dead/arbitraged away in the modern window?) is NOT answered. (2) The mechanism: the anomaly is visible in the raw means (TOM days +0.081%/day vs +0.031% for other days; mean 4-day TOM return +0.321% vs +0.156% for all 4-day windows) and the real book beats the placebo median by ~62pp — but the binding t-test is not a timing test on this asset: random long-only 4-day holds clear t ≥ 2.0 in 13.0% of permutations because SPY drifts up over 31 years (mean 4-day return of ALL windows is +0.156%; expected t for a random book ≈ 1.5). The test as built cannot separate "the turn of the month is special" from "any 4 days in a rising market do well" — market drift wearing a calendar costume, the #86/#90 shape. (3) Even absent the void it would have been a fragile pass (F = 1 on the thin 0.321% gross edge), and the return is spread across all nine blocks, so the failure is the placebo's verdict on the instrument, not on the window. A redesign would have to be drift-neutral — e.g. long the TOM window and short the rest of the month, so the claim is about timing relative to the month itself. That is a new pre-registration, not a re-run of this one. **No second-window validation triggered (void, not a pass). No contributor-bar case arises (no book exists).** Files: `design/turn_of_month_test93_preregistration.md` (frozen design), `turn_of_month_test93/run_turn_of_month_test93.py` (engine), `turn_of_month_test93/verify_data.py`, `turn_of_month_test93/data_verification_log.md`, `turn_of_month_test93/data/SPY.csv` (8,516 bars), `turn_of_month_test93/results/report.md` / `numbers.json` / `trades.csv` (377 trades, per-trade net $ and net %) / `equity_curve.csv`, `turn_of_month_test93/PROGRESS.md`. Test #93 of the arsenal; zero admitted weapons, no provisional leads outstanding.

## Test #94 — The vol book: defined-risk put-write engineered into a book (two tenors + stand-down + vol targeting), one $10k book, 2015–2024: INCONCLUSIVE — degenerate (stand-down deadlock; 0 OOS trades)

**The pivot test: the book is the admission unit, not the signal. Pre-registered in `design/vol_book_test94_preregistration.md` (frozen 2026-11-30). Run once, no tuning after seeing numbers.** **Design:** $10,000, one vol book, window 2015–2024 (same as #84, so the comparison is clean; history 2015–2016, OOS 2017–2024). Sleeve = #84 verbatim for Tenor A (vertical put spreads, short 30-delta / long 10-delta, monthly third-Friday expiries, entry ≤ 45 DTE, SPY+QQQ+IWM, hold to expiry, $0.65/leg commissions) plus Tenor B (same expiries/selection/fills, entry ≤ 21 DTE) for entry-date diversification. Sizing density-preserving vs #84 (1 spread per $10k/month): 1/6 spread per cell per month (3 underlyings × 2 tenors); the literal 1-spread-per-underlying reading (3× density, 2022 episode ≈ −130% of book) rejected pre-signal on the #89 D-1 math. Risk system, all thresholds fixed pre-signal: drawdown stand-down (trigger −10% / recovery −5% on the daily intrinsic-marked live equity curve, blocks new entries only, latched on new crossings), vol targeting (trailing-20d realised vol per underlying, halve above 30%, skip above 45%), gross cap 150% ($15,000) enforced in code. Judged under Protocol W + Ruler v2 at the BOOK level (9 checks, 8 binding); fragility V1–V6; placebo = risk-system shuffle (200 perms, seed 42, the two #86/#90 void triggers). A pass earns Protocol L second-window validation only; paper only after that.

**Data (verification passed, no block):** SPY/QQQ/IWM Parquet 2015–2024 + underlying prices present; V1 Yahoo max diff $0.000015 (bar $0.02); V2 schema matches #84; V4 only the known 2015-01-16 expiry missing for all three underlyings; underlying history from 1999 (RV lookback available from the first entry). Calendar assertion passed: Tenor A 120 pairs/underlying, identical to #84's (282 OOS traded + 6 OOS skips = 288 OOS cells, sets identical); Tenor B 120 pairs/underlying, entries strictly between Tenor A's (Jan-2015 exemption C-5, recorded before the run — both true entry dates fall in Dec 2014, outside the truncated trading-day list, and the expiry is absent from the dataset).

**Results — INCONCLUSIVE, degenerate (0 OOS trades):** the pre-registered stand-down **deadlocked**. It triggered on **2016-01-08** (book DD −10%), the book's drawdown troughed at **−14.37% on 2016-02-11**, and the equity recovered only to **−11.86% of the running peak** (final $9,467.38 vs peak $10,740.83) before the last open positions expired on 2016-02-19 — after which the equity froze (no open positions, no new entries allowed) and the −5% recovery line could never be reached, so the stand-down never lifted. **639 cells skipped by the stand-down** (576 OOS — every OOS cell), 8 no-qualifying-pair skips. The book traded **73 history trades** (all entered on or before 2016-01-05) and **0 OOS trades**: history −5.33% (−$532.62), t = −1.38, win 69.9% (Tenor A 38 trades −3.55%, Tenor B 35 trades −1.77%; SPY −1.66%, QQQ −1.61%, IWM −2.05%). The gate is **not computable** on 0 OOS trades; the placebo is not applicable (no traded cells to shuffle). Vol targeting engaged twice (both halves, QQQ Aug–Sep 2015, RV 32.6%/34.2%); gross cap never bound (realised max gross $858.00).

**Interpretation:** (1) This is a DESIGN flaw in the pre-registered rule, not a code bug: a "block ALL new entries until equity recovers to within −5% of peak" stand-down with no release valve permanently locks out a monthly book after its first 10% drawdown — with no new entries allowed and no open positions, there is no income and no mark movement left to lift the equity back to the line. It is reported as the test's finding, not silently fixed; fixing it (e.g. a time-based release) would be tuning after seeing numbers, and a fixed design is a NEW pre-registration, not a repair of this test. (2) The guardrail question is UNANSWERED by this run: the vol premium was never tested in the OOS window, so nothing follows about whether engineering can fix it — the book track at this construction is not resolved, and neither is it closed. (3) The one number that carries forward: the book's equity fell 14.37% from its peak in Jan–Feb 2016 on only 73 trades — the Jan–Feb 2016 drawdown alone would have failed the 15% DD bar only narrowly, and the stand-down that was supposed to protect the book instead killed it outright. **No second-window validation triggered. No contributor-bar case arises (single-sleeve book; the vol sleeve's CONTRIBUTOR label from #89 stands unchanged).** Files: `design/vol_book_test94_preregistration.md` (frozen design), `vol_book_test94/run_vol_book_test94.py` (engine), `vol_book_test94/verify_data.py`, `vol_book_test94/data_verification_log.md` (+ `data/data_verification.json`), `vol_book_test94/results/report.md` / `numbers.json` / `trades_history.csv` (73 trades) / `trades_pooled.csv` (header only — 0 OOS trades) / `equity_curve.csv` (daily LIVE equity + DD), `vol_book_test94/PROGRESS.md`. Test #94 of the arsenal; zero admitted weapons, no provisional leads outstanding.

## Test #95 — The vol book, second attempt: #94's design with a pre-registered stand-down release valve (two tenors + stand-down + vol targeting), one $10k book, 2015–2024: VOID — placebo, Gate W 6/9, t = 1.69

**The second attempt at the pivot test: the book is the admission unit, not the signal. Pre-registered in `design/vol_book_v2_test95_preregistration.md` (frozen 2026-11-30). Run once, no tuning after seeing numbers.** **Design:** #94 verbatim with ONE change — the §4.1 stand-down is a state machine with a release valve: trigger (ARMED → STAND-DOWN) at live drawdown −10%; release on (a) equity recovery to within −5% of peak OR (b) 20 trading days elapsed since the trigger, whichever first; re-arm rule disarms the trigger until drawdown recovers above −10% (a time release while DD is still ≤ −10% keeps the book trading disarmed until a genuine recovery). $10,000, one vol book, window 2015–2024 (history 2015–2016, OOS 2017–2024). Sleeve = #84 verbatim for Tenor A (vertical put spreads, short 30-delta / long 10-delta, monthly third-Friday expiries, entry ≤ 45 DTE, SPY+QQQ+IWM, hold to expiry, $0.65/leg commissions) plus Tenor B (same expiries/selection/fills, entry ≤ 21 DTE). Sizing density-preserving vs #84 (1/6 spread per cell per month). Vol targeting (trailing-20d RV, halve above 30%, skip above 45%), gross cap 150% ($15,000) enforced in code. Judged under Protocol W + Ruler v2 at the BOOK level (9 checks, 8 binding); fragility V1–V6; placebo = risk-system shuffle (200 perms, seed 42, the two #86/#90 void triggers). A pass earns Protocol L second-window validation only; paper only after that. Deviations D-1/D-2 (recorded in design §11 before the re-runs): two latent report-rendering bugs in the inherited #94 engine, never executed there (degenerate path) — `frag_rows` reading raw `frag` keys and the final print reading `result["n_oos_by_tenor"]` — fixed as rendering-only changes; no trading numbers had been seen (both run attempts died in output formatting with tracebacks only).

**Data (verification passed, no block):** SPY/QQQ/IWM Parquet 2015–2024 + underlying prices re-verified; V1 Yahoo max diff $0.000015 (bar $0.02); V1a anchors SPY 2020-01-02 = $324.87 exact, Yahoo AAPL 2020-01-02 = $75.0875 vs $75.09 (|diff| $0.0025, bar $0.02; AAPL is feed sanity only, not traded); V2 schema matches #84; V4 only the known 2015-01-16 expiry missing for all three underlyings; underlying history from 1999 (RV lookback available from the first entry). Calendar assertion passed: Tenor A 120 pairs/underlying, identical to #84's (272/272 Tenor A OOS trades matched to the cent; 10 #84 OOS cells not traded by #95's Tenor A, risk-system skips); Tenor B 120 pairs/underlying, entries strictly between Tenor A's (Jan-2015 exemption C-5, carried over from #94).

**Results — VOID, placebo (544 OOS trades):** pooled OOS **+32.53% (+$3,252.82)**, avg net +$5.98/trade, win 83.8%, t **1.6903**, bootstrap CI [−0.012%, +0.126%] (includes zero), DD **−37.12%** (2022-06-16), HHI 0.0030, month-close share 49.92% (2020-03), quarter-close share 78.85% (2022-Q1), episode 83.16% (diagnostic, 2022-01-04), blocks 6/9. **Gate 6/9** — passes return, beats-random seed 42 (+32.53% vs +25.10%; 5-seed median +41.24% beats the book), avg net/trade, trade count, blocks, benchmark vs cash 0% (+32.53% > 0%); fails DD, concentration, t. (Landing note: the report states 5/8 binding; the index counts all nine ruler rows per the #86/#90/#91 convention, so 6/9 — verdict VOID unchanged.) Fragility **F = 0** (all six variations also fail — a robust fail shape, superseded by the void). **Placebo VOID — both triggers fire:** risk-system shuffle median +28.45% (87.5% of the true +32.53%, bar 50%) and placebo t ≥ 2.0 in 9.5% of permutations (bar 5%); median placebo DD −35.40% vs real −37.12% — random skips reproduce the drawdown too. The release valve worked exactly as designed: the stand-down that deadlocked #94 on 2016-01-08 released via the time term on 2016-02-08 (trough −13.98%); 7 episodes total, 6 released via time, 1 open at window end (2024-12-18, trough −10.87%); 33 cells skipped by the stand-down (27 OOS), vol targeting halved 48 / skipped 2, gross cap never bound (realised max gross $3,919). History 130 trades, +3.58%, t = 0.87 (vs #94's 73 at −5.33%). Tenor A +28.85% (t = 1.85) vs Tenor B +3.68% (t = 0.33); SPY +17.43%, QQQ +19.04%, IWM −3.94%.

**Interpretation:** (1) Fifth test in the arsenal to be voided by its own placebo (#86, #90, #92, #93) — a void is neither a pass nor a fail, so no NULL finding is licensed and the guardrail question is UNANSWERED a second time by verdict. (2) The valve fixed the deadlock, not the book: absent the void the gate fails on the exact dimensions the book was engineered to fix (DD −37.12%, concentration month 49.92% / quarter 78.85%, t = 1.69), and the placebo shows the risk system's timing adds nothing over random skip/halve months — the return is premium-plus-calendar, not engineering. The tenor split did not de-cluster the P&L (top-3 months 133.08% of pooled net, all losses: Mar-2020 −$1,623.93, Jan-2022 −$1,539.60, Feb-2022 −$1,165.47). (3) A third attempt at this construction would need a different mechanism, not a different valve — that is a new pre-registration, not a re-run. **No second-window validation triggered (void, not a pass). No contributor-bar case arises (single-sleeve book; the vol sleeve's CONTRIBUTOR label from #89 stands unchanged).** Files: `design/vol_book_v2_test95_preregistration.md` (frozen design), `vol_book_v2_test95/run_vol_book_test95.py` (engine), `vol_book_v2_test95/verify_data.py`, `vol_book_v2_test95/data_verification_log.md` (+ `data/data_verification.json`), `vol_book_v2_test95/results/report.md` / `numbers.json` / `trades_pooled.csv` (544 trades) / `trades_tenor_a.csv` (272) / `trades_tenor_b.csv` (272) / `equity_curve.csv` (daily OOS equity + DD), `vol_book_v2_test95/PROGRESS.md`. Test #95 of the arsenal; zero admitted weapons, one CONTRIBUTOR (vol sleeve, portfolio-only), no provisional leads outstanding.

## Test #96 — Turn-of-month, drift-neutral redesign (SPY monthly pair book: long TOM window + short rest-of-month at duration-matched notional, 1993–2026): FAIL — NULL, Gate W 6/9, t = 1.22

**The redesign of #93 (VOID — placebo, V-3 only: random 4-day holds clear t ≥ 2.0 in 13.0% of permutations because SPY drifts up +1,245.63% over 31 years), same base, ONE variable changed: the drift separation. Pre-registered in `design/turn_of_month_neutral_test96_preregistration.md` (frozen 2026-11-30). Run once, no tuning after seeing numbers.** **Design:** Universe — SPY only, same series as #93 (reused in place, `turn_of_month_test93/data/SPY.csv`, 8,516 bars 1993-01-29 → 2026-11-27, md5 bb6b53b5ae42a4b1bd42f54315763268). Pair for month m: long leg = #93 verbatim (entry close of 2nd-to-last trading day of month m, exit close of 3rd trading day of month m+1, $10,000) + short leg over the non-TOM stretch of month m (entry close of 3rd trading day of month m, exit close of 2nd-to-last trading day of month m) at notional $10,000 × 4/N_m, N_m = trading days in the short leg — drift-neutral BY CONSTRUCTION (zero net drift-days: +4μ long vs −4μ short under uniform daily drift μ, for any μ; the pair's expected return is exactly 4 × (μ_TOM − μ_nonTOM)). Equal-notional short REJECTED pre-signal with the arithmetic (net short ≈13 drift-days/month; expected pair −0.20%/month even under #93's own daily means, so check 1 would be unpassable by construction). The pair is the trade (legs sequential, never open together; instantaneous gross 100%, both notionals together mean 123.7%, inside the 150% cap). Costs 0.05% per leg (mean $6.18/pair = 0.0618%). Protocol W: 600-bar initial history (OOS from ≈ 1995-06), 9 equal OOS blocks by long-leg entry date (identical spans to #93), $10k capital. Power stated honestly pre-signal: σ_pair ≈ 2.2%, 80% power at δ ≈ 0.32%/month; the edge implied by #93's published daily means (≈ +0.14%/month net) gives expected t ≈ 1.2 at n = 377 — below the bar. Judged under Protocol W + Ruler v2 (revised C10 in force), fragility V1–V6, bootstrap 95% CI (10,000 resamples, seed 42), within-month time-shuffle placebo on the long leg paired with the actual short leg (200 perms, seed 42, void triggers V-1/V-2/V-3 as #93). Benchmark cash 0% (Ruler v2 §3, market-neutral book — non-binding); B&H SPY diagnostic only. A pass earns Protocol L second-window validation (pre-registered as the same pair rule on QQQ 1999-03-10 → 2026-11-27) only; paper only after that. A fail or void here closes calendar as a lens.

**Data (verification passed, no block):** series re-verified from disk (anchors SPY 2020-01-02 = 324.87, first bar 1993-01-29; overlap vs cached `factor_breadth/prices/SPY.csv` exact, 4,274 bars, 0 diffs; same 3 legitimate gaps as #93). Calendar-determined expected OOS pairs 377 — realised exactly 377, no deviation. Skipped months (2, both at the edges, as pre-registered): 1993-01 (1 bar) and 2026-11 (no December data). Short leg feasible for every OOS month (N_m 11–19; hedge ratio mean 0.2369, range 0.2105–0.3636; short notional mean $2,368.52).

**Results — FAIL, NULL (377 OOS pairs, powered):** pooled OOS **+55.73%** (+$5,573.01), avg net +$14.78/pair (+0.1478%), avg gross +$20.97/pair (+0.2097% vs cost bar 0.0618%), t **1.22**, bootstrap CI [−0.081%, +0.385%] (includes zero), DD **−19.82%** (peak $12,714.04 → trough $10,194.56 on 1999-01-04), HHI 0.0093, month-close share 14.23% (2020-03), quarter-close share 27.55% (2002-Q3), episode 14.23% (diagnostic), top-5 gross 9.71%, months with trades 377. **Gate 6/9** — passes return, gross > cost, trades, concentration as ONE check, blocks 6/9, benchmark vs cash 0% (+55.73% > 0%); **fails check 2 beats-random** (seed-42 random timing through the same pair stack +71.17%; 5-seed median +50.72%; seeds {42:+71.17%, 1:−24.49%, 2:+85.75%, 3:+50.72%, 7:−86.13%}), **check 6 max DD −19.82%** (bar ≤ 15%), **check 9 t = 1.22**. Denominator guard does not bind (|pooled| $5,573 ≥ $500); the §5.4 anchor correctly not run (concentration passes outright). Fragility **F = 0** (all six variations also fail — a robust non-pass; V1 cost stress 0.30% → −60.84%, DD −76.15%). Blocks: B1 +$377.01, B2 +$4,006.82 (71.9% of pooled — one era's story, the 1999–2000 melt-up), B3 +$618.79, B4 +$785.36, B5 +$255.24, B6 −$982.58, B7 −$486.93, B8 +$1,432.62, B9 −$433.32. Leg decomposition: mean long gross +$32.06/pair (the #93 long-only book to the dollar: +$12,084.93 gross, +$10,199.93 net), mean short gross −$11.09/pair (the price of removing the drift). **Placebo is CLEAN — no void:** median −6.80%, p95 +54.48%; real +55.73% at the 95th percentile; A1 seed-42 −38.34%, t = −0.97; placebo t ≥ 2.0 in only 1.0% of perms (bar 5%), against #93's 13.0%. (Landing correction 2026-11-30: the engine's first run printed 7/9 with `max_dd: true` — the DD check compared the signed drawdown (`max_dd <= 0.15`), true for any negative drawdown, the same shape as #93's engine where it was harmless; fixed to `max_dd >= -dd_limit` and re-run once from the top, deterministic — identical pairs, random baselines and placebo, only `gate_score` 7/9 → 6/9. Verdict FAIL unchanged.)

**Interpretation:** (1) The construction worked as designed: #93's placebo was centred on drift (median +39.47%, V-3 at 13.0%); this placebo is centred near zero (median −6.80%, V-3 at 1.0%) — the drift-neutral pair removed the confound by construction, and the placebo confirms it rather than voiding on it, so the NULL finding IS licensed. (2) The edge is exactly the size #93's raw means imply (mean net +0.148%/pair vs +0.14% implied; realised t = 1.22 vs expected ≈ 1.2 pre-registered) — and that size does not clear the bar. Read with the §1 caveat: this NULL rules out a timing edge ≥ ≈0.32%/month at 80% power; it does not rule out a 0.14%/month edge — but a 0.14%/month edge that also fails beats-random and carries a −19.82% drawdown is not an arsenal weapon at this construction. (3) Random timing does as well: seed-42 random timing through the identical pair stack makes +71.17% vs the real +55.73%, and the real book sits at the 5-seed median — the timing concentration adds nothing over random timing once drift is removed. (4) The drawdown fails on its own (−19.82% vs 15%), on a book that is always invested. (5) The guardrail question is answered: #93's +102% / t = 2.43 was, to the extent this test can separate it, market drift wearing a calendar costume — the long leg alone reproduces #93's +$10,199.93, and the short leg takes back $4,626.92 of it as the price of removing the drift. **Calendar closes as a lens.** No further calendar construction is queued: the drift-neutral version is the strongest form of the claim, and it fails powered. **No second-window validation triggered (fail, not a pass). No contributor-bar case arises (no book exists).** Files: `design/turn_of_month_neutral_test96_preregistration.md` (frozen design), `turn_of_month_neutral_test96/run_turn_of_month_neutral_test96.py` (engine), `turn_of_month_neutral_test96/verify_data.py`, `turn_of_month_neutral_test96/data_verification_log.md` (+ `data_verification.json`), `turn_of_month_neutral_test96/results/report.md` / `numbers.json` / `pairs.csv` (377 pairs, both legs, per-leg and pair net $ and net %) / `equity_curve.csv`, `turn_of_month_neutral_test96/PROGRESS.md`. Test #96 of the arsenal; zero admitted weapons, one CONTRIBUTOR (vol sleeve, portfolio-only), no provisional leads outstanding.

## Test #97 — Pairs redesign (persistence + half-life screen on #92's breadth book, S&P 500 317-name panel): FAIL — NULL, Gate W 8/9, t = 1.18

**The redesign of #92 (VOID — placebo; screened pairs −2.87% vs random pairs +0.66% median, screen anti-informative), same base, ONE variable changed: the formation screen. Pre-registered in `design/pairs_redesign_test97_preregistration.md` (frozen 2026-11-30). Run once, no tuning after seeing numbers.** **Design:** Universe — #92's 317-name qualified set (S&P 500 constituents as of 2010-01-01, frozen roster; same 18 excluded by entry market-cap ≥ $1B), Yahoo daily closes from `factor_breadth/prices/`, raw Close only, 2009-12-01 → 2026-11-27. Formation walk-forward per block, trailing 504 bars; Stages 1–3 #92 verbatim (EG-ADF t < −3.34, cap 500; Johansen sequential trace 99% rank 1; dual-estimator agreement ≤ 0.50) PLUS new Stage 4 persistence (Stages 1–3 on both non-overlapping 252-bar halves of the formation window, same thresholds, ADF −3.34 NOT adjusted for shorter windows) and new Stage 5 half-life (AR(1) on the full-window spread, band 2 ≤ HL ≤ 20 bars, degenerate cases rejected). Disjoint book greedy by full-window trace, cap 50, no minimum. Trading #92 verbatim (z trailing-100, |z| > 2.0, z-cross-0 or 20-bar max hold, β-weighted dollars, $10,000/N_formed, 0.05% costs, force-close at block ends). Protocol W: 600-bar initial history (OOS from 2012-04-19), 9 blocks, $10k. Power stated pre-signal: ruler baseline ~350 trades for a 0.30% edge; #92-calibrated ~1,900 trades at 4.7% realised vol; < 150 trades = INCONCLUSIVE. Judged under Protocol W + Ruler v2 (revised C10), fragility V1–V6, bootstrap 95% CI (10,000 resamples, seed 42), pair-assignment-shuffle placebo (200 shuffles, void if real ≤ placebo median), random-selection placebo (check 2, seed 42 + 5-seed median), A1 ablation. Benchmark cash 0% (non-binding); B&H panel diagnostic only. A pass earns Protocol L validation; a fail or void closes pairs (guardrail: no further screen change queued).

**Data (verification passed, no block):** 317-name panel carried from #92 exactly (same 18 excluded names, same reasons); all 317 series readable at run time (4,274 bars each), 336 price files, anchors SPY 2020-01-02 = 324.87 / AAPL = 75.09 verified; persistence halves H1 = bars [96, 348), H2 = bars [348, 600) both inside the initial history for block 0. Code validated on synthetic data before any signal: vectorised EG-ADF matches `statsmodels.adfuller` to 0.0000; Johansen rank-99 rule returns rank 1/0/2 on known cointegrated/independent/stationary pairs (β ≈ 1.43 recovered); AR(1) half-life estimator recovers known half-lives within 25% for ρ = 0.5/0.8/0.9/0.95/0.97 and rejects constant, random-walk (HL ≈ 51.6, rejected by the 2–20 band), and alternating spreads.

**Results — FAIL, NULL (173 pooled trades, powered):** pooled OOS **+30.49%** (+$3,049.22), avg net +0.3249%/trade, avg gross +0.3749%/trade (cost bar 0.05%), t **1.18**, bootstrap CI [−0.21%, +0.87%] (includes zero), DD **−14.16%** (peak $11,451.77 on 2015-12-09 → trough $9,830.05 on 2018-05-03), HHI 0.0237, month-close share 17.84% (2018-05), quarter-close share 26.51% (2020-Q1), episode 17.84% (diagnostic, 2018-04-10, 1 trade, +$544.08), top-5 gross 25.01%, months with trades 105, largest sector Health Care 38.14% (passes 50%). **Gate 8/9** — passes return, beats-random (seed-42 +0.21%, 5-seed median +3.51%), benchmark vs cash 0%, gross > cost, trades, drawdown, concentration as ONE check, blocks 6/9; **fails check 9 t = 1.18 only**. Denominator guard does not bind (|pooled| $3,049 ≥ $500); §5.4 anchor correctly not run (no (b)/(c) exceedance). Fragility **F = 0** (all six variations also fail — a robust non-pass; V5 6-block positives 5/6). Blocks: B0 +$334.77, B1 +$703.11, B2 −$476.31, B3 −$6.85, B4 +$1,029.72, B5 +$545.31, B6 +$66.28, B7 $0.00 (stood aside — empty book), B8 +$853.18. **Placebo is CLEAN — no void:** median +24.61%, p95 +35.45%; real +30.49% at the 79.5th percentile; but A1 seed-42 shuffle **+31.07%** vs real +30.49% — a random pairing through the identical stack matches the real book, so the pairing adds nothing (design §6.5's A1 reading: fail on the signal).

**Interpretation:** (1) The screen change did what it was designed to do — persistence cut the book from #92's 430 pair-blocks to 24 (2,304 agreement survivors → H1 367 → H2 362 → both halves 24, i.e. 1.0%), and the return turned positive (+30.49% vs #92's −2.87%) — but the return is statistically indistinguishable from zero (t = 1.18) and from a random pairing (A1 +31.07%), so the NULL finding IS licensed. (2) The half-life filter was nearly non-binding and aimed at the wrong quantity: 99.3% of agreement survivors pass the 2–20-bar band (median HL 9.44 bars; only 17 of 2,304 fail, all HL > 20), it removed 0 of the 24 persistent pairs, and the max-hold exit share is *identical* to #92's 79% (137 of 173 trades) — the spread still rarely reverts to z = 0 inside 20 bars. (3) The return rides on three pair-blocks (BDX/WLP +$878.84, GS/NTRS +$853.18, A/DD +$703.11 = 80% of pooled), two of them single-pair blocks with the full $10,000 on one pair — pair-level concentration created by the design's own $10,000/N_formed sizing when the screen admits 1–2 pairs, invisible to trade-level HHI. (4) Power context: realised per-trade vol ≈ 3.6%, so 173 trades gives 80% power only for edges ≳ 0.75%/trade vs the observed +0.32% — the ruler label is NULL (≥ 150), and the #92-calibrated context says only large edges are ruled out. (5) The guardrail question is answered: the pairs failure was not (only) the screen — the strongest screen version of the claim, persistent cointegration at breadth, fails powered. **Pairs closes as a lens.** No further screen change is queued. **No second-window validation triggered (fail, not a pass). No contributor-bar case arises (no book exists).** Files: `design/pairs_redesign_test97_preregistration.md` (frozen design), `pairs_redesign_test97/data_verification_log.md`, `pairs_redesign_test97/scripts/run_pairs_test97.py` (engine), `pairs_redesign_test97/scripts/pairs_lib.py`, `pairs_redesign_test97/scripts/verify_data.py`, `pairs_redesign_test97/results/report.md` / `numbers.json` / `trades.csv` (173 trades) / `formations.csv` / `books.csv` (24 pairs) / `survivors.csv` (2,304 agreement survivors with per-stage outcomes) / `equity_curve.csv`, `pairs_redesign_test97/PROGRESS.md`. Test #97 of the arsenal; zero admitted weapons, one CONTRIBUTOR (vol sleeve, portfolio-only), no provisional leads outstanding.

## Test #98 — The vol book, third attempt: a DIFFERENT MECHANISM — iron condors (two-sided vol-premium expression), one $10k book, 2015–2024: FAIL — NULL, Gate W 2/9, t = −1.57

**The third attempt at the vol book, per the user's instruction after #95: a DIFFERENT MECHANISM, not a different valve. Pre-registered in `design/vol_book_v3_test98_preregistration.md` (frozen 2026-11-30). Run once, no tuning after seeing numbers.** **Design:** #95's book with ONE mechanism change — every put spread becomes an iron condor: the #84/#95 put spread (short nearest 30-delta put / long nearest 10-delta put, same expiry) PLUS a short call vertical (short nearest 30-delta call +0.25..+0.35 / long nearest 10-delta call +0.05..+0.15, same expiry, long strike strictly above short), same entry date, same expiries, both tenors (A ≤ 45 DTE, B ≤ 21 DTE), SPY+QQQ+IWM, hold to expiry, $5.20/full condor commissions. A cell trades ONLY if BOTH legs qualify, else the whole cell is skipped (no put-only/call-only cells); the condor is ONE trade (C-6). Sizing density-preserving vs #84/#95 (1/12 spread per leg per cell = 1 spread-equivalent/month total; the 1/6-per-leg "overlay" reading at 2× density rejected pre-signal on the #89 D-1 math). Risk system #95 verbatim, NOT re-litigated: stand-down state machine with release valve (trigger −10% / recovery −5% / 20 trading days, re-arm rule), vol targeting (halve above 30% RV, skip above 45%), gross cap 150% ($15,000) on condor max loss (max(width_put, width_call) − both credits). Rejected pre-signal: (a) tail hedge — pays in sharp crashes only, bleeds through the 2022 grind that sets the DD, cost-drag where the condor is self-financing; (c) regime sizing — a third timing knob, the exact shape ruled out, unfalsifiable against #95's placebo; term structure — replaces rather than extends the verified sleeve, kept as a later candidate. Judged under Protocol W + Ruler v2 at the BOOK level (9 checks, 8 binding); fragility V1–V6 with condor adaptations; placebo = call-leg pairing shuffle (200 perms, seed 42, the two #86/#90/#95 void triggers), with #95's risk-system shuffle retained as a NON-BINDING diagnostic only. Power arithmetic pre-signal: expected ~500–540 OOS trades; t ≥ 2.0 at n ≈ 540 needs mean/sd ≥ 0.086 vs #95's 0.073. A pass earns Protocol L second-window validation only; paper only after that. No deviations at freeze; clarifications C-1–C-10 (C-1–C-5 carried over from #94/#95).

**Data (verification passed, no block):** SPY/QQQ/IWM Parquet 2015–2024 + underlying prices re-verified; V1 Yahoo max diff $0.000015 (bar $0.02); V1a anchors SPY 2020-01-02 = $324.87 exact, Yahoo AAPL 2020-01-02 = $75.0875 vs $75.09 (|diff| $0.0025, bar $0.02; AAPL is feed sanity only, not traded); V2 schema matches #84; V4 only the known 2015-01-16 expiry missing for all three underlyings; underlying history from 1999 (RV lookback available from the first entry). **V5-call (NEW, the mechanism's data leg):** call rows ≈ put rows per underlying (SPY 8,949,238 calls / 8,949,227 puts; QQQ 5,964,346 / 5,964,345; IWM 4,817,455 / 4,817,440); BS call-delta spot-check (~100 random call rows/underlying, #84 V2 method) median |diff| 0.0005–0.0017, p90 0.034–0.038 (bar 0.02/0.05); data-level both-legs-qualify OOS cells 570/576 (block rule < 200). Calendar assertion passed: Tenor A 120 pairs/underlying, identical to #84's; Tenor B 120 pairs/underlying, entries strictly between Tenor A's (Jan-2015 exemption C-5). Put-leg replication (design §9, after the run, before the verdict): Tenor A OOS put legs matched to the cent vs #84 (266/266, max |diff| $0.0000; 16 #84 OOS cells not traded by #98's Tenor A) AND vs #95 (263/263, max |diff| $0.0000; 9 #95 OOS Tenor A cells not traded).

**Results — FAIL, NULL (538 OOS condor trades, powered):** pooled OOS **−16.21% (−$1,621.48)**, avg net −$3.01/trade, win 56.1%, t **−1.5695**, bootstrap CI [−0.0675%, +0.0059%] (includes zero), DD **−31.01%** (2024-08-05), HHI 0.0048, month-close share 43.93% (2020-03), quarter-close share 64.16% (2022-Q1), episode 71.79% (diagnostic, 2022-01-04), blocks 4/9. **Gate 2/9** — passes only beats-random seed 42 (−16.21% vs random condors −19.77%) and trade count; fails return, avg net/trade, DD, concentration, blocks, t, and the non-binding cash benchmark. (Landing note: the report states 2/8 binding; the index counts all nine ruler rows per the #86/#90/#91 convention, so 2/9 — verdict NULL unchanged.) The book LOSES to the 5-seed random median (−7.07%). Fragility **F = 0** (all six variations also fail — a robust non-pass; V1 cost stress → −29.05%, t −2.81; V2 half costs → −15.10%, t −1.46). Blocks: B1 +2.08%, B2 −2.27%, B3 −5.26%, B4 −11.11%, B5 +7.28%, B6 −10.99%, B7 +8.17%, B8 −8.93%, B9 +4.81%. Per-underlying all negative (SPY −5.60%, QQQ −6.13%, IWM −4.48%); Tenor A −7.47% vs Tenor B −8.74%. History 136 trades, −0.88%, t = −0.40 (reported, not judged). Live series (from inception): −17.10%, max DD −31.27% (2024-08-05). **Placebo does NOT void:** pairing shuffle median return −16.21% vs true −16.21%; placebo t ≥ 2.0 in 0.0% of perms (bar 5%); median placebo DD −31.01% vs real −31.01%. Risk-system shuffle diagnostic (non-binding): median −14.77% vs true −16.21%, placebo t ≥ 2.0 in 0.0%, median placebo DD −28.17% vs real −31.01% — also does not fire. (Landing disclosure, recorded here because it bears on the placebo's strength: the pairing shuffle's return and DD readouts are vacuous BY CONSTRUCTION — permuting call-leg rows preserves both the pooled total and the daily column sums, so median/p5/p95 return and DD are identically the true values. Only the t-trigger is operative (it varies with the pairing, since the per-trade variance changes): 0.0% of perms reach t ≥ 2.0. The does-NOT-void conclusion therefore rests on the t-trigger alone, and the return trigger is N/A anyway by the pre-registered sign rule (true return ≤ 0). This does not change the verdict — the gate fails decisively on return/t at 538 powered trades, and a void requires a trigger to fire — but the DD diagnostic as printed is an artifact of the construction, not evidence, and any future pairing-shuffle placebo must permute within a re-simulated equity path or drop the DD readout.)

**Mechanism diagnostics (no binding bar):** the offset WAS present — put/call monthly net-P&L correlation **−0.43** (95 months); Mar-2020 condor −$712.27 vs #95 put-only −$1,623.93 on the same 6 cells; 2022-Q1 condor −$1,040.27 vs #95 put-only −$2,564.73 on the same 12 cells (failure months shrank 56–59%). But the call leg has significantly NEGATIVE expected value in this window: call leg alone **−28.69%, t = −3.89**, avg net −$5.33/trade, win 63.8% — the short-call premium is overwhelmed by upward drift in a bull market — while the put leg alone at half size is +12.47% (t = 1.29, avg net +$2.32, win 83.1%), consistent with #95's put economics at half scale. DD improved vs #95 (−31.01% vs −37.12%) and its date moved from 2022-06-16 to 2024-08-05 (bull-market call bleed plus the Aug-2024 spike); concentration improved (month 43.93% vs 49.92%, quarter 64.16% vs 78.85%) but still fails by wide margins; top-3 months 115.72% of pooled net, all losses (2020-03 −$712.27, 2022-01 −$650.35, 2022-02 −$513.72). Stand-down: 4 episodes (2019-08-05, 2019-12-17, 2021-09-14, 2022-01-18), all released via time; 24 OOS cells skipped by the stand-down, vol targeting halved 51 / skipped 8, gross cap never bound (realised max gross $1,764.08). OOS skips: stand_down 24, vol-targeting skip 8, no qualifying short put 6.

**Interpretation:** (1) The guardrail answer: the two-sided expression is NOT the fix — combined with #94/#95, the book track CLOSES for the put-write family at this density. The premium's tail is not an expression problem. The mechanism worked mechanically (the offset is real: corr −0.43, failure months down ~56–59%) and still the book loses money, because the second leg's own expected value is significantly negative (t = −3.89) — the §7 illustration's stated failure mode, realised: the mechanism needed BOTH the call premium AND the negative correlation, and the call premium is absent-to-negative in 2017–2024. (2) The failure is a return/t failure first (−16.21%, t = −1.57), not only a tail failure: even with the offset, DD (−31.01%) and concentration (43.93%/64.16%) still fail, and blocks are 4/9 — the condor loses in both directions of the market (down months on the put leg net of the call offset, up months on the call leg outright). (3) The put leg's standalone economics survive at half scale (+12.47%), so nothing here impeaches #84's put premium; what it impeaches is the two-sided expression of it in a rising market. The term-structure expression (short front / long back) remains the untested candidate under mechanism (b) for a later test, if one is ever queued — it does not inherit this result, since it does not short upside. **No second-window validation triggered (fail, not a pass). No contributor-bar case arises (single-sleeve book; the vol sleeve's CONTRIBUTOR label from #89 stands unchanged).** Files: `design/vol_book_v3_test98_preregistration.md` (frozen design), `vol_book_v3_test98/run_vol_book_test98.py` (engine), `vol_book_v3_test98/verify_data.py`, `vol_book_v3_test98/data_verification_log.md` (+ `data/data_verification.json`), `vol_book_v3_test98/results/report.md` / `numbers.json` / `trades_pooled.csv` (538 condor trades) / `trades_tenor_a.csv` (266) / `trades_tenor_b.csv` (272) / `equity_curve.csv` (daily OOS equity + DD), `vol_book_v3_test98/PROGRESS.md`. Test #98 of the arsenal; zero admitted weapons, one CONTRIBUTOR (vol sleeve, portfolio-only), no provisional leads outstanding.

## Test #99 — Term-structure volatility: diagonal put calendar spreads (short front-month vol, long back-month vol), one $10k book, 2015–2024: FAIL — NULL, Gate W 5/9, t = −0.06

**Track A of the strategy improvement plan: the last untested expression of the only verified premium (short vol). Pre-registered in `design/term_structure_vol_test99_preregistration.md` (frozen 2026-11-30, before any signal). Run once, no tuning after seeing numbers.** **Design:** #95's book with ONE mechanism change — every put spread becomes a diagonal put calendar: the #84/#95 put spread (short nearest 30-delta put / long nearest 10-delta put, same expiry) at the FRONT monthly expiry, SHORT, PLUS the SAME put spread (same strikes) at the BACK monthly expiry (front expiry + 2 monthly cycles, ~90–105 DTE at entry), LONG. No calls anywhere, so #98's call-leg failure cannot recur. A cell trades ONLY if the front pair qualifies AND the back pair at the same strikes qualifies on the entry date, else the whole cell is skipped (no front-only cells); the calendar is ONE trade (C-6). Back leg closes at market on the front expiry date (sell the short-strike put at the bid, buy the long-strike put at the ask), with a pre-registered intrinsic close fallback (3 uses); no roll — both legs close at the front expiry and the next month enters a fresh calendar. Sizing density-preserving vs #84/#95/#98 (1/12 calendar per cell = 1 spread-equivalent/month total; the 1/6-per-calendar "overlay" reading at 2× density rejected pre-signal on the #89 D-1 math). Commissions $5.20/full calendar; calendar max loss = (width_front − credit_front) + debit_back (conservative sum — the two worst cases cannot both realise). Risk system #95/#98 verbatim, NOT re-litigated: stand-down state machine with release valve (trigger −10% / recovery −5% / 20 trading days, re-arm rule), vol targeting (halve above 30% RV, skip above 45%), gross cap 150% ($15,000) on the calendar max loss. Rejected pre-signal: ATM straddle calendar (reintroduces a short front call — the #98 failure mode); back spread at its own deltas (confounds term structure with a strike change, breaks the #84 replication); rolling the back leg (overlapping vintages, unclean comparison); back +1 cycle (term differential too thin) and +3 cycles (too much back time value, thinning chains) — +1/+3/+4 used only inside the §8 placebo. Judged under Protocol W + Ruler v2 at the BOOK level (9 checks, 8 binding); fragility V1–V6 with calendar adaptations; placebo = back-tenor shuffle (200 perms, seed 42, the two #86/#90/#95 void triggers), with #95's risk-system shuffle retained as a NON-BINDING diagnostic only. Power arithmetic pre-signal: expected ~500–540 OOS trades; t ≥ 2.0 at n ≈ 500 needs mean/sd ≥ 0.089 vs #95's 0.073; the §7 illustration under middling assumptions gave t ≈ 0.84 and stated honestly before running that the mechanism does NOT clear the bar on middling assumptions. A pass earns Protocol L second-window validation only; paper only after that. Deviations D-1–D-4, all recorded before the run completed with no trading numbers seen: D-1 V5-term delta spot-check sample n=100→500 (same bars; the n=100 SPY p90 straddled the bar at 0.0519, the documented #84 sampler noise); D-2 back-expiry lookup bug (last two front expiries' 2025 back expiries never checked — map extended through 2025); D-3 contribution-matrix expiry-day marking (marked value through the expiry day understated the realised net by the back leg's close value — first attempt died on the reconciliation assertion, $3.17 gap); D-4 latent report-rendering KeyError (two report references to the old `_by_98_` replication key — second attempt died in report formatting, no numbers printed). Clarifications C-1–C-14 (C-1–C-10 carried over from #94/#95/#98).

**Data (verification passed, no block):** SPY/QQQ/IWM Parquet 2015–2024 + underlying prices re-verified; V1 Yahoo max diff $0.000015 (bar $0.02); V1a anchors SPY 2020-01-02 = $324.87 exact, Yahoo AAPL 2020-01-02 = $75.0875 vs $75.09 (|diff| $0.0025, bar $0.02; AAPL is feed sanity only, not traded); V2 schema matches #84; V4 only the known 2015-01-16 expiry missing for all three underlyings; underlying history from 1999 (RV lookback available from the first entry). **V5-term (NEW, the mechanism's data leg):** back expiry (front + 2 monthly cycles) present as an expiration for every monthly front expiry, all three underlyings, including 2024-11-15 → 2025-01-17 and 2024-12-20 → 2025-02-21; BS put-delta spot-check (~500 random put rows/underlying, #84 V2 method, D-1) median |diff| 0.0015–0.0019, p90 0.0305–0.0399 (bar 0.02/0.05); data-level both-legs-qualify OOS cells 358/576 (block rule < 200). Fail reasons across all 720 cells: back strikes missing 265, front no short put 14, ok 441 — the back chain is the binding availability constraint, worst at Tenor B QQQ (43/96 OOS). Calendar assertion passed: Tenor A 120 pairs/underlying, identical to #84's; Tenor B 120 pairs/underlying, entries strictly between Tenor A's (Jan-2015 exemption C-5); back expiry = front + 2 cycles for all 120 front expiries. Front-leg replication (design §9, after the run, before the verdict): Tenor A OOS front legs matched to the cent vs #84 (198/198, max |diff| $0.0000; 84 #84 OOS cells not traded by #99's Tenor A) AND vs #95 (194/194, max |diff| $0.0000; 78 #95 OOS Tenor A cells not traded).

**Results — FAIL, NULL (352 OOS calendar trades, powered):** pooled OOS **−0.20% (−$20.31)**, avg net −$0.06/trade, win 56.8%, t **−0.0552**, bootstrap CI [−0.0219%, +0.0190%] (includes zero), DD **−4.17%** (2024-05-07), HHI 0.0098, month-close share 1266.64% (2022-01) and quarter-close share 1220.35% (2022-Q1) — both denominator artifacts, NOT adjudicable: |pooled| $20.31 < $500, so the guard binds and check 7 is judged on HHI alone (passes); episode 1869.92% (diagnostic, 2022-01-04, 5 trades, −$379.75 — same denominator artifact), blocks 5/9. **Gate 5/9** — passes beats-random seed 42 (−0.20% vs random calendars −2.27%), trade count, DD, concentration (HHI via the guard), blocks; fails return, avg net/trade, and t, plus the non-binding cash benchmark. (Landing note: the report states 5/8 binding; the index counts all nine ruler rows per the #86/#90/#91 convention, so 5/9 — verdict NULL unchanged.) The book LOSES to the 5-seed random median (+0.47%) and to the V6 median (+1.69%), though it beats seed 42. Fragility **F = 0** (all six variations also fail — a robust non-pass; V2 half costs flips the return to +0.54% but t stays 0.15; V1 cost stress → −8.73%, t −2.37). Blocks: B1 +0.03%, B2 −0.84%, B3 −0.55%, B4 +0.23%, B5 +3.09%, B6 −2.15%, B7 +1.73%, B8 −2.13%, B9 +0.40%. Per-underlying: QQQ +3.27% (t = 1.81) vs SPY −0.89% and IWM −2.58%; Tenor A −0.66% vs Tenor B +0.46%. History 83 trades, −1.16%, t = −1.34 (reported, not judged). Live series (from inception): −1.37%, max DD −4.22% (2024-05-07). **Placebo does NOT void:** back-tenor shuffle median return −2.71% (p5 −3.96%, p95 −1.26%) vs true −0.20%; placebo t ≥ 2.0 in 0.0% of perms (bar 5%); median placebo DD −7.68% vs real −4.17%. The return trigger is genuinely operative here by construction (back legs rebuilt from snapshots at shuffled tenors, not permuted nets — the #98 disclosure, fixed pre-signal): the placebo distribution is real, and it sits below the true return, so the +2 tenor does add tail value vs random tenors even though the book is flat. Risk-system shuffle diagnostic (non-binding): median −0.14% vs true −0.20%, placebo t ≥ 2.0 in 0.0%, median placebo DD −4.00% vs real −4.17% — also does not fire. Placebo exclusions: mean 10.9 trades per permutation (max 15) could not be rebuilt at any shuffled tenor and contributed their front leg only. Stand-down: 0 episodes — never triggered (max DD only −4.17%); 0 OOS cells skipped by the stand-down, vol targeting halved 24 / skipped 6, gross cap never bound (realised max gross $2,006.17). OOS skips: no qualifying back spread 212, no qualifying short put 6, vol-targeting skip 6.

**Mechanism diagnostics (no binding bar):** the hedge worked mechanically and the book is still flat. Front/back monthly net-P&L correlation **−0.94** (94 months) — the strongest offset in the vol-book series (#98: −0.43); Mar-2020 calendar −$55.55 vs #95 put-only −$653.63 on the same 3 cells; 2022-Q1 calendar −$247.83 vs #95 put-only −$1,357.53 on the same 10 cells (failure months shrank ~82–92%). But the back leg has significantly NEGATIVE expected value: back leg alone **−19.25%, t = −4.28**, avg net −$5.47/trade, win 23.6% — while the front leg alone at the traded cells is +19.04% (t = 2.67, avg net +$5.41, win 85.2%), and the two cancel to the cent (−$20.31 pooled). The §7 illustration's stated failure mode, realised: the mechanism needed the back leg to lose materially less than half its debit, and it did not — average back debit $371.97 per full calendar vs average front credit $231.82, and the term slope at entry is ~zero (front short-put IV minus back short-put IV = −0.0012): the term structure is flat, so there is no front/back IV differential to harvest and the back leg is pure cost. DD is the shallowest of any vol book (−4.17% vs #95 −37.12%, #98 −31.01%) because the hedge works — but a shallow DD on a flat book is not an edge. No back debit ≤ 0 cells; 3 back closes via the intrinsic fallback.

**Interpretation:** (1) The guardrail answer: the term-structure expression is NOT the fix — combined with #94/#95/#98, the vol thread CLOSES. The premium is real but unbankable in every expression tried: standalone put-write (#84, tail), engineered book (#94/#95, tail + placebo), two-sided (#98, negative-EV call leg), term structure (#99, flat term structure + negative-EV back leg). The mechanism worked mechanically in every case except #95's timing — the failure is always the second leg's own expected value or the absence of the differential it was priced on. (2) The failure is a return/t failure first (−0.20%, t = −0.06), not a tail failure: DD, concentration, and blocks all pass — the first vol-book test to pass the tail checks, and it passes them because the hedge works, not because the book makes money. (3) Nothing here impeaches #84's put premium: the front leg alone at the traded cells is +19.04% (t = 2.67), consistent with #84/#95's put economics; what it impeaches is paying for a back-month hedge against it when the term structure is flat. (4) The placebo construction note for future tests: the back-tenor shuffle is the first placebo in the series whose return readout is genuinely non-vacuous (median −2.71% vs true −0.20%, a real distribution) — the #98 disclosure is fixed by construction, and the method (rebuild legs from snapshots at shuffled tenors, never permute nets) is the template for any future pairing placebo. **No second-window validation triggered (fail, not a pass). No contributor-bar case arises (single-sleeve book; the vol sleeve's CONTRIBUTOR label from #89 stands unchanged).** Files: `design/term_structure_vol_test99_preregistration.md` (frozen design, deviations D-1–D-4), `term_structure_vol_test99/run_term_structure_vol_test99.py` (engine), `term_structure_vol_test99/verify_data.py`, `term_structure_vol_test99/data_verification_log.md` (+ `data/data_verification.json`), `term_structure_vol_test99/results/report.md` / `numbers.json` / `trades_pooled.csv` (352 calendar trades) / `trades_tenor_a.csv` (198) / `trades_tenor_b.csv` (154) / `equity_curve.csv` (daily OOS equity + DD), `term_structure_vol_test99/PROGRESS.md`. Test #99 of the arsenal; zero admitted weapons, one CONTRIBUTOR (vol sleeve, portfolio-only), no provisional leads outstanding.

## Test #100 — Index reconstitution drift (S&P 500 additions/deletions, announcement→effective window, long additions / short feasible deletions, 2010–2026): PASS — 9/9, FRAGILE (F = 1), t = 2.07 — NOT admitted, earns Protocol L validation

**The first index-reconstitution test in the arsenal, and the first gate pass that survives its placebo. Track B of the strategy improvement plan. Pre-registered in `design/index_reconstitution_test100_preregistration.md` (FROZEN 2026-11-30). Run once, no tuning after seeing numbers.** **Design:** every S&P 500 change row (Wikipedia changes table) with an effective date 2010-01-01 → 2026-10-30 trades the announcement→effective window: announcement reconstructed by rule as the 5th trading day before the effective date E (S&P DJI standard ~1-week notice, stated convention, not fitted), entry at the open of the trading day after A, exit at the close of E — a 5-trading-day hold. Long the added ticker; short the removed ticker ONLY if its Reason is non-empty and contains none of {acquir, acquisit, merger, merged, takeover, buyout, bought} AND Yahoo bars exist on every day of the hold window. $1,000 notional per position, max 10 concurrent, gross cap 150% enforced at entry, 0.05% round-trip costs ($0.50/position), no pyramiding, slot overflow ranked by effective date then ticker. Judged under Protocol W (9 fixed blocks, entry-date assignment) + Ruler v2 with the revised C10. Random baseline = same traded events, directions randomised (seed 42 binding, 5-seed median reported). Placebo = event-date shuffle, 200 perms, seed 42, void triggers V-1/V-2/V-3 on return and t. Power stated honestly pre-signal: expected n ≈ 450–500, marginally powered for a 0.30% edge at σ = 3% (detectable floor ≈ 0.39%). A pass earns Protocol L second-window validation only; paper only after that. **Deviation note (recorded in the verification log before the run):** the design's "177 non-acquisition deletions" / "517 maximum tradeable" counts the 4 empty-Reason deletions inside "non-acquisition", while §5.4 rule 1 separately excludes them — correct maximum is 513 = 340 + 173. The rule was followed literally; no threshold or eligibility rule changed. Borrow availability assumed, not verified — flagged as a Phase-2 check.

**Data (verification passed, no block; log written BEFORE any signal):** Wikipedia changes snapshot re-parsed from disk: 414 rows, in-window 361 rows (340 additions, 337 deletions, 270 distinct effective dates, max 5 per date); per-year counts match the design exactly. SPY calendar 2009-12-01 → 2026-11-27 (4,274 bars); anchors SPY 2020-01-02 = 324.87, AAPL = 75.09 ✓. Prices: 551 distinct event tickers; **364 with Yahoo bars** (279/336 added, 153/333 removed), **187 failed** — 168 HTTP 404 (acquired/delisted names Yahoo dropped) and 19 HTTP-200-with-empty-indicators, a Yahoo chart-endpoint gap verified on both query1/query2, two period ranges, with/without the events parameter (including live tickers QRVO, KVUE, WBD, AVB). No substitute data source used (§6.5). Three raw effective dates were non-trading days (2011-12-31, 2014-09-20 ×2) and moved to the next trading day per §5.1. Ticker-cell cleaning: `ALLE |` / `JCP |` / `ITT |` are the ticker before the pipe (verified in raw HTML).

**Results — PASS 9/9, FRAGILE (366 OOS trades):** pooled OOS **+29.01% (+$2,900.70)**, mean net +0.79%/trade, sd 7.32%, t **2.07**, bootstrap 95% CI [0.04%, 1.53%] (excludes zero), DD **−6.66%**, HHI 0.0098, month-close share 15.75% (2026-09), quarter-close share 19.74% (2026-Q3), literal C10 15.75% (diagnostic — the §8.4 expectation holds, not structurally inflated), blocks 6/9, month breadth 143. **Gate 9/9** — passes return, beats-random (real +29.01% vs seed-42 +6.12%, 5-seed median −16.98%), avg gross/trade 0.84% > 0.05%, trade count, DD, concentration, blocks, t, month breadth. Fragility **F = 1**: V1 cost stress 0.30% flips to 8/9 (pooled +19.86%, t = 1.42); V2–V6 all pass 9/9. **Placebo does NOT void:** event-date shuffle median +4.26%, p95 +20.29% vs real +29.01%; V-1 no, V-2 no (median < 50% of real), V-3 no — **4.5%** of perms reach t ≥ 2.0 vs the 5% bar (narrow: one more permutation would have flipped it). Blocks: B1 −$99.79, B2 −$21.91, B3 +$41.90, B4 +$209.54, B5 −$188.11, B6 +$711.34, B7 +$306.14, B8 +$338.04, B9 **+$1,603.54 (55.3% of pooled)** — back-loaded: 2010–2019 net −$58.37, 2019–2026 +$2,959.07. Per-leg (diagnostic): **long additions FAIL 7/9** (+12.90%, t = 1.06, month 31.09% fails concentration) while **short deletions PASS 9/9** (+16.11%, t = 2.32, DD −3.24%) — the pooled pass is carried by the short leg, so the borrow question is the first Phase-2 check. Benchmarks (non-binding): cash 0% beaten; SPY B&H +566.83%; EW B&H of added tickers entry→window-end +182.80%. Skips: 147 of 513 candidates (missing price file 116, missing window bar 30, already-held 1 — MBC short 2022-12-19); no slot skips (max 8 concurrent). Power: realised σ = 7.32% vs the design's 3% assumption — detectable edge at 80% power at realised σ is 1.07%/trade, above the realised mean edge (+0.79%); the t = 2.07 pass is a marginal clear on a noisier series than designed. No trade had a |5-day return| > 50% (no split anomalies). Top trades: KFT short +$324.89, MRNA long +$301.33; worst MBC long −$450.50. Win rate 55.2%.

**Interpretation:** (1) The guardrail answer: the announcement→effective drift is not fully priced in by the time a trader can act, and it is not just market drift — the real return beats the random-date placebo median ~7× and the random-direction baseline decisively, and the timing placebo does not void. That is the first such evidence in the arsenal for a dated, public, non-price event. (2) But only just, and only on the short side: the long leg fails on its own (t = 1.06), the edge is back-loaded (B9 = 55%), cost-sensitive (V1 flips), and the placebo's t-trigger clears by half a percentage point (4.5% vs 5%). The two-sided hypothesis is only half-supported: deletions fall into the effective date; additions do not reliably rise in the window. (3) Nothing here is a paper claim: borrow was never verified, and the pass is fragile. **Protocol L second-window validation is required before any paper claim** (design §11 — validation design settled at landing time: (a) three non-overlapping sub-windows of 2010–2026, or (b) a forward window on post-2026 changes; pre-2010 change data is too sparse for a full second window). The paper bar is unchanged: pass under at least two protocols AND survive second-window validation. Files: `design/index_reconstitution_test100_preregistration.md` (frozen design), `index_reconstitution_test100/scripts/run_test100.py` (engine, run once), `index_reconstitution_test100/scripts/fetch_prices.py`, `index_reconstitution_test100/data_verification_log.md`, `index_reconstitution_test100/fetch_log.json`, `index_reconstitution_test100/results/report.md` / `numbers.json` / `trades_pooled.csv` (366 trades) / `trades_long.csv` (262) / `trades_short.csv` (104) / `events.csv` (361 rows) / `skipped.csv` (147) / `equity_curve.csv` / `placebo.csv` (200 perms), `index_reconstitution_test100/PROGRESS.md`. Test #100 of the arsenal; zero admitted weapons, one CONTRIBUTOR (vol sleeve, portfolio-only). Protocol L validation WITHDRAWN 2026-12-01 (see paragraph below).

**Protocol L validation — WITHDRAWN (2026-12-01):** validation design `design/index_reconstitution_protocol_l_validation.md` (pre-registered 2026-11-30): three sub-windows aligned to the Protocol W block boundaries (W1 B1–B3 2010-01-01→2015-08-11, W2 B4–B6 2015-08-12→2021-03-21, W3 B7–B9 2021-03-22→2026-10-30), assigned by adjusted effective date E, one continuous re-run bucketed afterwards. **Reproduction exact** (366 trades, 0 field mismatches, +$2,900.70, t = 2.07; pooled placebo median +4.26%, share t ≥ 2.0 = 4.5%). **Per-window:** W1 −$79.81 (−0.80%, t = −0.12, 77 trades) — negative mean gross (−0.05% vs pooled +0.84%) is a sign flip, fails the C1/C4/C6 trio, and its placebo voids on V-1/V-2/V-3; W2 +$1,022.89 (+10.23%, t = 1.31, 139 trades) — trio passes, placebo voids on V-3 (6.5% of perms clear t ≥ 2.0 vs the 5% bar); W3 +$1,957.62 (+19.58%, t = 2.02, 150 trades) — 8/8 Ruler read, trio passes, placebo voids on V-3 (6.5%). **Pooled Gate C PASSES** (all ten checks + t overlay; C7 top-5 43.74%) — the named second protocol is met, so the paper bar fails only on the long-horizon part. **Borrow check:** FINRA Reg SHO coverage from 2025-12-01, Nasdaq short interest from 2025-11-14; 15 VERIFIED / 89 ASSUMED / 0 UNCONFIRMED / 0 NOT RUN — VERIFIED share 14.4% by count, 1.05% by short-leg P&L, below the 90% threshold (cap would have applied to a pass); no red flag. **Per F-06 the recorded PASS 9/9, FRAGILE verdict above stands as recorded; what is withdrawn is the candidate's paper-path status — it earns no paper, and the index-reconstitution drift lens (this construction) is closed.** The back-loaded shape is confirmed as the story: the edge, if it exists, lives in 2021–2026 and does not generalise across the window. Files: `index_reconstitution_test100/validation/data_verification_log.md`, `validation/results/validation_report.md` / `validation_numbers.json` / `trades_W1.csv` (77) / `trades_W2.csv` (139) / `trades_W3.csv` (150) / `placebo_W1/W2/W3/pooled.csv` / `borrow_check.csv` (104) / `reproduction_check.json`, `validation/borrow_check.md`, `validation/run_log.md`, `validation/scripts/run_validation.py` (engine, run once) / `borrow_check.py`, `validation/PROGRESS.md`. Test #100 of the arsenal; zero admitted weapons, one CONTRIBUTOR (vol sleeve, portfolio-only), no provisional leads outstanding.

## Test #101 — News sentiment on GDELT (market-level tone, SPY, trailing-60 rank, 3-day hold, 2015–2026): FAIL — NULL, Gate W 2/9, t = −0.21

**Track B of the strategy improvement plan; the news leg on a new data source, GDELT (user chose GDELT free over NewsAPI Business $449/mo). Pre-registered in `design/news_gdelt_test101_preregistration.md` (FROZEN 2026-11-30). Run once, no tuning after seeing numbers.** **Design:** GDELT GKG 2.1 direct files only, exactly one 15-minute batch per trading day — the 13:00 UTC batch, pre-open year-round (DOC API excluded entirely: 429-blocked from this VM and ~3 months of coverage). Primary tone measure (ONE): mean AvgTone across all records in the day's batch; GCAM not used at all. Market-level tone traded on SPY only — per-ticker attribution from GKG organisation fields was shown not determinable in the probe (fields record mentions, not subject; exact legal names ~0 hits) and is CLOSED; the test was re-scoped pre-signal to market-level tone. Signal: trailing-60-trading-day rank of daily mean AvgTone; long if rank ≥ 49, short if rank ≤ 12; entry same day's 09:30 ET open (batch strictly before open every day, both EST/EDT); 3-trading-day hold (exit close d+2); $1,000 notional; $10k capital; max 1 concurrent; no pyramiding; 0.05% round-trip costs; gross cap 150% enforced. Window 2015-02-19 → 2026-10-30 (2,943 trading days); initial history 600 bars; OOS from 2017-07-07 (2,343 days); 9 blocks B1–B9. Judged under Protocol W + Ruler v2 (revised C10), 9-row tally incl. check 3; month breadth ≥ 12 binding. Placebo: tone-series shuffle, 200 perms, seed 42, signals REBUILT from the shuffled series (never permuted nets, per the #99 template); VOID if median placebo return ≥ 50% of true (V-1) or placebo t ≥ 2.0 in ≥ 5% of perms (V-2). Power stated honestly pre-signal: expected ~350–450 OOS trades, powered for the canonical 0.30% edge at central σ = 2.2% (expected t ≈ 2.79). A pass earns Protocol L second-window validation only. **Deviations (recorded in design §14 before any signal):** D-1 column-number correction (DATE col 2, V1Tone col 16, V1Themes col 8 — design's numbers off by one; first fetch attempt failed the format check on 100/100 files); D-2 embedded-newline parsing (2015-04-21 continuation lines joined before checks); D-3 two transient transport-failure episodes (shared keep-alive session degraded ~1,400 files in, ~99 consecutive timeout fails from 2020-10-19; second episode 40 timeout fails from 2024-05-01) — fetcher fixed (fresh session per file, `Connection: close`) and `recover_fetch.py` re-fetched exactly the `fetch-fail` days; D-4 transport switched to curl (subprocess, `--max-time 120`) for the final 68 files after requests wedged twice on connections that never timed out. No threshold, rule, date, or window changed.

**Data (verification passed, no block; log written BEFORE any signal):** GKG slice: 2,943 files attempted, **2,861 usable (97.21%)**, 82 skipped (2.79%) — 43 HTTP 404 (genuine archive gaps, spot-checked) + 39 thin batches (2–17 records, verified directly). **§3.5 block rule PASSES** (82 < 148). 0 format failures; tone parseable 100%; batch timestamp uniform `YYYYMMDD130000`; records per usable batch 341–4,857 (median 1,936). SPY: reused `index_reconstitution_test100/prices/SPY.csv`; 22/22 close spot-checks vs Yahoo chart API, max |diff| ≈ 6e-14. Timestamp discipline: 13:00 UTC strictly before the 09:30 ET open on all 2,943 days (0 violations). Calendar/blocks re-derived and matched to §5 exactly (OOS start 2017-07-07, first signal day 2015-05-14). Skipped days produce no signal, never interpolated (67 in OOS).

**Results — FAIL 2/9, NULL (496 OOS trades):** pooled OOS **−0.83% (−$83.25)**, mean net −0.017%/trade, sd 1.77%, t **−0.21**, bootstrap 95% CI [−0.177%, +0.140%] (includes zero), DD **−3.25%**, HHI 0.0074, month breadth 112, annualised per-trade Sharpe −0.069 (diagnostic). **Gate 2/9** — passes trade count (496) and DD only; fails return, beats-random (real −0.83% vs seed-42 −0.37%; 5-seed median −1.46%), avg gross/trade 0.033% < 0.05% cost, blocks 3/9, t; check 3 misses (vs SPY B&H +214.16%, non-binding). Concentration **not adjudicable (denominator guard)**: |pooled| $83.25 < $500, so the (b)/(c) shares (235.9%/258.9%) and literal C10 (146.5%) are denominator artefacts, reported not read. Blocks ($): B1 −16.29, B2 −56.76, B3 −9.59, B4 +148.89, B5 −114.65, B6 +125.34, B7 +33.02, B8 −101.95, B9 −91.27. Per-year ($): 2023 +157.54 best, 2026 −115.78 worst. Long/short split: **260 long (+$374.78)** vs **236 short (−$458.03)** — balanced by construction (604 long-signal days vs 552 short-signal days); mean `T_d` on long-signal days −0.336 vs short-signal days −0.931, so the rank construction worked and the long-bias channel is absent — the failure is not a bias artefact. Fragility **F = 0**: all six variations also fail (V1 −13.23% t = −3.35; V2 +0.41% t = 0.10; V5 1/6 blocks positive) — a clean, stable null. **Placebo does NOT void:** median placebo return −2.27%, p95 +3.62%; median t −0.58, p95 +0.94; **0.0%** of perms reach t ≥ 2.0 (V-2 does not fire); V-1 not applicable (true return ≤ 0). Skips: 448 already-held, 67 missing-batch OOS days, 0 missing-price; one window-end forced close (entry 2026-10-29, −$17.50); zero overlapping trades. Power: realised σ = 1.77% at n = 496 — detectable edge at 80% power **0.223%**/trade; a true 0.30% edge would have cleared t ≈ 3.77 in expectation. The NULL rules out a ≥ ~0.22% per-trade edge.

**Interpretation:** (1) The guardrail answer: aggregate news tone carries no tradeable edge at this power on this design. The rank construction removed the long-bias channel that voided #86, the OOS window spans four regimes (2018 vol shock, COVID crash, 2022 bear, 2023–26 bull), and the placebo is clean — yet the pooled return is negative, t = −0.21, and the algo loses to seed-42 random direction on the same entry days. (2) **The GDELT leg closes.** Per the design §0, the informational lens now stands at 0-for-2 powered fails (#85 dictionary, this test) with one void (#86 LLM) — and with no live leg left, since the 8-K legs and the GDELT leg have all been tried. (3) The failure is a return/t failure first, not a tail failure: DD and month breadth pass comfortably, and concentration is not adjudicable on a −$83 pooled total. What this does not say: news tone is uninformative in every construction — only that this trailing-60-rank, quintile, 3-day-hold, market-level construction has no edge at ≥ ~0.22%/trade. **No second-window validation triggered (fail, not a pass). No contributor-bar case arises** (single-asset, standalone bar). Files: `design/news_gdelt_test101_preregistration.md` (frozen design, deviations D-1–D-4 in §14), `news_gdelt_test101/fetch_gdelt.py` (fetch + in-memory reduction) / `recover_fetch.py` (recovery pass) / `engine.py` (engine, run once), `news_gdelt_test101/data_verification_log.md` (written BEFORE any signal) / `fetch_log.csv` (2,943 rows) / `daily_tone.csv` (2,861 rows) / `spy_close_spotcheck.json`, `news_gdelt_test101/results/report.md` / `numbers.json` / `trades.csv` (496 OOS trades) / `signal_log.csv` (2,943 days), `news_gdelt_test101/PROGRESS.md`. Test #101 of the arsenal; zero admitted weapons, one CONTRIBUTOR (vol sleeve, portfolio-only), no provisional leads outstanding.

## Test #102 — Supervised ML on cross-sectional fundamental + price features, stocks at breadth: FAIL — NULL, Gate W 4/9, t = −0.01

**The complexity test: HistGradientBoosting on 13 fundamental + price features vs its own random twin and vs a hand-built quality sort. Pre-registered in `design/ml_fundamentals_test102_preregistration.md` (FROZEN 2026-12-01, deviations D-1–D-4; data verification PASS, universe v4 under D-4 — shares cut entirely, valuation family untested). Run once, no tuning after seeing numbers.** **Design:** 13 rank-transformed features + 2 missingness indicators (ROE, ROA, accruals, leverage, revenue growth, NI growth, gross margin, R&D intensity, MOM1/MOM6/MOM12-1, vol63, mean daily dollar volume), label = next-month excess price return vs SPY; HistGradientBoostingRegressor (max_iter=300, lr=0.05, 31 leaves, min_samples_leaf=50, L2=1.0, random_state=42), walk-forward expanding window retrained from scratch at each of 142 formations (Dec 2014–Sep 2026), long top decile / short bottom decile (decile = max(10, floor(N/10))), $5,000/$5,000 dollar-neutral on $10,000, 1-month holds, 0.05% round-trip charged at exit on closing trades only. A1 = identical pipeline with training labels shuffled within each training month (seeds {42, 7, 123, 2024, 555}, seed 42 binding). A2 = hand-built quality-only ROE deciles (no value leg — B/M needs shares). Placebo = prediction shuffle within month, 200 perms, seed 42. Fragility V1–V6. Power stated pre-signal: ~7,100 trades, powered for ≥0.70%/month on the monthly unit.

**Data (verification passed, no block):** panel v3 non-shares columns, 43,002 feature rows over 189 feature-months; OOS names/month mean 253.4 (min 157, max 354); F9 missing 64.5%, F10 missing 75.6% (median-imputed + indicators); 193 included name-months excluded on core features (all non-positive revenue); 0 price-gap exclusions. Training rows at final fit 42,300. Full run 852 GBM fits, 2,440 s.

**Results — FAIL, NULL (7,084 OOS trades, powered):** pooled OOS **+2.93% (+$601.13)**, mean net −0.0009%/trade, t **−0.01**, bootstrap 95% CI [−0.271%, +0.266%] (includes zero), DD **−15.75%**, HHI 0.0006, month-close share 52.53% (2026-07) and quarter-close share 56.58% (2026-Q2) — both far over bars, not marginal (exceedances +27.5pp/+16.6pp > 5pp, so the §2.3 anchor is correctly not run; denominator guard does not bind, |pooled| $601 ≥ $500), blocks 4/9, monthly-portfolio t 0.24. **Gate 4/9** — passes return, beats-random (seed 42 +1.70%), trade count, benchmark (non-binding); fails avg gross/trade (+0.032% < 0.05%), DD, concentration, blocks, t. Top-5 share of winners' gross 1.09%; turnover 2.01/month; win rate 49.3%; EW B&H +186.65%. Blocks: B1 −0.07%, B2 +2.34%, B3 +8.66%, B4 −1.68%, B5 +3.57%, B6 −3.77%, B7 −0.33%, B8 +4.43%, B9 −9.17%. Per-year: 2015 +122, 2016 −490, 2017 +491, 2018 +995, 2019 +93, 2020 +5, 2021 +147, 2022 −343, 2023 +59, 2024 +587, 2025 −249, 2026 −815 — flat for eleven years, then the 2026 collapse (Jul −$802, Oct window-end −$926) drives the DD and concentration failures on a near-zero pooled total. **A1:** seed 42 +1.70% (t +0.11), 5-seed median −15.79% (seeds: 7 −15.79%, 123 −18.66%, 2024 −22.09%, 555 −4.59%) — A0 beats its random twin, but both are flat. **A2: +39.04% (+$3,581.64), t = 1.84, gate 6/9** (fails DD −18.54%, concentration, t) — the hand-built ROE sort beats the GBM decisively (+39.04% vs +2.93%). Per-leg: A0 long +273.93% (t 6.08) vs short −82.63% (t −5.95); A2 long +$7,834 (t 7.75) vs short −$4,252 (t −4.09) — both books are long-carried and the short leg gives it back; the pooled gap between A0 and A2 is entirely the short leg (+$7,814 vs +$7,834 long, −$7,213 vs −$4,252 short). **Placebo does NOT void:** median −7.14% (p5 −23.27%, p95 +11.81%), median t −0.48, 0.0% of perms reach t ≥ 2.0, median placebo DD −15.61% — the NULL is licensed. **Fragility F = 0** (all six variations also fail; V1 −18.77% t −1.21, V2 +5.40% t 0.11, V3 still 5/9, V5 3/6 blocks). Power: realised per-trade σ 11.55%, monthly σ 2.09% — the NULL rules out a ≥ ~0.38%/trade / ≥ ~0.49%/month edge.

**Interpretation:** (1) The guardrail answer: complexity is not the missing ingredient on this evidence — the GBM adds nothing over (in fact underperforms) the single-factor hand rule on the same universe, panel, costs, and window, and its random twin is nearly as good (+1.70% vs +2.93%). The nonlinear interactions the test was built to detect are not there at this power. This is the outcome complexity_question.md §4 pre-registered as the honest conclusion. (2) The failure is a return/t failure first (t = −0.01); the DD and concentration failures ride on the 2026 collapse of a flat book, and no fragility variation comes close to flipping the verdict. (3) The one real signal is long-only and unclaimed: the top-decile long leg makes +273.93% (t 6.08) vs EW B&H +186.65% — but the test is dollar-neutral, the short leg returns it all, and a long-only claim would be a new pre-registration with its own market-beta accounting; the A2 long leg shows the same strength from a hand rule, so even the long signal is not ML-specific. (4) What this does not say: fundamentals carry no edge in any construction — only that this monthly cross-sectional GBM ranker has no edge at ≥ ~0.38%/trade; the valuation family was never tested (shares cut under D-4). **No second-window validation triggered (fail, not a pass). No contributor-bar case arises** (standalone bar; no passing book). **The supervised-ML-on-fundamentals lens closes as run** (complexity_question.md candidate 1, 0-for-1 powered NULL). Files: `design/ml_fundamentals_test102_preregistration.md` (frozen design, deviations D-1–D-4), `ml_fundamentals_test102/scripts/run_test102.py` (engine, run once — smoke first, then one full run, 852 fits), `ml_fundamentals_test102/data_verification_log.md` (Stage D, PASS, universe v4), `ml_fundamentals_test102/results/report.md` / `numbers.json` / `trades_pooled.csv` (7,084 trades) / `trades_a1_seed42.csv` (7,084) / `trades_a2.csv` (7,084) / `equity_curve.csv` (142 months) / `placebo.csv` (200 perms) / `predictions.csv` (35,980 scores) / `features.parquet` (43,002 rows) / `run_log.md`, `ml_fundamentals_test102/PROGRESS.md`. Test #102 of the arsenal; zero admitted weapons, one CONTRIBUTOR (vol sleeve, portfolio-only), no provisional leads outstanding.
## Test #104 — Valuation family via per-share features (earnings yield): supervised ML ranker, stocks at breadth: FAIL — NULL, Gate W 7/9, t = 0.21

**Data (verification passed, no block):** EPS panel built from #102's on-disk EDGAR facts with the frozen construction verbatim, 165,034 rows (817 tickers × 202 months); 0 PIT violations; naive contamination 47.63%; OOS names/month mean 415.6 (min 350, max 476), no month below 300; 6,637 pool name-months excluded on core V1/V2; 0 price-gap, 0 label-missing exclusions; V3/V4 missing 8.23% each (median-imputed + indicators). Training rows at final fit 73,096. Full run 852 GBM fits, 4,934 s.

**Results — FAIL, NULL (11,662 OOS trades, powered):** pooled OOS **+2.40% (+$327.80)**, mean net +0.021%/trade, t **0.21**, bootstrap 95% CI [−0.173%, +0.214%] (includes zero), DD **−6.94%**, HHI 0.0003, month-close share 133.10% (2026-07) and quarter-close share 215.60% (2026-Q2) — but the denominator guard BINDS (|pooled| $327.80 < $500), so check 7 is not read (the >100% shares are denominator artefacts of the near-zero pooled total, same 2026 shape as #102), blocks 5/9, monthly-portfolio t 0.24. **Gate 7/9** — passes return, beats-random (seed 42 −12.19%), benchmark (non-binding), avg gross/trade (+0.0515% vs 0.05% cost, by 0.0015pp), trade count, DD, blocks; fails t. Top-5 share of winners' gross 0.82%; turnover 2.01/month; win rate 50.4%; costs $437.25 on 7,104 closing trades; EW B&H +190.74%. Blocks: B1 +2.21%, B2 +2.94%, B3 −2.99%, B4 −1.65%, B5 +0.59%, B6 +4.42%, B7 +0.89%, B8 −3.54%, B9 −0.22%. Per-year: 2015 +30, 2016 +343, 2017 +145, 2018 −296, 2019 −304, 2020 +102, 2021 +363, 2022 +202, 2023 −54, 2024 −134, 2025 −280, 2026 +211 — flat in every year. **A1:** seed 42 −12.19% (t −0.86), 5-seed median −1.21% (seeds: 7 +9.69%, 123 −1.21%, 2024 −4.91%, 555 +13.51%) — A0 beats its random twin, but two of five random twins beat the model outright. **A2: +21.45% (+$2,162.40), t = 1.42, gate 7/9** (fails concentration — month 39.13% (2020-11), quarter 45.03% (2020-Q4), guard does not bind — and t) — the hand-built earnings-yield sort beats the GBM decisively (+21.45% vs +2.40%). Per-leg: A0 long +225.39% (t 7.27) vs short −79.07% (t −6.93); A2 long +$9,570 vs short −$7,407 — both books are long-carried and the short leg gives it back; the pooled gap between A0 and A2 is the short leg (+$6,977 vs +$9,570 long, −$6,649 vs −$7,407 short). **Placebo does NOT void:** median −6.25% (p5 −21.63%, p95 +13.96%), median t −0.43, 0.5% of perms reach t ≥ 2.0, median placebo DD −13.50% — the NULL is licensed. **Fragility F = 0** (all six variations also fail; V1 −17.73% t −1.37, V2 +4.66% t 0.37, V5 2/6 blocks). Power: realised per-trade σ 10.52%, monthly σ 1.14% — the NULL rules out a ≥ ~0.27%/trade / ≥ ~0.27%/month edge.

**Interpretation:** (1) The guardrail answer: valuation features carry no ML-exploitable edge beyond the hand-built value sort — on this evidence. The GBM (+2.40%, t 0.21) is beaten decisively by the single-factor earnings-yield sort (+21.45%, t 1.42) on the same universe, panel, costs, and window, and two of its five random twins beat it outright. The nonlinear interactions the test was built to detect are not there at this power — the second consecutive test (#102, now #104) with exactly this shape, on two different fundamental families. (2) The failure is a t failure only: seven of nine checks pass or are not read, and no fragility variation moves t (even half costs give 0.37). The near-miss on check 4 (gross barely above cost) is itself the story — the decile spread earns almost exactly its own transaction cost and nothing more. (3) The one real signal is long-only and unclaimed — again: the top-decile long leg makes +225.39% (t 7.27) vs EW B&H +190.74%, but the test is dollar-neutral, the short leg returns it all, and a long-only claim would be a new pre-registration; the A2 long leg shows the same strength from a hand rule, so even the long signal is not ML-specific — and A2 wins on both legs here. (4) What this does not say: valuation carries no edge in any construction — only that this monthly GBM ranker has no edge at ≥ ~0.27%/trade; the hand-built V1 sort itself (+21.45%, t 1.42) does not pass either, and its concentration failure is real, not a denominator artefact, so no passing value claim hides inside this test. **No second-window validation triggered (fail, not a pass). No contributor-bar case arises** (standalone bar; no passing book). **The valuation family closes as run** (the family #102 cut under D-4, now tested at breadth via per-share EPS): supervised ML on valuation features is 0-for-1 with a powered NULL, and the ML-on-fundamentals lens is now 0-for-2 (#102, #104). Files: `design/valuation_pershare_test104_preregistration.md` (frozen design, no deviations), `valuation_pershare_test104/scripts/run_test104.py` (engine, run once — smoke first, then one full run, 852 fits), `valuation_pershare_test104/scripts/build_eps_panel.py` / `complete_verification.py` / `verify_eps_coverage.py`, `valuation_pershare_test104/data_verification_log.md` (Stage D, PASS, items 1–9 complete before any signal) / `data/panel_eps.parquet` (165,034 rows) / `data/eps_coverage.json` / `data/verification_results104.json`, `valuation_pershare_test104/results/report.md` / `numbers.json` / `trades_pooled.csv` (11,662 trades) / `trades_a1_seed42.csv` (11,662) / `trades_a2.csv` (11,662) / `equity_curve.csv` (142 months) / `placebo.csv` (200 perms) / `predictions.csv` (59,012 scores) / `features.parquet` (74,049 rows) / `run_log.md`, `valuation_pershare_test104/PROGRESS.md`. Test #104 of the arsenal; zero admitted weapons, one CONTRIBUTOR (vol sleeve, portfolio-only), no provisional leads outstanding.

## Test #106 — Mechanical chart patterns (head & shoulders, inverse H&S, double top, double bottom, pivot-arithmetic definitions, neckline/valley breaks, 20-day hold, S&P 500 breadth, 2010–2026): FAIL — NULL, Gate W 4/9, t = −1.80

**The last untested technical-analysis family, defined without discretion and judged under the same ruler as everything else. Pre-registered in `design/chart_patterns_test106_preregistration.md` (FROZEN 2026-12-01, no deviations). Run once, no tuning after seeing numbers.** **Design:** 4 patterns in 2 families (HS/IHS 5-pivot, DT/DB 3-pivot), pivots = strict extremum over ±5 bars, span 15–60 bars, completion ≥6 bars after the last pivot (look-ahead proof by construction); triangles and all other shapes CUT pre-signal (no textbook-fixed tolerance); entry open t+1 after a close beyond the neckline/valley, exit close t+20 (fixed hold, no target/stop); $1,000 notional, max 10 concurrent, 0.05% round-trip, $10k capital; universe S&P 500 per completion date (daily walk-back roster); window 2010-01-01 → 2026-10-31; 9 blocks by entry date. Judged under Protocol W + Ruler v2 (9 binding checks incl. month breadth ≥ 12; a not-read concentration check under the denominator guard is NOT a pass). A1 = random entry dates through the identical stack (deciding check); placebo = entry-date shuffle, 200 perms, void triggers V-1/V-2/V-3. Fragility V1–V6. Power stated pre-signal: expected ~1,500–2,100 pooled trades (slot-bound), powered for ≥~0.5%/trade, NOT for the canonical 0.30%.

**Data (verification passed, no block; log written BEFORE any signal):** daily roster verified 202/202 month-ends exact vs #102's monthly roster, 6/6 daily spot-checks, FB→META gap confirmed; full-universe Yahoo fetch 636 fetched / 187 failed (167 × 404 delisted, recorded not substituted); SPY calendar 4,233 bars; anchors AAPL 2020-01-02 $75.0875, SPY $324.8700 — PASS.

**Results — FAIL, NULL (1,988 OOS trades, powered):** pooled OOS **−70.61% (−$7,060.62)**, mean net −0.355%/trade, sd 8.82%, t **−1.80**, bootstrap 95% CI [−0.744%, +0.037%] (includes zero), DD **−86.72%** (peak $11,178.40 on 2011-03-16 → trough $1,485.01 on 2021-03-23; final equity $2,939.38), HHI 0.0019, month-close share 14.88% (2011-09) and quarter-close share 19.00% (2021-Q1), literal C10 episode 18.92% (diagnostic), month breadth 195, blocks 4/9, monthly-portfolio t −1.38 over 195 months. **Gate 4/9** — passes beats-random (check 2), trade count, concentration, month breadth; fails return, avg gross/trade (−0.305% < 0.05% cost), DD, blocks, t; check 3 misses (vs SPY B&H +566.83%, EW B&H +892.76%, non-binding). Blocks ($): B1 −2,068.30, B2 +1,384.10, B3 +189.06, B4 −872.80, B5 −1,881.40, B6 −5,135.91, B7 +806.94, B8 +1,517.73, B9 −1,000.05. **A1:** seed 42 −78.69% (n = 1,613, t = −2.24), 5-seed median −5.69% (seeds: 42 −78.69%, 7 +11.18%, 123 +70.70%, 2024 −5.69%, 555 −31.10%) — A0 beats seed 42 but loses to the median; the ±70pp seed dispersion is itself a finding (random 20-day holds cluster in the same regimes). **Placebo does NOT void:** median −4.56% (p5 −67.37%, p95 +58.28%), median t −0.12, 0.0% of perms reach t ≥ 2.0, median placebo DD −36.59%; V-1/V-2 recorded not applicable (real return ≤ 0 — the triggers are written for the positive case, design §10.4 / #101 precedent; raw values in `numbers.json` so the literal reading can be re-derived, under which the verdict would read VOID). **Fragility F = 0** (all six variations also fail; V1 −120.31% t = −3.06, V2 −65.64% t = −1.67, V6 3/9). Per-pattern: HS 2/9 (−8.06%, t = −0.97, 92 trades), IHS 7/9 (+6.70%, t = 0.63, 137; fails concentration — one month 84.6% — and t), DT 3/9 (−125.98%, t = −4.69, 897), DB 7/9 (+56.74%, t = 2.27, 862; fails its own random twin +90.25% and DD −15.92%). Per-direction: long 7/9 (+63.44%, t = 2.34, 999; fails random twin +172.88% and DD −18.96%), short 3/9 (−134.04%, t = −4.76, 989). Completions 13,995 (HS 786, IHS 855, DT 6,493, DB 5,861) → 10,366 candidates (not-member 3,451; <126 bars 178; missing price 0) → 1,988 traded (slot skips 8,372; already-held 6; forced closes 10). Power: realised σ 8.82% at n = 1,988 — detectable edge at 80% power **0.55%**/trade; the NULL rules out a ≥ ~0.5% per-trade edge, not 0.30%.

**Interpretation:** (1) The short leg is the failure, and it is decisive: DT shorts lose −1.35%/trade gross (t = −4.69) and the short book −134.04% (t = −4.76) — shorting textbook reversal breaks into a 17-year bull market loses systematically. (2) The long leg's positive return is drift, not pattern timing: longs make +63.44% (t = 2.34) but random 20-day long holds of the same tickers make +172.88% (seed 42); DB's t = 2.27 likewise loses to its own random twin (+90.25%). (3) Concentration is NOT the story: largest single-completion-date share 10.30%, month/quarter shares well inside bars — the failure is a return failure spread across 17 years. (4) No passing pattern hides inside: the best pattern (DB, 7/9) fails its own random baseline and drawdown; IHS (7/9) fails concentration and significance. **No second-window validation triggered (fail, not a pass). No contributor-bar case arises** (standalone bar; no passing book). **The chart-pattern lens closes as run** — the last untested TA family, tested at breadth with 1,988 powered trades, a clean placebo, and F = 0. Files: `design/chart_patterns_test106_preregistration.md` (frozen design, no deviations), `chart_patterns_test106/scripts/run_test106.py` (engine, run once — smoke first, then one full run, 277 s) / `detect_patterns.py` (frozen detector, sha256 `8bae0d53…d62`) / `verify_daily_roster.py` / `fetch_prices.py` / `verify_results106.py` (independent recomputation of every headline number from the saved outputs — all checks pass), `chart_patterns_test106/data_verification_log.md` (extended pre-signal, §§8–10) / `data/roster_daily_check.json` / `data/fetch_log.json` / `prices/` (636 tickers), `chart_patterns_test106/results/report.md` / `numbers.json` / `trades_pooled.csv` (1,988 trades) / `trades_a1_seed42.csv` (1,613) / `equity_curve.csv` (4,233 days) / `placebo.csv` (200 perms) / `completions.csv` (13,995) / `run_log.md`, `chart_patterns_test106/PROGRESS.md`. Test #106 of the arsenal; zero admitted weapons, one CONTRIBUTOR (vol sleeve, portfolio-only), no provisional leads outstanding.

## Test #109 — Actual share repurchases (executed buybacks, TTM repurchase $ / TTM revenue), stocks at breadth: BLOCKED at Stage D — no test run, no verdict

**The design:** TTM repurchase dollars / TTM revenue ("buyback intensity"), monthly cross-sectional ranker, long top decile / short bottom decile, dollar-neutral, 0.05% round-trip at exit, $10k, OOS Jan 2015–Oct 2026 (142 months, same window as #102/#104). Repurchase dollars from a frozen-priority tag union (`PaymentsForRepurchaseOfCommonStock` > `TreasuryStockValueAcquiredCostMethod` > `StockRepurchasedDuringPeriodValue` > `StockRepurchasedAndRetiredDuringPeriodValue`, one tag per (name, period), never summed); no shares anywhere (the D-4 ban — no share counts, no market-cap ratios, no fourth cleaning round). Pre-registered in `design/buyback_actuals_test109_preregistration.md` (FROZEN 2026-12-01, amended pre-signal under D-109-2; no signal computed under any version). Guardrail: a positive would rule out that actual repurchase intensity carries no edge — a new signal (executed buybacks, not announcements, which is test #108 under a separate coordinator) with a mechanism (management returning cash at scale) distinct from fundamentals ranking and announcement effects. Judged under Protocol W + Ruler v2; A1 = within-month intensity shuffle (deciding check); placebo = 200 perms of the same shuffle, void triggers V-1/V-2/V-3; fragility V1–V6. Power stated pre-signal: ~13,000 expected trades, detectable ≥ ~0.25%/trade nominal, ≥ ~0.7%/month on the conservative monthly unit.

**Stage D (verification BLOCKED twice; log written BEFORE any signal):** first verification BLOCKED on D-109-2 — the frozen median tie-break (borrowed verbatim from #102 §3) blends different XBRL contexts into values appearing in no filing. Coordinator-verified on the raw companyfacts: AON FY2025 treasury Q2 carries $500M (YTD, `start` 2025-01-01) and $250M (quarterly, `start` 2025-04-01) in one filing (panel median $375M); AON's retired-value 10-K carries $1,000M (the year's flow) and $26,200M (cumulative balance since 2012) — median $13,600M, ~13× the true flow. Census: 3,647 of 56,460 winning groups (6.5%, 362 tickers) conflict with max/min > 2×, including the priority-1 cash-flow tag (547 groups). Design amended pre-signal (D-109-2): context selection by `start` field (earliest in-year `start`; FY start → YTD, differenced via sequential running-sum; later in-year `start` → standalone quarterly, used as-is; `start` < FY start ignored; median only within one context), per-group not per-tag, applied to all flow tags including revenue; cross-context agreement check added to §11 item 3; the sum check re-scoped as an arithmetic identity (it cannot validate values); pre-committed stopping point recorded (a second Stage D failure blocks the test, no further rule round). **Rebuild BLOCKED under the stopping point:** cross-context agreement 18/20 on the sample (full population 4,082/4,538 = 89.95%, vs the 100% modulo $1 bar) and 13.1% of winning groups with no in-year context (7,542/57,592, vs the 10% bar); tag-union coverage 94.8% (779/822) passes. The agreement failure is structural, not rounding: 196 of 456 failures exceed 1% of the quarterly value, 122 exceed $10M, max $4.7B; even at a 1% tolerance the rate is only 95.68%. Coordinator-verified on raw facts: PYPL FY2017 10-K carries $1,006M (annual flow) and $4,999M (Q4 context) for the same tag — the Q4-context value exceeds the annual total, so it cannot be the quarter's flow. Other verified disagreements: ADM FY2024 Q2 (differenced $1,481M vs quarterly $1,018M — non-monotonic YTD), AMAT FY2011 Q2 (Q1 YTD −$150M — the treasury tag nets reversals), FITB 2019 Q2 (−$2,026M vs −$200M), DD/DWDP 2019 Q3 (−$1,220M vs +$359M — sign flip). By tag the cash-flow tag is worst (81.7% agreement) — the tag supplying 94% of merged periods. The AON cases still verify exactly, so the rule resolves the documented cases but does not generalise. The engine (`buyback_actuals_test109/scripts/run_test109.py`, written, audited) never ran — not even smoke; `results/` is empty; no signal was computed at any point. Everything else in §11 verified clean on re-run: roster 5/5, EDGAR fetch (6 CIKs 404), AAPL FY2026 spot check matching the probe exactly, revenue TTM reconciled vs #102's panel on 10 names (97/110, worst GOOGL 2021-12 at 28.2% — the D-109-2 build governs #109's denominator per the design), 0 PIT violations, anchors exact, shares-ban audit PASS (0 shares-tag references in build/engine/verify).

**Interpretation:** (1) The XBRL context structure is not reliably machine-readable for this signal under the amended rule — the exact outcome the stopping point anticipates, and no further rule round is permitted by the design. The YTD and quarterly contexts in the same filing genuinely disagree about the quarter's flow for ~10% of groups; there is no clean selection rule that recovers the flow, and the 13.1% of groups with no in-year context would thin the panel on top of it. (2) The sum check is vacuous as a validation — it is an algebraic identity given the differencing construction, and it passed on the corrupted median panel. The cross-context agreement check is the real validation, and it failed; any future XBRL-flow test should lead with it. (3) Flagged, not asserted: #102 and #104 used the same median tie-break (and #102's revenue panel a first-wins extraction) for flow tags. The revenue reconciliation (97/110 vs #102's panel, worst 28.2%) shows the D-109-2 build differs from #102's panel on some names. Whether #102/#104's panels carry the same context corruption is an open question for the parent — this test does not re-score them and makes no claim about their verdicts. (4) The buyback-actuals lens closes as a buildable signal from free EDGAR XBRL as constructed here; the announcements construction (#108) is a different signal (8-K text, not XBRL tags) and is unaffected. Files: `design/buyback_actuals_test109_preregistration.md` (frozen design, deviations D-109-1/D-109-2 + stopping point), `buyback_actuals_test109/data_verification_log.md` (full §11 log, verdict BLOCKED; median-rule log preserved at `data/data_verification_log_median_rule.md`), `buyback_actuals_test109/data/panel_repurchases.parquet` (D-109-2 build, 165,034 rows — must NOT be used for signal; median-rule panel quarantined as `panel_repurchases_MEDIAN_DO_NOT_USE.parquet`), `buyback_actuals_test109/data/verification_results109.json` / `stage_d_diagnostics.json`, `buyback_actuals_test109/scripts/build_repurchase_panel.py` / `verify_stage_d.py` / `run_test109.py` (engine written, never executed), `buyback_actuals_test109/PROGRESS.md`. Test #109 of the arsenal; zero admitted weapons, one CONTRIBUTOR (vol sleeve, portfolio-only), no provisional leads outstanding.

## Test #108 — Buyback announcements (rule-based classifier on 8-K + EX-99.1, S&P 500, 20-day hold): VOID — gate passes 8/9, placebo voids on all three triggers

**The announcements test: a frozen rule-based classifier reads 8-K bodies and EX-99.1 exhibits for new buyback authorizations and increases, and the portfolio buys the announcing S&P 500 names for 20 trading days. Pre-registered in `design/buyback_announcements_test108_preregistration.md` (FROZEN 2026-12-01, deviations D-1/D-2/D-3). Run once, no tuning after seeing numbers.** **Design:** classifier on 8-K body + EX-99.1 text (structure-aware splitter, verb↔noun proximity ≤25 words, scoped disqualifiers, `refreshed`/`increases` verbs); NEW = initiations + increases pooled; entry close of the first trading day after the filing date; 20-trading-day hold; $200/position, max 50 concurrent, $10k book, 0.05% exit cost; OOS Jan 2015–Oct 2026 (142 months). Controls frozen: Item 2.02 filings excluded entirely (§4), $10M dollar floor (§5.3), stale dedupe S1 (text date >30 days) + S2 (same CIK + amount ±10% within 180 days, keep earliest), universe S&P 500 at entry date, no shares anywhere (D-4). Protocol W + Ruler v2 (§9.1 layout: check 2 is beats-random, check 9 is t ≥ 2.0, DD ≤ 15%, trade count ≥ 30). A1 = random entry-date shuffle (seeds {42, 7, 123, 2024, 555}, seed 42 binding, deciding check); secondary ablation = name shuffle; placebo = 200 perms of signal→name shuffle, V-1/V-2/V-3 verbatim; fragility V1–V6. Power stated pre-signal: ~370 usable OOS events, powered for ≥ ~0.5%/trade, NOT for 0.30%.

**Classifier validation (the design gate, §3.8):** round 1 (seed 7, fresh 40) BLOCKED at precision 17/22 = 77.3% (recall 85.0%) — all 5 FPs the merged-sentence defect, all 3 FNs disqualifier scope. Revision D-3 recorded before any new-sample validation. Round 2 (seed 99, fresh 40, excluding both the probe's 30 and round-1's 40) PASSED: precision 15/18 = 83.3%, recall 15/18 = 83.3% (TP 15, FP 3, FN 3, TN 19; UNCLASSIFIED 10.0%). No further revision in the round whatever the full run showed.

**Data (verification passed, no block; log written BEFORE any signal):** efts phrase screen 39,862 hits → 33,550 distinct filings 2010–2026, all classified (0 bad JSON lines); NEW 11,839 (initiation 8,100, increase 3,739), MENTION 7,089, BOILERPLATE 6,701, UNCLASSIFIED 2,935 (8.7%), STALE 2,687, EXECUTION 1,607, AMOUNT_MISSING 414, NCIB 135, UPDATE 125, FALSE_POSITIVE 3, unfetchable 15 (all `index.json` 502/504). Roster 5/5 spot-checks vs #100's events.csv (effective-at-close convention: member_from = eff+1, member_to = eff). Anchors AAPL 2020-01-02 $75.0875, SPY $324.87 — PASS. PIT violations 0. Stage D was interrupted twice by external runtime restarts and resumed cleanly both times from per-filing checkpoints; `N_WORKERS` raised 6 → 12 between restarts (governor unchanged at 0.12 s, ≤ ~8 req/s). Phase 1 funnel: NEW 11,839 → earnings −7,502 (63.4%) → floor −869 (excluded median $3,000; included median $187.5M) → S2 dedupe −265 → 3,203 → no CIK in map −2,337 → no availability date 3 → not a roster member −220 → no entry price −127 → **370 usable OOS events** (146 pre-OOS anchor the dedupe). S2 spot-check 5/5 genuine re-reports.

**Results — VOID, gate 8/9 (367 OOS trades, powered):** pooled OOS **+9.22% (+$922.34)**, mean net +1.26%/trade, mean gross +1.31%, t **2.89**, bootstrap 95% CI [0.42%, 2.09%], DD **−3.24%**, HHI 0.0091, month-close share 16.46% (2020-04) and quarter-close share 21.87% (2020Q2), literal C10 episode 19.39% ($178.85, 2020-04-02, diagnostic), blocks 7/9, monthly-portfolio t 2.13. **Gate 8/9** — all 8 binding checks pass (return, beats-random, gross > cost, trade count, DD, concentration, blocks, t); only the non-binding benchmark check fails (vs EW B&H +157.25%). **A1:** seed 42 +8.74% (t 2.46), 5-seed median +8.74% (range +7.89% to +13.05%) — A0 beats the binding seed by 0.48pp, but every random-date seed is positive with t ≥ 2.17. **Secondary name-shuffle: median +11.79%** (seeds +6.79% to +17.20%) — random names beat the announcing names. **Placebo VOIDS on all three triggers:** median +9.39% (p5 +4.34%, p95 +14.02%), median t 2.76, **76.5%** of perms reach t ≥ 2.0 (V-1: +9.22% ≤ +9.39%; V-2: +9.39% ≥ 50% of true; V-3: 76.5% ≥ 5%). **Fragility F = 1** (only V1, the 0.30% cost stress, flips — +7.36%, t 2.31, fails check 2 vs A1-42; V2–V6 pass). Per-year ($): 2023 +301.55 best, 2020 +202.23, 2021 +164.91, 2026 +166.36; 2018 −22.15, 2019 −21.32, 2022 −34.88 worst. Largest entry month 2020-03 (16.5% of pooled $, +$152.32). Power: realised per-trade σ = 8.33% at n = 367 — detectable edge at 80% power **~1.22%**/trade; the VOID, not the power, is the binding statement. Every headline number was independently re-derived from the saved CSVs (all checks pass).

**Interpretation:** (1) The sixth gate pass voided by its own placebo (#86, #90, #92, #93, #95, now #108) — and the cleanest demonstration of the pattern: the signal clears every binding check, yet random names on the same clustered dates earn more (+9.39% median placebo, +11.79% median name-shuffle) and 76.5% of random name sets reach t ≥ 2.0. Neither timing (A1 median +8.74%) nor selection carries an edge; the +9.22% is market drift under clustered 20-day holds, and the announcing names are slightly worse than random ones. (2) The §4 earnings exclusion was load-bearing: 63.4% of classified NEW events sit in Item 2.02 filings in every year — without it this would have been a re-test of the closed PEAD lens wearing a buyback costume. (3) The S&P 500 universe is the binding constraint on scale, not the classifier: 11,839 NEW events collapse to 370 usable ones, mostly because 2,337 events have no CIK in the ticker map and 220 more are not members on their entry date — there is no headroom to slice initiations vs increases with any power, and the placebo says there is nothing to slice. **No second-window validation triggered (void, not a pass). No contributor-bar case arises** (standalone bar; no passing book). **The buyback-announcements lens closes as run** — the announcement itself, at a 20-day hold on S&P 500 names, carries no edge over random names on the same dates. Files: `design/buyback_announcements_test108_preregistration.md` (frozen design, deviations D-1–D-3), `buyback_announcements_test108/scripts/stage_d_fetch_classify.py` (fetch + classify, 33,550 filings) / `stage_e_engine.py` (engine, run once — smoke first, then one full run, 75.8 s) / `classify_buyback.py` (D-3 classifier), `buyback_announcements_test108/data_verification_log.md` (full §7 log, §§7.1–7.11 complete) / `data/classified_<year>.jsonl` (17 files, 33,550 records) / `data/efts_full.json` / `data/dedupe_s2_duplicates.json`, `buyback_announcements_test108/results/report.md` / `numbers.json` / `trades_pooled.csv` (367 trades) / `trades_a1_seed42.csv` (356) / `trades_a2.csv` (359) / `equity_curve.csv` (4,233 days) / `placebo.csv` (200 perms). Test #108 of the arsenal; zero admitted weapons, one CONTRIBUTOR (vol sleeve, portfolio-only), no provisional leads outstanding.

## Test #111 — Fed liquidity as risk-asset timing (weekly change in net liquidity → SPY, 1-week hold): FAIL — NULL, Gate W 7/8 binding, t = 2.64

**Pioneer ideation entry 4, tested at breadth over 23 years: the weekly change in net liquidity (Fed assets minus TGA minus reverse repo) does not time SPY. Pre-registered in `design/fed_liquidity_test111_preregistration.md` (FROZEN 2026-12-01, one post-freeze code fix D-0, design unchanged). Run once, no tuning after seeing numbers.** **Design:** NL(t) = WALCL − WTREGEN − RRPONTSYD (all $B, Wednesday observations); long SPY if ΔNL > 0, flat if ΔNL ≤ 0 — binary, no threshold; signal computed Friday after close from Wednesday values (H.4.1 Thursday, Daily Treasury Statement Thursday, ON RRP results same-day — all public by Friday); entry Monday open, exit next Monday open (Monday holiday → first trading day of the week; verified: 2007-01-03 Wednesday entry, New Year's Day + Ford funeral; 2012-10-31, Hurricane Sandy); each long week is one trade (close + re-enter each Monday — overstates costs vs holding through, so the test is a conservative lower bound); $10k book, fully invested when long, cash when flat, 0.05% round-trip at exit, no shorting (long-only default); primary asset SPY only (BTC not tested as primary). OOS 2003-02-24 → 2026-11-30 (1,241 signal weeks, 9 blocks). Judged under Protocol W + Ruler v2. A1 = signal-sequence shuffle (seeds {42, 7, 123, 555, 2026}, seed 42 binding); placebo = 200 perms shuffling the ΔNL series, V-1/V-2/V-3 verbatim; fragility V1–V6. Power stated pre-signal: ~600–650 expected long trades, powered for ≥ ~0.25%/trade.

**Data (verification passed, no block; log written BEFORE any signal):** FRED CSVs, no key — WALCL 1,250 weekly (all Wednesdays, 7-day spacing, 0 missing), WTREGEN 1,250 weekly (same), RRPONTSYD 6,213 daily with 2,835 blanks → 0 per §1.1 (overnight repo matures daily; no operation = no outstanding balance; pre-2013 max $26B, post-2014 ~12/year holidays; max $2,553.7B on 2022-12-30). Joint availability from RRPONTSYD start 2003-02-07 → first weekly observation 2003-02-12, first ΔNL week 2003-02-19. SPY daily OHLC from Yahoo, 6,017 bars 2003-01-02 → 2026-12-01, 0 missing opens, 1,128 Mondays all with opens; anchors 2015-01-05 $204.17, 2020-01-02 $323.54, 2024-01-02 $472.16. **D-0:** `build_weekly` initially included 8 pre-joint-availability weeks (2002-12-25–2003-02-05) with RRP imputed 0 where the series did not exist; fixed to start 2003-02-12 per §1, first run's numbers discarded, single counted run is post-fix.

**Results — FAIL, NULL (673 OOS trades, powered):** pooled OOS **+169.17% (+$16,916.68)**, mean net +0.251%/trade, mean gross +0.301%/trade, t **2.64**, bootstrap 95% CI [+0.065%, +0.439%] (excludes zero), DD **−41.56%** (peak $15,197.82 week of 2007-02-21 → trough $8,881.37 on 2008-10-22), final equity $26,916.68. **Gate 7/8 binding** — passes return, beats-random, avg gross/trade, trade count, concentration, blocks (8/9), t; **fails DD only**. Check 3 (non-binding) fails: SPY B&H +765.76% vs strategy +169.17%. HHI 0.0052, month-close 18.28%, quarter-close 16.39% (guard does not bind), literal C10 episode 7.81% (diagnostic — no two trades overlap). Blocks ($): +3,529 / −786 / +13 / +590 / +736 / +2,306 / +3,402 / +3,360 / +3,766. Monthly-portfolio t 2.65 over 284 months. Long weeks 673/1,241 = 54.2%. Per-year ($): 2008 −4,307 worst; only 2005, 2007, 2008 negative; 2022 +1,638. **A1:** seed 42 +$5,936.72, 5-seed median +$8,420.03 — real beats every random twin. **Placebo VOIDS on V-2 and V-3:** median placebo +$9,822.89 = 58.1% of true (V-2); placebo t ≥ 2.0 in **31.0%** of perms (V-3); median placebo t 1.60; V-1 does not fire. Per the #106 precedent the void supersedes a gate PASS; at 7/8 there is no pass to void, so FAIL NULL stands with the void recorded. **Fragility F = 0** (all six variations also fail; V3 DD 25% still fails at −41.56%). Power: realised σ 2.47%/trade at n = 673 — detectable edge 0.27%/trade; the NULL rules out ≥ ~0.27%/trade. Every headline number independently re-derived from the saved CSVs (all checks pass).

**Interpretation:** (1) The mechanism is backwards in crises: net liquidity expands as the Fed's RESPONSE to stress (QE), so the signal is long into falling markets — long 32/53 weeks in 2008, −$4,306.78, and the −41.56% drawdown is the 2007–2008 crash ridden long. The 2022 mirror proves it the other way: QT made ΔNL negative, the strategy sat flat 28/52 weeks and made +$1,638.44 while SPY fell. A timing rule keyed to a counter-cyclical policy variable inherits the cycle's direction. (2) The positive return is drift, not timing: random weekly timing earns 58% of the return and clears t ≥ 2.0 in 31% of permutations — being long half the weeks in a 23-year bull market is most of the story. (3) Drawdown is the binding failure and is structural, not a sizing artefact: a fully-invested-when-long single-asset rule carries the market's drawdown on the weeks it happens to be long, and this rule is systematically long in the worst weeks. **No second-window validation triggered (fail, not a pass). No contributor-bar case arises** (standalone bar; no passing book). **The Fed-liquidity lens closes as run** (pioneer ideation entry 4, 0-for-1 powered NULL). Files: `design/fed_liquidity_test111_preregistration.md` (frozen design, D-0 code fix), `fed_liquidity_test111/scripts/run_test111.py` (engine, run once, 20 s), `fed_liquidity_test111/data/data_verification_log.md` / `data/WALCL.csv` / `RRPONTSYD.csv` / `WTREGEN.csv` / `SPY_daily.csv`, `fed_liquidity_test111/results/report.md` / `numbers.json` / `trades_pooled.csv` (673 trades) / `equity_curve.csv` (1,242 rows) / `placebo.csv` (200 perms). Test #111 of the arsenal; zero admitted weapons, one CONTRIBUTOR (vol sleeve, portfolio-only), no provisional leads outstanding.

## Test #110 — On-chain crypto (CoinMetrics Community API: active-address momentum, MVRV mean-reversion, exchange net flows; BTC+ETH flows, 12-asset network legs, 2015–2026): FAIL — NULL, Gate W 1/9, t = −2.37

**The first new-data lens of the ground-zero redesign, and the first test of a data family never used in any test: on-chain metrics instead of price. Pre-registered in `design/onchain_crypto_test110_preregistration.md` (FROZEN 2026-12-01, deviation D-1 only). Run once, no tuning after seeing numbers.** **Design:** CoinMetrics Community API, free, no key (CC BY-NC 4.0). Universe 12 non-stablecoin assets with AdrActCnt history (btc, eth, ltc, bch, xrp, doge, ada, link, dot, trx, bnb, uni; SOL excluded — 403 on free tier). Leg A (PRIMARY): weekly cross-sectional active-address momentum — z-score of 7-day AdrActCnt growth vs trailing 90d, long top 3 / short bottom 3, $1,500/position, 7-day hold. Leg B (PRIMARY): monthly MVRV mean-reversion — z-score of CapMVRVCur vs trailing 365d, long z ≤ −1 / short z ≥ +1 (cap 10), $1,000/position, 30-day hold. Leg C (SECONDARY / DIAGNOSTIC ONLY): weekly exchange net-flow z-score (FlowInExUSD − FlowOutExUSD), BTC+ETH only, long z ≤ −1 / short z ≥ +1, $1,000/position, 7-day hold. Entry D+1 close on date-D values (next-day availability verified). Costs 0.10% round-trip at exit (ruler §1 crypto rate; the brief listed 0.05% — the equities rate would understate crypto costs; V2 half-cost 0.05% tests it). $10k book, fixed notionals. OOS signal dates 2015-01-01 → 2026-10-30 (entries); exits run to natural close; no forced closes. Protocol W + Ruler v2. A1 = random assignment preserving per-date counts (seeds {42, 7, 123, 2024, 555}); placebo = 200 perms of within-date score permutation, V-1/V-2/V-3; fragility V1–V6. Power stated pre-signal: expected ~3,000 pooled trades, detectable ~0.26%/trade at σ = 5%. **The restatement handling (design §0, frozen before any signal):** CoinMetrics exchange-flow history was restated in full in April 2026 — every historical flow/balance value carries an April 2026 status-time (confirmed on this test's own fetch). The pooled book and the verdict use ONLY non-restated metrics (legs A+B); flows are leg C, diagnostic-only, excluded from the book, and can never change the verdict. Sensitivities S1 (cross-check vs frozen Glassnode charts) and S2 (leg C split at 2026-04-01) pre-registered.

**Data (verification passed, no block; log written BEFORE any signal):** 12 requests, 42,856 panel rows. Anchors exact: BTC PriceUSD 2015-01-01 $314.78, CapMVRVCur 0.9827, AdrActCnt 145,765, FlowIn $5,242,782, FlowOut $4,344,172; AdrActCnt 2026-12-01 793,208. Coverage 97.9–100% for 10 assets; TRX has no CapMVRVCur (leg A only); flows BTC+ETH only. New finding: DOT AdrActCnt 31.0% and BNB 19.1% non-null — sparse throughout, not late-starting — mostly ineligible for leg A under the ≥60-valid-g rule (frozen eligibility rule handles it). Zero/negative prices: 0. Blockchain.com cross-check: market-price is a daily average vs CoinMetrics' 00:00 UTC close — diffs (+1.97%, −7.3%, −1.0%) are intraday range, not data error. **Engine bug found in verification, fixed pre-verdict (no design change):** leg C was computed inside the leg-A branch, so a `continue` on <6 leg-A-eligible assets skipped leg C entirely before Oct 2017 (first signal showed 2017-10-30 although its z-scores exist from Mar 2015). Fixed so leg C is computed independently; the full run was repeated with the corrected engine. A0 pooled (A+B) numbers are byte-identical before/after the fix (pooled CSV identical, all headline numbers identical) — the verdict is unaffected. Corrected leg C: 288 → 379 trades. A1 pooled numbers differ between runs only because the corrected code draws additional RNG values for leg C, shifting the random stream; the A1 procedure and seeds are unchanged. Deviation D-1 (pre-smoke): smoke window extended from the first 2 years to signal dates ≤ 2018-12-31 so the smoke exercises all three legs; smoke discarded.

**Results — FAIL, NULL (3,303 pooled OOS trades, powered):** pooled OOS **−381.80% (−$38,179.51)**, mean net −1.12%/trade, mean gross −1.02%/trade, realised σ **27.21%/trade**, t **−2.37**, bootstrap 95% CI [−2.06%, −0.23%] (excludes zero — significantly *negative*), max DD **−370.89%** (peak $12,974.23 on 2017-03-31 → trough −$35,146.11 on 2022-06-18; final equity −$28,179.51 — the book goes negative), HHI 0.0018, month-close share 35.22% (2017-05), quarter-close share 36.08% (2021Q2), literal C10 episode 33.80% ($12,909.98, 2021-04-13, diagnostic), blocks **3/9**, monthly-portfolio t −1.61 over 142 months, turnover 3.66/month. **Gate 1/9** — only check 5 (trade count) passes; fails return, beats-random, benchmark (vs cash 0%, non-binding), avg gross/trade, DD, concentration, blocks, t. Blocks ($): B1 +25, B2 −10,681, B3 −3,527, B4 +3,903, B5 −29,049, B6 −1,279, B7 −4,396, B8 +9,326, B9 −2,500. **Per leg:** Leg A (activity) −32.12% (−$3,212.36), 2,826 trades, t −0.24, DD −72.48% — roughly flat, no edge; longs +$31,306 (+1.48%/trade), shorts −$34,519 (−1.63%/trade); first signal 2017-10-23 as designed, 471 Mondays with picks. Leg B (MVRV) −349.67% (−$34,967.15), 477 trades, t −2.75, DD −338.93% — significantly negative; shorts −$41,192 (−18.47%/trade), longs +$6,225 (+2.45%/trade); worst trades short DOGE Jan 2021 −$5,851 (−585%), short DOGE Apr 2021 −$5,389, short XRP May 2017 −$3,452. Leg C (flows, diagnostic) −13.72% (−$1,372.46), 379 trades, t −0.52, DD −38.41%; shorts −$5,006, longs +$3,634; first signal 2015-03-09 (corrected engine). **Per direction (pooled):** longs +$37,532 (+1.63%/trade, 1,667), shorts −$75,711 (−3.92%/trade, 1,636). Per year ($): 2021 −23,799, 2017 −10,379, 2018 −3,060, 2020 −2,477, 2022 −1,624; best 2024 +4,127. **A1:** seed 42 −358.60% (t −2.49), 5-seed median −380.76% (range −281.02% to −562.83%) — the real book loses to the binding random seed and is marginally worse than the median random twin; random long/short crypto also loses catastrophically. **Placebo does NOT void:** median −415.59% (p5 −624.57%, p95 −234.45%), median t −2.61, 0.0% of perms reach t ≥ 2.0; V-1/V-2/V-3 all false (triggers written for the positive case; no pass to void — #106 precedent; random permutations lose *more* than the real book, because every permutation still shorts crypto into bull markets). **Fragility F = 0** (all six variations also fail; V1 cost 0.30% → −476.12%, t −2.80; V2 half costs 0.05% → −358.22%, t −2.27). **Flow sensitivities:** S1 NOT COMPUTABLE — the repo's charts exist (`gn_exchange_netflow_btc/_eth`, live + PIT twins) but the local sparse checkout carries no data files, and the cloned repo content failed an execution-risk check: loading its CSVs into a comparison script is prohibited without authorization; no substitute source used. Corroboration (SOURCES.md, plain viewing): the repo's own live-vs-PIT gate found BTC daily netflow differed from its PIT twin on 30/30 days (mean 232%, max 1,150%, one sign flip; 7-day sum flipped sign +4,904 live vs −19,494 PIT), ETH agreed to 0.2%. S2: revised-history period (2015 → 2026-03-31) n = 361, −18.26%, t −0.70; as-published period (2026-04-01 → 2026-10-30) n = 18, +4.54%, t +2.25 — too thin to say anything. **Power caveat:** realised σ 27.21% at n = 3,303 — detectable edge at 80% power **1.33%/trade**; this NULL rules out ≥ ~1.3% per trade, NOT 0.30%. **Benchmarks:** EW B&H of the 12-asset universe +1,053,935% (10,539.4x) vs the book −381.80%; BTC alone 244x. Every headline number independently recomputed from the saved CSVs (all exact).

**Interpretation:** (1) The short leg is the failure, and it is structural: shorting crypto into 2015–2026 means shorting assets that 10–100x in weeks; the worst single trade (−585% on $1,000) is what the distribution looks like (leg B σ 58%), and no sizing rule fixes a short leg whose losses are unbounded. The DD check (−370.89%) fails because the book *can* go negative, and did. (2) MVRV mean-reversion is significantly negative (t −2.75), not just null — high MVRV marks the middle of a parabolic run, not a top. (3) Network activity carries no edge as cross-sectional momentum (leg A flat, t −0.24, 2,826 trades). (4) Exchange flows carry no demonstrable edge either, with the PIT caveat intact (leg C flat in the revised period, unmeasurable in the as-published period; S1 uncomputed). (5) The long legs are positive but unclaimed (A longs +1.48%/trade, B longs +2.45%/trade) — same-window, post-hoc, exactly like #102/#104's long legs; a long-only on-chain test on a fresh window would be the follow-up, not run here. **No second-window validation triggered (fail, not a pass). No contributor-bar case arises** (standalone bar; no passing book). **The on-chain crypto lens closes as run.** Files: `design/onchain_crypto_test110_preregistration.md` (frozen design, deviation D-1), `onchain_crypto_test110/scripts/fetch_coinmetrics.py` (12 requests, 42,856 rows) / `run_test110.py` (engine, run once — smoke first, then one full run 271 s, plus a corrected re-run after a pre-verdict bug fix; A0 numbers byte-identical) / `s1_s2_sensitivity.py`, `onchain_crypto_test110/data_verification_log.md` / `data/panel.csv` / `data/raw/cm_{asset}.json` (12 files) / `data/s1_s2.json`, `onchain_crypto_test110/results/report.md` / `numbers.json` / `trades_pooled.csv` (3,303 trades) / `trades_legA.csv` (2,826) / `trades_legB.csv` (477) / `trades_legC.csv` (379) / `equity_curve.csv` (4,335 days) / `placebo.csv` (200 perms). Test #110 of the arsenal; zero admitted weapons, one CONTRIBUTOR (vol sleeve, portfolio-only), no provisional leads outstanding.

## Test #113 — GitHub developer activity → token returns (Santiment dev_activity + contributors growth, monthly cross-sectional rank, long-only top decile, 2018–2026): FAIL — NULL, Gate W 5/9, t = 1.99

**Pioneer ideation entry 3, tested on a data family never used in any test: software-development activity as an input to token returns. Pre-registered in `design/github_dev_activity_test113_preregistration.md` (FROZEN 2026-12-01, deviations D-1–D-4, all pre-signal). Run once, no tuning after seeing numbers.** **Design:** Santiment GraphQL, no key (D-1: the brief's local-git-clone route was unusable — a live clone test succeeded technically but the cloned content failed a system execution-risk check and was removed unprocessed; Santiment dev_activity + dev_activity_contributors_count verified live keyless with full history back to 2018-01-01). Universe: 34 seed assets (CoinMetrics code → Santiment slug, frozen), ranked monthly by Santiment marketcap_usd (D-3: CoinMetrics CapMrktCurUSD is null on the free tier for several mid-caps), top 30, eligibility ≥180 days dev + contributor history and both 90d/90d growth windows computable (≥80 valid days each, prior-90d mean > 0). Signal: s = mean of cross-sectional z-scores of trailing-90-day dev-activity growth and contributor growth; long the top decile (k = max(2, ceil(10%))), $1,000/position, entry D+1 close, exit D+31 close, 0.10% at exit (D-4: ruler's crypto-spot rate; the brief's 0.05% is V2). Prices CoinMetrics PriceUSD (D-2: CoinGecko market_chart days=max returns 401 without a key). $10k book, long-only. OOS month-ends 2018-01-31 → 2026-10-31 (106 months, 0 skipped). Protocol W + Ruler v2. A1 = random same-count longs per month (seeds {42, 7, 123, 2024, 555}); placebo = 200 perms of within-month score permutation, V-1/V-2/V-3; fragility V1–V6. Power stated pre-signal: ~210–315 expected trades, detectable ~1.4%/trade at σ = 8%.

**Data (verification passed, no block; log written BEFORE any signal):** 102 Santiment + 34 CoinMetrics requests, 136 raw files; panels 116,960 + 91,113 rows, 34 codes, 0 nulls in dev/contributors, 0 duplicate (date, code). Anchors exact: Santiment dev_activity BTC 2018-01-01 = 12.0, contributors = 9.0, marketcap_usd = $229,119,155,396; CoinMetrics BTC PriceUSD 2018-01-01 = $13,464.65. Quirks: Santiment zero-fills pre-inception history (binding gate is the frozen growth rule); MKR price series ends 2026-03-25 and EOS 2026-07-13 (rebrands) — 13 trade skips, no substitution. Fetch transport: one metric per Santiment query via curl (the 3-metric aliased query was cut off mid-transfer and then 400'd); same data, smaller pieces. **Engine bugs found in verification, fixed pre-verdict (no design change):** DatetimeIndex/object-index misalignment made all growth lookups fail (smoke produced 0 trades); a shadowed loop variable overwrote the t-stat inside gate(); a numpy bool leaked into the gate dict. All three fixed in the engine only; the panel and the signal rules were untouched; smoke re-run clean, then one full run.

**Results — FAIL, NULL (286 OOS trades, powered):** pooled OOS **+162.04% (+$16,204.34)**, mean net +5.67%/trade, mean gross +5.77%/trade, **t = 1.99**, bootstrap 95% CI [+0.58%, +11.84%], **DD −25.72%**, HHI 0.0311, month-close share 32.88% (2021-05, +$5,329; exceedance +7.88pp > 5pp, so it fails regardless of the anchor per ruler §2.3), quarter-close 38.13% (2021-Q1), episode 37.39% (2021-04-01, +$6,059, diagnostic), blocks **5/9**, monthly-portfolio t 1.82, turnover 0.27/month, win rate 47.9%. **Gate 5/9** — passes return, beats-random (seed 42 +64.79%), avg gross/trade, trade count, blocks; fails DD, concentration, t; benchmark non-binding and fails (EW B&H +531.91%). Blocks ($): B0 −1,001, B1 −903, B2 +5,782, B3 +11,236, B4 −3,825, B5 +2,714, B6 +2,670, B7 −628, B8 +159. Per-year ($): 2021 +11,236 (69% of the pooled total), 2020 +5,782, 2023 +4,183; 2018 −1,001, 2019 −903, 2022 −4,286, 2025 −836, 2026 +269. **A1:** seed 42 +64.79% (t 1.20), 5-seed median **+150.33%** — random selection nearly matches the real book, and seeds 123 (+178.91%, t 2.51) and 2024 (+257.77%, t 2.44) beat it outright. **Placebo fires V-2 and V-3:** median placebo +131.20% (81.0% of real), t ≥ 2.0 in **43.5%** of perms; V-1 does not fire. **Fragility F = 0** (all six variations also fail; V2 half costs → t 2.01 but DD and concentration still fail, no flip). **Verdict note:** the engine froze the verdict as VOID per design §6 ("VOID if placebo voids, regardless of gate tally"), but that line contradicts the #106/#111 precedent (the void supersedes a gate PASS; at 5/9 there is no pass to void, so FAIL NULL stands). No number was changed; only the label follows the live precedent — recorded in numbers.json verdict_note for the parent to confirm at landing. Power: realised σ 56.9%/trade at n = 286 — detectable edge ~9.4%/trade; the NULL rules out ≥ ~9%/trade, and the verdict rests on the placebo and A1, not on power.

**Interpretation:** (1) Dev-activity growth carries no leading edge for token returns at monthly horizons that survives a random-selection control — the ranking is indistinguishable from random names drawn from the same universe. (2) The +162% is the #86/#108 shape again: a positive backtest that is drift. The discriminating evidence is the placebo (median +131%, 43.5% of perms clear t ≥ 2.0) and A1 (median +150%), not the t (1.99, a coin flip from 2.0). (3) The failure is concentrated, not diffuse: 2021 contributes 69% of the pooled total and the max month (2021-05) is a third of it; the concentration check fails for the right reason and the DD failure is the 2022 drawdown of the same book. (4) What this does not say: developer activity carries no information in any construction — only that this monthly cross-sectional growth ranker, long-only, top decile, has no edge over random selection at this power. **No second-window validation triggered (fail, not a pass). No contributor-bar case arises** (standalone bar; no passing book). **The GitHub-dev-activity lens closes as run** (pioneer ideation entry 3). Files: `design/github_dev_activity_test113_preregistration.md` (frozen design, deviations D-1–D-4), `github_dev_activity_test113/scripts/fetch_panels.py` (v2) / `build_panels.py` / `run_test113.py` (engine, run once — smoke first, discarded, then one full run 23 s) / `verify_numbers.py` (independent recomputation — all headline numbers recompute exactly), `github_dev_activity_test113/data_verification_log.md` / `data/panel_santiment.csv` (116,960 rows) / `data/panel_prices.csv` (91,113 rows) / `data/raw/` (136 files), `github_dev_activity_test113/results/report.md` / `numbers.json` / `trades_pooled.csv` (286 trades) / `equity_curve.csv` / `placebo.csv` (200 perms) / `a1.csv` / `month_diagnostics.json`. Test #113 of the arsenal; zero admitted weapons, one CONTRIBUTOR (vol sleeve, portfolio-only), no provisional leads outstanding.

## Test #115 — Polymarket Fed-odds chains as TLT timing (daily change in the next meeting's implied 25bp-cut probability → TLT, 1-day hold, 2023–2026): FAIL — NULL, Gate W 1/9, t = −1.25

**Pioneer ideation entry 2, tested on a data family never used in any test: real-money prediction-market odds as an input to a tradeable asset. Pre-registered in `design/polymarket_odds_test115_preregistration.md` (FROZEN 2026-12-01, D-0 pre-run code fix only). STAGE 0 power gate passed before the run: ~440 pooled long trades maximum feasible (796 realised signal days, 269 long), ≥ 150. Run once, no tuning after seeing numbers.** **Design:** Polymarket Gamma discovery (fed-rates tag 100196 + interest-rates tag 131, paginated; slug lookup for the 2023 meetings, whose tag postdates them) + CLOB `/prices-history` (`interval=1d&fidelity=1440`, ≤14d chunks, no key). Chain of 29 meetings with a 25bp-decrease market (Mar 2023–Jan 2027), outcome rule strict regex `/decreas\w* interest rates by 25 bps/i`, Yes token = `clobTokenIds[0]` (list-or-string). Exactly one market per date — overlapping markets on the same event never double-counted. Signal: ΔP25(T) = p(M(D), D) − p(M(D), D−1), both points from the SAME meeting M(D) (differencing across meetings forbidden); long TLT if ΔP25 > 0, flat otherwise. Points stamped ~00:00 UTC, before the US open; entry at TLT open, exit next open. No-signal days (gap, newly created market, history stopped early, the Sep–Dec 2023 hole) are flat and stay flat in every permutation. $10k book, 0.05%/trade, long-only. Primary asset TLT only. OOS first chained price (2023-03-23) → last signal day 2026-12-01. Protocol W + Ruler v2. A1 = signal permutation across signal days (seeds {42, 7, 123, 555, 2026}); placebo = 200 perms shuffling daily ΔP25 across signal days, V-1/V-2/V-3; fragility V1–V6.

**Data (verification passed, no block; log written BEFORE any signal):** 223 CLOB calls, 0 errors, 0 HTTP 429; 2,765 daily odds points across 29 markets; TLT 982 daily bars (Yahoo chart API, explicit period1/period2), 2023-01-03 → 2026-12-01, 0 missing opens, 0 weekend bars, no daily move > 5%, opens $76.46–$108.92. Quirks: Mar 2023 meeting market has 0 points (created on the meeting day) — contributes nothing, not substituted; 42 gap-events verified REAL by direct re-fetch (April 2026 window returned exactly its 2 endpoints) — gaps cluster when p is pinned near 0 (no trades at a near-zero price); the Sep–Dec 2023 hole confirmed (no 25bp-decrease market for the Sep/Nov/Dec 2023 meetings; Jan 2024 market created 2023-12-08). **Engine fix pre-run (no design change, D-0):** `build_chained` crashed on `min()` over the empty Mar 2023 points dict; fixed to skip empty markets. Single counted run post-fix.

**Results — FAIL, NULL (269 OOS trades, powered):** pooled **−17.52% (−$1,751.82)**, mean net −0.065%/trade, mean gross −0.015%/trade, **t = −1.25**, bootstrap 95% CI [−0.167%, +0.039%], **DD −23.24%**, HHI 0.0133, month-close share 42.46% (October 2024, −$743.83), quarter-close 47.50%, episode 20.44% (diagnostic), blocks **2/9**, monthly-portfolio t −1.26, long fraction 33.8% (269/796 signal days). **Gate 1/9** — only trade count passes; benchmark non-binding passes (TLT B&H −24.15% — the strategy lost less than holding TLT by being flat 66% of days in a bond bear market, not by timing; random timing also beats B&H); fails return, beats-random, avg gross/trade, DD, concentration, blocks, t. Blocks ($): +467 / −602 / −114 / −796 / +399 / −50 / −319 / −469 / −268. Per-year ($): 2023 +467 (11 trades), 2024 −1,521 (101), 2025 +39 (101), 2026 −737 (56). **A1:** seed 42 −$1,109.06, 5-seed median −$1,126.99 — **the real signal LOSES to random timing**. **Placebo CLEAN:** median −$1,755.76, median t −1.35, t ≥ 2.0 in **0.0%** of perms — no void triggers fire, so the NULL is licensed. **Fragility F = 0** (all six variations also fail). Power: realised σ 0.854%/trade at n = 269 — detectable edge 0.146%/trade; the NULL rules out ≥ ~0.15%/trade (design estimated ~440 long trades at a ~50% long fraction; realised 269 at 33.8% — P25 decays toward 0/1 as meetings approach, so daily changes skew negative — still ≥ 150, still powered).

**Interpretation:** (1) The signal is worse than random: daily changes in the next meeting's implied cut probability do not predict next-day TLT moves. Polymarket's Fed odds repackage the same public macro data the bond market already prices — deeper, faster, and on the underlying itself. The prediction market does not lead Treasuries. (2) The loss concentrates where the mapping breaks: October 2024 is 42% of the pooled loss (Nov 2024 meeting window −$877.62, half of |pooled|) — yields surged on the post-election fiscal repricing, a driver the cut-odds signal cannot see and points against. A single-input odds signal cannot time a market with many daily drivers. (3) The long fraction (34%) is structural: a converging probability's daily changes skew negative. (4) What this does not say: prediction-market odds carry no information in any construction — only that the daily change in the next meeting's 25bp-cut probability does not time TLT at a one-day horizon at ≥ ~0.15%/trade. **No second-window validation triggered (fail, not a pass). No contributor-bar case arises** (standalone bar; no passing book). **The Polymarket-odds lens closes as run** (pioneer ideation entry 2 — the Fed leg; the election and CPI legs were considered at design time and not run). Files: `design/polymarket_odds_test115_preregistration.md` (frozen design, D-0), `polymarket_odds_test115/scripts/build_chain.py` (chain resolution) / `fetch_data.py` (223 CLOB calls + TLT) / `run_test115.py` (engine, run once — 6 s) / `verify_test115.py` (independent re-derivation from saved CSVs + trade-list rebuild from raw source data — ALL OK), `polymarket_odds_test115/data/data_verification_log.md` / `data/chain_markets.json` (29 markets) / `data/clob_raw/` (29 markets, 2,765 points) / `data/fetch_summary.json` / `data/TLT_daily.csv` (982 bars), `polymarket_odds_test115/results/report.md` / `numbers.json` / `trades_pooled.csv` (269 trades) / `equity_curve.csv` (797 rows) / `placebo.csv` (200 perms). Test #115 of the arsenal; zero admitted weapons, one CONTRIBUTOR (vol sleeve, portfolio-only), no provisional leads outstanding.

## Test #112 — Crowded shorts / short-interest covering (FINRA bi-monthly SI, DTC top decile + ≥5% SI decline → long, 20-day hold, 2018–2026): FAIL — NULL, Gate W 7/9, t = 3.32

**Pioneer ideation entry 5, tested on a data family never used in any test: FINRA short interest as an input to equity returns. Pre-registered in `design/crowded_shorts_test112_preregistration.md` (FROZEN 2026-12-01, deviations D-0–D-5, all pre-signal except the post-run V6 engine correction below). Run once, no tuning after seeing numbers.** **Design:** FINRA bi-monthly short-interest files only (D-0c — daily short-volume files are a Stage-D diagnostic, never traded on; D-0a — OOS starts 2018-01 because FINRA's own files begin 2018-01-12, 2015–2017 all 403). Universe S&P 500 (reused #102 roster) + S&P MidCap 400 (Wikipedia changes table, same method). Per settlement S, eligible = universe names with SI rows at S and S−1, SI > 0, ADV > 0, DTC finite > 0 (D-0b — crowding by days-to-cover, not SI % of float: no free historical float; D-0d — long-only, borrowability vacuous). Signal: DTC in the top decile of eligible names AND SI declined ≥ 5% vs prior print; long top 10 by DTC, $500/position, max 20 concurrent; entry close of first trading day after publication P = S + 7 business days; exit entry + 20 trading days; costs 0.05% at exit; $10k book. Protocol W + Ruler v2. A1 = random same-count names per formation (seeds {42, 7, 123, 2024, 555}); placebo = 200 perms of within-formation DTC permutation, V-1/V-2/V-3; fragility V1–V6. Power stated pre-signal: ~2,000 expected trades, detectable ~0.50%/trade at σ = 8%.

**Data (verification passed, no block; log written BEFORE any signal):** SI panel 4,023,934 rows, 212 settlements, 49,542 symbols. Publication rule verified 3/3. Previous-quantity match 99.32% on consecutive settlements; changePercent within 0.01pp 99.99%. Published DTC is a censored field — 0.00 if SI == 0, else clip(SI/ADV, 1.00, 999.99), verified exact on 3,506,296 rows (D-1; floor binds 43.3%, cap 4.4%, neither affects the top-decile rank). GME anchor: 2021-01-15 SI 61,782,730, −13.22%, DTC 2.10; AMC SI 44,671,962, +14.56%, DTC 1.21. Prices: Yahoo chart API, 1,288 universe tickers — 1,100 fetched, 161 HTTP 404 (delisted, recorded not substituted), 27 empty-indicators gap (retry recovered 0). Anchors exact: AAPL 2020-01-02 $75.09, SPY $324.87. **D-5 (pre-run data correction):** the first panel build silently dropped ~11,600 rows from each of four 2018 files (2018-03-29/04-13/04-30/05-31) — one row per file carries an unterminated quote ('ELEMENTS "Dogs of the Dow"') that made default csv quoting swallow the rest of the file; fixed with `csv.QUOTE_NONE` + quote-stripping, panel rebuilt (+45,356 rows), items 3/4 re-verified unchanged. **Engine fixes pre-run (no design change):** `equity_curve` rewritten cleanly (dead code + undefined `mtm_cum` call); `gate_tally` gate score counts True rows only (null check-7 is not a pass, #104 precedent). Smoke test on the first 24 formations clean, then one full run.

**Results — FAIL, NULL (1,586 OOS trades, powered):** pooled **+70.07% (+$7,006.81)**, mean net +0.884%/trade, sd 10.60%/trade, **t = 3.32**, bootstrap 95% CI [+0.358%, +1.396%], **DD −25.56%** peak (−31.51% of book), HHI 0.00236, month-close share 22.49% (2020-03), quarter-close 29.37% (2020Q1), episode 23.37% (2020-03-11, −$1,637.31, diagnostic), blocks **6/9**, monthly-portfolio t 1.70, turnover 0.748/month, win rate 53.34%, avg gross +0.934%/trade, top-5 share 4.60%. **Gate 7/9** — passes return, beats-random, avg gross/trade, trade count, concentration, blocks, t; fails DD (binding) and benchmark (non-binding, EW B&H +103.14%). Blocks ($): +97 / +2,129 / +901 / +1,362 / −1,112 / −6 / +1,944 / −525 / +2,348. Per-year ($): 2018 +361, 2019 +1,871, 2020 +1,461, 2021 +570, 2022 −797, 2023 +531, 2024 +567, 2025 +148, 2026 +2,295. **A1:** seed 42 +$6,120.91 (t 2.91, n 1,699); 5-seed median +$6,120.91 (range +$5,315 to +$9,684) — random names with the same trigger earn +53% to +97%. **Placebo fires V-2 and V-3:** median placebo +66.29% (94.6% of real), median t 3.20, t ≥ 2.0 in **92.5%** of perms; V-1 does not fire. Per D-3 the verdict stays FAIL NULL (gate did not pass, no pass to void) and the rank adds nothing over the trigger. **Fragility F = 0** (all six variations also fail on DD; V1 +50.24% t 2.38, V2 +72.05% t 3.41, V5 5/6 blocks). **§8 item 8 daily short-volume diagnostic:** 20 sampled trigger dates, 145/145 tickers — median post-P short-volume ratio 57.85% vs trailing 55.29% (+1.31pp); 8/20 formations lower. Short volume does not fall after publication; covering does not continue after P. (CNMS volumes turn fractional during 2026 — integers 2026-01-02, fractional by 2026-03-02; the first diagnostic pass parsed them as int and dropped all 2026 rows — fixed to float, re-run.) **Post-run engine correction:** the V6 branch stored only the check-2 comparison as `binding_pass` and counted a spurious flip (first run reported F = 1); fixed to the frozen §4 definition (full gate under the 3-seed A1 median) and re-run — the re-run reproduced run 1 exactly except F: 1 → 0. (First re-run attempt was killed mid-run, SIGTERM at 264 s, no output written; relaunched detached and completed in 398 s.) **Verification:** `verify_run.py` independently re-derives every headline number from the saved CSVs — all checks pass. Power: realised σ 10.60%/trade at n = 1,586 — detectable edge 0.745%/trade; the NULL rules out ≥ ~0.75%/trade on the crowding rank, and the verdict rests on the placebo and A1, not on power.

**Interpretation:** (1) The +70% is drift, not a squeeze edge: random names with the same trigger earn +53–97%, random DTC rankings earn a median +66% with t ≥ 2.0 in 92.5% of perms, and the book underperforms an equal-weight buy-and-hold of its own universe (+103%). The return is 20-day exposure to a rising large/mid-cap universe, not crowding. (2) The gate fails where it should: the −25.56% drawdown is March 2020, and the concentration diagnostics point at the same week (month 22.49% in 2020-03, episode 23.37% on 2020-03-11, largest formation share 16.27% on the 2020-02-12 cohort) — one week wearing many tickers. (3) The daily data agrees with the placebo: short volume does not fall after the SI decline is published. (4) What this does not say: it does not test the decline trigger alone (a separate future test per §6/D-3), SI % of float (no free historical float), or a pre-2018 window (no free data). **No second-window validation triggered (fail, not a pass). No contributor-bar case arises** (standalone bar; no passing book). **The crowded-shorts lens closes as run** (pioneer ideation entry 5). Files: `design/crowded_shorts_test112_preregistration.md` (frozen design, deviations D-0–D-5), `crowded_shorts_test112/scripts/engine.py` / `verify_run.py` (independent recomputation — all checks pass) / `daily_shvol_diagnostic.py` (§8 item 8) / `stage_d.py` / `fetch_prices.py`, `crowded_shorts_test112/data_verification_log.md` / `verification_results112.json`, `crowded_shorts_test112/data/si/` (212 FINRA files) / `si_panel.parquet` (4,023,934 rows) / `prices/` (1,100 series) / `roster_midcap400_monthly.csv`, `crowded_shorts_test112/results/report.md` / `numbers.json` / `trades_pooled.csv` (1,586 trades) / `equity_curve.csv` / `formations.csv` / `a1_results.json` / `placebo.csv` (200 perms) / `fragility.json` / `benchmark.json` / `daily_shvol_sample.csv` / `daily_shvol_summary.json`. Test #112 of the arsenal; zero admitted weapons, one CONTRIBUTOR (vol sleeve, portfolio-only), no provisional leads outstanding.

## Test #116 — Stablecoin supply growth as crypto market timing (combined USDT+USDC SplyCur, trailing-30d growth top quartile → long BTC, 30-day hold): BLOCKED at Stage-0 power gate — no test run, no verdict

**The design:** trailing-30-day growth in combined USDT+USDC total supply vs its own trailing-252-day history; long BTC when growth is in the top quartile, flat otherwise; entry next day after the supply print, exit on signal flip or 30 days; $10k, 0.10% per trade, long-only; ETH secondary (same signal, same dates). Total supply, not exchange balances — no free "stablecoins on exchanges" metric exists. Pre-registered in `design/stablecoin_supply_test116_preregistration.md` (FROZEN 2026-12-01; no signal computed under any version). Guardrail: a positive would rule out that stablecoin supply growth carries no timing edge for BTC/ETH — i.e. that inflows are fully deployed (and priced) the moment they are minted. Judged under Protocol W + Ruler v2; A1 = long/flat shuffle (deciding check); placebo = 200 perms of the g(t) shuffle, void triggers V-1/V-2/V-3; fragility V1–V6.

**Stage-0 (power gate BLOCKED; supply series only, no prices fetched):** the top-quartile state persists — it is a slow 30-day growth ratio, not a daily-refreshing signal. Combined USDT+USDC: trailing-252d quartile gives 1,245 long days but only **54 episodes** (median 8d, max 205d); expanding quartile gives 22 episodes. USDT-only (longest window): 50 / 15 episodes. The most generous honest count (54) is 36% of the 150 bar; the block is not marginal. Alternatives arithmetic (documented, not run): 1-day holds would count 1,245 long days but are not effectively independent (one slow decision counted hundreds of times; contradicts the frozen 30-day hold) — rejected; long/short top+bottom quartile = 137 episodes, still < 150 and violates long-only — rejected; BTC+ETH adds zero episodes (same signal, same dates; cross-ticker episode rule) — rejected; 7-day growth is a different signal (weekly mint momentum) needing its own design — not evaluated, not a rescue. **No run. No verdict.** A run would be INCONCLUSIVE-scale (< 150) by construction.

**Point-in-time check on SplyCur:** the rows carry no status-time field (only asset/time/SplyCur). The probe established only Exchange-category metrics carry status fields, and the April 2026 restatement #110 found was Exchange-category; SplyCur is chain-derived total supply — no restatement metadata exists to check, and no evidence of restatement. Residual risk disclosed, not eliminated; sampled values frozen in the verification log for future re-fetch comparison. Anchors exact vs probe (USDT SplyCur 2016-01-01 = 951,600; first values 2014-10-06 / 2018-08-03).

**Interpretation:** (1) The idea is not refuted — it is untestable at powered scale in this construction. A time-series timing signal whose state persists for weeks can only produce as many independent trades as it has episodes, and twelve years of stablecoin history contain 15–54 of them. (2) The daily-trade counting that powered #101/#111/#115 does not transfer: those signals refreshed daily (news tone, weekly liquidity changes, daily odds changes); this one does not. The "effectively-independent" qualifier in the power gate is doing real work here — it is the difference between 1,245 counted days and 54 decisions. (3) Any future stablecoin-supply test must either find a faster-refreshing supply signal (a different hypothesis, to be designed from scratch with its own guardrail) or accept INCONCLUSIVE scale — it cannot be rescued by redefining trades, adding assets, or adding a short leg. **The stablecoin-supply lens closes as blocked on power** (pioneer ideation entry 6). Files: `design/stablecoin_supply_test116_preregistration.md` (frozen design, Stage-0 block in §3), `stablecoin_supply_test116/data_verification_log.md` (fetch record, anchors, PIT finding, Stage-0 counts), `stablecoin_supply_test116/data/raw/cm_usdt.json` (4,440 rows) / `cm_usdc.json` (3,043 rows), `stablecoin_supply_test116/scripts/fetch_supply.py` / `stage0_power.py`. No `results/` directory — nothing ran. Test #116 of the arsenal; zero admitted weapons, one CONTRIBUTOR (vol sleeve, portfolio-only), no provisional leads outstanding.

## Test #105 — Insider purchases (Form 4 open-market buys, officers/directors, 90-day hold), stocks at breadth: FAIL — NULL, Gate 7/9, t = 3.62, PLACEBO VOID

**Data (verification passed, no block):** EDGAR Form 4/4A fetch, 822 CIKs, 2010–2026: **791,555 XMLs** of 791,557 listed filings (the 2 missing are PHANTOM filings — empty primaryDocument/primaryDocDescription, archive directories 404 under every CIK path — permanently unavailable, 0.00025%); 429 = 0, 403 = 0; 25 VM restarts, resume verified every time. Roster: fresh Wikipedia fetch identical to #102's (503 constituents; changes table 414 rows); 832 ever-roster tickers, all mapped, 0 unmapped. Parser verified 15/15 on the probe sample (all three relationship encodings; nested-`<value>` transactionAcquiredDisposedCode trap caught; NVDA 12-row filing → 1 group; AMT DRIP re-found, 15 clusters, 0 usable). Clusters: 14,485 post-amendment (24,224 eligible P rows from 1,347,127 non-derivative rows); 11,031 usable; lag median 2 days, p90 7 days, 91.5% ≤ 10 days; DRIP catch-ups 47 filings → 429 clusters, all excluded; role filter excludes 12,899 rows (pure-10% owners 12,768 = 34.4% of candidates); 237 amendment groups, 256 superseded, 0 cross-CIK duplicates; 3 transaction-date oddities (transactions dated after filing — filer errors, entries still after filing, no PIT leakage); 0 PIT violations; Yahoo anchors match (AAPL 2020-01-02 $75.0875, SPY $324.87); 197/832 tickers lack OK Yahoo prices. Phase 1: 4,930 usable clusters (8,155 OOS usable minus 2,591 not members on availability minus 634 no entry price). Pilot Stage P PASS (58,745 filings, 648 usable clusters, 0.972/name-year, 509 OOS); full Stage D complete, items 1–14 in the verification log before any signal. Parser fix during the build (not a frozen-rule change): `_norm_date()` normalises timezone-suffixed transaction dates ("2012-10-11-04:00" → "2012-10-11"); sample re-verified 15/15 after the fix.

**Results — FAIL, NULL (326 OOS trades, powered):** pooled OOS **+114.64% (+$11,464.28)**, mean net +3.52%/trade, t **3.62**, bootstrap 95% CI [+1.60%, +5.46%], DD **−28.07%** (2020-03-23, COVID crash), HHI 0.0088, month-close share 12.85% (2020-07) and quarter-close share 12.85% (2020-Q3), blocks 7/9, monthly-portfolio t 1.97. **Gate 7/9** — passes return, beats-random (seed 42 +67.93%), gross-vs-cost (+3.568%), trade count, concentration, blocks, t; fails benchmark (non-binding, EW B&H +157.25%) and DD. Top-5 share of winners' gross 10.02%; turnover 0.47/month; win rate 56.75%; costs $168.82 on 326 closing trades; exits 315 scheduled, 11 window-end force-closes. Blocks: B1 +7.33%, B2 +17.64%, B3 +6.73%, B4 +4.30%, B5 +30.82%, B6 −2.25%, B7 +13.95%, B8 +12.48%, B9 −6.83%. Per-year (exit year): 2015 −239, 2016 +1,846, 2017 +1,846, 2018 +1,159, 2019 −452, 2020 +1,624, 2021 +2,484, 2022 −1,005, 2023 +1,402, 2024 +3,519, 2025 +390, 2026 −1,110 — positive in 8 of 12 years. **A1:** seed 42 +67.93% (t 2.23, 5/9), 5-seed median **+128.72%** (seeds: 7 +122.93%, 123 +134.10%, 2024 +142.22%, 555 +128.72%) — **four of five random-name twins beat the real signal outright**; seed 42 is the weakest of the five, so check 2 passes only on the binding seed. **A2 (date-shuffle): +125.60% (+$12,559.71), t = 3.39, gate 7/9** — shuffled entry dates beat A0 by 10.96pp. **Placebo VOIDS (V-2 and V-3):** median **+112.22%** (p5 +65.58%, p95 +159.19%), median t 3.36, **95.0%** of perms reach t ≥ 2.0, median placebo DD −30.82% — a random name-shuffle reproduces 98% of the real return. **Fragility F = 0** (all six variations also fail; V1 +106.20% t 3.36, V2 +115.49% t 3.65, V5 5/6 blocks, V6 6/9 — the A1-median variation drops a row because the median random name beats A0). Power: realised per-trade σ 17.53%, monthly σ 3.66% — the NULL rules out an insider edge of ≥ ~2.72%/trade / ≥ ~0.86%/month over the random-name construction, and the point estimate of that edge is negative (−14.1pp pooled vs the A1 median).

**Interpretation:** (1) The guardrail answer: insider purchases carry no exploitable edge in this construction — on this evidence. The real signal (+114.64%) is beaten by the median random-name twin (+128.72%, 4 of 5 seeds), by the date-shuffled book (+125.60%), and nearly matched by the placebo median (+112.22%). The insider's identity and timing both fail to matter. The return is the market's, not the insiders'. (2) The +114.64% is real money and it is not the signal's — that is the whole finding. A naive reading (t 3.62, gate 7/9, +$11,464) would call this a pass. Three independent controls say otherwise, and they agree: EW B&H makes more (+157.25%), random names make more (median +128.72%), shuffled dates make more (+125.60%), and the placebo reproduces 98% of it. The construction is long-only in a bull market; the 90-day hold after ANY purchase is a long position, and the market did the work. The DD failure (−28.07% vs the 15% bar, on the COVID crash) is the same story from the risk side. (3) The placebo void is the cleanest in the project so far: the gate itself is 7/9 (DD and benchmark fail) AND the placebo voids on two triggers with 95% of perms clearing t ≥ 2.0; the median placebo t (3.36) is nearly the real t (3.62). There is no reading of this run in which the insider signal adds value. (4) What this does not say: insider trading carries no edge in any construction — only that this one (officers/directors, open-market buys ≥ $10,000, filed within 10 days, entry filing+1 day, 90-day hold, $1,000/position, max 10 concurrent, 2015–2026, S&P 500) has no edge over random names at ≥ ~2.72%/trade. Narrower cuts (larger purchases, cluster buys by multiple insiders, CEOs only, buys after price drops) were not tested and are not ruled out — but they would be new pre-registrations, and the base rate from this test (the median random name beats the signal) says the prior for any such cut should be set low. **No second-window validation triggered (fail, not a pass). No contributor-bar case arises** (standalone bar; no passing book — A0 fails standalone and its ablations beat it). **The insider-purchases (Form 4) family closes as run** (the first and only test of a new data family, powered with 326 trades, voided by its own placebo). Files: `design/insider_purchases_test105_preregistration.md` (frozen design; parser robustness fix `_norm_date()`, no frozen-rule change), `insider_purchases_test105/scripts/run_test105.py` (engine, run once — smoke on synthetic clusters, then smoke on the real full clusters, then one full run, 472.7 s; the first full-run attempt was killed by a VM restart before writing any results and was re-run once, deterministically), `insider_purchases_test105/scripts/fetch_edgar.py` (token bucket 10.0/s, largest-first CIK order, workers 10 → 25 → 40) / `build_universe.py` / `build_clusters.py` / `verify_data.py` / `form4_parse.py` / `verify_sample.py`, `insider_purchases_test105/data_verification_log.md` (Stage P PASS + Stage D complete, items 1–14 before any signal) / `data/clusters_full.parquet` (14,485 clusters) / `data/transactions_p_full.parquet` (24,224 eligible P rows) / `data/verification_full.json` / `data/verification_pilot.json` / `data/verification_results_sample.json` / `data/cluster_build_full.json` / `data/roster_current.csv` / `data/roster_changes.csv` / `data/cik_map.csv`, `insider_purchases_test105/results/report.md` / `numbers.json` / `trades_pooled.csv` (326 trades) / `trades_a1_seed42.csv` (326) / `trades_a2.csv` (326) / `equity_curve.csv` (4,233 daily points) / `placebo.csv` (200 perms) / `run_log.md` / `run_full_stdout.log`, `insider_purchases_test105/PROGRESS.md`. Test #105 of the arsenal; zero admitted weapons, one CONTRIBUTOR (vol sleeve, portfolio-only), no provisional leads outstanding.
