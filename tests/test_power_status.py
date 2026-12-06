from __future__ import annotations

import unittest

from pearleye.research.episodes import extract_episodes
from pearleye.research.power.contracts import (
    ArtifactReference,
    DefinedRiskPayoffSpec,
    EffectiveEpisodeEstimateArtifact,
    ManifestValidationResult,
    PowerBasisStatus,
    PowerManifestArtifact,
    PowerStatusArtifact,
    SelectedRouteSummary,
    VarianceComponents,
    serialize_artifact,
    validate_artifact_bytes,
)
from pearleye.research.power.monthly_cycles import estimate_monthly_cycles
from pearleye.research.power.status import (
    build_power_manifest,
    resolve_power_status,
    validate_gate_report_invariants,
    verify_power_evidence_chain,
)
from pearleye.research.power.tail_bounds import evaluate_monthly_tail_bound

try:
    from test_power_monthly_cycles import CYCLE_DATA_REF, CYCLE_DEF, VALID_MEMO, _build_monthly_rows
    from test_power_tail_bounds import _defined_risk_stresses
except ImportError:
    from tests.test_power_monthly_cycles import CYCLE_DATA_REF, CYCLE_DEF, VALID_MEMO, _build_monthly_rows
    from tests.test_power_tail_bounds import _defined_risk_stresses


TRADE_LIST_REF = ArtifactReference(
    artifact_id="source-trades-status-001",
    sha256="d" * 64,
    media_type="application/json",
    schema_version="2.0",
    uri="d2://run/source-trades-status-001.json",
)


def _episode_groups_and_ref():
    groups = extract_episodes(
        [
            {"trade_id": "t1", "ticker": "SPY", "entry_date": "2024-01-01", "exit_date": "2024-01-10", "net_return": 0.02},
            {"trade_id": "t2", "ticker": "QQQ", "entry_date": "2024-02-01", "exit_date": "2024-02-10", "net_return": -0.01},
        ],
        TRADE_LIST_REF,
    )
    ref = serialize_artifact(groups).reference("d2://run/stage3/power/episode_groups.json")
    return groups, ref


def _synthetic_episode_estimate(groups_ref: ArtifactReference, *, n_raw: int, lcb95: int, ucb95: int) -> EffectiveEpisodeEstimateArtifact:
    # Build 10,000 bootstrap_n_eff values with exact nearest-rank 5th (idx 499) and 95th (idx 9499) percentiles.
    draws = [lcb95] * 500 + [ucb95] * 9500
    v_dep = 1.0 / max(1, ucb95)
    n_eff = min(n_raw, int(1.0 / v_dep))
    return EffectiveEpisodeEstimateArtifact(
        source_episode_groups=groups_ref,
        source_trade_list=TRADE_LIST_REF,
        n_raw=n_raw,
        sample_variance=1.0,
        variance_components=VarianceComponents(
            iid=1.0 / n_raw,
            cr2_multiway=v_dep,
            block_l=v_dep,
            block_2l=v_dep,
        ),
        v_dep=v_dep,
        n_eff=n_eff,
        block_length_days=28,
        seed=42,
        n_eff_lcb95=lcb95,
        bootstrap_mean_l=[0.001] * 10_000,
        bootstrap_mean_2l=[0.001] * 10_000,
        bootstrap_n_eff=draws,
    )


def _monthly_artifacts(*, n_months: int = 120, per_cycle_budget: float = 800.0):
    rows = _build_monthly_rows(n_months, tickers=("SPY", "QQQ", "IWM"), seed=11)
    cycles = estimate_monthly_cycles(rows, CYCLE_DATA_REF, CYCLE_DEF, VALID_MEMO)
    cycles_ref = serialize_artifact(cycles).reference("d2://run/stage3/power/monthly_cycle_independence.json")
    payoff = DefinedRiskPayoffSpec(
        contracts_fully_identified=True,
        legs_bounded_and_verified=True,
        execution_can_exceed_bound=False,
        contractual_max_loss=400.0,
        fees_and_execution_costs=35.0,
        total_defined_max_loss=435.0,
    )
    tail = evaluate_monthly_tail_bound(
        cycles,
        cycles_ref,
        route_type="defined_risk_spread",
        loss_unit="usd_per_cycle",
        per_cycle_loss_budget=per_cycle_budget,
        book_risk_budget=1500.0,
        stress_results=_defined_risk_stresses(1200.0),
        reviewer="tail-reviewer",
        defined_risk_payoff=payoff,
    )
    tail_ref = serialize_artifact(tail).reference("d2://run/stage3/power/monthly_tail_bound.json")
    return cycles, cycles_ref, tail, tail_ref


class TestPowerStatusResolverAndVerifier(unittest.TestCase):
    def test_table_driven_all_four_statuses(self) -> None:
        groups, groups_ref = _episode_groups_and_ref()
        ep_met = _synthetic_episode_estimate(groups_ref, n_raw=200, lcb95=152, ucb95=175)
        ep_met_ref = serialize_artifact(ep_met).reference("d2://run/stage3/power/effective_episode_estimate.json")

        ep_cross = _synthetic_episode_estimate(groups_ref, n_raw=200, lcb95=142, ucb95=155)
        ep_cross_ref = serialize_artifact(ep_cross).reference("d2://run/stage3/power/effective_episode_estimate.json")

        ep_not_met = _synthetic_episode_estimate(groups_ref, n_raw=200, lcb95=110, ucb95=135)
        ep_not_met_ref = serialize_artifact(ep_not_met).reference("d2://run/stage3/power/effective_episode_estimate.json")

        m_cycles_met, m_cycles_met_ref, m_tail_met, m_tail_met_ref = _monthly_artifacts(
            n_months=120, per_cycle_budget=800.0
        )
        m_cycles_fail, m_cycles_fail_ref, m_tail_fail, m_tail_fail_ref = _monthly_artifacts(
            n_months=120, per_cycle_budget=100.0
        )

        cases = [
            (
                "episode_met",
                dict(
                    declared_basis="episode",
                    episode_groups=groups,
                    episode_groups_ref=groups_ref,
                    episode_estimate=ep_met,
                    episode_estimate_ref=ep_met_ref,
                ),
                PowerBasisStatus.MET_EFFECTIVE_EPISODES,
                True,
            ),
            (
                "episode_ci_crosses_150_not_verified",
                dict(
                    declared_basis="episode",
                    episode_groups=groups,
                    episode_groups_ref=groups_ref,
                    episode_estimate=ep_cross,
                    episode_estimate_ref=ep_cross_ref,
                ),
                PowerBasisStatus.NOT_VERIFIED,
                False,
            ),
            (
                "episode_ucb_below_150_not_met",
                dict(
                    declared_basis="episode",
                    episode_groups=groups,
                    episode_groups_ref=groups_ref,
                    episode_estimate=ep_not_met,
                    episode_estimate_ref=ep_not_met_ref,
                ),
                PowerBasisStatus.NOT_MET,
                False,
            ),
            (
                "monthly_met",
                dict(
                    declared_basis="monthly",
                    monthly_cycles=m_cycles_met,
                    monthly_cycles_ref=m_cycles_met_ref,
                    monthly_tail_bound=m_tail_met,
                    monthly_tail_bound_ref=m_tail_met_ref,
                ),
                PowerBasisStatus.MET_MONTHLY_CYCLES,
                True,
            ),
            (
                "monthly_tail_over_budget_not_met",
                dict(
                    declared_basis="monthly",
                    monthly_cycles=m_cycles_fail,
                    monthly_cycles_ref=m_cycles_fail_ref,
                    monthly_tail_bound=m_tail_fail,
                    monthly_tail_bound_ref=m_tail_fail_ref,
                ),
                PowerBasisStatus.NOT_MET,
                False,
            ),
            (
                "missing_evidence_not_verified",
                dict(declared_basis="episode"),
                PowerBasisStatus.NOT_VERIFIED,
                False,
            ),
        ]

        for name, kwargs, expected_status, expected_verified in cases:
            with self.subTest(name=name):
                result = resolve_power_status(
                    hyp_id="H-001",
                    pass_id="P-001",
                    run_id="R-001",
                    attempt_id="A-001",
                    gate_version="v3",
                    evaluated_at="2026-12-05T18:50:00Z",
                    **kwargs,
                )
                self.assertEqual(result.status, expected_status)
                self.assertEqual(result.gate_power_verified, expected_verified)

    def test_missing_run_linkage_or_contradictory_both_basis_defaults_to_not_verified(self) -> None:
        groups, groups_ref = _episode_groups_and_ref()
        ep_met = _synthetic_episode_estimate(groups_ref, n_raw=200, lcb95=152, ucb95=175)
        ep_met_ref = serialize_artifact(ep_met).reference("d2://run/stage3/power/effective_episode_estimate.json")

        no_run = resolve_power_status(
            hyp_id="H-001",
            pass_id="P-001",
            run_id="",
            attempt_id="A-001",
            gate_version="v3",
            declared_basis="episode",
            evaluated_at="2026-12-05T18:50:00Z",
            episode_groups=groups,
            episode_groups_ref=groups_ref,
            episode_estimate=ep_met,
            episode_estimate_ref=ep_met_ref,
        )
        self.assertEqual(no_run.status, PowerBasisStatus.NOT_VERIFIED)
        self.assertFalse(no_run.gate_power_verified)

        both_without_rule = resolve_power_status(
            hyp_id="H-001",
            pass_id="P-001",
            run_id="R-001",
            attempt_id="A-001",
            gate_version="v3",
            declared_basis="both",
            route_selection_rule=None,
            evaluated_at="2026-12-05T18:50:00Z",
            episode_groups=groups,
            episode_groups_ref=groups_ref,
            episode_estimate=ep_met,
            episode_estimate_ref=ep_met_ref,
        )
        self.assertEqual(both_without_rule.status, PowerBasisStatus.NOT_VERIFIED)
        self.assertFalse(both_without_rule.gate_power_verified)

    def test_clean_manifest_and_status_chain_verifies_and_rejects_cross_run_reuse(self) -> None:
        groups, groups_ref = _episode_groups_and_ref()
        ep_met = _synthetic_episode_estimate(groups_ref, n_raw=200, lcb95=152, ucb95=175)
        ep_met_ref = serialize_artifact(ep_met).reference("d2://run/stage3/power/effective_episode_estimate.json")

        status = resolve_power_status(
            hyp_id="H-001",
            pass_id="P-001",
            run_id="R-001",
            attempt_id="A-001",
            gate_version="v3",
            declared_basis="episode",
            evaluated_at="2026-12-05T18:50:00Z",
            episode_groups=groups,
            episode_groups_ref=groups_ref,
            episode_estimate=ep_met,
            episode_estimate_ref=ep_met_ref,
        )
        status_ser = serialize_artifact(status)
        status_ref = status_ser.reference("d2://run/stage3/power/power_status.json")

        manifest = build_power_manifest(
            status_artifact=status,
            status_ref=status_ref,
            inputs=[TRADE_LIST_REF],
            outputs=[groups_ref, ep_met_ref, status_ref],
            computation_revisions={"episodes": "1.1", "estimator": "1.1", "status": "1.0"},
            deterministic_parameters={"block_length_days": 28, "seed": 42, "bootstrap_replicates": 10000},
            validation_results=[ManifestValidationResult(check_name="schema_and_hash", passed=True, detail="ok")],
        )
        manifest_ser = serialize_artifact(manifest)
        self.assertEqual(
            validate_artifact_bytes(manifest_ser.content, PowerManifestArtifact, manifest_ser.sha256),
            manifest,
        )

        ok = verify_power_evidence_chain(
            claimed_status_bytes=status_ser.content,
            claimed_status_sha256=status_ser.sha256,
            manifest_bytes=manifest_ser.content,
            manifest_sha256=manifest_ser.sha256,
            expected_hyp_id="H-001",
            expected_pass_id="P-001",
            expected_run_id="R-001",
            expected_attempt_id="A-001",
            expected_gate_version="v3",
            episode_groups=groups,
            episode_estimate=ep_met,
        )
        self.assertTrue(ok.verified)
        self.assertTrue(ok.gate_can_use_verified)
        self.assertEqual(ok.resolved_status.status, PowerBasisStatus.MET_EFFECTIVE_EPISODES)

        cross_run = verify_power_evidence_chain(
            claimed_status_bytes=status_ser.content,
            claimed_status_sha256=status_ser.sha256,
            manifest_bytes=manifest_ser.content,
            manifest_sha256=manifest_ser.sha256,
            expected_hyp_id="H-001",
            expected_pass_id="P-001",
            expected_run_id="R-OTHER",
            expected_attempt_id="A-001",
            expected_gate_version="v3",
            episode_groups=groups,
            episode_estimate=ep_met,
        )
        self.assertFalse(cross_run.verified)
        self.assertFalse(cross_run.gate_can_use_verified)
        self.assertEqual(cross_run.resolved_status.status, PowerBasisStatus.NOT_VERIFIED)

    def test_planted_error_exit_lcb149_claiming_met_150_is_rejected(self) -> None:
        groups, groups_ref = _episode_groups_and_ref()
        # Recomputed LCB95 is 149 (< 150 floor).
        ep_149 = _synthetic_episode_estimate(groups_ref, n_raw=200, lcb95=149, ucb95=170)
        ep_149_ref = serialize_artifact(ep_149).reference("d2://run/stage3/power/effective_episode_estimate.json")

        # Plant a false power_status.json claiming MET_EFFECTIVE_EPISODES with LCB95=150.
        planted_status = PowerStatusArtifact(
            hyp_id="H-001",
            pass_id="P-001",
            run_id="R-PLANTED",
            attempt_id="A-001",
            gate_version="v3",
            declared_basis="episode",
            status=PowerBasisStatus.MET_EFFECTIVE_EPISODES,
            gate_power_verified=True,
            reason="planted false MET claim",
            selected_route_summary=SelectedRouteSummary(
                route="episode",
                raw_count=200,
                effective_count=160,
                lcb95=150,
                ucb95=170,
                required_floor=150,
            ),
            evidence_artifacts=[groups_ref, ep_149_ref],
            validator="planted-actor",
            evaluated_at="2026-12-05T18:50:00Z",
        )
        planted_status_ser = serialize_artifact(planted_status)
        planted_status_ref = planted_status_ser.reference("d2://run/stage3/power/power_status.json")

        manifest = build_power_manifest(
            status_artifact=planted_status,
            status_ref=planted_status_ref,
            inputs=[TRADE_LIST_REF],
            outputs=[groups_ref, ep_149_ref, planted_status_ref],
            computation_revisions={"episodes": "1.1", "estimator": "1.1", "status": "1.0"},
            deterministic_parameters={"block_length_days": 28, "seed": 42, "bootstrap_replicates": 10000},
            validation_results=[ManifestValidationResult(check_name="planted", passed=True, detail="planted")],
        )
        manifest_ser = serialize_artifact(manifest)

        verification = verify_power_evidence_chain(
            claimed_status_bytes=planted_status_ser.content,
            claimed_status_sha256=planted_status_ser.sha256,
            manifest_bytes=manifest_ser.content,
            manifest_sha256=manifest_ser.sha256,
            expected_hyp_id="H-001",
            expected_pass_id="P-001",
            expected_run_id="R-PLANTED",
            expected_attempt_id="A-001",
            expected_gate_version="v3",
            episode_groups=groups,
            episode_estimate=ep_149,
        )
        self.assertFalse(verification.verified)
        self.assertFalse(verification.gate_can_use_verified)
        self.assertEqual(verification.resolved_status.status, PowerBasisStatus.NOT_VERIFIED)
        self.assertIn("does not match claimed status", verification.reason)

    def test_tenth_power_row_and_mutated_binding_tally_invariants_rejected(self) -> None:
        valid_rows = [{"name": f"row_{i}", "passed": True} for i in range(9)]
        validate_gate_report_invariants(valid_rows, binding_passed=9, binding_total=9)

        tenth_power_row = valid_rows + [{"name": "stage0_power", "passed": True}]
        with self.assertRaisesRegex(ValueError, "exactly 9 rows"):
            validate_gate_report_invariants(tenth_power_row, binding_passed=10, binding_total=10)

        replaced_with_power = valid_rows[:8] + [{"name": "power_basis", "passed": True}]
        with self.assertRaisesRegex(ValueError, "power cannot appear as a gate row"):
            validate_gate_report_invariants(replaced_with_power, binding_passed=9, binding_total=9)

        with self.assertRaisesRegex(ValueError, "binding_total must remain 9"):
            validate_gate_report_invariants(valid_rows, binding_passed=9, binding_total=10)


if __name__ == "__main__":
    unittest.main()
