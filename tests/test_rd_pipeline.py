"""Unit tests for R&D foundations: closed-family guardrails, stage order, and AI prompt generation."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from pearleye.domain.enums import RiskTier, Verdict
from pearleye.research import import_arsenal_bundle
from pearleye.research.rd_pipeline import (
    RDHypothesis,
    check_closed_family_guardrail,
    render_quant_ai_prompt,
    validate_stage_transition,
)
from pearleye.storage import PearleyeRepository, init_db


class TestRDPipeline(unittest.TestCase):
    def test_blank_power_declaration_fails_stage0_screen(self) -> None:
        hyp = RDHypothesis(
            hyp_id="HYP-BLANK-POWER",
            title="Delta-Neutral Spot-Perp Carry",
            family="structural_carry",
            tier=RiskTier.CARRY_INCOME,
            stage="question",
            payer_mechanism="Perp longs pay carry to hedged spot+perp holder.",
            data_route="Historical funding and spot bars",
            guardrail="Rules out zero net carry after costs.",
        )

        self.assertEqual(hyp.expected_trades, 0)
        self.assertEqual(hyp.expected_monthly_cycles, 0)
        self.assertFalse(hyp.tail_bounds_defined)
        with self.assertRaisesRegex(ValueError, "Stage 0 power check failed"):
            validate_stage_transition("question", "data", hyp)

    def test_explicit_episode_target_is_declaration_not_evidence(self) -> None:
        hyp = RDHypothesis(
            hyp_id="HYP-DECLARED-POWER",
            title="Delta-Neutral Spot-Perp Carry",
            family="structural_carry",
            tier=RiskTier.CARRY_INCOME,
            stage="question",
            payer_mechanism="Perp longs pay carry to hedged spot+perp holder.",
            data_route="Historical funding and spot bars",
            guardrail="Rules out zero net carry after costs.",
            expected_trades=150,
        )

        # The prospective declaration satisfies Stage 0's declaration screen;
        # it creates no measured evidence or research verdict.
        validate_stage_transition("question", "data", hyp)
        self.assertEqual(hyp.expected_trades, 150)
        self.assertEqual(hyp.verdict, Verdict.PENDING)
        self.assertIsNone(hyp.t_stat)
        self.assertIsNone(hyp.return_pct)
        self.assertEqual(hyp.notes, "")

    def test_closed_family_guardrail_blocks_reskins(self) -> None:
        self.assertIsNotNone(
            check_closed_family_guardrail(
                "ta_price_only", "Bollinger RSI Crypto Crossover", "Mean reversion"
            )
        )
        self.assertIsNotNone(
            check_closed_family_guardrail(
                "custom_ml", "LSTM Price Forecaster on ETH", "Neural net predicts next close"
            )
        )
        self.assertIsNone(
            check_closed_family_guardrail(
                "structural_carry",
                "Delta-Neutral Spot-Perp Funding Carry",
                "Collects positive funding paid by levered perp longs.",
            )
        )

    def test_stage_progression_enforces_sequence_and_verdict(self) -> None:
        hyp = RDHypothesis(
            hyp_id="HYP-TEST-1",
            title="Delta-Neutral Spot-Perp Carry",
            family="structural_carry",
            tier=RiskTier.CARRY_INCOME,
            stage="question",
            payer_mechanism="Perp longs pay carry to hedged spot+perp holder.",
            data_route="OKX public funding + spot bars",
            guardrail="Rules out zero net carry after fees.",
            expected_trades=180,
        )
        # Cannot skip data and construction before the first window
        with self.assertRaises(ValueError):
            validate_stage_transition("question", "first_window", hyp)

        # Cannot enter paper without a passed second window
        hyp.stage = "second_window"
        with self.assertRaises(ValueError):
            validate_stage_transition("second_window", "paper", hyp)

        hyp.verdict = Verdict.PASS
        validate_stage_transition("second_window", "paper", hyp)

        prompt = render_quant_ai_prompt(hyp)
        self.assertIn("HYP-TEST-1", prompt)
        self.assertIn("Ruler v2", prompt)

    def test_import_arsenal_bundle_preserves_titles_and_grades(self) -> None:
        bundle_dir = (
            Path(__file__).resolve().parents[1]
            / "imports"
            / "arsenal"
            / "registry"
        )
        if not bundle_dir.exists():
            self.skipTest("Muse bundle not present")
        conn = init_db(":memory:")
        repo = PearleyeRepository(conn)
        counts = import_arsenal_bundle(repo, bundle_dir)
        self.assertEqual(counts["tests_index"], 118)
        self.assertEqual(counts["grades_csv"], 118)
        t105 = repo.get_research_test("T105")
        self.assertIsNotNone(t105)
        self.assertNotEqual(t105["title"], "T105")
        self.assertEqual(t105["grade"], "Fail")
        self.assertEqual(t105["verdict"], Verdict.FAIL_NULL.value)
        conn.close()


if __name__ == "__main__":
    unittest.main()
