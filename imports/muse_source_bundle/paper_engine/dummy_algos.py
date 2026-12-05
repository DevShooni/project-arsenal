"""
TEST DUMMIES ONLY — not admitted algos, not trading results.

Two deliberately simple placeholder algos used to prove the engine
works end-to-end (fills, positions, P&L, netting, risk, kill switches).
Their returns mean nothing: they exist to exercise the plumbing.

  DummyMeanRev  — z-score mean reversion on the replayed bars
                  (long when z < -1.5, flat when z > 0), fixed $2,000
                  notional per entry, one position at a time.
  DummyMomentum — EMA12 > EMA48 long-only momentum, fixed $2,000
                  notional per entry, one position at a time.
  DummySuicide  — buys and holds through anything; used ONLY to prove
                  the drawdown kill switch fires (it is run against a
                  deliberately crashing price series in the test harness).
"""

from __future__ import annotations

import math
from typing import List

from replay import Bar

NOTIONAL = 2_000.0


def _sma(values, n):
    return sum(values[-n:]) / n if len(values) >= n else None


def _std(values, n):
    if len(values) < n:
        return None
    m = _sma(values, n)
    return math.sqrt(sum((v - m) ** 2 for v in values[-n:]) / n)


def dummy_meanrev(broker, symbol, bars: List[Bar], i: int):
    closes = [b.close for b in bars[: i + 1]]
    if len(closes) < 21:
        return []
    z = (closes[-1] - _sma(closes, 20)) / (_std(closes, 20) or 1e-9)
    pos = broker.positions["DummyMeanRev"].get(symbol)
    qty = pos.qty if pos else 0.0
    if z < -1.5 and qty == 0:
        return [{"algo": "DummyMeanRev", "symbol": symbol, "side": "BUY",
                 "qty": NOTIONAL / bars[i].close}]
    if z > 0 and qty > 0:
        return [{"algo": "DummyMeanRev", "symbol": symbol, "side": "SELL",
                 "qty": qty}]
    return []


def dummy_momentum(broker, symbol, bars: List[Bar], i: int):
    closes = [b.close for b in bars[: i + 1]]
    if len(closes) < 49:
        return []
    fast = _sma(closes, 12)
    slow = _sma(closes, 48)
    pos = broker.positions["DummyMomentum"].get(symbol)
    qty = pos.qty if pos else 0.0
    if fast > slow and qty == 0:
        return [{"algo": "DummyMomentum", "symbol": symbol, "side": "BUY",
                 "qty": NOTIONAL / bars[i].close}]
    if fast <= slow and qty > 0:
        return [{"algo": "DummyMomentum", "symbol": symbol, "side": "SELL",
                 "qty": qty}]
    return []


def dummy_suicide(broker, symbol, bars: List[Bar], i: int):
    """Buys once at bar 25 and never sells. Run against a crashing
    series so the drawdown kill switch must fire and flatten it."""
    pos = broker.positions["DummySuicide"].get(symbol)
    qty = pos.qty if pos else 0.0
    if i == 25 and qty == 0:
        return [{"algo": "DummySuicide", "symbol": symbol, "side": "BUY",
                 "qty": NOTIONAL / bars[i].close}]
    return []
