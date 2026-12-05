# Simulated Paper-Trading Engine — Design

**Status:** built 2026-11-29. Infrastructure only. Phase 2 paper trading
itself **cannot start yet** — zero admitted algos, no provisional leads.
This engine is ready for the day an algo+protocol combo qualifies.

**Route (user decision 2026-11-29):** hybrid — simulated engine first,
then a real broker's paper account to validate fills. The validation
broker **does not have to be Alpaca** (user correction, 2026-11-29):
Alpaca is one option; IBKR paper or another broker's paper account are
equally valid. Alpaca is not required — same as the earlier standing note.

## What it is

An algo-agnostic simulated paper broker in `engine.py`, plus a replay
runner in `replay.py`. No live trading, no real money, no broker account,
no keys, no server for the user. Fills are simulated.

- **Capital:** fixed $10,000 paper, allocated across registered algos
  (allocations must sum to ≤ $10k; enforced at registration).
- **Orders:** market orders. An algo sees bar *t* and its order fills at
  bar *t+1*'s close — no look-ahead, ever.
- **Shorting:** NOT allowed in this engine. Paper Phase 2 is long-only
  until a short venue is decided (perpetuals would be the venue for
  crypto shorts — a Phase 2 question, not decided).

## Fill model (`FillModel`)

All parameters explicit, none hidden. Defaults:

| Parameter | Default | Meaning |
|---|---|---|
| `spread_bps` | 5.0 | full bid/ask spread; buy lifts the ask, sell hits the bid |
| `base_slippage_bps` | 2.0 | slippage even for a tiny order |
| `impact_bps_per_pct_volume` | 10.0 | extra slippage per 1% of bar volume taken |
| `fee_bps` | 5.0 | commission per fill, bps of notional |

Fill price = mid × (1 ± half-spread ± slippage). Slippage grows with
order size relative to bar volume — a $2,000 order on a thin bar pays
more than the same order on a deep bar. Fee is charged separately in
dollars and deducted from cash. Every fill records mid, spread,
slippage, fee, and bar index, so any fill can be audited after the fact.

## Multi-algo and netting

Positions are tracked **per algo** (each algo's book, P&L, and drawdown
are its own) and **netted at portfolio level** (net position per symbol
= sum of every algo's qty). Two algos may hold the same asset in
opposite directions: the per-algo books keep both legs and both legs'
P&L; the portfolio book nets them for exposure and risk. Netting never
hides a leg's P&L. Gross exposure (sum of |net position| × price) is
what the portfolio exposure limit is checked against.

## Risk rules (`RiskConfig`, defaults)

| Rule | Default | On breach |
|---|---|---|
| Per-algo position limit | 100% of that algo's capital | order rejected before the fill |
| Portfolio gross-exposure limit | 150% of capital | event recorded (breach is only reachable via limit gaps) |
| Per-algo drawdown limit | 10% from that algo's peak | algo stood down + book flattened |
| Portfolio drawdown limit | 15% from portfolio peak | **all** algos stood down + books flattened |

Risk is checked at **every bar close**, mark-to-market. A stand-down
means: no new entries, open positions flattened at the next bar close
(the flatten path bypasses the stand-down rejection — a stood-down algo
must still be able to close its book; this was a real bug the test
harness caught). A stood-down algo **never auto-resumes**; it stays down
until a human or the conductor explicitly re-enables it
(`enable_algo()`), which also resets its peak.

## Reconciliation

Every bar's mark-to-market equity is recorded (`equity_curve`).
`reconcile(predicted_equity)` compares it against a backtest-predicted
equity curve over the same bars and reports max/mean absolute
divergence and max relative divergence. A paper run that cannot be
reconciled against its backtest is a **failed run, not a result** —
the divergence is the slippage/fees/fills the backtest assumed away,
and if it is large the cost model (not the algo) is wrong.

## Replay and live feeds

- **Replay** (`run_replay`): deterministic re-play of cached bars — the
  same CSVs the backtests used. Same bars + same algos + same
  parameters reproduce the same fills, equity, and fees exactly.
  Replay is how a paper run is audited.
- **Live feed** (`BinancePublicFeed`): polls Binance.US public klines —
  no account, no keys, public data only. This is the feed a live
  forward paper run will use. Replay remains the deterministic mode
  for validation.

## Files

| File | What it is |
|---|---|
| `engine.py` | `PaperBroker`, `FillModel`, `RiskConfig`, fills, risk, reconciliation |
| `options_sleeve.py` | `OptionsSleeve`: defined-risk 30/10-delta put spreads, intrinsic settlement, margin reservation, K2/K3/R1/K6 hooks, broker bridge; K3 time-based release (`release_rule="time"`, `maybe_release_governor`) |
| `test_options_sleeve.py` | Harness: 99 assertions (see `options_sleeve_README.md`) |
| `demo_options_sleeve.py` | One spread, entry to expiry, on the saved SPY fixture (no network) |
| `options_sleeve_README.md` | What the sleeve does / does not do; Phase 2A needs |
| `options_data.py` | Yahoo options chains, Black-Scholes delta, 30/10 spread selection, K6 staleness |
| `test_options_data.py` | Harness: 54 assertions (fixture-based, no network) |
| `options_data_README.md` | How to fetch, how delta is computed, caveats, Phase 2B needs |
| `hist_options.py` | Historical options dataset provider (duckdb), third-Friday expiry selection, monthly calendar, point-in-time chains |
| `qv_panel.py` | QV panel adapter: frozen A2 holdings, as-of closes/volumes, month-ends, universe, EW benchmark |
| `book_metrics.py` | Pure §9 metrics: returns, t, max DD, blocks, concentration, contributor bar, bootstrap CI, report_metrics (P1–P7) |
| `replay_driver.py` | Phase 2A replay driver: calendar walk, VOL + QV legs, K1–K4/R1 at driver level, random/placebo/fragility; time-based K4/K3 release (`release_rule="time"`, default `"permanent"` = frozen 2A behavior) + RSP benchmark override |
| `test_replay_driver.py` | Harness: 112 checks (see `replay_driver_README.md`) |
| `demo_replay_driver.py` | VOL-only Jan–Jun 2015 + three-leg Jan–Mar 2015 + time-based K4 release smoke (short clocks) — all smoke runs (NOT the scored run) |
| `run_phase2a.py` | The ONE counted 2A run (frozen 2026-12-04 03:41 UTC) — already executed, verdict FAILED; do not re-run |
| `run_phase2a_diagnostics.py` | P4/P5/P7 + R1 ablation on the 2A run (already executed) |
| `run_phase2a_rerun.py` | The ONE counted 2A re-run (time-based release + RSP benchmark) — NOT YET AUTHORIZED, do not run until the user says so |
| `data/rsp_benchmark_monthly.json` | Frozen RSP total-return benchmark: 120 monthly returns, +159.29% total (fetched 2026-12-04) |
| `phase2a_replay_report.md` / `phase2a_replay_numbers.json` | 2A counted run: FAILED (+58.10% vs +271.61%, t 1.68) + diagnostics |
| `phase2a_leg_diagnosis.md` | Why each leg performed as it did (governor, not factor, for ROE) |
| `replay_driver_README.md` | How to run the vol-leg replay, QV plug-in interface, dataset location, Phase 2A needs |
| `replay.py` | `load_bars_csv`, `run_replay`, `BinancePublicFeed` |
| `dummy_algos.py` | **TEST DUMMIES ONLY** — mean-reversion + momentum placeholders |
| `test_engine.py` | Harness: 26 assertions (see `test_report.md`) |
| `test_report.md` | Dummy-run results |
| `PAPER_ENGINE.md` | This design doc |

## What is still missing before Phase 2 can start

1. **Admitted algos.** Zero. Nothing may run on paper until an
   algo+protocol combo passes under at least two protocols AND survives
   second-window validation (the user's paper-test bar).
2. **Conductor wiring.** The conductor (Moose, Phase 1) does not yet
   drive this engine — no live loop that polls prices, asks algos for
   orders, and enforces the risk rules in real time. The engine is the
   broker; the conductor is the trader. That wiring is Phase 2 work.
3. **Alpaca/real-broker validation step.** Once the engine has run a
   paper portfolio, the same algos must be run on a real broker's paper
   account and the fills compared: if real fills are systematically
   worse than the engine's modelled fills, the fill model (spread /
   slippage / fee parameters) is wrong and must be re-calibrated —
   the algos are not re-tuned to fit the broker.
4. **Live-feed hardening.** `BinancePublicFeed` is a minimal poller:
   no retry/backoff, no gap detection, no handling of late/missing
   bars. A forward run needs those before it can run unattended.
