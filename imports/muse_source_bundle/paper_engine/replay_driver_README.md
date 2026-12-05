# Phase 2A replay driver — README

Walks the 2015–2024 monthly calendar and replays the premium-harvesting
book ($100k paper: EY-LONG $35k, ROE-LONG $35k, VOL $30k) against
historical data. Paper only, no live money.

## How to run

```bash
cd ~/workspace/projects/ai-trading/paper_engine
.venv/bin/python demo_replay_driver.py   # smoke runs (see below)
.venv/bin/python test_replay_driver.py   # harness: 87 checks
```

The venv is required: `duckdb` (historical options queries) and
`yfinance`/`pandas` live there, not in system Python. Never use
`pip install --break-system-packages`.

## What the driver does

- **Calendar:** 120 (entry, expiry) pairs, 2015-01-16 … 2024-12-20.
  Entry = first trading day ≥ expiry − 45d. Expiry = nearest monthly
  third Friday ≤ 45 DTE (`select_expiry` in `hist_options.py`;
  Good Friday moves to Thursday: 2019-04-19→18, 2022-04-15→14).
- **VOL leg:** each month, for SPY/QQQ/IWM, fetch that month's chain
  from the historical options dataset, open 1 defined-risk 30/10-delta
  put spread per underlying via the options sleeve ($2.60/spread cost,
  1 spread per $10k of sleeve capital = 3/month), mark monthly, settle
  at expiry on the underlying close.
- **QV legs:** at each month-end, rebalance to the frozen hand-built
  A2 deciles (EY top decile, ROE top decile), equal weight, 1-month hold.
  Sells leavers, buys joiners, trims overweight names. Cash-aware:
  a buy that doesn't fit the leg's cash is skipped and recorded, never
  partially filled.
- **Kill switches (driver level; engine stand-downs disabled):**
  K1 book DD ≥ 30% (latches, flattens QV at next event's closes,
  blocks further vol entries); K2 vol sleeve DD ≥ 40% (sleeve);
  K3 governor 25% (sleeve); K4 QV leg trails EW benchmark ≥ 10pp
  over trailing 12m (leg stood down, holdings flattened at month-end).
  R1 re-entry ban after a max-loss month (sleeve; consumed after
  exactly one skipped entry).
- **Output:** `ReplayResult` — month-ends, book + per-leg equity
  curves, fills, sleeve trade log, skips, events, benchmark monthly
  returns, K1/K4 state. `reconcile_book()` rebuilds the book equity
  from fills + sleeve log and diffs it against the recorded curve
  (same keys as the engine's `reconcile()`).

## The pre-registration skeleton's 2A metrics (design §9)

`book_metrics.report_metrics()` assembles P1–P7 from a run:
P1 book return vs EW benchmark, P2 monthly t ≥ 2.0, P3 max DD ≤ 30%,
P4 beat the random book (3 seeds 42/7/123, median), P5 placebo clean
(200 perms; median return < 50% of real AND t ≥ 2.0 in < 5% of perms),
P6 contributor bar per leg (sign-flip bootstrap, 1,000 flips, seed 42),
P7 fragility F = 0 across V1–V6 (cost stress 2×, half costs, DD bar
25%, tight concentration 20%/32%, 6 blocks positive, random median).
`random_book()` / `placebo_book()` / `run_fragility()` build the
P4/P5/P7 inputs. V1–V3 compare the deterministic core verdict
(P1/P2/P3) of each variation against the base run's core verdict.

## Historical dataset (where it lives)

`~/workspace/projects/ai-trading/arsenal/research/options_data/` —
`{spy,qqq,iwm}_options_{2015..2024}.parquet` plus
`{sym}_underlying_prices.parquet` (closes back to 1999). Mirror:
GitHub `anahatsingh-ui/options-dataset-hist`. Validated in #84.
SPY 18.4M rows, QQQ 11.9M, IWM 9.6M, through 2024-12-31. Columns
include date, expiration, type, strike, bid, ask, delta,
implied_volatility. Yahoo has no options history — this dataset is the
only source for the replay. `hist_options.py` queries it with duckdb
and returns `ChainSnapshot`s with `rate_source="hist_dataset"`
(provenance: never a live chain).

## QV plug-in interface

The driver takes a `QVPanel` object (`qv_panel.py`). The panel is a
READ-ONLY adapter over the rebuilt QV panel
(`arsenal/qv_panel/data/panel_qv.parquet` + `trades_a2_{ey,roe}_rebuilt.csv`)
and the on-disk Yahoo closes
(`arsenal/ml_fundamentals_test102/data/prices/*.csv`). The driver
expects exactly this contract:

- `holdings(leg, month_end) -> list[str]` — the leg's long decile for
  the month ending `month_end` (equal weight, 1-month hold). Frozen
  hand-built A2 sorts (#104 EY, #102 ROE) from the rebuilt trades;
  the driver does NOT re-rank. Availability was enforced upstream
  (filed date + 1 trading day ≤ month-end), so the driver cannot look
  ahead through the panel. Jan 2015 deciles: EY 33 names, ROE 16.
- `close(ticker, date) / volume(ticker, date)` — as-of close/volume
  on or before `date`. Prices are split-adjusted (AAPL 2015-01-30 =
  $29.29, not $117.16).
- `month_ends(start, end)` — last SPY trading day of each month.
- `universe(leg, month_end)` — tickers with the leg's core fields
  present that month (the random-decile / shuffle pool).
- `benchmark_monthly_returns(start, end)` — equal-weight monthly
  returns, one per consecutive month-end pair, mean across all
  price-file tickers priced on both month-ends themselves. This is the
  frozen benchmark definition for Phase 2A.

Pass `qv=None` to run VOL-only. Passing a QV config leg without a
panel raises.

## Smoke runs (what's verified, what isn't)

`demo_replay_driver.py` runs two smokes — these are NOT results:

1. **VOL-only, Jan–Jun 2015:** book $100,000 → $101,854.
   15 entries, 15 settlements, 3 skips, realised vol P&L +$1,854.
   No K1. Deterministic (same config → identical curve).
2. **Three-leg, Jan–Mar 2015:** book $99,933 → $101,224 (+1.29%,
   monthly t 0.26, max DD 1.30%, benchmark +3.91%). 203 QV fills,
   6 vol entries. Proves the QV plug-in end-to-end.

The harness (`test_replay_driver.py`, 87 checks) covers: expiry
selection (third-Friday rule, 45-DTE bound on a custom list, edge
months), calendar (120 pairs, identical across underlyings, chains
only from the entry date — verified by comparing the entry-date
(chain, underlying) against the next day's), capital/allocations
($100k, $35k/$35k/$30k, 3 spreads/month), K1 forced-drawdown trip,
R1 ban consume-after-one-skip, K4 synthetic trailing test, reconcile
output shape, metrics on synthetic data, contributor bar on synthetic
series, and the random/placebo/fragility machinery on a 3-month window.
Tests that touch the historical dataset or the panel are marked
`[DATA]`; the calendar and metrics tests are pure.

## What Phase 2A still needs after this driver

1. **The pre-registered full run.** This driver builds and smoke-tests
   only. The scored 2015–2024 replay runs once, under the design §9
   pre-registration, with P1–P7 judged as written. Do not run it as an
   exploratory loop.
2. **Placebo/random compute.** P5 is 200 placebo perms × a full run
   each; P4 is 3 random books. Each full run is ~120 months ×
   (3 chains + 2 decile rebalances). Budget the compute before
   launching; the harness only proves the machinery on 3 months.
3. **Benchmark freeze confirmation.** The benchmark definition lives
   in `qv_panel.benchmark_monthly_returns` (equal-weight mean across
   price-file tickers). The pre-registration should name it explicitly
   before the scored run.
4. **Foundation integration.** The foundation design (in flight) may
   re-home these modules; the driver is built on the existing modules
   (`engine.py`, `options_sleeve.py`, `hist_options.py`, `qv_panel.py`)
   so it moves as a unit.
