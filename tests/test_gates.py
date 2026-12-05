"""Unit tests for Ruler v2 gate evaluation, denominator guard, and placebo rules."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from pearleye.domain.enums import Verdict
from pearleye.research.gates import GateInput, evaluate_ruler_v2


class TestRulerV2Gates(unittest.TestCase):
    def _sample_trades(self, n: int = 180, mean: float = 0.6, alt: float = 1.2):
        rets = [mean + (alt if i % 2 == 0 else -alt * 0.7) for i in range(n)]
        pnls = [r * 10.0 for r in rets]
        return rets, pnls

    def test_clean_pass(self) -> None:
        rets, pnls = self._sample_trades(180, mean=0.5, alt=1.0)
        res = evaluate_ruler_v2(
            GateInput(
                per_trade_net_returns_pct=rets,
                per_trade_net_pnl=pnls,
                pooled_return_pct=sum(pnls) / 100.0,
                random_seed42_return_pct=5.0,
                benchmark_return_pct=40.0,
                avg_gross_pct_per_trade=0.65,
                cost_assumption_pct=0.05,
                max_drawdown_pct=-9.5,
                positive_blocks=7,
                total_blocks=9,
                month_close_share_pct=12.0,
                quarter_close_share_pct=21.0,
                placebo_median_return_pct=2.0,
                placebo_t_ge_2_share=0.01,
            )
        )
        self.assertEqual(res.verdict, Verdict.PASS)
        self.assertGreaterEqual(res.t_stat, 2.0)
        self.assertFalse(res.underpowered)

    def test_placebo_voids_passing_gate_only(self) -> None:
        rets, pnls = self._sample_trades(180, mean=0.5, alt=1.0)
        res = evaluate_ruler_v2(
            GateInput(
                per_trade_net_returns_pct=rets,
                per_trade_net_pnl=pnls,
                pooled_return_pct=sum(pnls) / 100.0,
                random_seed42_return_pct=5.0,
                benchmark_return_pct=40.0,
                avg_gross_pct_per_trade=0.65,
                cost_assumption_pct=0.05,
                max_drawdown_pct=-9.5,
                positive_blocks=7,
                total_blocks=9,
                month_close_share_pct=12.0,
                quarter_close_share_pct=21.0,
                placebo_median_return_pct=60.0,
                placebo_t_ge_2_share=0.25,
            )
        )
        self.assertEqual(res.verdict, Verdict.VOID_PLACEBO)

    def test_failing_gate_with_placebo_remains_fail_null(self) -> None:
        rets, pnls = self._sample_trades(180, mean=0.5, alt=1.0)
        res = evaluate_ruler_v2(
            GateInput(
                per_trade_net_returns_pct=rets,
                per_trade_net_pnl=pnls,
                pooled_return_pct=sum(pnls) / 100.0,
                random_seed42_return_pct=5.0,
                benchmark_return_pct=40.0,
                avg_gross_pct_per_trade=0.65,
                cost_assumption_pct=0.05,
                max_drawdown_pct=-25.0,  # fails W 15% DD bar
                positive_blocks=7,
                total_blocks=9,
                month_close_share_pct=12.0,
                quarter_close_share_pct=21.0,
                placebo_median_return_pct=60.0,
                placebo_t_ge_2_share=0.40,
            )
        )
        self.assertEqual(res.verdict, Verdict.FAIL_NULL)

    def test_denominator_guard_and_underpowered_flag(self) -> None:
        rets = [0.08, -0.07] * 25
        pnls = [r * 10.0 for r in rets]
        res = evaluate_ruler_v2(
            GateInput(
                per_trade_net_returns_pct=rets,
                per_trade_net_pnl=pnls,
                pooled_return_pct=0.5,
                random_seed42_return_pct=-1.0,
                benchmark_return_pct=10.0,
                avg_gross_pct_per_trade=0.06,
                cost_assumption_pct=0.05,
                max_drawdown_pct=-5.0,
                positive_blocks=5,
                total_blocks=9,
                month_close_share_pct=190.0,  # denominator artefact
                quarter_close_share_pct=220.0,
            )
        )
        self.assertTrue(res.denominator_guard_active)
        self.assertTrue(res.underpowered)
        self.assertEqual(res.verdict, Verdict.FAIL_INCONCLUSIVE)


if __name__ == "__main__":
    unittest.main()
