"""Broker adapter interface and realistic SimulatedBroker with live-mode safety lock."""

import uuid
from abc import ABC, abstractmethod
from typing import Dict, List

from pearleye.config import PortfolioPolicy
from pearleye.domain.enums import ExecutionMode
from pearleye.domain.models import FillRecord, MarketSnapshot, OrderIntent, utc_now_iso


class BrokerAdapter(ABC):
    """Unified broker execution and account state interface."""

    mode: ExecutionMode

    @abstractmethod
    def get_cash(self) -> float:
        """Current cash balance."""

    @abstractmethod
    def get_positions(self) -> Dict[str, float]:
        """Map of symbol -> current share/unit quantity."""

    @abstractmethod
    def execute_orders(
        self, orders: List[OrderIntent], snapshot: MarketSnapshot
    ) -> List[FillRecord]:
        """Submit netted orders and return resulting fills."""


class SimulatedBroker(BrokerAdapter):
    """Deterministic local broker with configurable fees, slippage, and cash-yield accrual."""

    def __init__(self, policy: PortfolioPolicy) -> None:
        if policy.execution_mode == ExecutionMode.LIVE and not policy.allow_live_trading:
            raise PermissionError("Live execution mode is locked unless allow_live_trading=True.")
        self.policy = policy
        self.mode = policy.execution_mode
        self.cash: float = policy.initial_capital
        self.positions: Dict[str, float] = {}
        self.avg_cost: Dict[str, float] = {}
        self.realized_trading_pnl: float = 0.0

    def get_cash(self) -> float:
        return self.cash

    def get_positions(self) -> Dict[str, float]:
        return {k: v for k, v in self.positions.items() if abs(v) > 1e-9}

    def mark_to_market(self, prices: Dict[str, float]) -> Dict[str, float]:
        """Compute invested notional, unrealized PnL, and total equity."""
        invested = 0.0
        unrealized = 0.0
        for sym, qty in self.positions.items():
            if abs(qty) <= 1e-9:
                continue
            px = prices.get(sym, self.avg_cost.get(sym, 0.0))
            invested += abs(qty * px)
            cost_basis = self.avg_cost.get(sym, px)
            unrealized += qty * (px - cost_basis)
        total_equity = self.cash + sum(
            qty * prices.get(sym, self.avg_cost.get(sym, 0.0))
            for sym, qty in self.positions.items()
        )
        return {
            "total_equity": round(total_equity, 2),
            "invested_notional": round(invested, 2),
            "unrealized_pnl": round(unrealized, 2),
        }

    def accrue_cash_yield(self, annual_yield_pct: float, days: float = 1.0) -> float:
        """Credit risk-free cash sweep yield on positive idle cash."""
        if self.cash <= 0 or annual_yield_pct <= 0:
            return 0.0
        interest = self.cash * (annual_yield_pct / 100.0) * (days / 365.0)
        self.cash += interest
        return round(interest, 4)

    def execute_orders(
        self, orders: List[OrderIntent], snapshot: MarketSnapshot
    ) -> List[FillRecord]:
        if self.mode == ExecutionMode.LIVE and not self.policy.allow_live_trading:
            raise PermissionError("Refusing LIVE order execution while allow_live_trading is False.")

        fills: List[FillRecord] = []
        slip_rate = self.policy.simulated_slippage_bps / 10_000.0
        fee_rate = self.policy.simulated_fee_bps / 10_000.0

        for order in orders:
            mid = snapshot.prices.get(order.symbol, order.estimated_price)
            if mid <= 0 or order.quantity <= 0:
                continue

            is_buy = order.side.upper() == "BUY"
            fill_px = mid * (1.0 + slip_rate) if is_buy else mid * (1.0 - slip_rate)
            notional = order.quantity * fill_px
            slippage_cost = order.quantity * abs(fill_px - mid)
            fee = notional * fee_rate

            if is_buy:
                total_cost = notional + fee
                if total_cost > self.cash:
                    # Cap order size to available cash when buying
                    affordable_qty = max(0.0, (self.cash / (fill_px * (1.0 + fee_rate))))
                    if affordable_qty * fill_px < self.policy.rebalance_min_notional:
                        continue
                    order_qty = affordable_qty
                    notional = order_qty * fill_px
                    slippage_cost = order_qty * abs(fill_px - mid)
                    fee = notional * fee_rate
                    total_cost = notional + fee
                else:
                    order_qty = order.quantity

                prev_qty = self.positions.get(order.symbol, 0.0)
                prev_cost = self.avg_cost.get(order.symbol, fill_px)
                new_qty = prev_qty + order_qty
                if abs(new_qty) > 1e-9:
                    self.avg_cost[order.symbol] = (
                        (prev_qty * prev_cost) + (order_qty * fill_px)
                    ) / new_qty
                self.positions[order.symbol] = new_qty
                self.cash -= total_cost
            else:
                order_qty = order.quantity
                prev_qty = self.positions.get(order.symbol, 0.0)
                prev_cost = self.avg_cost.get(order.symbol, fill_px)
                closed_qty = min(abs(prev_qty), order_qty) if prev_qty > 0 else 0.0
                if closed_qty > 0:
                    self.realized_trading_pnl += closed_qty * (fill_px - prev_cost)
                new_qty = prev_qty - order_qty
                if abs(new_qty) <= 1e-9:
                    self.positions.pop(order.symbol, None)
                    self.avg_cost.pop(order.symbol, None)
                else:
                    self.positions[order.symbol] = new_qty
                    if prev_qty <= 0:
                        self.avg_cost[order.symbol] = fill_px
                self.cash += notional - fee

            fills.append(
                FillRecord(
                    order_id=f"ORD-{uuid.uuid4().hex[:10].upper()}",
                    timestamp=snapshot.timestamp or utc_now_iso(),
                    symbol=order.symbol,
                    side=order.side.upper(),
                    quantity=round(order_qty, 6),
                    fill_price=round(fill_px, 4),
                    notional=round(notional, 2),
                    fee=round(fee, 4),
                    slippage_cost=round(slippage_cost, 4),
                    mode=self.mode,
                )
            )
        return fills
