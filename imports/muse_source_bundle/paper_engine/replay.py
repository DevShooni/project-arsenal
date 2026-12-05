"""
Replay mode + live-price feed interface for the paper engine.

Replay: deterministic re-play of cached bars (same CSVs the backtests
used). Every bar is fed in order; algos see bar t and their orders
fill at bar t+1's close. Re-running the same bars + same algos +
same seed reproduces the same fills exactly — replay is how a paper
run is audited and how a backtest prediction is reconciled.

Live feed: `BinancePublicFeed` polls Binance.US public klines — no
account, no keys, public data only. It is the feed Phase 2 will use
when a paper run goes live (forward, in real time). Replay remains
the deterministic mode for validation.
"""

from __future__ import annotations

import csv
import json
import urllib.request
from dataclasses import dataclass
from typing import Callable, Dict, List, Optional

from engine import PaperBroker


@dataclass
class Bar:
    time: str
    open: float
    high: float
    low: float
    close: float
    volume: float


def load_bars_csv(path: str) -> List[Bar]:
    """Load a cached bars CSV. Accepts both column layouts used in the
    arsenal: (open_time,open,high,low,close,volume,time) and
    (time,open,high,low,close,volume)."""
    bars: List[Bar] = []
    with open(path, newline="") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            t = row.get("time") or row.get("open_time") or ""
            bars.append(Bar(time=str(t), open=float(row["open"]),
                            high=float(row["high"]), low=float(row["low"]),
                            close=float(row["close"]),
                            volume=float(row["volume"])))
    return bars


class BinancePublicFeed:
    """Public klines from Binance.US — no keys, no account. One symbol,
    one interval; `fetch` returns the latest closed bars."""

    BASE = "https://api.binance.us/api/v3/klines"

    def __init__(self, symbol: str, interval: str = "1h", limit: int = 500):
        self.symbol = symbol
        self.interval = interval
        self.limit = limit

    def fetch(self) -> List[Bar]:
        url = (f"{self.BASE}?symbol={self.symbol}&interval={self.interval}"
               f"&limit={self.limit}")
        with urllib.request.urlopen(url, timeout=30) as resp:
            raw = json.load(resp)
        out = []
        for k in raw:
            out.append(Bar(time=str(k[0]), open=float(k[1]), high=float(k[2]),
                           low=float(k[3]), close=float(k[4]),
                           volume=float(k[5])))
        return out


# Algo protocol: a callable taking (broker, symbol, bars, index) and
# returning a list of orders as dicts:
#   {"algo": name, "symbol": sym, "side": "BUY"/"SELL", "qty": float}
# qty is in asset units. Orders are executed at the NEXT bar's close.
AlgoFn = Callable[[PaperBroker, str, List[Bar], int], List[dict]]


def run_replay(broker: PaperBroker, symbol: str, bars: List[Bar],
               algos: Dict[str, AlgoFn]) -> dict:
    """Replay cached bars through the broker. Deterministic: same inputs
    reproduce the same fills. Returns the broker summary at the last bar."""
    marks = {symbol: bars[0].close}
    volumes = {symbol: bars[0].volume}
    for i in range(len(bars) - 1):
        bar = bars[i]
        nxt = bars[i + 1]
        marks = {symbol: bar.close}
        volumes = {symbol: bar.volume}
        # Risk check on bar i's close (mark-to-market), before new orders.
        events = broker.check_risk(marks, i)
        # Kill-switch flattening happens on breach, at THIS bar's close.
        for ev in events:
            if ev.algo is None:
                for name in broker.allocations:
                    broker.flatten(name, marks, volumes, i)
            elif ev.rule == "algo_drawdown":
                broker.flatten(ev.algo, marks, volumes, i)
        # Algos see bar i; their orders fill at bar i+1's close.
        for name, fn in algos.items():
            for order in fn(broker, symbol, bars, i):
                broker.order(order["algo"], order["symbol"], order["side"],
                             order["qty"], nxt.close, nxt.volume, i + 1)
    # Final mark-to-market.
    broker.check_risk({symbol: bars[-1].close}, len(bars) - 1)
    return broker.summary({symbol: bars[-1].close})
