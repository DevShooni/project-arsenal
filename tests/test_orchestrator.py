"""Integration tests for PortfolioOrchestrator, netting, cash yield, and safety locks."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from pearleye.config import AppConfig, PortfolioPolicy
from pearleye.domain.enums import ExecutionMode, LifecycleStage
from pearleye.domain.models import MarketSnapshot
from pearleye.orchestrator import PortfolioOrchestrator
from pearleye.risk.governor import SleeveRiskMetrics
from pearleye.storage import PearleyeRepository, init_db
from pearleye.strategies import (
    EarningsYieldSleeve,
    StrategyRegistry,
    TreasurySweepSleeve,
    VolPutSpreadIncomeSleeve,
)


class TestOrchestrator(unittest.TestCase):
    def setUp(self) -> None:
        self.config = AppConfig(db_path=Path(":memory:"))
        self.conn = init_db(":memory:")
        self.repo = PearleyeRepository(self.conn)
        self.registry = StrategyRegistry()
        self.registry.register(TreasurySweepSleeve(target_weight=0.25))
        self.registry.register(EarningsYieldSleeve(target_weight=0.40))
        self.registry.register(VolPutSpreadIncomeSleeve(target_weight=0.25))
        self.orch = PortfolioOrchestrator(self.config, self.repo, self.registry)

    def tearDown(self) -> None:
        self.conn.close()

    def test_live_mode_blocked_by_default(self) -> None:
        with self.assertRaises(PermissionError):
            PortfolioOrchestrator(
                AppConfig(
                    db_path=Path(":memory:"),
                    portfolio=PortfolioPolicy(execution_mode=ExecutionMode.LIVE, allow_live_trading=False),
                ),
                self.repo,
                self.registry,
            )
        with self.assertRaises(PermissionError):
            self.orch.promote_sleeve("SLV-TBILL", LifecycleStage.LIVE_ACTIVE)

    def test_tick_executes_rebalance_and_recovers_from_governor_stand_down(self) -> None:
        prices = {"SGOV": 100.0, "RSP": 180.0, "SPY": 600.0, "BRK-B": 450.0, "JPM": 240.0, "UNH": 580.0}
        r1 = self.orch.run_tick(MarketSnapshot("2026-12-01T15:00:00+00:00", prices), accrue_days=1.0)
        self.assertGreater(len(r1.fills), 0)
        self.assertGreater(r1.snapshot.realized_income_total, -500.0)
        self.assertLessEqual(r1.snapshot.gross_exposure_pct, 100.0)

        # Trigger STAND_DOWN on EY sleeve and ensure allocation drops and then recovers
        r2 = self.orch.run_tick(
            MarketSnapshot("2026-12-02T15:00:00+00:00", prices),
            sleeve_risk_overrides={"SLV-EY-LONG": SleeveRiskMetrics("SLV-EY-LONG", drawdown_pct=20.0)},
        )
        self.assertEqual(len(r2.governor_transitions), 1)
        self.assertEqual(r2.snapshot.sleeve_equities["SLV-EY-LONG"], 0.0)

        # Cooldown ticks -> recovery restores non-zero equity
        self.orch.run_tick(
            MarketSnapshot("2026-12-03T15:00:00+00:00", prices),
            sleeve_risk_overrides={"SLV-EY-LONG": SleeveRiskMetrics("SLV-EY-LONG", drawdown_pct=3.0)},
        )
        r4 = self.orch.run_tick(
            MarketSnapshot("2026-12-04T15:00:00+00:00", prices),
            sleeve_risk_overrides={"SLV-EY-LONG": SleeveRiskMetrics("SLV-EY-LONG", drawdown_pct=3.0)},
        )
        self.assertGreater(r4.snapshot.sleeve_equities["SLV-EY-LONG"], 0.0)


if __name__ == "__main__":
    unittest.main()
