# Phase 2A Re-run Pre-registration — Portfolio Test #1, second run (time-based governor release)

**Status: FROZEN 2026-12-04 10:15 UTC.** This file is the full pre-registration
for the second scored replay of the premium-harvesting portfolio
book. It is frozen the moment it is written: no edits after the run
starts. It mirrors
`arsenal/design/phase2a_replay_preregistration.md` (the 2A run,
frozen 2026-12-04 03:41 UTC, verdict FAILED) with exactly TWO
changes, listed in §0. Everything else — legs, weights, window,
costs, P1–P7 judgement — is identical. Any deviation found during
or after the run is recorded in the run report, never by editing
this file.

Paper only. No live money anywhere in this test.

## 0. Changes vs the 2A pre-registration (exactly two)

1. **Benchmark (change a).** The frozen benchmark is replaced by
   the published RSP total-return series (see §4). The 2A benchmark
   — an equal-weight mean over the retrospective price-file universe
   — was survivorship-tilted (finding F-2A-1: it compounded to
   +271.61% while the actual equal-weight S&P 500 returned +156–159%
   total). P1 and the K4 trailing comparisons are now judged against
   the RSP series.
2. **Governor release rule (change b).** K4 and K3 gain a
   time-based release (see §5), chosen by the user 2026-12-04 02:07
   PST over the shadow-based rule (design
   `governor_reentry_design.md` §3, option B for both governors):
   a stood-down QV leg re-enters automatically after 12 months in
   cash, at full weight; a paused vol sleeve resumes entries after
   3 months paused. K1 is unchanged and stays latched. R1 stays ON.

**What does NOT change:** the 2A verdict stands as judged
regardless of this re-run's outcome. This re-run is a separate,
separately-recorded test (outputs §9). All three legs stay in the
book — dropping a leg after seeing it fail would be selection on
the outcome. The re-run tests the book *with the fixed governor and
the corrected benchmark*, not a new book.

## 1. The book (frozen, identical to 2A)

| Item | Frozen rule |
|---|---|
| Notional | **$100,000 paper.** |
| Weights | EY-LONG 35% ($35,000), ROE-LONG 35% ($35,000), VOL 30% ($30,000). Fixed weights; no tactical reweighting, no Kelly, no vol-targeting overlay. |
| Rebalance | QV legs: monthly, at month-end close, equal-weight top deciles. VOL: monthly entries per #84's calendar. Uninvested sleeve cash sits idle (no sweep, no yield assumed). |
| Gross exposure | ≤ 100% of book notional at any rebalance. |

### Leg 1 — EY-LONG (from #104 A2, frozen)

S&P 500 universe; rank by trailing-12m diluted EPS / price (V1
earnings yield); long the top decile, equal weight; 1-month holds;
monthly rebalance; 0.05% round-trip costs. **Long only. No short
leg.** Holdings are the frozen hand-built A2 deciles from the
rebuilt QV panel; the driver does NOT re-rank.

### Leg 2 — ROE-LONG (from #102 A2, frozen)

S&P 500 universe; rank by ROE (net income / equity, per-share-free
construction per #102); long the top decile, equal weight; 1-month
holds; monthly rebalance; 0.05% round-trip costs. **Long only. No
short leg.** Holdings are the frozen hand-built A2 deciles from the
rebuilt QV panel; the driver does NOT re-rank.

### Leg 3 — VOL (from #84, frozen verbatim)

SPY + QQQ + IWM; first trading day the next monthly (third-Friday)
expiry is ≤ 45 DTE; short nearest 30-delta put (delta −0.35 to
−0.25), long nearest 10-delta put (delta −0.15 to −0.05), same
expiry, strike strictly below short strike; filters bid > 0,
ask > bid, IV ≤ 1.0 on both legs; sell short at bid, buy long at
ask; hold to expiry; payoff at intrinsic vs underlying close;
commissions $0.65/leg, $2.60/spread. Skip months with no qualifying
pair (record the skip; no substitution). **Spreads only — never
naked short vol.** Sizing: 1 spread per $10,000 of sleeve capital
per underlying → 3 spreads/month.

R1 re-entry ban — after any spread hits max loss at expiry for
an underlying, skip that underlying's next monthly entry. **R1
stays ON in this re-run** (the R1 ablation was a diagnostic on the
2A run, not a change to the frozen book).

## 2. Window

**2015-01-01 → 2024-12-31 (120 months).** Same as 2A. The book is
first invested at the month-end before the window (2014-12-31), so
the book's first monthly return runs Dec 2014 → Jan 2015.

## 3. Costs (frozen, identical to 2A)

QV legs 0.05% round-trip (as tested). VOL $2.60/spread (as tested).
Engine fill model on top in sim: spread 5bps, slippage 2bps base,
fee 5bps (`FillModel(spread_bps=5.0, base_slippage_bps=2.0,
impact_bps_per_pct_volume=10.0, fee_bps=5.0)`). The report
reconciles engine fills against the backtest costs and reports the
divergence.

## 4. Benchmark — FROZEN definition (change a: RSP total return)

The benchmark is the **RSP total-return monthly series**: the
Invesco S&P 500 Equal Weight ETF, Yahoo Finance via yfinance,
adjusted close (dividends reinvested), last trading day of each
month, Dec 2014 → Dec 2024 (121 closes). Monthly return =
close2/close1 − 1. Month 1 is Dec 2014 → Jan 2015, aligned with
the book's first monthly return. The series is frozen below and in
`paper_engine/data/rsp_benchmark_monthly.json` (fetched
2026-12-04 10:10 UTC); the run reads the JSON, and the two must
match exactly.

- **Total return over the window: +159.29%.** Price return over the
  same closes: +118.90%.
- **Recorded, not adjusted:** the RSP total-return series includes
  dividends (~1.7%/yr: +159.29% total vs +118.90% price), which the
  book's QV legs do NOT collect in the replay — the panel is
  price-only and the engine models no dividend payments. P1 as
  frozen here is therefore stricter than a price-vs-price
  comparison by about the dividend yield. This is a property of the
  frozen benchmark as chosen, recorded before the run; it is not a
  reason to change the benchmark after seeing numbers.
- **K4 uses the same series:** the trailing-12m benchmark in the
  K4 check is the RSP series, aligned to the check date
  (bench_monthly[n−12:n], n = len(months)−1 — the D-1 alignment
  fix from 2A is in the driver).

Frozen monthly returns (120, month 1 = Dec 2014 → Jan 2015):

-0.029232, +0.057265, -0.009557, +0.004072, +0.007249, -0.022706, +0.009651, -0.054612, -0.030212, +0.069875
+0.003050, -0.024830, -0.055585, +0.009949, +0.079821, +0.012479, +0.013583, -0.000634, +0.041443, +0.001554
+0.001009, -0.024404, +0.052360, +0.011247, +0.020084, +0.031342, +0.000208, +0.006607, +0.005579, +0.011643
+0.015968, -0.009983, +0.029347, +0.010886, +0.037998, +0.012422, +0.043849, -0.043903, -0.009240, +0.003720
+0.014521, +0.009717, +0.031014, +0.019610, +0.001682, -0.072465, +0.026143, -0.095518, +0.098139, +0.036664
+0.008374, +0.035907, -0.069323, +0.075496, +0.008442, -0.032655, +0.032699, +0.012306, +0.034000, +0.027049
-0.018839, -0.088691, -0.179998, +0.144250, +0.047535, +0.014611, +0.049921, +0.042681, -0.025121, -0.005550
+0.142963, +0.041547, -0.008155, +0.060870, +0.060463, +0.046731, +0.019153, +0.000284, +0.012937, +0.023710
-0.037958, +0.052997, -0.026432, +0.062713, -0.043686, -0.008931, +0.026704, -0.065056, +0.010038, -0.093847
+0.086494, -0.034833, -0.091641, +0.096480, +0.066352, -0.046970, +0.074194, -0.033810, -0.008543, +0.003596
-0.038101, +0.076487, +0.035017, -0.032024, -0.050793, -0.041358, +0.091806, +0.068218, -0.008492, +0.040458
+0.044741, -0.048238, +0.028412, -0.005064, +0.044558, +0.024883, +0.022713, -0.016019, +0.064269, -0.062748

## 5. Kill switches (frozen, design §5; K3/K4 amended by change b)

Engine drawdown stand-downs are disabled (100% limits) so that
K1–K4, and only K1–K4, govern this run.

| ID | Trigger (exact) | Action | Scope |
|---|---|---|---|
| K1 | Book drawdown ≥ **30%** from peak | Latches; flatten QV legs at next close; stop all vol entries; book frozen pending review. **UNCHANGED: no release, ever.** | Book |
| K2 | VOL sleeve drawdown ≥ **40%** from sleeve peak | Stop vol entries; open spreads held to expiry. Release explicit only (`release_kill`, written reason). | VOL leg |
| K3 | VOL sleeve drawdown ≥ **25%** from sleeve peak | Pause vol entries (governor). **Release (change b):** resume entries at the next monthly entry once **3 calendar months** have passed since the pause date (the month-end/settle/entry date on which the governor latched). The explicit release (`release_governor`, DD < 15%) remains available and is unchanged. | VOL leg |
| K4 | Either QV leg trails the RSP benchmark by ≥ **10pp** over trailing 12 months | Leg stood down (flatten at next event, no further rebalances, capital idle). **Release (change b):** the leg re-enters automatically at the next monthly rebalance once **12 calendar months** have passed since its stand-down date (the month-end date of the K4 event), at full weight — the rebalance buys the full decile with the leg's idle cash. | QV leg |
| R1 | Any spread hits max loss at expiry for an underlying | Skip that underlying's next monthly entry (ban consumed after exactly one skipped entry). **Stays ON.** | VOL leg |
| K5 | Any leg fails its contributor bar (§9 P6) | Flagged for removal at the next pre-registered redesign; **not** removed mid-test | Leg |
| K6 | Data failure | Not applicable to replay (cached data, no live fetches). A missing chain/panel is recorded as a skip, not silently filled. | — |
| K7 | Broker-validation fill failure | Phase 2C only. Not applicable. | — |

**Known properties of the time-based rule as chosen** (recorded
before the run, so the re-run's outcome is interpretable — these
are consequences of the rule, not bugs to fix mid-run):

- **K4 immediate re-trip.** A re-entered leg is subject to the K4
  check at the SAME month-end, and its trailing-12m return includes
  its cash months (a flat year). If the benchmark ran ahead over
  the stand-down year, the leg re-trips immediately — it buys the
  decile at one rebalance and is stood down again. In the 2A data
  this is exactly what happens to ROE: stood down 2017-01-31,
  released 2018-01-31 (12 months, measured from the K4 event date —
  not Feb 2018 as the design note loosely said), re-tripped the
  same day (leg +1.89% vs benchmark +25.52% trailing 12m). The
  release is a re-entry, not a pardon: after release the leg must
  survive the check on live returns, and it has none yet.
- **K3 re-latch / duty cycle.** After a time-based K3 release, the
  governor may re-latch at the next mark if sleeve DD is still ≥
  25% — the pause clock then restarts from the new latch date. While
  DD stays high the sleeve therefore trades roughly one month in
  every four. Same shape as the K4 property, same reason.
- **No grace period, no shadow computation.** The rule as chosen
  has neither. Adding either would be a different rule and would
  need a new pre-registration and a new decision — it is not done
  here.

No other auto-resume anywhere. A stood-down leg or book stays down
until its time-based release (K3/K4) or explicit re-enable, with
the reason recorded.

## 6. Data sources (frozen)

- **Benchmark:** `paper_engine/data/rsp_benchmark_monthly.json`
  (RSP, fetched 2026-12-04 10:10 UTC, 120 monthly returns, total
  +159.29%). The run reads this file; the §4 series must match it.
- **Options chains 2015–2024:** `arsenal/research/options_data/`
  (`{spy,qqq,iwm}_options_2015..2024.parquet` + underlying prices,
  through 2024-12-31). Queried by `hist_options.py` (duckdb);
  snapshots carry `rate_source="hist_dataset"`.
- **QV panel (rebuilt):** `arsenal/qv_panel/data/panel_qv.parquet`
  (165,034 rows, 817 tickers, Jan 2010–Oct 2026) + rebuilt A2 trade
  files (`trades_a2_{ey,roe}_rebuilt.csv`). Driver does not re-rank.
- **Prices:** on-disk Yahoo closes
  (`arsenal/ml_fundamentals_test102/data/prices/*.csv`).
- **Engine:** `paper_engine/replay_driver.py` `BookConfig` with
  `release_rule="time"`, `k4_release_months=12`,
  `k3_release_months=3`, `benchmark_monthly` = the §4 series;
  capital $100,000; allocations EY-LONG $35,000 / ROE-LONG $35,000 /
  VOL $30,000; legs (EY, ROE, VOL); k1 30.0%; k4 10.0pp / 12 months;
  vol_cost $2.60/spread; FillModel as §3 above; r1_enabled True.
- **Harness versions at freeze:** engine 26/26, options-data
  54/54, options sleeve 99/99, replay driver 112/112.

## 7. Pass criteria — full §9 (all must pass; any one fails = the book fails)

- **P1 — Beats the benchmark.** Book return > RSP total return
  (§4, +159.29%), net of all costs, over the window.
- **P2 — Significance.** Monthly book-return t ≥ 2.0 (n = 120
  months). Monthly unit, not per-trade.
- **P3 — Drawdown.** Book max drawdown ≤ 30% (the K1 kill level).
  Hitting K1 during the test = fail.
- **P4 — Beats random.** Book return > seed-42 random book (random
  decile selection through the identical QV sizing stack +
  random-delta spreads through the identical vol stack, same
  weights, same release rule, same RSP benchmark). 5-seed median
  reported.
- **P5 — Placebo.** Time-shuffle each leg's signals (QV ranks
  shuffled within month; vol entries shuffled across months),
  200 perms, book rebuilt each perm, same release rule and
  benchmark. Must NOT fire: V-2 (median placebo book return ≥ 50%
  of real) or V-3 (placebo monthly t ≥ 2.0 in ≥ 5% of perms).
- **P6 — Contributor bar, per leg** (grading system §5; #89 §7):
  correlations of each leg's monthly returns to the book recorded
  BEFORE judging; sign-flip bootstrap (1,000 flips per leg, seed
  42) — a leg passes iff the real book t exceeds the p95 of the
  flipped book t-stats. Every leg must pass. Leave-one-out
  reported as a diagnostic, not binding.
- **P7 — Fragility F = 0.** V1 cost stress (QV 0.30% round-trip;
  vol +$30/spread); V2 half costs; V3 DD bar 25% (tighter, not
  looser); V4 tighter concentration; V5 6 blocks (≥ 4/6 positive);
  V6 random median of seeds {42, 7, 123}. No variation flips the
  verdict.

### Leg-level honest nulls (design §9, unchanged)

- **QV legs:** null is random decile selection through the identical
  sizing stack (as in #102/#104 A1). Each QV leg must beat its
  seed-42 random twin. (Judged with the P4 machinery.)
- **VOL leg:** null is **cash/breakeven**, not random selection —
  the record shows the leg loses to random spreads (#84, #89), so
  a random-selection bar would be a bar the leg is known to fail.
  The leg passes its leg-level test iff its monthly sleeve-return
  t ≥ 2.0 and its bootstrap CI excludes zero (as #84's
  [+0.04%, +1.44%] does).

### Execution scope of THIS run (core replay, P1–P3 + P6)

This execution runs the core replay ONCE and reports **P1, P2, P3,
and P6** (the contributor bar is computed from the single run's
leg/book monthly series, no variation runs needed). **P4, P5, and
P7 are NOT part of this run** — they are a separate later variation
run under this same pre-registration, with the same config
(`release_rule="time"`, RSP benchmark). The R1 ablation is NOT
part of this re-run (R1 stays ON; the 2A ablation was diagnostic).

**Verdict rule for this run:** the book's final re-run verdict
requires all of P1–P7. If any of P1, P2, P3, or P6 fails in this
run, the book FAILS outright (any one fails = the book fails) and
the variation run need not be run. If P1, P2, P3, and P6 all pass,
the core verdict is "core passes" and the full verdict stays
PENDING until P4, P5, and P7 land. This run never declares a full
pass on its own. **The 2A verdict (FAILED) stands as judged
regardless of this re-run's outcome.**

## 8. Run-once rule

One counted run. No re-run to improve the outcome, no tuning after
seeing numbers. If the run crashes on a data or code error, the bug
(not the parameters) may be fixed, the fix recorded as a deviation
with its reason, and the run repeated once. A crash fix is not
tuning. Any second crash is reported as-is with the failure, not
worked around by changing the book.

## 9. Outputs

- Run script: `paper_engine/run_phase2a_rerun.py` (NOT yet executed
  — this pre-registration is the freeze; the run is authorized
  separately).
- Report: `paper_engine/phase2a_rerun_report.md` (numbers +
  equity curves + per-leg breakdown + kill-switch events, including
  K4_release/K3_release events, + skips).
- Numbers: `paper_engine/phase2a_rerun_numbers.json`.
- This is a portfolio test, not an Arsenal test: its results do
  NOT go in the Arsenal index, findings, grading, or strategy plan.
  The pivot design doc is not edited by this run. The 2A numbers
  and report are not touched.
- Second window is Phase 2B forward paper (≥ 12 months live on the
  engine, same P1–P6), not this replay. A replay pass earns forward
  paper; it is not a product.
