"""Unit tests for Ruler v2 gate evaluation, denominator guard, and placebo rules."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from pearleye.domain.enums import Verdict
from pearleye.research.gates import (
    GateInput,
    evaluate_gate_v3,
    evaluate_ruler_v2,
    render_power_qualification_block,
)
from pearleye.research.power.contracts import (
    ArtifactReference,
    PowerBasisStatus,
    PowerStatusArtifact,
    SelectedRouteSummary,
)
from pearleye.research.power.status import PowerVerificationResult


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


class TestGateV3Adapter(unittest.TestCase):
    def _base_input(
        self,
        *,
        n: int = 180,
        max_drawdown_pct: float = -9.5,
        placebo_t_ge_2_share: float = 0.01,
        fragility_count: int = 0,
    ) -> GateInput:
        rets = [0.5 + (1.0 if i % 2 == 0 else -0.7) for i in range(n)]
        pnls = [r * 10.0 for r in rets]
        return GateInput(
            per_trade_net_returns_pct=rets,
            per_trade_net_pnl=pnls,
            pooled_return_pct=sum(pnls) / 100.0,
            random_seed42_return_pct=5.0,
            benchmark_return_pct=40.0,
            avg_gross_pct_per_trade=0.65,
            cost_assumption_pct=0.05,
            max_drawdown_pct=max_drawdown_pct,
            positive_blocks=7,
            total_blocks=9,
            month_close_share_pct=12.0,
            quarter_close_share_pct=21.0,
            placebo_median_return_pct=2.0,
            placebo_t_ge_2_share=placebo_t_ge_2_share,
            fragility_count=fragility_count,
        )

    def _status(
        self,
        status: PowerBasisStatus,
        *,
        run_id: str = "R-V3-001",
        gate_version: str = "v3",
        route: str = "episode",
    ) -> PowerStatusArtifact:
        ref = ArtifactReference(
            artifact_id="sha256:" + "e" * 64,
            sha256="e" * 64,
            media_type="application/json",
            schema_version="1.0",
            uri="d2://run/stage3/power/evidence.json",
        )
        is_met = status in (PowerBasisStatus.MET_EFFECTIVE_EPISODES, PowerBasisStatus.MET_MONTHLY_CYCLES)
        if route == "monthly":
            summary = SelectedRouteSummary(
                route="monthly",
                raw_count=72,
                effective_count=68,
                lcb95=62 if status == PowerBasisStatus.MET_MONTHLY_CYCLES else 45,
                ucb95=72,
                required_floor=60,
                tail_accepted=(status == PowerBasisStatus.MET_MONTHLY_CYCLES),
            )
            basis = "monthly"
        else:
            summary = SelectedRouteSummary(
                route="episode",
                raw_count=180,
                effective_count=165,
                lcb95=155 if status == PowerBasisStatus.MET_EFFECTIVE_EPISODES else 120,
                ucb95=175 if status == PowerBasisStatus.MET_EFFECTIVE_EPISODES else 140,
                required_floor=150,
                tail_accepted=None,
            )
            basis = "episode"
        return PowerStatusArtifact(
            hyp_id="H-001",
            pass_id="P-001",
            run_id=run_id,
            attempt_id="A-001",
            gate_version=gate_version,
            declared_basis=basis,
            status=status,
            gate_power_verified=is_met,
            reason=f"status={status.value}",
            selected_route_summary=summary,
            evidence_artifacts=[ref],
            validator="stage0-resolver",
            evaluated_at="2026-12-05T19:00:00Z",
        )

    def test_table_driven_six_precedence_branches(self) -> None:
        met_ep = self._status(PowerBasisStatus.MET_EFFECTIVE_EPISODES, route="episode")
        met_mo = self._status(PowerBasisStatus.MET_MONTHLY_CYCLES, route="monthly")
        not_met = self._status(PowerBasisStatus.NOT_MET, route="episode")
        not_ver = self._status(PowerBasisStatus.NOT_VERIFIED, route="episode")

        cases = [
            (
                "1_missing_evidence_blocked",
                None,
                met_ep,
                dict(missing_required_evidence=True),
                Verdict.BLOCKED,
                False,
            ),
            (
                "1_invalid_evidence_not_evaluable",
                self._base_input(),
                met_ep,
                dict(invalid_required_evidence=True),
                Verdict.NOT_EVALUABLE,
                False,
            ),
            (
                "2_binding_failure_cannot_be_rescued_by_verified_power",
                self._base_input(max_drawdown_pct=-25.0),
                met_ep,
                {},
                Verdict.FAIL_NULL,
                False,
            ),
            (
                "3_placebo_void_supersedes_verified_power",
                self._base_input(placebo_t_ge_2_share=0.25),
                met_ep,
                {},
                Verdict.VOID_PLACEBO,
                False,
            ),
            (
                "4_binding_pass_power_not_met_is_pass_provisional",
                self._base_input(),
                not_met,
                {},
                Verdict.PASS_PROVISIONAL,
                False,
            ),
            (
                "4_binding_pass_power_not_verified_is_pass_provisional",
                self._base_input(),
                not_ver,
                {},
                Verdict.PASS_PROVISIONAL,
                False,
            ),
            (
                "5_binding_pass_verified_power_fragile_is_pass_fragile",
                self._base_input(fragility_count=2),
                met_ep,
                {},
                Verdict.PASS_FRAGILE,
                False,
            ),
            (
                "6_binding_pass_verified_episodes_clean_is_pass",
                self._base_input(),
                met_ep,
                {},
                Verdict.PASS,
                True,
            ),
            (
                "6_binding_pass_verified_monthly_underpowered_raw_is_pass",
                self._base_input(n=84),
                met_mo,
                {},
                Verdict.PASS,
                True,
            ),
        ]

        for name, inp, p_status, extra_kwargs, expected_verdict, expected_promotable in cases:
            with self.subTest(name=name):
                res = evaluate_gate_v3(
                    inp,
                    run_id="R-V3-001",
                    gate_version="v3",
                    power_status=p_status,
                    **extra_kwargs,
                )
                self.assertEqual(res.verdict, expected_verdict)
                self.assertEqual(res.promotable_to_paper_admission_deployment, expected_promotable)
                if res.checks:
                    self.assertEqual(len(res.checks), 9)
                    self.assertEqual(res.binding_total, 8)
                    self.assertFalse(any("power" in k for k in res.checks))

    def test_failed_verification_or_run_mismatch_forces_not_verified_and_provisional(self) -> None:
        inp = self._base_input()
        claimed_met = self._status(PowerBasisStatus.MET_EFFECTIVE_EPISODES)
        failed_verification = PowerVerificationResult(
            verified=False,
            gate_can_use_verified=False,
            resolved_status=self._status(PowerBasisStatus.NOT_VERIFIED),
            reason="planted LCB mismatch",
        )
        res_failed_ver = evaluate_gate_v3(
            inp,
            run_id="R-V3-001",
            gate_version="v3",
            power_status=claimed_met,
            verification=failed_verification,
        )
        self.assertEqual(res_failed_ver.power_block.status, PowerBasisStatus.NOT_VERIFIED)
        self.assertEqual(res_failed_ver.power_block.gate_power_disposition, "NOT_VERIFIED")
        self.assertEqual(res_failed_ver.verdict, Verdict.PASS_PROVISIONAL)
        self.assertFalse(res_failed_ver.promotable_to_paper_admission_deployment)

        wrong_run = evaluate_gate_v3(
            inp,
            run_id="R-OTHER",
            gate_version="v3",
            power_status=claimed_met,
        )
        self.assertEqual(wrong_run.power_block.status, PowerBasisStatus.NOT_VERIFIED)
        self.assertEqual(wrong_run.verdict, Verdict.PASS_PROVISIONAL)

    def test_power_block_renders_adjacent_to_unchanged_tally(self) -> None:
        res = evaluate_gate_v3(
            self._base_input(n=84),
            run_id="R-V3-001",
            gate_version="v3",
            power_status=self._status(PowerBasisStatus.MET_MONTHLY_CYCLES, route="monthly"),
        )
        self.assertTrue(res.underpowered)
        self.assertEqual(res.binding_passed, 8)
        self.assertEqual(res.binding_total, 8)
        self.assertEqual(res.power_block.gate_power_disposition, "VERIFIED")
        self.assertTrue(res.power_block.tail_accepted)
        rendered = render_power_qualification_block(res)
        self.assertIn("Binding tally 8/8", rendered)
        self.assertIn("UNDERPOWERED (72 < 150)", rendered)
        self.assertIn("MET_MONTHLY_CYCLES (VERIFIED)", rendered)
        self.assertIn("disposition PASS", rendered)


if __name__ == "__main__":
    unittest.main()
