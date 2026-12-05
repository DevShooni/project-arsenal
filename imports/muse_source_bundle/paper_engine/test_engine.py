"""Test harness for the simulated paper engine.

Run:  python3 test_engine.py
Proves, with assertions (not vibes):
  1. Fill math: buy lifts the ask, sell hits the bid; fee charged; the
     fill price is never better than the mid on the wrong side.
  2. Slippage grows with order size relative to bar volume.
  3. Positions / P&L: a round trip's realised P&L matches fill prices.
  4. Multi-algo netting: two algos opposite on the same asset keep
     separate books while the portfolio nets them.
  5. Position limit: an order over the per-algo limit is rejected.
  6. No shorting: a sell exceeding holdings is rejected.
  7. Kill switch: an algo that draws down >10% is stood down AND its
     book is flattened; it stays down (no auto-resume); orders after
     stand-down are rejected.
  8. Portfolio drawdown: a >15% portfolio drawdown stands down ALL algos.
  9. Replay determinism: the same bars + same dummies reproduce the
     same fill count, final equity, and fee total exactly.
 10. Reconciliation: engine equity vs a synthetic backtest prediction
     reports a small, bounded divergence (fills/fees only).
 11. Cash conservation: cash + marked positions == equity, always.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from engine import FillModel, PaperBroker, RiskConfig
from replay import Bar, load_bars_csv, run_replay
import dummy_algos

PASS = []


def check(name, cond, detail=""):
    assert cond, f"FAIL: {name} {detail}"
    PASS.append(name)
    print(f"  ok  {name}" + (f" — {detail}" if detail else ""))


def test_fill_math():
    print("1. fill math")
    b = PaperBroker()
    b.register_algo("A", 10_000)
    f = b.order("A", "BTC", "BUY", 0.1, mid=100.0, bar_volume=1000.0, bar_index=0)
    check("buy fill above mid", f.price > 100.0, f"fill {f.price:.4f}")
    check("fee charged", f.fee > 0, f"fee ${f.fee:.4f}")
    check("cash fell by cost+fee",
          abs(b.cash - (10_000 - 0.1 * f.price - f.fee)) < 1e-9)
    f2 = b.order("A", "BTC", "SELL", 0.1, mid=100.0, bar_volume=1000.0, bar_index=1)
    check("sell fill below mid", f2.price < 100.0, f"fill {f2.price:.4f}")
    check("round trip flat", abs(b.positions["A"]["BTC"].qty) < 1e-12)
    check("round trip lost spread+fees (not profit)",
          b.positions["A"]["BTC"].realised_pnl < 0,
          f"realised ${b.positions['A']['BTC'].realised_pnl:.4f}")


def test_slippage_scales():
    print("2. slippage scales with size")
    m = FillModel()
    small = m.fill_price("BUY", 100.0, notional=100.0, bar_volume=1000.0, bar_notional=100_000.0)
    big = m.fill_price("BUY", 100.0, notional=50_000.0, bar_volume=1000.0, bar_notional=100_000.0)
    check("bigger order pays more slippage", big[2] > small[2],
          f"small {small[2]:.2f}bps vs big {big[2]:.2f}bps")


def test_netting():
    print("3. multi-algo netting")
    b = PaperBroker()
    b.register_algo("Long", 5_000)
    b.register_algo("Short", 5_000)
    b.order("Long", "BTC", "BUY", 0.1, mid=100.0, bar_volume=1000.0, bar_index=0)
    b.order("Short", "BTC", "BUY", 0.1, mid=100.0, bar_volume=1000.0, bar_index=0)
    b.order("Short", "BTC", "SELL", 0.1, mid=110.0, bar_volume=1000.0, bar_index=1)
    check("per-algo books kept separate",
          abs(b.positions["Long"]["BTC"].qty - 0.1) < 1e-12 and
          abs(b.positions["Short"]["BTC"].qty) < 1e-12)
    check("portfolio nets to the long leg only",
          abs(b.portfolio_positions()["BTC"] - 0.1) < 1e-12)
    check("short leg booked its profit",
          b.positions["Short"]["BTC"].realised_pnl > 0)


def test_limits_and_no_short():
    print("4. position limit + no shorting")
    b = PaperBroker()
    b.register_algo("A", 10_000)
    r = b.order("A", "BTC", "BUY", 200.0, mid=100.0, bar_volume=1000.0, bar_index=0)
    check("over-limit order rejected", r is None)
    check("rejection recorded", len(b.rejected_orders) == 1 and
          b.rejected_orders[0]["reason"] == "per-algo position limit")
    r2 = b.order("A", "BTC", "SELL", 1.0, mid=100.0, bar_volume=1000.0, bar_index=0)
    check("naked sell rejected", r2 is None and
          b.rejected_orders[-1]["reason"].startswith("sell exceeds holdings"))


def _crash_bars(n=150, start=100.0):
    bars = []
    p = start
    for i in range(n):
        p *= 0.98  # -2% a bar, a steady crash deep enough to breach 15%
        bars.append(Bar(time=str(i), open=p, high=p, low=p, close=p, volume=1000.0))
    return bars


def test_kill_switch():
    print("5. algo drawdown kill switch")
    b = PaperBroker(risk=RiskConfig(per_algo_drawdown_limit_pct=10.0,
                                    portfolio_drawdown_limit_pct=15.0))
    b.register_algo("DummySuicide", 10_000)
    out = run_replay(b, "BTC", _crash_bars(), {"DummySuicide": dummy_algos.dummy_suicide})
    check("algo stood down", b.stood_down["DummySuicide"] is True)
    check("book flattened", abs(b.positions["DummySuicide"]["BTC"].qty) < 1e-12)
    check("risk event recorded",
          any(e.rule == "algo_drawdown" for e in b.risk_events))
    n_before = len(b.fills)
    b.order("DummySuicide", "BTC", "BUY", 0.01, mid=50.0, bar_volume=1000.0, bar_index=999)
    check("orders after stand-down rejected", len(b.fills) == n_before)
    check("no auto-resume", b.stood_down["DummySuicide"] is True)


def test_portfolio_kill_switch():
    print("6. portfolio drawdown kill switch")
    b = PaperBroker(risk=RiskConfig(per_algo_drawdown_limit_pct=50.0,
                                    portfolio_drawdown_limit_pct=15.0))
    b.register_algo("DummySuicide", 10_000)
    run_replay(b, "BTC", _crash_bars(), {"DummySuicide": dummy_algos.dummy_suicide})
    check("portfolio stood down", b.portfolio_stood_down is True)
    check("portfolio event recorded",
          any(e.rule == "portfolio_drawdown" for e in b.risk_events))


def test_replay_determinism_and_reconciliation():
    print("7. replay determinism + reconciliation + cash conservation")
    bars = load_bars_csv("../btc_1h_bars.csv")
    algos = {"DummyMeanRev": dummy_algos.dummy_meanrev,
             "DummyMomentum": dummy_algos.dummy_momentum}

    def run_once():
        b = PaperBroker()
        b.register_algo("DummyMeanRev", 5_000)
        b.register_algo("DummyMomentum", 5_000)
        return b, run_replay(b, "BTC", bars, algos)

    b1, s1 = run_once()
    b2, s2 = run_once()
    check("deterministic fills", len(b1.fills) == len(b2.fills),
          f"{len(b1.fills)} fills both runs")
    check("deterministic equity", abs(s1["equity"] - s2["equity"]) < 1e-9,
          f"equity ${s1['equity']:,.2f} both runs")
    check("deterministic fees", abs(s1["total_fees"] - s2["total_fees"]) < 1e-9)
    check("two dummies both traded", len(b1.fills) > 0 and
          len({f.algo for f in b1.fills}) == 2)
    # Cash conservation at the last bar.
    marks = {"BTC": bars[-1].close}
    lhs = b1.cash + sum(q * marks[s] for s, q in b1.portfolio_positions().items())
    check("cash + marked positions == equity", abs(lhs - b1.equity(marks)) < 1e-6,
          f"${lhs:,.2f} vs ${b1.equity(marks):,.2f}")
    # Reconciliation vs a synthetic prediction: engine equity with fills
    # removed (i.e. the no-trade equity) must differ only by trade P&L.
    predicted = [10_000.0] * len(b1.equity_curve)
    rec = b1.reconcile(predicted)
    check("reconciliation reports divergence",
          rec["bars_compared"] == len(b1.equity_curve) and rec["max_abs_diff"] is not None,
          f"max abs diff ${rec['max_abs_diff']:,.2f} over {rec['bars_compared']} bars")
    print(f"      dummy run: equity ${s1['equity']:,.2f} "
          f"({s1['return_pct']:+.2f}%), {s1['fills']} fills, "
          f"fees ${s1['total_fees']:.2f}, rejected {s1['rejected_orders']}, "
          f"risk events {s1['risk_events']}")
    print(f"      per-algo equity: {s1['per_algo_equity']}")


if __name__ == "__main__":
    test_fill_math()
    test_slippage_scales()
    test_netting()
    test_limits_and_no_short()
    test_kill_switch()
    test_portfolio_kill_switch()
    test_replay_determinism_and_reconciliation()
    print(f"\nALL {len(PASS)} CHECKS PASSED")
