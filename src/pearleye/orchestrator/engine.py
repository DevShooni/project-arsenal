"""Main Pearleye Orchestrator ("The Conductor").

Runs the portfolio lifecycle:
  1. Evaluate sleeve governors (with re-entry recovery)
  2. Collect target weights from active sleeves (PAPER_SHADOW / LIVE_ACTIVE)
  3. Apply netting, concentration caps, and cash floor
  4. Plan and execute netted rebalance orders
  5. Accrue passive income + fees and persist full portfolio telemetry
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional

from pearleye.config import AppConfig
from pearleye.domain.enums import (
    ExecutionMode,
    IncomeCategory,
    LifecycleStage,
    Verdict,
)
from pearleye.domain.models import (
    FillRecord,
    GovernorTransition,
    IncomeEntry,
    MarketSnapshot,
    PortfolioSnapshot,
    SleeveDefinition,
    TargetAllocation,
)
from pearleye.execution.broker import SimulatedBroker
from pearleye.execution.planner import plan_rebalance_orders
from pearleye.risk.governor import GraduatedGovernor, SleeveRiskMetrics
from pearleye.risk.portfolio_limits import combine_and_constrain_targets
from pearleye.storage.repository import PearleyeRepository
from pearleye.strategies.builtins import StrategyRegistry


@dataclass
class TickReport:
    """Structured summary of one orchestrator evaluation cycle."""

    timestamp: str
    snapshot: PortfolioSnapshot
    fills: List[FillRecord]
    governor_transitions: List[GovernorTransition]
    warnings: List[str] = field(default_factory=list)


class PortfolioOrchestrator:
    """Coordinates multiple strategies, risk governors, execution, and income ledger."""

    ACTIVE_STAGES = {LifecycleStage.PAPER_SHADOW, LifecycleStage.LIVE_ACTIVE}

    def __init__(
        self,
        config: AppConfig,
        repo: PearleyeRepository,
        registry: StrategyRegistry,
        broker: Optional[SimulatedBroker] = None,
    ) -> None:
        self.config = config
        self.repo = repo
        self.registry = registry
        self.broker = broker or SimulatedBroker(config.portfolio)
        self.governor = GraduatedGovernor(config.governor)
        self._peak_equity = config.portfolio.initial_capital
        self._sync_registered_sleeves()

    def _sync_registered_sleeves(self) -> None:
        """Ensure code-registered sleeves exist in DB and restore governor state."""
        existing = {s.sleeve_id: s for s in self.repo.list_sleeves()}
        for strategy in self.registry.all():
            sdef = strategy.definition
            if sdef.sleeve_id not in existing:
                self.repo.upsert_sleeve(sdef)
                self.governor.set_state(sdef.sleeve_id, sdef.governor_state, sdef.governor_scale)
            else:
                persisted = existing[sdef.sleeve_id]
                self.governor.set_state(
                    persisted.sleeve_id, persisted.governor_state, persisted.governor_scale
                )

    def promote_sleeve(self, sleeve_id: str, target_stage: LifecycleStage) -> SleeveDefinition:
        """Promote or demote a sleeve while enforcing safety & research gate invariants."""
        sleeve = self.repo.get_sleeve(sleeve_id)
        if sleeve is None:
            raise KeyError(f"Unknown sleeve: {sleeve_id}")

        if target_stage == LifecycleStage.LIVE_ACTIVE:
            if not self.config.portfolio.allow_live_trading:
                raise PermissionError("Cannot promote to LIVE_ACTIVE while allow_live_trading=False.")
            if sleeve.verdict not in {Verdict.PASS, Verdict.PASS_FRAGILE} or sleeve.placebo_void:
                raise ValueError(f"Sleeve {sleeve_id} has not cleared research gate + clean placebo.")

        if target_stage == LifecycleStage.PAPER_SHADOW:
            if sleeve.placebo_void is True:
                raise ValueError(f"Sleeve {sleeve_id} is placebo-voided and cannot enter PAPER_SHADOW.")

        self.repo.update_sleeve_stage(sleeve_id, target_stage)
        updated = self.repo.get_sleeve(sleeve_id)
        assert updated is not None
        return updated

    def run_tick(
        self,
        market: MarketSnapshot,
        sleeve_risk_overrides: Optional[Dict[str, SleeveRiskMetrics]] = None,
        accrue_days: float = 1.0,
    ) -> TickReport:
        """Execute one full orchestrator decision, risk, execution, and attribution cycle."""
        if not market.prices:
            self.repo.record_alert("WARNING", "orchestrator", "Empty market prices snapshot; tick skipped.")
            raise ValueError("MarketSnapshot.prices cannot be empty")

        sleeves = self.repo.list_sleeves()
        active_sleeves = [
            s for s in sleeves
            if s.stage in self.ACTIVE_STAGES
            and (s.stage != LifecycleStage.LIVE_ACTIVE or self.config.portfolio.allow_live_trading)
            and self.registry.has(s.sleeve_id)
        ]

        # 1. Evaluate graduated governors for active sleeves
        transitions: List[GovernorTransition] = []
        overrides = sleeve_risk_overrides or {}
        for sleeve in active_sleeves:
            metrics = overrides.get(
                sleeve.sleeve_id,
                SleeveRiskMetrics(sleeve_id=sleeve.sleeve_id, drawdown_pct=0.0, trailing_12m_lag_pp=0.0),
            )
            transition = self.governor.evaluate(metrics, timestamp=market.timestamp)
            sleeve.governor_state = self.governor.get_state(sleeve.sleeve_id)
            sleeve.governor_scale = self.governor.get_scale(sleeve.sleeve_id)
            if transition is not None:
                transitions.append(transition)
                self.repo.update_sleeve_governor(
                    sleeve.sleeve_id, transition.to_state, transition.scale
                )
                self.repo.record_governor_event(transition)

        # 2. Mark current portfolio and collect sleeve targets
        mtm_before = self.broker.mark_to_market(market.prices)
        current_equity = mtm_before["total_equity"]
        raw_targets: List[TargetAllocation] = []
        for sleeve in active_sleeves:
            strategy = self.registry.get(sleeve.sleeve_id)
            allocated = current_equity * sleeve.target_capital_weight * sleeve.governor_scale
            raw_targets.extend(strategy.generate_targets(market, allocated))

        # 3. Net across sleeves and apply exposure / concentration caps
        constrained = combine_and_constrain_targets(
            active_sleeves, raw_targets, self.config.portfolio
        )

        # 4. Plan and execute netted rebalance orders
        orders = plan_rebalance_orders(
            constrained,
            self.broker.get_positions(),
            current_equity,
            market,
            self.config.portfolio,
        )
        prev_realized_trading = self.broker.realized_trading_pnl
        fills = self.broker.execute_orders(orders, market)
        for fill in fills:
            self.repo.record_fill(fill)
            drag = -(fill.fee + fill.slippage_cost)
            if abs(drag) > 1e-6:
                self.repo.record_income(
                    IncomeEntry(
                        timestamp=market.timestamp,
                        sleeve_id="PORTFOLIO",
                        category=IncomeCategory.FEE_OR_SLIPPAGE,
                        amount=round(drag, 4),
                        description=f"{fill.side} {fill.quantity:.2f} {fill.symbol} @ {fill.fill_price:.2f}",
                    )
                )

        trading_delta = self.broker.realized_trading_pnl - prev_realized_trading
        if abs(trading_delta) > 1e-6:
            self.repo.record_income(
                IncomeEntry(
                    timestamp=market.timestamp,
                    sleeve_id="PORTFOLIO",
                    category=IncomeCategory.REALIZED_TRADING,
                    amount=round(trading_delta, 4),
                    description="Realized P&L from position reduction/close",
                )
            )

        # 5. Accrue cash sweep interest on remaining idle cash
        cash_yield = self.broker.accrue_cash_yield(market.cash_yield_annual_pct, days=accrue_days)
        if cash_yield > 0:
            self.repo.record_income(
                IncomeEntry(
                    timestamp=market.timestamp,
                    sleeve_id="CASH_SWEEP",
                    category=IncomeCategory.CASH_YIELD,
                    amount=round(cash_yield, 4),
                    description=f"Idle cash yield ({market.cash_yield_annual_pct:.2f}% ann., {accrue_days}d)",
                )
            )

        # 6. Mark to market after execution and persist snapshot
        mtm_after = self.broker.mark_to_market(market.prices)
        total_equity = mtm_after["total_equity"]
        self._peak_equity = max(self._peak_equity, total_equity)
        dd_pct = (
            ((self._peak_equity - total_equity) / self._peak_equity) * 100.0
            if self._peak_equity > 0
            else 0.0
        )

        income_stats = self.repo.income_breakdown()
        positions = self.broker.get_positions()
        invested = mtm_after["invested_notional"]
        gross_pct = (invested / total_equity * 100.0) if total_equity > 0 else 0.0
        net_val = sum(qty * market.prices.get(sym, 0.0) for sym, qty in positions.items())
        net_pct = (net_val / total_equity * 100.0) if total_equity > 0 else 0.0

        # Estimate monthly passive income run-rate from cash yield + active core/carry targets
        cash_ann = self.broker.get_cash() * (market.cash_yield_annual_pct / 100.0)
        tbill_notional = positions.get("SGOV", 0.0) * market.prices.get("SGOV", 0.0)
        tbill_ann = tbill_notional * (market.cash_yield_annual_pct / 100.0)
        monthly_run_rate = round((cash_ann + tbill_ann) / 12.0, 2)

        sleeve_equities = {
            s.sleeve_id: round(total_equity * s.target_capital_weight * s.governor_scale, 2)
            for s in active_sleeves
        }

        snap = PortfolioSnapshot(
            timestamp=market.timestamp,
            total_equity=total_equity,
            cash_balance=round(self.broker.get_cash(), 2),
            invested_notional=invested,
            gross_exposure_pct=round(gross_pct, 2),
            net_exposure_pct=round(net_pct, 2),
            realized_income_total=income_stats["total"],
            unrealized_pnl=mtm_after["unrealized_pnl"],
            drawdown_pct=round(dd_pct, 2),
            monthly_income_run_rate=monthly_run_rate,
            mode=ExecutionMode(self.broker.mode),
            positions={k: round(v, 4) for k, v in positions.items()},
            sleeve_equities=sleeve_equities,
        )
        self.repo.record_snapshot(snap)

        return TickReport(
            timestamp=market.timestamp,
            snapshot=snap,
            fills=fills,
            governor_transitions=transitions,
            warnings=constrained.warnings,
        )
