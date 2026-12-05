"""Synthetic, non-research sleeves for the isolated Pearleye DEMO profile."""

from typing import List

from pearleye.domain.enums import LifecycleStage, RiskTier, Verdict
from pearleye.domain.models import MarketSnapshot, SleeveDefinition, TargetAllocation
from pearleye.strategies.base import BaseStrategy


class DemoBasketSleeve(BaseStrategy):
    """Static sample targets used only to exercise the existing sim pipeline."""

    def __init__(
        self,
        sleeve_id: str,
        name: str,
        tier: RiskTier,
        capital_weight: float,
        symbols: List[str],
        rationale: str,
        asset_class: str = "demo_equity",
        sleeve_target_weight: float = 1.0,
    ) -> None:
        self.symbols = symbols
        self.rationale = rationale
        self.asset_class = asset_class
        self.sleeve_target_weight = sleeve_target_weight
        self.definition = SleeveDefinition(
            sleeve_id=sleeve_id,
            name=f"DEMO ONLY — {name}",
            tier=tier,
            stage=LifecycleStage.PAPER_SHADOW,
            target_capital_weight=capital_weight,
            max_drawdown_pct=15.0,
            description=f"DEMO ONLY — NOT A STRATEGY. {rationale}",
            grade="DEMO",
            verdict=Verdict.PENDING,
            trade_count=0,
            placebo_void=False,
            gate_score="DEMO — NO RESEARCH EVALUATION",
            source_ref="demo://synthetic-snapshot-fixture",
        )

    def generate_targets(
        self, snapshot: MarketSnapshot, allocated_capital: float
    ) -> List[TargetAllocation]:
        available = [symbol for symbol in self.symbols if symbol in snapshot.prices]
        if not available:
            return []
        weight = self.sleeve_target_weight / len(available)
        return [
            TargetAllocation(
                sleeve_id=self.definition.sleeve_id,
                symbol=symbol,
                target_weight=weight,
                rationale=self.rationale,
                asset_class=self.asset_class,
            )
            for symbol in available
        ]


def build_demo_registry():
    """Create the explicitly synthetic 35/35/30 demo target mix.

    The VOL allocation is an SPY exposure proxy for order plumbing only; it
    does not model an option contract, option premium, or defined risk.
    """
    from pearleye.strategies.builtins import StrategyRegistry

    registry = StrategyRegistry()
    registry.register(
        DemoBasketSleeve(
            sleeve_id="DEMO-EY",
            name="EY sample basket (35%)",
            tier=RiskTier.CORE_YIELD,
            capital_weight=0.35,
            symbols=["RSP", "BRK-B", "JPM", "UNH"],
            rationale="Fixed synthetic-input basket; not an earnings-yield signal.",
        )
    )
    registry.register(
        DemoBasketSleeve(
            sleeve_id="DEMO-ROE",
            name="ROE sample basket (35%)",
            tier=RiskTier.CORE_YIELD,
            capital_weight=0.35,
            symbols=["MSFT", "AAPL", "V", "MA"],
            rationale="Fixed synthetic-input basket; not an ROE signal.",
        )
    )
    registry.register(
        DemoBasketSleeve(
            sleeve_id="DEMO-VOL-PROXY",
            name="VOL SPY allocation proxy (30%)",
            tier=RiskTier.CARRY_INCOME,
            capital_weight=0.30,
            symbols=["SPY"],
            rationale=(
                "SPY market exposure proxy only; no option contracts, premium, "
                "or defined-risk spread is modeled."
            ),
            asset_class="demo_spy_proxy",
            sleeve_target_weight=0.75,
        )
    )
    return registry
