"""Unit tests for the graduated governor with re-entry recovery."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from pearleye.config import GovernorPolicy
from pearleye.domain.enums import GovernorState
from pearleye.risk.governor import GraduatedGovernor, SleeveRiskMetrics


class TestGraduatedGovernor(unittest.TestCase):
    def test_throttle_stand_down_and_full_recovery(self) -> None:
        policy = GovernorPolicy(
            throttle_drawdown_pct=10.0,
            stand_down_drawdown_pct=18.0,
            cooldown_ticks=2,
            recovery_drawdown_pct=7.0,
            recovery_trail_lag_pp=5.0,
            recovering_steps=2,
        )
        gov = GraduatedGovernor(policy)
        sid = "SLV-EY"

        # 1. Moderate drawdown -> THROTTLED (50%)
        t1 = gov.evaluate(SleeveRiskMetrics(sid, drawdown_pct=11.0, trailing_12m_lag_pp=2.0), "2026-01-01")
        self.assertIsNotNone(t1)
        self.assertEqual(gov.get_state(sid), GovernorState.THROTTLED)
        self.assertEqual(gov.get_scale(sid), 0.5)

        # 2. Severe drawdown -> STAND_DOWN (0%)
        t2 = gov.evaluate(SleeveRiskMetrics(sid, drawdown_pct=20.0, trailing_12m_lag_pp=15.0), "2026-02-01")
        self.assertIsNotNone(t2)
        self.assertEqual(gov.get_state(sid), GovernorState.STAND_DOWN)
        self.assertEqual(gov.get_scale(sid), 0.0)

        # 3. Cooldown tick 1 even if metrics improve -> stays STAND_DOWN
        t3 = gov.evaluate(SleeveRiskMetrics(sid, drawdown_pct=3.0, trailing_12m_lag_pp=0.0), "2026-03-01")
        self.assertIsNone(t3)
        self.assertEqual(gov.get_state(sid), GovernorState.STAND_DOWN)

        # 4. Cooldown tick 2 + healthy metrics -> RECOVERING (25%)
        t4 = gov.evaluate(SleeveRiskMetrics(sid, drawdown_pct=3.0, trailing_12m_lag_pp=0.0), "2026-04-01")
        self.assertIsNotNone(t4)
        self.assertEqual(gov.get_state(sid), GovernorState.RECOVERING)
        self.assertEqual(gov.get_scale(sid), 0.25)

        # 5. Healthy tick -> ramp to 50%
        t5 = gov.evaluate(SleeveRiskMetrics(sid, drawdown_pct=2.0, trailing_12m_lag_pp=0.0), "2026-05-01")
        self.assertIsNotNone(t5)
        self.assertEqual(gov.get_state(sid), GovernorState.RECOVERING)
        self.assertEqual(gov.get_scale(sid), 0.5)

        # 6. Healthy tick -> back to NORMAL (100%)
        t6 = gov.evaluate(SleeveRiskMetrics(sid, drawdown_pct=1.0, trailing_12m_lag_pp=0.0), "2026-06-01")
        self.assertIsNotNone(t6)
        self.assertEqual(gov.get_state(sid), GovernorState.NORMAL)
        self.assertEqual(gov.get_scale(sid), 1.0)


if __name__ == "__main__":
    unittest.main()
