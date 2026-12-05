# Test #110 — On-chain crypto (CoinMetrics Community API)

**Status: FROZEN 2026-12-01.** Pre-registered before any signal exists. No deviations at freeze.
**Verdict rule:** see §6. Run once. No tuning after seeing numbers.

## Guardrail

If this comes back positive, it rules out that on-chain flows carry no edge — a new data family never used in any test, with a mechanism (exchange flows = selling pressure / accumulation, network activity = demand, MVRV = valuation) no price-only test could see.

## §0 The restatement trap — the handling, frozen here

Probe §4.1: every CoinMetrics Exchange-category value (FlowInExUSD / FlowOutExUSD / SplyExUSD) carries `status: "flash"` and a `status-time`. Every historical flow/balance value sampled — 2015-01-01 (status-time 2026-04-03), 2018-03-15 (2026-04-01), 2020-06-01 (2026-04-10), 2023-01-01 (2026-04-15), 2025-06-01 (2026-04-15) — was recomputed in **April 2026**: a full-history exchange-label / methodology revision. **The flow history as served today is not what was published at the time.** Network metrics (AdrActCnt, TxCnt, HashRate, FeeTotNtv, BlkCnt, CapMVRVCur) carry no status fields at all — they show no such revision metadata.

Frozen handling, three parts:

1. **The PRIMARY signal (the pooled book, the verdict) is built ONLY on non-restated metrics** — legs A (active-address activity) and B (MVRV valuation). No flow metric enters any leg that can affect the verdict.
2. **Exchange flows are a SECONDARY leg only (leg C), reported as a DIAGNOSTIC.** Leg C is excluded from the pooled book. Its numbers are reported with the label `NOT POINT-IN-TIME CLEAN — flow history restated in full April 2026`. Leg C can never change the verdict: if legs A+B fail and leg C passes, the verdict is FAIL.
3. **Sensitivity checks (both pre-registered, both reported whether or not they flatter leg C):**
   - **S1 — revision-magnitude cross-check.** Sample 20 dates (one per ~6 months, 2015–2025, plus the probe's five dates 2015-01-01, 2018-03-15, 2020-06-01, 2023-01-01, 2025-06-01) and compare CoinMetrics as-served FlowInExUSD / FlowOutExUSD against the frozen Glassnode-derived exchange-flow charts in GitHub repo `thatssoheil/crypto-macro-analysis` (keyless Glassnode door closed 2026-10-01, so those charts are frozen second-hand history — usable as a cross-check, not a primary source). Report median |% difference| and max |% difference| across the sampled dates. If the repo's charts cannot be fetched or contain no matching flow series, record S1 as NOT COMPUTABLE with the reason — do not substitute another source after freeze.
   - **S2 — leg C split at the restatement.** Report leg C pooled return / t / n separately for 2015-01-01 → 2026-03-31 (revised-history period, values as-served-today) and 2026-04-01 → 2026-10-30 (as-published period, values published after the revision). A leg-C edge that exists only in the revised period and not in the as-published period is evidence the revision manufactured it.

No flow backtest in this test is presented as point-in-time-clean. If S1 shows large revisions and S2 shows the edge living only in the revised period, leg C is uninterpretable in both directions and is reported as such.

## §1 Source, universe, metrics

- **Primary source: CoinMetrics Community API only**, `https://community-api.coinmetrics.io/v4/timeseries/asset-metrics`. Free, no key, no signup. Documented limit 10 req / 6 s; fetch paced at ≥ 0.7 s between requests. Terms CC BY-NC 4.0, no persistence restriction found. Attribution recorded in the verification log.
- **Blockchain.com charts API only as a cross-check** (BTC price on 5 sampled dates, `sampled=false`). It answers keyless today but its pricing page lists Charts as a paid ($99/mo) feature — do not build on it.
- **Universe (12 assets):** btc, eth, ltc, bch, xrp, doge, ada, link, dot, trx, bnb, uni. These are the 12 non-stablecoin assets with AdrActCnt history in the probe's breadth table. Stablecoins (usdt, usdc) are excluded — pegged prices make them untradeable as a signal. SOL is excluded (AdrActCnt returns 403 on the free tier).
- **Metrics fetched (exact names as probed):** AdrActCnt, PriceUSD, CapMVRVCur, FlowInExUSD, FlowOutExUSD, SplyExUSD. Catalog verification 2026-12-01: AdrActCnt 138 assets (all 12 in universe), PriceUSD 1152 assets (all 12), CapMVRVCur 125 assets (11 of 12 — **TRX has no CapMVRVCur**, so TRX joins leg A only, never leg B), FlowInExUSD / FlowOutExUSD / SplyExUSD exactly 2 assets (btc, eth). Forbidden on free tier (403, do not use): FeeMeanUSD, TxTfrValUSD, TxTfrValAdjUSD, SOPR, CapRealUSD. There is no net-flow metric — net flow is computed as in minus out.
- **No signups, no spending, no accounts, no API keys.**

## §2 Timing / point-in-time

- Daily CoinMetrics values are available the **next day** (verified by the probe: Dec 1 value present Dec 2 03:30 UTC; no partial row for the current day).
- Every leg keys its signal to date-D values and **enters at the D+1 daily close** (PriceUSD on D+1). No look-ahead: the signal uses only values dated ≤ D, which are published before the D+1 close.
- Crypto trades 24/7, so "close" is the CoinMetrics daily PriceUSD (00:00 UTC reference). Entry and exit both at daily closes.

## §3 The three legs (all rules frozen here)

### Leg A — PRIMARY: active-address activity momentum (cross-sectional, weekly)

- **Signal date:** every Monday D, from the first Monday on/after 2015-01-05 through 2026-10-26.
- **Signal:** for each asset, daily growth `g_t = mean(AdrActCnt last 7d) / mean(AdrActCnt prior 7d) − 1`, computed on a rolling daily basis. Then `z_t = (g_D − mean(g trailing 90d)) / sd(g trailing 90d)`, sample sd (ddof=1), requiring ≥ 60 valid g values in the trailing 90-day window. The z-score removes structural growth-rate differences across chains (a young chain grows addresses fast by construction).
- **Eligibility:** ≥ 104 days of AdrActCnt history before D AND z computable. If fewer than 6 assets are eligible on a Monday, the week is skipped (recorded as a skip).
- **Trade:** long the top 3 z, short the bottom 3 z. Ties broken by asset code, alphabetical, ascending (deterministic).
- **Size:** $1,500 per position. Max 6 concurrent (one weekly cohort; cohorts do not overlap).
- **Entry:** D+1 close. **Exit:** D+8 close (7-day hold, 7 daily returns).
- **Expected start:** ~Oct 2017 (6th asset, bnb, first AdrActCnt 2017-07-05 + 104 days ≈ 2017-10-17; first Monday on/after that date). Expected n ≈ 2,600 trades over ~470 weeks.

### Leg B — PRIMARY: MVRV valuation mean-reversion (time-series vs own history, monthly)

- **Signal date:** last calendar day of each month D, 2016-01-31 through 2026-09-30.
- **Signal:** `z = (CapMVRVCur_D − mean(CapMVRVCur trailing 365d)) / sd(CapMVRVCur trailing 365d)`, requiring ≥ 300 valid MVRV values in the trailing 365-day window. MVRV is already a ratio (market / realised cap), so the z-score measures cheapness vs the asset's own history.
- **Eligibility:** asset has CapMVRVCur (11 assets — TRX excluded) AND z computable. Expected first signal 2016-01-31 (BTC MVRV from 2015-01-01 + 365d).
- **Trade:** long assets with z ≤ −1 (cheap vs own history), short assets with z ≥ +1 (expensive vs own history). If more than 10 assets qualify in a month, take the 10 with largest |z|. If none qualify, no trades that month.
- **Size:** $1,000 per position. Max 10 concurrent.
- **Entry:** D+1 close. **Exit:** D+31 close (30-day hold, 30 daily returns).
- **Expected n:** ~300–500 trades.

### Leg C — SECONDARY / DIAGNOSTIC ONLY: exchange net flows (BTC+ETH, weekly)

- **Signal date:** every Monday D, same grid as leg A.
- **Signal:** daily net flow `NF = FlowInExUSD − FlowOutExUSD`; 7-day mean `NF7 = mean(NF last 7d)`; `z = (NF7_D − mean(NF7 trailing 90d)) / sd(NF7 trailing 90d)`, requiring ≥ 60 valid values. Mechanism: net inflow (coins flooding onto exchanges) = selling pressure → short; net outflow (accumulation off exchanges) → long.
- **Trade:** short an asset if z ≥ +1, long if z ≤ −1. Otherwise no trade for that asset that week.
- **Size:** $1,000 per position. Max 2 concurrent.
- **Entry:** D+1 close. **Exit:** D+8 close.
- **Expected n:** ~300 trades (P(|z| ≥ 1) ≈ 32% per asset-week).
- **Status:** DIAGNOSTIC ONLY. Excluded from the pooled book and from the verdict (§0). Reported with the restatement disclosure and sensitivities S1/S2.

## §4 Execution, sizing, costs

- **Book:** $10,000. Position notionals are fixed ($1,500 leg A, $1,000 legs B/C) and do not compound with equity — same convention as prior tests.
- **Costs:** **0.10% of position notional per trade, charged once at exit.** Disclosure: the task brief listed "Costs 0.05%"; Ruler v2 §1 check 4 assigns **0.10% to crypto spot** (0.05% is the equities/FX/futures rate). The ruler's asset-class rate governs — charging the equities rate on crypto would understate the asset class's realistic cost. The brief's 0.05% is tested as fragility variation V2 (half costs). Gross return = price return over the hold; net return = gross − 0.10%.
- **Long and short positions are symmetric** (short P&L = −price return, same cost). No borrow fee is charged — noted as a limitation; crypto perps/spot-short borrow is a real cost, and the V1 0.30% stress bounds it.
- **Equity curve:** daily mark-to-market. Each open position is marked at each day's PriceUSD close; equity = $10,000 + realised net $ + open MTM $. Max drawdown is computed on this daily series. Final equity must equal $10,000 + pooled net $ (asserted in verification).

## §5 OOS window, blocks, warm-up

- **OOS window:** signal dates 2015-01-01 → 2026-10-30 (entries). Exits run to their natural close past the window end (last leg-A cohort exits 2026-11-03; last leg-B cohort exits 2026-10-31). There are **no window-end forced closes** by design.
- **Warm-up is inside the window:** legs start when their eligibility first binds (leg A ~Oct 2017, leg B ~Jan 2016, leg C when BTC/ETH z computable, ~mid-2015). Early blocks are thin by construction and are reported as such, not backfilled.
- **Blocks (Protocol W):** 9 equal calendar spans over 2015-01-01 → 2026-10-30, trades bucketed by ENTRY date. Block boundaries are computed in the engine and reported.
- **Power (pre-run statement):** expected pooled n ≈ 3,000 (leg A ~2,600 + leg B ~400). Detectable edge at 80% power, two-sided α = 0.05: δ = 2.8σ/√n. At realised per-trade σ = 5%, n = 3,000 → δ ≈ 0.26%/trade; t ≥ 2.0 implies δ = 2σ/√n. The report states the realised detectable edge at the realised n and σ. **< 150 pooled trades = INCONCLUSIVE-scale, not a fudge** (not expected to bind).

## §6 Gate, A1, placebo, fragility, verdict

- **Gate:** Ruler v2, all nine rows counted. Check 1 pooled return > 0. Check 2 beats random (A1, binding seed 42). Check 3 beats benchmark — benchmark is **cash 0%** (dollar-neutral book, ruler §3); non-binding. Check 4 avg gross/trade > 0.10% (the charged cost). Check 5 ≥ 30 pooled trades. Check 6 max DD ≤ 15% (daily-MTM equity curve). Check 7 concentration: HHI ≤ 0.08 AND largest month-close share ≤ 25% AND largest quarter-close share ≤ 40% (both excluding window-end forced closes — none exist by design), denominator guard §2.2 (|pooled| < $500 → shares not adjudicable, check 7 not read). Literal C10 (episode share) is a reported diagnostic only. Check 8 ≥ 5 of 9 blocks positive. Check 9 t ≥ 2.0 on mean per-trade NET.
- **The verdict rests on the POOLED leg A + leg B trade list.** Per-leg gate tallies are reported as decomposition (same machinery per leg), not as separate verdicts.
- **A1 (random ablation, binding check 2):** seeds {42, 7, 123, 2024, 555}. Each seed re-runs the engine with the signal replaced by random assignment preserving per-date counts: leg A — random 3 long / 3 short from the eligible set each Monday; leg B — random long/short sets of the same sizes as the real leg B that month, from the eligible set; leg C — random same-count assignment (reported in the leg-C diagnostic). Pooled A1 = random leg A + random leg B. Per seed report pooled_ret, t, n, gate_score. Binding comparison is seed 42; the 5-seed median is reported so a seed artefact is visible.
- **Placebo:** 200 permutations, seed 42. Within each signal date, permute the scores across eligible assets (leg A: permute z across eligible assets each Monday; leg B: permute z across eligible assets each month-end) and rebuild trades with the same rules; compute pooled return + t per perm. Void triggers V-1 (real pooled return ≤ median placebo), V-2 (median placebo ≥ 50% of real), V-3 (≥ 5% of perms with t ≥ 2.0). Any trigger fires → VOID. Leg-A-only and leg-B-only placebo medians are reported as diagnostics.
- **Fragility V1–V6 (ruler §4):** V1 cost 0.30%, V2 half costs (0.05%), V3 DD limit 25%, V4 tighter concentration (HHI ≤ 0.06, month ≤ 20%, quarter ≤ 32%), V5 6 blocks (≥ 4/6 positive), V6 random median of seeds {42, 7, 123} (median A1 pooled return < A0 pooled return). **F = number of variations whose pass/fail differs from the base verdict** (either direction).
- **Verdict labels:** PASS if all 8 binding checks pass AND placebo does not void (FRAGILE if F > 0 — earns second-window validation, not admission). VOID if placebo voids (regardless of gate tally). FAIL NULL if powered (n ≥ 150) and any binding check fails. FAIL INCONCLUSIVE if n < 150. The paper bar (≥ 2 protocols + second-window validation) sits above this ruler and nothing has cleared it.

## §7 Benchmarks and diagnostics reported

- EW buy-and-hold of the 12-asset universe (per-date formation, equal weight among assets with price data at month start, monthly rebalanced, 2015-01-01 → 2026-10-30) — diagnostic only.
- Monthly-portfolio t (t-stat of monthly net portfolio returns, $ basis / $10,000).
- Turnover: monthly mean (notional traded / $10,000).
- Per-leg decomposition: pooled return, t, n, gate tally for legs A, B, C separately.
- Top-5 share of winners' gross (diagnostic), HHI, episode share + date + dollars (diagnostic), month/quarter close shares with and without window-end (no forced closes exist; both figures coincide — report both anyway).
- Bootstrap 95% CI on mean per-trade net return (10,000 resamples, seed 42).

## §8 Edge cases / missing data (frozen)

- Missing daily metric values: forward-fill up to 3 days for signal computation; a 7-day window with < 5 valid days → signal not computed for that asset that week. PriceUSD missing on entry/exit date → use the next available close within 3 days, else skip the trade (recorded as a skip).
- PriceUSD ≤ 0 or null → asset excluded that date. MVRV null → leg B skips that asset-month.
- A leg-A Monday with < 6 eligible assets → week skipped (counted). A leg-B month with no |z| ≥ 1 → no trades (counted). A leg-C week with no |z| ≥ 1 → no trades (counted).
- Same asset long in one leg and short in another simultaneously is allowed — legs are separate positions; P&L pools at the trade level, netting only in the equity curve.
- No position is ever resized, averaged, or re-entered mid-hold. No stop-loss, no take-profit, no early exit. The ONLY exit is the scheduled D+8 / D+31 close.

## §9 Build order

1. Fetch panel from CoinMetrics (one request per asset, all metrics, 2015-01-01 → 2026-12-01), save raw JSON + built panel CSV.
2. Data verification log (anchors §9a, coverage per asset-metric, missing rates, flow status-time spot check, Blockchain.com price cross-check on 5 dates).
3. Smoke run on the first 2 years of signal dates (discarded, verifies the engine end-to-end).
4. ONE full run. Independent recomputation of every headline number from the saved CSVs.
5. Report + ARSENAL.md entry. Parent does the landing (index row, frontier, grading).

### §9a Verification anchors (from the probe, checked live 2026-12-01/02)

- BTC PriceUSD 2015-01-01 = $314.78; CapMVRVCur 2015-01-01 = 0.9827; AdrActCnt 2015-01-01 = 145,765; FeeTotNtv 2015-01-01 = 8.197 BTC (fee metric not fetched in this test — anchor is informational).
- BTC FlowInExUSD 2015-01-01 = $5,242,782; FlowOutExUSD 2015-01-01 = $4,344,172.
- BTC AdrActCnt 2026-12-01 = 793,208 (probe sample). Blockchain.com cross-check: transaction-fees 2015-01-01 = 8.054 BTC vs CoinMetrics FeeTotNtv 8.197 BTC (within 2%).

## Deviations

- **D-1 (recorded before the smoke run):** smoke window extended from "first 2 years of signal dates" (2015–2016) to signal dates ≤ 2018-12-31. Reason: the 2015–2016 window contains only leg B trades (leg A first trades ~late 2017), so it cannot verify the leg A / leg C engine paths. The smoke is discarded either way and does not affect the full run.
