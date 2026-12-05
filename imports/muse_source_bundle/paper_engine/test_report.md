# Paper Engine — Test Report

Run date: 2026-11-29. Command: `python3 test_engine.py` in
`~/workspace/projects/ai-trading/paper_engine/`. **All 26 checks passed.**

> The dummy algos below are **test dummies, NOT admitted algos**.
> Their returns are plumbing results, not trading results, and must
> never be quoted as evidence that any strategy works.

## Harness results (26 assertions)

| # | Area | Result |
|---|---|---|
| 1 | Fill math — buy lifts ask, sell hits bid, fee charged, round trip loses spread+fees | 6/6 pass |
| 2 | Slippage scales with order size vs bar volume (3.00 bps small vs 502.00 bps for a 50%-of-bar order) | 1/1 pass |
| 3 | Multi-algo netting — separate per-algo books, portfolio nets, short leg books its profit | 3/3 pass |
| 4 | Position limit + no shorting — over-limit and naked-sell orders rejected and recorded | 3/3 pass |
| 5 | Algo drawdown kill switch — stood down, book flattened, event recorded, later orders rejected, no auto-resume | 5/5 pass |
| 6 | Portfolio drawdown kill switch — all algos stood down, portfolio event recorded | 2/2 pass |
| 7 | Replay determinism + reconciliation + cash conservation | 6/6 pass |

## Dummy end-to-end run (replay)

- **Data:** cached `btc_1h_bars.csv` (751 bars, 2026-10-29 → 2026-11-29).
- **Algos:** DummyMeanRev ($5,000) + DummyMomentum ($5,000), same asset
  (BTC), $2,000 notional per entry.
- **Result:** final equity **$9,119.28 (−8.81%)**, 36 fills, fees $35.79.
  Per-algo equity: DummyMeanRev $4,532.59, DummyMomentum $4,622.47.
- **Determinism:** two identical runs produced identical fill counts
  (36), identical equity ($9,119.28), identical fees — exact, not close.
- **Cash conservation:** cash + marked positions == equity, to < $0.000001.
- **Reconciliation:** vs a flat $10,000 prediction, max abs divergence
  $898.96 over 751 bars (the divergence is the dummies' trading P&L;
  the check proves the reporting works, not that the dummies are good).
- **Kill switch fired in the dummy run:** DummyMeanRev breached its 10%
  drawdown limit (10.14%) and was stood down and flattened. The 68
  rejected orders in the run are all "algo stood down" — the dummy kept
  signalling after stand-down and every one of its orders was correctly
  rejected. That is the kill switch working, not a defect.

## Bugs the harness caught (fixed, not hidden)

1. **Kill-switch flatten could not execute.** `flatten()` called
   `order()`, which rejects orders from a stood-down algo — so a
   stood-down algo's book could never close. Fixed with a `force`
   path: forced closes bypass only the stand-down rejection, and
   flatten only ever sells what the algo holds (never a new entry).
2. **Portfolio kill-switch test series too shallow.** The first crash
   series only reached a 14.89% portfolio drawdown, just under the 15%
   limit. The test series was steepened (−2%/bar, 150 bars); the
   engine was not touched.
3. **A `typing` import typo** (`from typing Callable` — invalid syntax),
   fixed before the first run.

## What the dummy run does NOT prove

- It does not prove any trading edge. Both dummies lost money, as
  expected for placeholder rules on a falling BTC window.
- It does not prove live-feed reliability (replay only; the Binance
  public poller has no retry/backoff or gap detection yet).
- It does not prove conductor behaviour — no conductor drives the
  engine yet.
