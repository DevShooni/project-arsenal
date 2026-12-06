from __future__ import annotations

import calendar
import random
import unittest

from pydantic import ValidationError

from pearleye.research.power.contracts import (
    ArtifactReference,
    IndependenceMemo,
    MonthlyCycleDefinition,
    MonthlyCycleIndependenceArtifact,
    serialize_artifact,
    validate_artifact_bytes,
)
from pearleye.research.power.estimator import PowerEstimationError
from pearleye.research.power.monthly_cycles import estimate_monthly_cycles


CYCLE_DATA_REF = ArtifactReference(
    artifact_id="source-cycles-001",
    sha256="b" * 64,
    media_type="application/json",
    schema_version="1.0",
    uri="d2://run/source-cycles-001.json",
)

CYCLE_DEF = MonthlyCycleDefinition(
    cycle_unit="calendar_month",
    reset_rule="monthly_expiry_flat_reset",
    boundary_rule="open_and_settle_within_calendar_month",
    return_normalization="net_return_on_allocated_margin",
    block_length_cycles=2,
    seed=42,
)

VALID_MEMO = IndependenceMemo(
    economic_reset_justification="All option spreads settle or close at monthly expiry.",
    cycle_boundary_treatment="Positions crossing month-end are linked via overlap_group.",
    overlap_treatment="Overlapping cycles share one CR2 overlap cluster.",
    common_risk_grouping="Underlyings grouped by macro factor regime.",
    serial_dependence_assessment="Conservative CR2 and 2L block bootstrap applied.",
    reviewer="stage0-reviewer",
)


def _month_span(month_index: int) -> tuple[str, str]:
    year = 2018 + (month_index // 12)
    month = (month_index % 12) + 1
    last_day = calendar.monthrange(year, month)[1]
    return f"{year:04d}-{month:02d}-01", f"{year:04d}-{month:02d}-{last_day:02d}"


def _build_monthly_rows(
    num_months: int,
    *,
    tickers: tuple[str, ...] = ("SPY", "QQQ", "IWM"),
    overlap_every: int = 0,
    incomplete_indices: set[int] | None = None,
    seed: int = 7,
) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    incomplete = incomplete_indices or set()
    rng = random.Random(seed)
    for idx in range(num_months):
        start, end = _month_span(idx)
        if overlap_every:
            block_idx = idx // overlap_every
            base_ret = 0.015 if block_idx % 2 == 0 else -0.015
        else:
            base_ret = rng.gauss(0.01, 0.025)
        dep_group = f"regime-{idx % 24}"
        overlaps: list[str] = []
        if overlap_every and idx % overlap_every != 0:
            prev_start, _ = _month_span(idx - 1)
            overlaps = [prev_start[:7]]
        for t_idx, ticker in enumerate(tickers):
            ret = (base_ret / len(tickers)) + (t_idx - 1) * 0.0005
            rows.append(
                {
                    "cycle_id": start[:7],
                    "cycle_start_date": start,
                    "cycle_end_date": end,
                    "underlying": ticker,
                    "net_return": ret,
                    "net_pnl": ret * 10_000.0,
                    "dependence_group": dep_group,
                    "overlaps_with": overlaps,
                    "is_complete": idx not in incomplete,
                }
            )
    return rows


class TestMonthlyCycles(unittest.TestCase):
    def test_multiple_underlyings_collapse_to_one_portfolio_cycle_and_round_trip(self) -> None:
        rows = _build_monthly_rows(120, tickers=("SPY", "QQQ", "IWM"), seed=11)
        artifact = estimate_monthly_cycles(rows, CYCLE_DATA_REF, CYCLE_DEF, VALID_MEMO)
        self.assertEqual(artifact.n_raw_observations, 360)
        self.assertEqual(artifact.n_complete_cycles, 120)
        self.assertGreaterEqual(artifact.n_eff_cycles_lcb95, 60)
        self.assertTrue(artifact.count_basis_met)
        self.assertEqual(artifact.diagnostics.overlapping_cycle_count, 0)

        serialized = serialize_artifact(artifact)
        restored = validate_artifact_bytes(
            serialized.content,
            MonthlyCycleIndependenceArtifact,
            serialized.sha256,
        )
        self.assertEqual(restored, artifact)

    def test_fewer_than_60_complete_cycles_cannot_meet_count_basis(self) -> None:
        # 61 months total, but 2 are incomplete -> 59 complete cycles (< 60), even with 183 raw rows.
        rows = _build_monthly_rows(61, tickers=("SPY", "QQQ", "IWM"), incomplete_indices={59, 60})
        artifact = estimate_monthly_cycles(rows, CYCLE_DATA_REF, CYCLE_DEF, VALID_MEMO)
        self.assertEqual(artifact.n_raw_observations, 183)
        self.assertEqual(artifact.n_complete_cycles, 59)
        self.assertEqual(artifact.n_incomplete_excluded, 2)
        self.assertFalse(artifact.count_basis_met)

    def test_overlapping_exposures_link_cycles_and_discount_effective_count(self) -> None:
        # 64 complete months, but contiguous 8-month overlap chains link exposures in CR2.
        rows = _build_monthly_rows(64, tickers=("SPY", "QQQ"), overlap_every=8)
        artifact = estimate_monthly_cycles(rows, CYCLE_DATA_REF, CYCLE_DEF, VALID_MEMO)
        self.assertEqual(artifact.n_complete_cycles, 64)
        self.assertGreater(artifact.diagnostics.overlapping_cycle_count, 0)
        self.assertLess(artifact.n_eff_cycles_lcb95, 60)
        self.assertFalse(artifact.count_basis_met)

    def test_non_significant_autocorrelation_is_not_proof_of_independence(self) -> None:
        rows = _build_monthly_rows(50, tickers=("SPY", "QQQ"))
        artifact = estimate_monthly_cycles(rows, CYCLE_DATA_REF, CYCLE_DEF, VALID_MEMO)
        self.assertTrue(artifact.diagnostics.autocorrelation_non_significant)
        self.assertTrue(artifact.diagnostics.autocorrelation_not_proof_of_independence)
        self.assertFalse(artifact.count_basis_met)

    def test_blank_independence_memo_is_rejected(self) -> None:
        with self.assertRaises(ValidationError):
            IndependenceMemo(
                economic_reset_justification="   ",
                cycle_boundary_treatment="ok",
                overlap_treatment="ok",
                common_risk_grouping="ok",
                serial_dependence_assessment="ok",
                reviewer="rev",
            )

    def test_underidentified_monthly_cr2_fails_closed(self) -> None:
        rows = _build_monthly_rows(64, tickers=("SPY",))
        for row in rows:
            row["dependence_group"] = "single_shared_group"
        with self.assertRaisesRegex(PowerEstimationError, "fewer than two"):
            estimate_monthly_cycles(rows, CYCLE_DATA_REF, CYCLE_DEF, VALID_MEMO)


if __name__ == "__main__":
    unittest.main()
