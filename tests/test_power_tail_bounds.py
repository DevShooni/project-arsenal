from __future__ import annotations

import unittest

from pearleye.research.power.contracts import (
    ArtifactReference,
    CarryTailModelSpec,
    DefinedRiskPayoffSpec,
    MonthlyTailBoundArtifact,
    StressScenarioResult,
    serialize_artifact,
    validate_artifact_bytes,
)
from pearleye.research.power.monthly_cycles import estimate_monthly_cycles
from pearleye.research.power.tail_bounds import (
    bootstrap_es_ucb95,
    evaluate_monthly_tail_bound,
    expected_shortfall_975,
)
try:
    from test_power_monthly_cycles import CYCLE_DATA_REF, CYCLE_DEF, VALID_MEMO, _build_monthly_rows
except ImportError:
    from tests.test_power_monthly_cycles import CYCLE_DATA_REF, CYCLE_DEF, VALID_MEMO, _build_monthly_rows


CALIBRATION_REF = ArtifactReference(
    artifact_id="carry-tail-cal-001",
    sha256="c" * 64,
    media_type="application/json",
    schema_version="1.0",
    uri="d2://run/carry-tail-cal-001.json",
)


def _cycle_artifact_and_ref():
    rows = _build_monthly_rows(84, tickers=("SPY", "QQQ", "IWM"), seed=11)
    artifact = estimate_monthly_cycles(rows, CYCLE_DATA_REF, CYCLE_DEF, VALID_MEMO)
    serialized = serialize_artifact(artifact)
    return artifact, serialized.reference("d2://run/monthly_cycle_independence.json")


def _defined_risk_stresses(max_loss: float = 1200.0) -> list[StressScenarioResult]:
    return [
        StressScenarioResult(scenario_id="s1", category="gap", stressed_loss=max_loss, within_book_budget=True),
        StressScenarioResult(scenario_id="s2", category="volatility", stressed_loss=max_loss * 0.9, within_book_budget=True),
        StressScenarioResult(scenario_id="s3", category="early_assignment", stressed_loss=max_loss * 0.8, within_book_budget=True),
        StressScenarioResult(scenario_id="s4", category="settlement", stressed_loss=max_loss * 0.7, within_book_budget=True),
        StressScenarioResult(scenario_id="s5", category="correlated_underlying", stressed_loss=max_loss * 0.95, within_book_budget=True),
    ]


def _carry_stresses(max_loss: float = 1200.0) -> list[StressScenarioResult]:
    return [
        StressScenarioResult(scenario_id="c1", category="venue", stressed_loss=max_loss * 0.7, within_book_budget=True),
        StressScenarioResult(scenario_id="c2", category="funding_reversal", stressed_loss=max_loss * 0.85, within_book_budget=True),
        StressScenarioResult(scenario_id="c3", category="liquidity", stressed_loss=max_loss * 0.9, within_book_budget=True),
        StressScenarioResult(scenario_id="c4", category="basis_gap", stressed_loss=max_loss, within_book_budget=True),
    ]


class TestMonthlyTailBounds(unittest.TestCase):
    def test_defined_risk_spread_accepted_and_round_trips(self) -> None:
        cycle_art, cycle_ref = _cycle_artifact_and_ref()
        payoff = DefinedRiskPayoffSpec(
            contracts_fully_identified=True,
            legs_bounded_and_verified=True,
            execution_can_exceed_bound=False,
            contractual_max_loss=400.0,
            fees_and_execution_costs=35.0,
            total_defined_max_loss=435.0,
        )
        tail = evaluate_monthly_tail_bound(
            cycle_art,
            cycle_ref,
            route_type="defined_risk_spread",
            loss_unit="usd_per_cycle",
            per_cycle_loss_budget=800.0,
            book_risk_budget=1500.0,
            stress_results=_defined_risk_stresses(1200.0),
            reviewer="tail-reviewer",
            defined_risk_payoff=payoff,
        )
        self.assertEqual(tail.acceptance_outcome, "ACCEPTED")
        self.assertTrue(tail.accepted)
        self.assertLessEqual(tail.es_975_ucb95, 800.0)

        serialized = serialize_artifact(tail)
        restored = validate_artifact_bytes(
            serialized.content,
            MonthlyTailBoundArtifact,
            serialized.sha256,
        )
        self.assertEqual(restored, tail)

    def test_defined_risk_unbounded_execution_or_missing_stress_is_not_verified(self) -> None:
        cycle_art, cycle_ref = _cycle_artifact_and_ref()
        unbounded = DefinedRiskPayoffSpec(
            contracts_fully_identified=True,
            legs_bounded_and_verified=True,
            execution_can_exceed_bound=True,
            contractual_max_loss=400.0,
            fees_and_execution_costs=35.0,
            total_defined_max_loss=435.0,
        )
        tail = evaluate_monthly_tail_bound(
            cycle_art,
            cycle_ref,
            route_type="defined_risk_spread",
            loss_unit="usd_per_cycle",
            per_cycle_loss_budget=500.0,
            book_risk_budget=1500.0,
            stress_results=_defined_risk_stresses(1200.0),
            reviewer="tail-reviewer",
            defined_risk_payoff=unbounded,
        )
        self.assertEqual(tail.acceptance_outcome, "NOT_VERIFIED")
        self.assertFalse(tail.accepted)

        # Missing required 'gap' stress also yields NOT_VERIFIED.
        partial_stresses = [item for item in _defined_risk_stresses(1200.0) if item.category != "gap"]
        valid_payoff = DefinedRiskPayoffSpec(
            contracts_fully_identified=True,
            legs_bounded_and_verified=True,
            execution_can_exceed_bound=False,
            contractual_max_loss=400.0,
            fees_and_execution_costs=35.0,
            total_defined_max_loss=435.0,
        )
        tail_missing_stress = evaluate_monthly_tail_bound(
            cycle_art,
            cycle_ref,
            route_type="defined_risk_spread",
            loss_unit="usd_per_cycle",
            per_cycle_loss_budget=500.0,
            book_risk_budget=1500.0,
            stress_results=partial_stresses,
            reviewer="tail-reviewer",
            defined_risk_payoff=valid_payoff,
        )
        self.assertEqual(tail_missing_stress.acceptance_outcome, "NOT_VERIFIED")
        self.assertFalse(tail_missing_stress.accepted)

    def test_carry_uncapped_accepted_when_calibrated_and_within_budgets(self) -> None:
        cycle_art, cycle_ref = _cycle_artifact_and_ref()
        carry = CarryTailModelSpec(
            model_name="evt_gpd_cycle_loss",
            model_version="1.0",
            calibration_artifact=CALIBRATION_REF,
            threshold=0.0,
            exceedance_count=8,
            min_exceedances_required=5,
            diagnostics_passed=True,
            independent_tail_support=True,
        )
        tail = evaluate_monthly_tail_bound(
            cycle_art,
            cycle_ref,
            route_type="carry_uncapped",
            loss_unit="usd_per_cycle",
            per_cycle_loss_budget=800.0,
            book_risk_budget=1500.0,
            stress_results=_carry_stresses(1200.0),
            reviewer="tail-reviewer",
            carry_tail_model=carry,
        )
        self.assertEqual(tail.acceptance_outcome, "ACCEPTED")
        self.assertTrue(tail.accepted)

    def test_valid_estimate_above_budget_is_not_met_not_accepted(self) -> None:
        cycle_art, cycle_ref = _cycle_artifact_and_ref()
        carry = CarryTailModelSpec(
            model_name="evt_gpd_cycle_loss",
            model_version="1.0",
            calibration_artifact=CALIBRATION_REF,
            threshold=0.0,
            exceedance_count=8,
            min_exceedances_required=5,
            diagnostics_passed=True,
            independent_tail_support=True,
        )
        # Tight cycle budget below es_975_ucb95 -> NOT_MET (not accepted).
        tail_over_cycle = evaluate_monthly_tail_bound(
            cycle_art,
            cycle_ref,
            route_type="carry_uncapped",
            loss_unit="usd_per_cycle",
            per_cycle_loss_budget=100.0,
            book_risk_budget=1500.0,
            stress_results=_carry_stresses(1200.0),
            reviewer="tail-reviewer",
            carry_tail_model=carry,
        )
        self.assertEqual(tail_over_cycle.acceptance_outcome, "NOT_MET")
        self.assertFalse(tail_over_cycle.accepted)
        self.assertFalse(tail_over_cycle.within_cycle_budget)

        # Stress loss above book budget -> NOT_MET.
        tail_over_book = evaluate_monthly_tail_bound(
            cycle_art,
            cycle_ref,
            route_type="carry_uncapped",
            loss_unit="usd_per_cycle",
            per_cycle_loss_budget=800.0,
            book_risk_budget=1000.0,
            stress_results=_carry_stresses(1200.0),
            reviewer="tail-reviewer",
            carry_tail_model=carry,
        )
        self.assertEqual(tail_over_book.acceptance_outcome, "NOT_MET")
        self.assertFalse(tail_over_book.accepted)
        self.assertFalse(tail_over_book.within_book_budget)

    def test_unsupported_or_missing_tail_model_is_not_verified(self) -> None:
        cycle_art, cycle_ref = _cycle_artifact_and_ref()
        missing = evaluate_monthly_tail_bound(
            cycle_art,
            cycle_ref,
            route_type="carry_uncapped",
            loss_unit="usd_per_cycle",
            per_cycle_loss_budget=500.0,
            book_risk_budget=1500.0,
            stress_results=_carry_stresses(1200.0),
            reviewer="tail-reviewer",
            carry_tail_model=None,
        )
        self.assertEqual(missing.acceptance_outcome, "NOT_VERIFIED")
        self.assertFalse(missing.accepted)

        failed_diag = CarryTailModelSpec(
            model_name="evt_gpd_cycle_loss",
            model_version="1.0",
            calibration_artifact=CALIBRATION_REF,
            threshold=0.0,
            exceedance_count=8,
            min_exceedances_required=5,
            diagnostics_passed=False,
            independent_tail_support=True,
        )
        tail_failed_diag = evaluate_monthly_tail_bound(
            cycle_art,
            cycle_ref,
            route_type="carry_uncapped",
            loss_unit="usd_per_cycle",
            per_cycle_loss_budget=500.0,
            book_risk_budget=1500.0,
            stress_results=_carry_stresses(1200.0),
            reviewer="tail-reviewer",
            carry_tail_model=failed_diag,
        )
        self.assertEqual(tail_failed_diag.acceptance_outcome, "NOT_VERIFIED")
        self.assertFalse(tail_failed_diag.accepted)

    def test_es_975_calculation_and_seeded_ucb95_reproducibility(self) -> None:
        losses = [float(i) for i in range(1, 81)]  # 80 values; top 2.5% = ceil(2.0) = 2 -> 80 and 79
        self.assertEqual(expected_shortfall_975(losses), 79.5)
        es1, ucb1 = bootstrap_es_ucb95(losses, block_length_cycles=2, seed=99)
        es2, ucb2 = bootstrap_es_ucb95(losses, block_length_cycles=2, seed=99)
        self.assertEqual(es1, 79.5)
        self.assertEqual((es1, ucb1), (es2, ucb2))
        self.assertGreaterEqual(ucb1, es1)


if __name__ == "__main__":
    unittest.main()
