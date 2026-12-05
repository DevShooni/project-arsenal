# Phase 2A Pre-registration — Portfolio Test #1 (the book, as a book)

**Status: FROZEN 2026-12-04 03:41 UTC.** This file is the full
pre-registration for the first scored Phase 2A replay of the
premium-harvesting portfolio book. It is frozen the moment it is
written: no edits after the run starts. It implements design §9
(`arsenal/design/premium_harvesting_portfolio_design.md`) in full.
Any deviation found during or after the run is recorded in the
run report, never by editing this file.

Paper only. No live money anywhere in this test.

## 1. The book (frozen, design §2–§3)

| Item | Frozen rule |
|---|---|
| Notional | **$100,000 paper.** Driven by integer-spread executability of the vol leg (1 spread per $10k per underlying × 3 underlyings). |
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

New rules frozen in the pivot design (untested before this run):
**R1** re-entry ban — after any spread hits max loss at expiry for
an underlying, skip that underlying's next monthly entry.
**R2** sleeve governor — if sleeve drawdown from peak reaches 25%,
stop new entries until sleeve drawdown recovers below 15% and the
conductor re-enables (in replay: the driver re-enables on the
rule, recorded as an event).

## 2. Window

**2015-01-01 → 2024-12-31 (120 months).** This is the legs' own
OOS window. The test validates the *combination*, sizing, and kill
switches; it is NOT a fresh window for the legs, and the fresh-window
evidence comes from Phase 2B forward paper. The book is first
invested at the month-end before the window (2014-12-31), so the
book's first monthly return runs Dec 2014 → Jan 2015.

## 3. Costs (frozen, design §3)

QV legs 0.05% round-trip (as tested). VOL $2.60/spread (as tested).
Engine fill model on top in sim: spread 5bps, slippage 2bps base,
fee 5bps (`FillModel(spread_bps=5.0, base_slippage_bps=2.0,
impact_bps_per_pct_volume=10.0, fee_bps=5.0)` — verified from the
driver defaults before this run). The report reconciles engine fills
against the backtest costs and reports the divergence.

## 4. Benchmark — FROZEN definition (verbatim)

From `paper_engine/qv_panel.py::benchmark_monthly_returns`:

> "Equal-weight monthly returns, one per month-end after the first:
> for each consecutive month-end pair, the mean across all
> price-file tickers with closes at both ends of (close2/close1 - 1).
> Aligned with month_ends(start, end)[1:]."

Implementation notes, recorded here so the definition is complete:

- **Price return, no dividends.** Closes are the on-disk Yahoo
  closes (`arsenal/ml_fundamentals_test102/data/prices/*.csv`),
  split-adjusted.
- **Universe:** all tickers with a price file, not the S&P 500
  roster as of each month. A ticker counts for a month pair only if
  it is priced on both month-ends themselves (as-of to an earlier
  day would smear the return — the code skips names whose
  `close_date` is not the month-end itself).
- **Alignment:** the driver starts the benchmark one month before
  the window (`bench_start = 2014-12-01`), so the benchmark has
  120 monthly returns aligned with the book's 120 months (Dec 2014
  → Jan 2015 is month 1). A direct call with start 2015-01-01
  returns 119 — that is not the frozen computation; the frozen
  computation is the driver's, with the month-before shift.
- No ambiguity was found that blocks the run: the definition is the
  code above, and the alignment rule is the driver's month-before
  shift, both recorded here before the run.

## 5. Kill switches (frozen, design §5; enforced at driver level)

Engine drawdown stand-downs are disabled (100% limits) so that
K1–K4, and only K1–K4, govern this run.

| ID | Trigger (exact) | Action | Scope |
|---|---|---|---|
| K1 | Book drawdown ≥ **30%** from peak | Latches; flatten QV legs at next close; stop all vol entries; book frozen pending review | Book |
| K2 | VOL sleeve drawdown ≥ **40%** from sleeve peak | Stop vol entries; open spreads held to expiry | VOL leg |
| K3 | VOL sleeve drawdown ≥ **25%** from sleeve peak | Pause vol entries (governor); resume only when sleeve DD < 15% and re-enabled | VOL leg |
| K4 | Either QV leg trails the EW benchmark by ≥ **10pp** over trailing 12 months | Leg stood down for review; other legs unaffected; leg's capital sits idle | QV leg |
| R1 | Any spread hits max loss at expiry for an underlying | Skip that underlying's next monthly entry (ban consumed after exactly one skipped entry) | VOL leg |
| K5 | Any leg fails its contributor bar (§9 P6) | Flagged for removal at the next pre-registered redesign; **not** removed mid-test | Leg |
| K6 | Data failure (options data stale > 5 trading days, or fetch failure for a rebalance) | Not applicable to replay (cached data, no live fetches). A missing chain/panel is recorded as a skip, not silently filled. | — |
| K7 | Broker-validation fill failure | Phase 2C only. Not applicable to 2A. | — |

No auto-resume anywhere. A stood-down leg or book stays down until
explicitly re-enabled, with the reason recorded.

## 6. Data sources (frozen)

- **Options chains 2015–2024:** `arsenal/research/options_data/`
  (`{spy,qqq,iwm}_options_2015..2024.parquet` + underlying prices,
  through 2024-12-31). Queried by `hist_options.py` (duckdb);
  snapshots carry `rate_source="hist_dataset"` (never a live chain).
- **QV panel (rebuilt):** `arsenal/qv_panel/data/panel_qv.parquet`
  (165,034 rows, 817 tickers, Jan 2010–Oct 2026) + rebuilt A2 trade
  files (`trades_a2_{ey,roe}_rebuilt.csv`), built with the fixed
  extractor (F-39). Driver does not re-rank.
- **Prices:** on-disk Yahoo closes
  (`arsenal/ml_fundamentals_test102/data/prices/*.csv`).
- **Engine:** `paper_engine/replay_driver.py` `BookConfig`
  defaults, verified before this run: capital $100,000;
  allocations EY-LONG $35,000 / ROE-LONG $35,000 / VOL $30,000;
  legs (EY, ROE, VOL); k1 30.0%; k4 10.0pp / 12 months;
  vol_cost $2.60/spread; FillModel as §3 above.
- **Harness versions at freeze:** engine 26/26, options-data
  54/54, options sleeve 82/82, replay driver 87/87.

## 7. Pass criteria — full §9 (all must pass; any one fails = the book fails)

- **P1 — Beats the benchmark.** Book return > equal-weight S&P 500
  price return (§4), net of all costs, over the window.
- **P2 — Significance.** Monthly book-return t ≥ 2.0 (n = 120
  months). Monthly unit, not per-trade.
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
  flipped book t-stats. Every leg must pass. Leave-one-out
  reported as a diagnostic, not binding.
- **P7 — Fragility F = 0.** V1 cost stress (QV 0.30% round-trip;
  vol +$30/spread); V2 half costs; V3 DD bar 25% (tighter, not
  looser); V4 tighter concentration; V5 6 blocks (≥ 4/6 positive);
  V6 random median of seeds {42, 7, 123}. No variation flips the
  verdict.

### Leg-level honest nulls (design §9)

- **QV legs:** null is random decile selection through the identical
  sizing stack (as in #102/#104 A1). Each QV leg must beat its
  seed-42 random twin. (Judged with the P4 machinery.)
- **VOL leg:** null is **cash/breakeven**, not random selection —
  the record shows the leg loses to random spreads (#84, #89), so
  a random-selection bar would be a bar the leg is known to fail.
  The leg passes its leg-level test iff its monthly sleeve-return
  t ≥ 2.0 and its bootstrap CI excludes zero (as #84's
  [+0.04%, +1.44%] does). This distinction is stated here, in the
  frozen design, before any run — it is not a post-hoc lowering of
  the bar.

### Execution scope of THIS run (core replay, P1–P3 + P6)

This execution runs the core replay ONCE and reports **P1, P2, P3,
and P6** (the contributor bar is computed from the single run's
leg/book monthly series, no variation runs needed). **P4, P5, and
P7 are NOT part of this run** — they are a separate later variation
run (`random_book` / `placebo_book` / `run_fragility`), under this
same pre-registration. The R1 ablation (re-run with R1 disabled) is
likewise deferred to that run; it is diagnostic, reported not
binding, and R1 stays in the frozen design either way.

**Verdict rule for this run:** the book's final Phase 2A verdict
requires all of P1–P7. If any of P1, P2, P3, or P6 fails in this
run, the book FAILS outright (any one fails = the book fails) and
the variation run need not be run. If P1, P2, P3, and P6 all pass,
the core verdict is "core passes" and the full verdict stays
PENDING until P4, P5, and P7 land. This run never declares a full
Phase 2A pass on its own.

## 8. Run-once rule

One counted run. No re-run to improve the outcome, no tuning after
seeing numbers. If the run crashes on a data or code error, the bug
(not the parameters) may be fixed, the fix recorded as a deviation
with its reason, and the run repeated once. A crash fix is not
tuning. Any second crash is reported as-is with the failure, not
worked around by changing the book.

## 9. Outputs

- Report: `paper_engine/phase2a_replay_report.md` (numbers +
  equity curves + per-leg breakdown + kill-switch events + skips).
- Numbers: `paper_engine/phase2a_replay_numbers.json`.
- This is a portfolio test, not an Arsenal test: its results do
  NOT go in the Arsenal index, findings, grading, or strategy plan.
  The pivot design doc is not edited by this run.
- Second window is Phase 2B forward paper (≥ 12 months live on the
  engine, same P1–P6), not this replay. A replay pass earns forward
  paper; it is not a product.
