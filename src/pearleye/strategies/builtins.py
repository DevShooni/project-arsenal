"""Foundational passive-income reference sleeves across RiskTier 1 and 2."""

from typing import Dict, List

from pearleye.domain.enums import LifecycleStage, RiskTier, Verdict
from pearleye.domain.models import MarketSnapshot, SleeveDefinition, TargetAllocation
from pearleye.strategies.base import BaseStrategy


class TreasurySweepSleeve(BaseStrategy):
    """Tier 1: Short-duration T-bill ETF core yield anchor (eliminates 0% dead cash)."""

    def __init__(self, target_weight: float = 0.25) -> None:
        self.definition = SleeveDefinition(
            sleeve_id="SLV-TBILL",
            name="T-Bill Cash Sweep Core",
            tier=RiskTier.CORE_YIELD,
            stage=LifecycleStage.PAPER_SHADOW,
            target_capital_weight=target_weight,
            max_drawdown_pct=2.0,
            description="Allocates defensive reserve into SGOV for risk-free passive yield.",
            grade="A",
            verdict=Verdict.PASS,
            t_stat=6.4,
            sharpe=3.1,
            return_pct=4.5,
            trade_count=24,
            placebo_void=False,
            gate_score="9/9",
            source_ref="pearleye/core_yield",
        )

    def generate_targets(
        self, snapshot: MarketSnapshot, allocated_capital: float
    ) -> List[TargetAllocation]:
        if "SGOV" not in snapshot.prices:
            return []
        return [
            TargetAllocation(
                sleeve_id=self.definition.sleeve_id,
                symbol="SGOV",
                target_weight=0.95,
                rationale=f"Park defensive core in T-bill ETF (~{snapshot.cash_yield_annual_pct:.2f}% ann.)",
                asset_class="fixed_income",
            )
        ]


class EarningsYieldSleeve(BaseStrategy):
    """Tier 1/2: Long-only Earnings Yield sleeve (Phase 2A Re-run top leg: +267.15%, t=2.43)."""

    def __init__(self, target_weight: float = 0.40) -> None:
        self.definition = SleeveDefinition(
            sleeve_id="SLV-EY-LONG",
            name="Earnings Yield Quality Core",
            tier=RiskTier.CORE_YIELD,
            stage=LifecycleStage.PAPER_SHADOW,
            target_capital_weight=target_weight,
            max_drawdown_pct=27.87,
            description="Equal-weight top earnings-yield liquid equities; beat RSP (+267.15% vs +159.29%) and passed P6 in Phase 2A Re-run.",
            grade="B",
            verdict=Verdict.PASS_FRAGILE,
            t_stat=2.43,
            sharpe=1.24,
            return_pct=267.15,
            trade_count=120,
            placebo_void=False,
            gate_score="Phase2A Re-run EY (P6 PASS)",
            source_ref="imports/arsenal/phase2a/rerun/report.md",
        )

    def generate_targets(
        self, snapshot: MarketSnapshot, allocated_capital: float
    ) -> List[TargetAllocation]:
        # Select highest-ranked symbols passed in snapshot.metadata['ey_top_symbols'] or liquid core ETF/names
        candidates: List[str] = snapshot.metadata.get("ey_top_symbols") or ["RSP", "BRK-B", "JPM", "UNH"]
        available = [sym for sym in candidates if sym in snapshot.prices]
        if not available:
            return []
        weight = round(1.0 / len(available), 6)
        return [
            TargetAllocation(
                sleeve_id=self.definition.sleeve_id,
                symbol=sym,
                target_weight=weight,
                rationale="Top earnings-yield cohort allocation",
                asset_class="equity",
            )
            for sym in available
        ]


class ROELongSleeve(BaseStrategy):
    """Tier 1/2: Long-only Return-on-Equity sleeve (recovered to +130.95%, t=2.41 in Re-run; awaiting GraduatedGovernor retest)."""

    def __init__(self, target_weight: float = 0.25) -> None:
        self.definition = SleeveDefinition(
            sleeve_id="SLV-ROE-LONG",
            name="ROE Quality Factor Core",
            tier=RiskTier.CORE_YIELD,
            stage=LifecycleStage.GAUNTLET_QUEUE,
            target_capital_weight=target_weight,
            max_drawdown_pct=18.09,
            description="Top-decile ROE equities. Passed P6 contributor bar (+130.95%, t=2.41) once K4 could release; queued for GraduatedGovernor validation.",
            grade="B",
            verdict=Verdict.FAIL_INCONCLUSIVE,
            t_stat=2.41,
            sharpe=1.12,
            return_pct=130.95,
            trade_count=120,
            placebo_void=False,
            gate_score="Phase2A Re-run ROE (P6 PASS; spread t=1.85)",
            source_ref="imports/arsenal/phase2a/rerun/report.md",
        )

    def generate_targets(
        self, snapshot: MarketSnapshot, allocated_capital: float
    ) -> List[TargetAllocation]:
        candidates: List[str] = snapshot.metadata.get("roe_top_symbols") or ["MSFT", "AAPL", "V", "MA"]
        available = [sym for sym in candidates if sym in snapshot.prices]
        if not available:
            return []
        weight = round(1.0 / len(available), 6)
        return [
            TargetAllocation(
                sleeve_id=self.definition.sleeve_id,
                symbol=sym,
                target_weight=weight,
                rationale="Top ROE quality cohort allocation",
                asset_class="equity",
            )
            for sym in available
        ]


class VolPutSpreadIncomeSleeve(BaseStrategy):
    """Tier 2: Defined-risk Volatility Risk Premium overlay (retired after failing both Phase 2A Replay and Re-run P6)."""

    def __init__(self, target_weight: float = 0.25) -> None:
        self.definition = SleeveDefinition(
            sleeve_id="SLV-VRP-SPREAD",
            name="Defined-Risk Put Spread VRP",
            tier=RiskTier.CARRY_INCOME,
            stage=LifecycleStage.RETIRED,
            target_capital_weight=target_weight,
            max_drawdown_pct=32.28,
            description="Failed cash/breakeven null (t=1.06, 95% CI spans zero) and failed P6 contributor bar in both Replay and Re-run.",
            grade="Fail",
            verdict=Verdict.FAIL_NULL,
            t_stat=1.06,
            sharpe=0.58,
            return_pct=39.87,
            trade_count=258,
            placebo_void=False,
            gate_score="Phase2A Re-run VOL (P6 FAIL)",
            source_ref="imports/arsenal/phase2a/rerun/report.md",
        )

    def generate_targets(
        self, snapshot: MarketSnapshot, allocated_capital: float
    ) -> List[TargetAllocation]:
        if "SPY" not in snapshot.prices:
            return []
        vix = snapshot.vix_level if snapshot.vix_level is not None else 16.0
        # Scale up moderately in elevated vol, taper in ultra-low vol or extreme panic
        if vix < 12.0:
            scale = 0.40
        elif vix > 35.0:
            scale = 0.35
        else:
            scale = 0.85
        return [
            TargetAllocation(
                sleeve_id=self.definition.sleeve_id,
                symbol="SPY",
                target_weight=scale * 0.25,  # Delta-equivalent proxy weight when active
                rationale=f"VRP sleeve regime scale={scale:.2f} at VIX={vix:.1f}",
                asset_class="options_overlay",
            )
        ]


class StrategyRegistry:
    """In-memory lookup of executable strategy implementations by sleeve_id."""

    def __init__(self) -> None:
        self._strategies: Dict[str, BaseStrategy] = {}

    def register(self, strategy: BaseStrategy) -> None:
        self._strategies[strategy.definition.sleeve_id] = strategy

    def get(self, sleeve_id: str) -> BaseStrategy:
        return self._strategies[sleeve_id]

    def all(self) -> List[BaseStrategy]:
        return list(self._strategies.values())

    def has(self, sleeve_id: str) -> bool:
        return sleeve_id in self._strategies
