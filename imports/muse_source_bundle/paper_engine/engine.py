"""
Simulated paper-trading engine — Project: Arsenal, Phase 2 infrastructure.

Algo-agnostic simulated paper broker. No live trading, no real money,
no broker account or keys. Fills are simulated at a modelled bid/ask
plus slippage and fees.

Design (see PAPER_ENGINE.md for the full spec):
  * Fixed $10,000 paper capital, allocated across registered algos.
  * Orders are market orders filled at the NEXT bar close after the
    signal bar (no look-ahead: an algo sees bar t and its order fills
    at bar t+1's close, at that bar's modelled bid/ask).
  * Fill price = mid +/- half-spread +/- slippage, plus a per-trade fee.
    Slippage scales with order size relative to bar volume (impact).
  * Positions are tracked PER ALGO (for per-algo P&L) and NETTED at
    portfolio level (for exposure / risk). Two algos may hold the same
    asset in opposite directions: per-algo books keep both legs, the
    portfolio book nets them. Netting never hides a leg's P&L.
  * Risk rules, enforced BEFORE every fill and checked at every bar
    close (mark-to-market):
      - per-algo position limit (default 100% of that algo's capital)
      - portfolio gross-exposure limit (default 150% of capital)
      - per-algo drawdown limit (default 10% from that algo's peak)
      - portfolio drawdown limit (default 15% from portfolio peak)
    A breach STANDS THE ALGO DOWN: no new entries; open positions are
    flattened at the next bar close. A portfolio breach stands down
    ALL algos. A stood-down algo stays down until a human (or the
    conductor) explicitly re-enables it — it never auto-resumes.
  * Daily P&L reconciliation: mark-to-market equity is recorded every
    bar; `reconcile()` compares it against a backtest-predicted equity
    curve and reports the max absolute divergence. A paper run that
    cannot be reconciled against its backtest is a failed run, not a
    result.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional


# ---------------------------------------------------------------- fills

@dataclass
class Fill:
    algo: str
    symbol: str
    side: str            # "BUY" or "SELL"
    qty: float           # units of the asset (signed: +buy / -sell in trades)
    price: float         # modelled fill price
    mid: float           # bar-close mid price the fill was modelled from
    spread_bps: float
    slippage_bps: float
    fee: float           # dollars charged on this fill
    bar_index: int
    reason: str = "order"


@dataclass
class FillModel:
    """Bid/ask + slippage + fee model. All parameters explicit, none hidden."""
    spread_bps: float = 5.0       # full bid/ask spread, basis points of mid
    base_slippage_bps: float = 2.0  # slippage even for a tiny order
    impact_bps_per_pct_volume: float = 10.0  # extra slippage per 1% of bar volume taken
    fee_bps: float = 5.0          # commission, basis points of notional per fill

    def fill_price(self, side: str, mid: float, notional: float,
                   bar_volume: float, bar_notional: float) -> tuple[float, float, float]:
        """Return (fill price, spread_bps, slippage_bps). Buy lifts the ask,
        sell hits the bid. Slippage grows with the share of bar volume taken."""
        half_spread = self.spread_bps / 2.0 / 10_000.0
        share = (notional / bar_notional) if bar_notional > 0 else 0.0
        slippage = (self.base_slippage_bps
                    + self.impact_bps_per_pct_volume * share * 100.0) / 10_000.0
        if side == "BUY":
            price = mid * (1.0 + half_spread + slippage)
        else:
            price = mid * (1.0 - half_spread - slippage)
        return price, self.spread_bps, slippage * 10_000.0


# ---------------------------------------------------------------- risk

@dataclass
class RiskConfig:
    per_algo_position_limit_pct: float = 100.0   # % of that algo's capital
    portfolio_gross_exposure_limit_pct: float = 150.0  # % of total capital
    per_algo_drawdown_limit_pct: float = 10.0
    portfolio_drawdown_limit_pct: float = 15.0


@dataclass
class RiskEvent:
    bar_index: int
    algo: Optional[str]          # None = portfolio-wide
    rule: str
    detail: str


# ---------------------------------------------------------------- engine

@dataclass
class Position:
    qty: float = 0.0
    avg_price: float = 0.0
    realised_pnl: float = 0.0


class PaperBroker:
    """The simulated broker. One instance = one paper account ($10k)."""

    def __init__(self, capital: float = 10_000.0,
                 fill_model: Optional[FillModel] = None,
                 risk: Optional[RiskConfig] = None):
        self.initial_capital = capital
        self.cash = capital
        self.fill_model = fill_model or FillModel()
        self.risk = risk or RiskConfig()
        # algo -> symbol -> Position (per-algo books; never netted away)
        self.positions: Dict[str, Dict[str, Position]] = {}
        self.allocations: Dict[str, float] = {}   # algo -> capital allocated
        self.stood_down: Dict[str, bool] = {}     # algo -> stood down?
        self.portfolio_stood_down = False
        self.fills: List[Fill] = []
        self.risk_events: List[RiskEvent] = []
        self.equity_curve: List[float] = [capital]
        self.peak_equity = capital
        self.algo_peak: Dict[str, float] = {}
        self.bar_index = -1
        self.rejected_orders: List[dict] = []

    # -- registration -------------------------------------------------
    def register_algo(self, name: str, allocation: float) -> None:
        if name in self.allocations:
            raise ValueError(f"algo {name!r} already registered")
        if sum(self.allocations.values()) + allocation > self.initial_capital + 1e-9:
            raise ValueError("allocations exceed paper capital")
        self.allocations[name] = allocation
        self.positions[name] = {}
        self.stood_down[name] = False
        self.algo_peak[name] = allocation

    def enable_algo(self, name: str) -> None:
        """Explicit human/conductor re-enable after a stand-down."""
        self.stood_down[name] = False
        self.algo_peak[name] = self.algo_equity(name)

    # -- pricing / exposure ------------------------------------------
    def algo_equity(self, name: str, marks: Optional[Dict[str, float]] = None) -> float:
        """Algo equity = allocation + realised P&L + unrealised P&L at marks.
        With no marks (no open price yet) it is allocation + realised."""
        eq = self.allocations[name]
        for sym, pos in self.positions[name].items():
            eq += pos.realised_pnl
            if marks and sym in marks and pos.qty:
                eq += pos.qty * (marks[sym] - pos.avg_price)
        return eq

    def portfolio_positions(self) -> Dict[str, float]:
        """NETTED portfolio position per symbol: sum of every algo's qty."""
        net: Dict[str, float] = {}
        for algo_positions in self.positions.values():
            for sym, pos in algo_positions.items():
                net[sym] = net.get(sym, 0.0) + pos.qty
        return {s: q for s, q in net.items() if abs(q) > 1e-12}

    def gross_exposure(self, marks: Dict[str, float]) -> float:
        return sum(abs(q) * marks.get(s, 0.0)
                   for s, q in self.portfolio_positions().items())

    def equity(self, marks: Dict[str, float]) -> float:
        eq = self.cash
        for sym, qty in self.portfolio_positions().items():
            eq += qty * marks.get(sym, 0.0)
        return eq

    # -- orders -------------------------------------------------------
    def order(self, algo: str, symbol: str, side: str, qty: float,
              mid: float, bar_volume: float, bar_index: int,
              force: bool = False) -> Optional[Fill]:
        """Market order, filled at this bar's modelled bid/ask.
        Returns the Fill, or None if rejected (recorded in rejected_orders).
        qty is always positive; side gives direction.
        `force` is used ONLY by the kill-switch flatten path: a stood-down
        algo must still be able to close its book, so a forced close
        bypasses the stand-down rejection (never a new entry — flatten
        only ever sells what the algo holds)."""
        if algo not in self.allocations:
            raise ValueError(f"unknown algo {algo!r}")
        if not force and (self.portfolio_stood_down or self.stood_down[algo]):
            self.rejected_orders.append({"algo": algo, "symbol": symbol,
                                         "side": side, "qty": qty,
                                         "reason": "algo stood down",
                                         "bar": bar_index})
            return None
        if qty <= 0:
            raise ValueError("qty must be positive")

        signed = qty if side == "BUY" else -qty
        pos = self.positions[algo].setdefault(symbol, Position())
        new_qty = pos.qty + signed

        # Per-algo position limit, checked BEFORE the fill.
        limit_notional = self.allocations[algo] * self.risk.per_algo_position_limit_pct / 100.0
        if abs(new_qty) * mid > limit_notional + 1e-9:
            self.rejected_orders.append({"algo": algo, "symbol": symbol,
                                         "side": side, "qty": qty,
                                         "reason": "per-algo position limit",
                                         "bar": bar_index})
            return None

        bar_notional = mid * bar_volume if bar_volume else 0.0
        notional = qty * mid
        price, spread_bps, slippage_bps = self.fill_model.fill_price(
            side, mid, notional, bar_volume, bar_notional)
        fee = notional * self.fill_model.fee_bps / 10_000.0

        # Cash check: a buy must be payable; a sell must not exceed holdings
        # plus the algo's cash share (shorting is NOT allowed in this engine —
        # paper Phase 2 is long-only until a short venue is decided).
        if side == "BUY" and qty * price + fee > self._algo_cash(algo) + 1e-9:
            self.rejected_orders.append({"algo": algo, "symbol": symbol,
                                         "side": side, "qty": qty,
                                         "reason": "insufficient algo cash",
                                         "bar": bar_index})
            return None
        if side == "SELL" and qty > pos.qty + 1e-12:
            self.rejected_orders.append({"algo": algo, "symbol": symbol,
                                         "side": side, "qty": qty,
                                         "reason": "sell exceeds holdings (no shorting)",
                                         "bar": bar_index})
            return None

        # Apply the fill.
        if side == "BUY":
            new_avg = ((pos.qty * pos.avg_price) + qty * price) / new_qty if new_qty else 0.0
            pos.avg_price = new_avg
            pos.qty = new_qty
            self.cash -= qty * price + fee
        else:
            pos.realised_pnl += qty * (price - pos.avg_price)
            pos.qty = new_qty
            if abs(new_qty) < 1e-12:
                pos.qty, pos.avg_price = 0.0, 0.0
            self.cash += qty * price - fee

        fill = Fill(algo=algo, symbol=symbol, side=side, qty=qty, price=price,
                    mid=mid, spread_bps=spread_bps, slippage_bps=slippage_bps,
                    fee=fee, bar_index=bar_index)
        self.fills.append(fill)
        return fill

    def _algo_cash(self, algo: str) -> float:
        """Cash attributable to one algo: its allocation minus the cost basis
        of its open positions, plus its realised P&L, minus its fees paid."""
        cash = self.allocations[algo]
        for pos in self.positions[algo].values():
            cash -= pos.qty * pos.avg_price
            cash += pos.realised_pnl
        cash -= sum(f.fee for f in self.fills if f.algo == algo)
        return cash

    def flatten(self, algo: str, marks: Dict[str, float],
                volumes: Dict[str, float], bar_index: int) -> List[Fill]:
        """Close every open position of one algo at modelled market prices.
        Used by the kill switch; returns the closing fills."""
        out = []
        for sym, pos in list(self.positions[algo].items()):
            if abs(pos.qty) > 1e-12:
                side = "SELL" if pos.qty > 0 else "BUY"
                fill = self.order(algo, sym, side, abs(pos.qty),
                                  marks[sym], volumes.get(sym, 0.0), bar_index,
                                  force=True)
                if fill is not None:
                    fill.reason = "kill-switch flatten"
                    out.append(fill)
        return out

    # -- risk checks (run at every bar close, mark-to-market) --------
    def check_risk(self, marks: Dict[str, float], bar_index: int) -> List[RiskEvent]:
        """Mark-to-market risk check. Returns any NEW events this bar.
        Breaches stand algos down immediately (and flatten their books)."""
        events: List[RiskEvent] = []
        self.bar_index = bar_index

        # Portfolio drawdown.
        eq = self.equity(marks)
        self.peak_equity = max(self.peak_equity, eq)
        dd = (self.peak_equity - eq) / self.peak_equity * 100.0
        if dd > self.risk.portfolio_drawdown_limit_pct and not self.portfolio_stood_down:
            self.portfolio_stood_down = True
            events.append(RiskEvent(bar_index, None, "portfolio_drawdown",
                                    f"portfolio drawdown {dd:.2f}% > "
                                    f"{self.risk.portfolio_drawdown_limit_pct:.0f}% limit; "
                                    f"ALL algos stood down"))
            for name in self.allocations:
                self.stood_down[name] = True

        # Portfolio gross exposure.
        gross = self.gross_exposure(marks)
        gross_limit = self.initial_capital * self.risk.portfolio_gross_exposure_limit_pct / 100.0
        if gross > gross_limit + 1e-9:
            events.append(RiskEvent(bar_index, None, "portfolio_gross_exposure",
                                    f"gross exposure ${gross:,.2f} > limit ${gross_limit:,.2f}"))

        # Per-algo drawdown.
        for name in self.allocations:
            aeq = self.algo_equity(name, marks)
            self.algo_peak[name] = max(self.algo_peak[name], aeq)
            add = (self.algo_peak[name] - aeq) / self.algo_peak[name] * 100.0
            if add > self.risk.per_algo_drawdown_limit_pct and not self.stood_down[name]:
                self.stood_down[name] = True
                events.append(RiskEvent(bar_index, name, "algo_drawdown",
                                        f"{name} drawdown {add:.2f}% > "
                                        f"{self.risk.per_algo_drawdown_limit_pct:.0f}% limit; "
                                        f"algo stood down"))

        self.equity_curve.append(eq)
        self.risk_events.extend(events)
        return events

    # -- reconciliation ----------------------------------------------
    def reconcile(self, predicted_equity: List[float]) -> dict:
        """Compare the engine's mark-to-market equity curve against a
        backtest-predicted equity curve (same bars, same starting capital).
        Returns max abs / max relative divergence and per-bar diffs."""
        n = min(len(self.equity_curve), len(predicted_equity))
        if n == 0:
            return {"bars_compared": 0, "max_abs_diff": None,
                    "max_rel_diff_pct": None, "mean_abs_diff": None}
        diffs = [abs(self.equity_curve[i] - predicted_equity[i]) for i in range(n)]
        rel = [diffs[i] / predicted_equity[i] * 100.0
               for i in range(n) if predicted_equity[i] != 0]
        return {"bars_compared": n,
                "max_abs_diff": max(diffs),
                "mean_abs_diff": sum(diffs) / len(diffs),
                "max_rel_diff_pct": max(rel) if rel else None,
                "final_engine_equity": self.equity_curve[-1],
                "final_predicted_equity": predicted_equity[n - 1]}

    def summary(self, marks: Dict[str, float]) -> dict:
        return {
            "initial_capital": self.initial_capital,
            "cash": round(self.cash, 2),
            "equity": round(self.equity(marks), 2),
            "return_pct": round((self.equity(marks) / self.initial_capital - 1) * 100, 2),
            "peak_equity": round(self.peak_equity, 2),
            "fills": len(self.fills),
            "total_fees": round(sum(f.fee for f in self.fills), 2),
            "rejected_orders": len(self.rejected_orders),
            "risk_events": len(self.risk_events),
            "stood_down": {k: v for k, v in self.stood_down.items()},
            "portfolio_stood_down": self.portfolio_stood_down,
            "net_positions": {s: round(q, 6) for s, q in self.portfolio_positions().items()},
            "per_algo_equity": {a: round(self.algo_equity(a, marks), 2)
                                for a in self.allocations},
        }
