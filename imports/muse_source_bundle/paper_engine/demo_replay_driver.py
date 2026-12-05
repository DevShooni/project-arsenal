"""Demo: Phase 2A replay driver smoke runs (NOT the pre-registered run).

Runs two short smokes and prints the equity curves:
  1. VOL-only, Jan-Jun 2015 — the vol leg end-to-end (entries,
     settlements, sleeve equity curve).
  2. Three-leg, Jan-Mar 2015 — proves the QV plug-in (EY/ROE rebalances
     + VOL) and the benchmark alignment.

The full 2015-2024 book replay is the pre-registered Phase 2A run and
is deliberately NOT run here.

Usage: .venv/bin/python demo_replay_driver.py
"""

from __future__ import annotations

import sys

sys.path.insert(0, __file__.rsplit("/", 1)[0])

from book_metrics import report_metrics
from hist_options import HistoricalOptions
from qv_panel import QVPanel
from replay_driver import BookConfig, BookDriver


def main():
    hist = HistoricalOptions()

    print("== 1. VOL-only smoke, Jan-Jun 2015 ==")
    cfg = BookConfig(legs=("VOL",), start="2015-01-01", end="2015-06-30")
    drv = BookDriver(cfg, hist, None)
    res = drv.run()
    entries = [e for e in res.trade_log if e["kind"] == "entry"]
    settles = [e for e in res.trade_log if e["kind"] == "settlement"]
    print(f"months: {res.months}")
    print(f"book equity: {[round(x, 2) for x in res.book_equities]}")
    print(f"VOL equity:  {[round(x, 2) for x in res.leg_equities['VOL']]}")
    print(f"entries: {len(entries)}  settlements: {len(settles)}  "
          f"skips: {len(res.skips)}")
    print(f"total realised vol P&L: "
          f"${sum(e['realised_pnl'] for e in settles):,.2f}")
    print(f"K1 latched: {res.k1_latched}  K4 stood down: {res.k4_stood_down}")
    print(f"reconcile max abs diff: "
          f"{drv.reconcile_book(None, res)['max_abs_diff']:.6f}")

    print()
    print("== 2. Three-leg smoke, Jan-Mar 2015 ==")
    qv = QVPanel()
    cfg3 = BookConfig(start="2015-01-01", end="2015-03-31")
    res3 = BookDriver(cfg3, hist, qv).run()
    print(f"months: {res3.months}")
    print(f"book equity: {[round(x, 2) for x in res3.book_equities]}")
    for leg, curve in res3.leg_equities.items():
        print(f"{leg:>9} equity: {[round(x, 2) for x in curve]}")
    print(f"QV fills: {len(res3.fills)}  vol entries: "
          f"{sum(1 for e in res3.trade_log if e['kind'] == 'entry')}")
    print(f"benchmark monthly: {[round(r, 4) for r in res3.benchmark_monthly]}")
    m = report_metrics(res3.book_equities, res3.leg_equities,
                       res3.benchmark_monthly)
    print(f"book total return: {m['book_return_pct']:.2f}%  "
          f"monthly t: {m['monthly_t']:.2f}  "
          f"max DD: {m['max_drawdown_pct']:.2f}%  "
          f"benchmark return: {m['benchmark_return_pct']:.2f}%")
    print()
    print("== 3. Time-based K4 release smoke, Jan-Jun 2015 (short clocks) ==")
    cfg_t = BookConfig(start="2015-01-01", end="2015-06-30",
                       k4_window_months=2, k4_trail_pp=-100.0,
                       release_rule="time", k4_release_months=1)
    res_t = BookDriver(cfg_t, hist, qv).run()
    for e in res_t.events:
        if e["kind"] in ("K4", "K4_release"):
            print(f"  {e}")
    print(f"QV fills: {len(res_t.fills)} — under the default permanent rule "
          f"the legs stay down after the first trip and never re-enter.")
    print()
    print("These are SMOKE runs (3-6 months). The scored full replay is "
          "the pre-registered Phase 2A run — see replay_driver_README.md.")


if __name__ == "__main__":
    main()
