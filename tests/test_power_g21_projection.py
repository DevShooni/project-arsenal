from __future__ import annotations

import json
import sqlite3
import threading
import unittest
from dataclasses import replace
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from pearleye.api import PearleyeAppContext, create_server
from pearleye.config import AppConfig
from pearleye.domain.enums import RiskTier, Verdict
from pearleye.orchestrator import PortfolioOrchestrator
from pearleye.research.episodes import extract_episodes
from pearleye.research.gates import GateInput, evaluate_gate_v3
from pearleye.research.power.contracts import (
    ArtifactReference,
    EffectiveEpisodeEstimateArtifact,
    ManifestValidationResult,
    PowerBasisStatus,
    VarianceComponents,
    serialize_artifact,
)
from pearleye.research.power.parity import check_stage3_record_parity
from pearleye.research.power.status import (
    build_power_manifest,
    resolve_power_status,
    verify_power_evidence_chain,
)
from pearleye.research.rd_pipeline import RDHypothesis
from pearleye.storage import (
    HypothesisStageRecord,
    PearleyeRepository,
    StageRecordConflictError,
    init_db,
)
from pearleye.strategies import StrategyRegistry, TreasurySweepSleeve


TRADE_LIST_REF = ArtifactReference(
    artifact_id="source-trades-g21-001",
    sha256="f" * 64,
    media_type="application/json",
    schema_version="2.0",
    uri="d2://run/source-trades-g21-001.json",
)


def _gate_input(n: int = 180) -> GateInput:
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
        max_drawdown_pct=-9.5,
        positive_blocks=7,
        total_blocks=9,
        month_close_share_pct=12.0,
        quarter_close_share_pct=21.0,
        placebo_median_return_pct=2.0,
        placebo_t_ge_2_share=0.01,
    )


def _prospective_stage3_bundle(*, hyp_id: str, run_id: str, lcb95: int, ucb95: int):
    groups = extract_episodes(
        [
            {"trade_id": "t1", "ticker": "SPY", "entry_date": "2024-01-01", "exit_date": "2024-01-10", "net_return": 0.02},
            {"trade_id": "t2", "ticker": "QQQ", "entry_date": "2024-02-01", "exit_date": "2024-02-10", "net_return": -0.01},
        ],
        TRADE_LIST_REF,
    )
    groups_ref = serialize_artifact(groups).reference("d2://run/stage3/power/episode_groups.json")

    v_dep = 1.0 / max(1, ucb95)
    estimate = EffectiveEpisodeEstimateArtifact(
        source_episode_groups=groups_ref,
        source_trade_list=TRADE_LIST_REF,
        n_raw=200,
        sample_variance=1.0,
        variance_components=VarianceComponents(
            iid=1.0 / 200,
            cr2_multiway=v_dep,
            block_l=v_dep,
            block_2l=v_dep,
        ),
        v_dep=v_dep,
        n_eff=min(200, int(1.0 / v_dep)),
        block_length_days=28,
        seed=42,
        n_eff_lcb95=lcb95,
        bootstrap_mean_l=[0.001] * 10_000,
        bootstrap_mean_2l=[0.001] * 10_000,
        bootstrap_n_eff=[lcb95] * 500 + [ucb95] * 9500,
    )
    estimate_ref = serialize_artifact(estimate).reference("d2://run/stage3/power/effective_episode_estimate.json")

    power_status = resolve_power_status(
        hyp_id=hyp_id,
        pass_id="P-G21-01",
        run_id=run_id,
        attempt_id="A-001",
        gate_version="v3",
        declared_basis="episode",
        evaluated_at="2026-12-05T21:00:00Z",
        episode_groups=groups,
        episode_groups_ref=groups_ref,
        episode_estimate=estimate,
        episode_estimate_ref=estimate_ref,
    )
    status_ser = serialize_artifact(power_status)
    status_ref = status_ser.reference("d2://run/stage3/power/power_status.json")

    manifest = build_power_manifest(
        status_artifact=power_status,
        status_ref=status_ref,
        inputs=[TRADE_LIST_REF],
        outputs=[groups_ref, estimate_ref, status_ref],
        computation_revisions={"episodes": "1.1", "estimator": "1.1", "status": "1.0"},
        deterministic_parameters={"block_length_days": 28, "seed": 42, "bootstrap_replicates": 10000},
        validation_results=[ManifestValidationResult(check_name="schema_and_hash", passed=True, detail="ok")],
    )
    manifest_ser = serialize_artifact(manifest)

    verification = verify_power_evidence_chain(
        claimed_status_bytes=status_ser.content,
        claimed_status_sha256=status_ser.sha256,
        manifest_bytes=manifest_ser.content,
        manifest_sha256=manifest_ser.sha256,
        expected_hyp_id=hyp_id,
        expected_pass_id="P-G21-01",
        expected_run_id=run_id,
        expected_attempt_id="A-001",
        expected_gate_version="v3",
        episode_groups=groups,
        episode_estimate=estimate,
    )
    gate_inp = _gate_input()
    gate_eval = evaluate_gate_v3(
        gate_inp,
        run_id=run_id,
        gate_version="v3",
        power_status=power_status,
        verification=verification,
    )
    gate_rows = [
        {"name": name, "passed": passed}
        for name, passed in gate_eval.checks.items()
    ]
    record = HypothesisStageRecord(
        hyp_id=hyp_id,
        stage="first_window",
        run_id=run_id,
        first_window="window_1",
        pass_id="P-G21-01",
        preregistration_id="PREREG-001",
        attempt_id="A-001",
        gate_version="v3",
        stage_disposition=gate_eval.verdict.value,
        research_verdict=gate_eval.verdict.value,
        binding_passed=gate_eval.binding_passed,
        binding_total=gate_eval.binding_total,
        gate_rows=gate_rows,
        power_status=json.loads(status_ser.content),
        power_status_sha256=status_ser.sha256,
        power_manifest_sha256=manifest_ser.sha256,
        evidence_artifacts=[
            {"artifact_id": groups_ref.artifact_id, "sha256": groups_ref.sha256, "uri": groups_ref.uri},
            {"artifact_id": estimate_ref.artifact_id, "sha256": estimate_ref.sha256, "uri": estimate_ref.uri},
        ],
        created_at="2026-12-05T21:00:00Z",
    )
    return record, gate_inp, groups, estimate, status_ser, manifest_ser


class TestG21OptionCProjection(unittest.TestCase):
    def setUp(self) -> None:
        config = AppConfig(db_path=Path(":memory:"))
        self.conn = init_db(":memory:")
        self.repo = PearleyeRepository(self.conn)
        registry = StrategyRegistry()
        registry.register(TreasurySweepSleeve())
        orch = PortfolioOrchestrator(config, self.repo, registry)
        ctx = PearleyeAppContext(repo=self.repo, orchestrator=orch)
        self.server = create_server(ctx, host="127.0.0.1", port=0)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.conn.close()

    def test_dual_projection_preserves_legacy_verdict_and_exposes_stage_records(self) -> None:
        # Historical hypothesis with legacy PASS; must remain untouched and never backfilled.
        legacy_hyp = RDHypothesis(
            hyp_id="HYP-HIST-001",
            title="Historical Carry Hypothesis",
            family="structural_carry",
            tier=RiskTier.CARRY_INCOME,
            stage="first_window",
            payer_mechanism="Historical payer",
            data_route="Fixture",
            guardrail="Guardrail",
            expected_trades=180,
            verdict=Verdict.PASS,
        )
        self.repo.upsert_hypothesis(legacy_hyp)

        # Prospective hypothesis with legacy PASS, receiving a new Stage 3 PASS_PROVISIONAL record.
        prosp_hyp = RDHypothesis(
            hyp_id="HYP-G21-001",
            title="Prospective Carry Hypothesis",
            family="structural_carry",
            tier=RiskTier.CARRY_INCOME,
            stage="first_window",
            payer_mechanism="Prospective payer",
            data_route="Fixture",
            guardrail="Guardrail",
            expected_trades=200,
            verdict=Verdict.PASS,
        )
        self.repo.upsert_hypothesis(prosp_hyp)

        record, gate_inp, groups, estimate, status_ser, manifest_ser = _prospective_stage3_bundle(
            hyp_id="HYP-G21-001",
            run_id="RUN-PROSP-001",
            lcb95=120,
            ucb95=140,
        )
        self.assertEqual(record.stage_disposition, "PASS_PROVISIONAL")
        self.assertEqual(self.repo.insert_stage_record(record), "created")

        # Legacy verdict on RDHypothesis remains untouched.
        stored_prosp = self.repo.get_hypothesis("HYP-G21-001")
        self.assertIsNotNone(stored_prosp)
        self.assertEqual(stored_prosp.verdict, Verdict.PASS)

        # The key and both artifact hashes round-trip through the store.
        stored_record = self.repo.get_stage_record(
            "HYP-G21-001", "first_window", "RUN-PROSP-001"
        )
        self.assertIsNotNone(stored_record)
        self.assertEqual(stored_record.power_status_sha256, status_ser.sha256)
        self.assertEqual(stored_record.power_manifest_sha256, manifest_ser.sha256)
        self.assertEqual(stored_record.hyp_id, "HYP-G21-001")

        # API exposes both legacy_verdict and ordered stage_records without cutover.
        with urlopen(f"http://127.0.0.1:{self.port}/api/rd/hypotheses") as resp:
            body = json.loads(resp.read().decode("utf-8"))
        by_id = {h["hyp_id"]: h for h in body["hypotheses"]}
        self.assertEqual(by_id["HYP-HIST-001"]["legacy_verdict"], "PASS")
        self.assertEqual(by_id["HYP-HIST-001"]["stage_records"], [])
        self.assertEqual(by_id["HYP-G21-001"]["legacy_verdict"], "PASS")
        self.assertEqual(len(by_id["HYP-G21-001"]["stage_records"]), 1)
        api_record = by_id["HYP-G21-001"]["stage_records"][0]
        self.assertEqual(api_record["run_id"], "RUN-PROSP-001")
        self.assertEqual(api_record["stage_disposition"], "PASS_PROVISIONAL")
        self.assertEqual(api_record["power_status_sha256"], status_ser.sha256)
        self.assertEqual(api_record["power_manifest_sha256"], manifest_ser.sha256)

        # Parity passes even though legacy_verdict is PASS and prospective Gate v3 is PASS_PROVISIONAL.
        parity = check_stage3_record_parity(
            record,
            gate_input=gate_inp,
            claimed_status_bytes=status_ser.content,
            claimed_status_sha256=status_ser.sha256,
            manifest_bytes=manifest_ser.content,
            manifest_sha256=manifest_ser.sha256,
            episode_groups=groups,
            episode_estimate=estimate,
        )
        self.assertTrue(parity.parity_ok, parity.mismatches)
        self.assertEqual(parity.recomputed_gate_verdict, "PASS_PROVISIONAL")

    def test_collision_under_same_key_fails_closed_in_storage_and_api(self) -> None:
        self.repo.upsert_hypothesis(
            RDHypothesis(
                hyp_id="HYP-G21-002",
                title="Collision Hypothesis",
                family="structural_carry",
                tier=RiskTier.CARRY_INCOME,
                stage="first_window",
                payer_mechanism="Collision payer",
                data_route="Fixture",
                guardrail="Guardrail",
                expected_trades=200,
                verdict=Verdict.PASS,
            )
        )
        record, *_ = _prospective_stage3_bundle(
            hyp_id="HYP-G21-002",
            run_id="RUN-COLLIDE-001",
            lcb95=155,
            ucb95=175,
        )
        self.assertEqual(self.repo.insert_stage_record(record), "created")
        # Identical resubmission is idempotent.
        self.assertEqual(self.repo.insert_stage_record(record), "idempotent")

        # Conflicting content under the same (hyp_id, stage, run_id) fails closed.
        conflicting = HypothesisStageRecord(
            **{
                **record.__dict__,
                "stage_disposition": "PASS_FRAGILE",
            }
        )
        with self.assertRaises(StageRecordConflictError):
            self.repo.insert_stage_record(conflicting)

        # API POST /api/rd/stage_records returns 200 on idempotent and 409 on conflict.
        req_idemp = Request(
            f"http://127.0.0.1:{self.port}/api/rd/stage_records",
            data=json.dumps(record.__dict__).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urlopen(req_idemp) as resp:
            self.assertEqual(resp.status, 200)

        req_conflict = Request(
            f"http://127.0.0.1:{self.port}/api/rd/stage_records",
            data=json.dumps(conflicting.__dict__).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with self.assertRaises(HTTPError) as ctx:
            urlopen(req_conflict)
        self.assertEqual(ctx.exception.code, 409)

    def test_stage_record_write_rejects_non_stage3_and_mismatched_status(self) -> None:
        record, *_ = _prospective_stage3_bundle(
            hyp_id="HYP-G21-005",
            run_id="RUN-WRITE-001",
            lcb95=155,
            ucb95=175,
        )

        def post(candidate: HypothesisStageRecord) -> None:
            req = Request(
                f"http://127.0.0.1:{self.port}/api/rd/stage_records",
                data=json.dumps(candidate.__dict__).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            urlopen(req)

        with self.assertRaises(HTTPError) as wrong_stage:
            post(replace(record, stage="paper", run_id="RUN-PAPER-001"))
        self.assertEqual(wrong_stage.exception.code, 400)
        self.assertIsNone(self.repo.get_stage_record(record.hyp_id, "paper", "RUN-PAPER-001"))

        tampered = replace(
            record,
            power_status={**record.power_status, "status": "NOT_MET"},
        )
        with self.assertRaises(HTTPError) as bad_status:
            post(tampered)
        self.assertEqual(bad_status.exception.code, 400)
        self.assertIsNone(
            self.repo.get_stage_record(record.hyp_id, record.stage, record.run_id)
        )

    def test_stage_records_are_append_only_in_store(self) -> None:
        record, *_ = _prospective_stage3_bundle(
            hyp_id="HYP-G21-004",
            run_id="RUN-IMMUTABLE-001",
            lcb95=155,
            ucb95=175,
        )
        self.assertEqual(self.repo.insert_stage_record(record), "created")
        with self.assertRaises(sqlite3.DatabaseError):
            self.conn.execute(
                "UPDATE hypothesis_stage_records SET stage_disposition = 'FAIL_NULL' WHERE hyp_id = ?",
                (record.hyp_id,),
            )
            self.conn.commit()
        self.conn.rollback()
        with self.assertRaises(sqlite3.DatabaseError):
            self.conn.execute(
                "DELETE FROM hypothesis_stage_records WHERE hyp_id = ?",
                (record.hyp_id,),
            )
            self.conn.commit()
        self.conn.rollback()
        stored = self.repo.get_stage_record(record.hyp_id, record.stage, record.run_id)
        self.assertIsNotNone(stored)
        self.assertEqual(stored.stage_disposition, record.stage_disposition)

    def test_parity_checker_catches_tampered_hash_status_tally_and_rows(self) -> None:
        record, gate_inp, groups, estimate, status_ser, manifest_ser = _prospective_stage3_bundle(
            hyp_id="HYP-G21-003",
            run_id="RUN-PARITY-001",
            lcb95=155,
            ucb95=175,
        )
        clean = check_stage3_record_parity(
            record,
            gate_input=gate_inp,
            claimed_status_bytes=status_ser.content,
            claimed_status_sha256=status_ser.sha256,
            manifest_bytes=manifest_ser.content,
            manifest_sha256=manifest_ser.sha256,
            episode_groups=groups,
            episode_estimate=estimate,
        )
        self.assertTrue(clean.parity_ok, clean.mismatches)

        def check(candidate: HypothesisStageRecord):
            return check_stage3_record_parity(
                candidate,
                gate_input=gate_inp,
                claimed_status_bytes=status_ser.content,
                claimed_status_sha256=status_ser.sha256,
                manifest_bytes=manifest_ser.content,
                manifest_sha256=manifest_ser.sha256,
                episode_groups=groups,
                episode_estimate=estimate,
            )

        # Plant 1: tampered artifact hash in projected record.
        bad_hash = check(replace(record, power_status_sha256="0" * 64))
        self.assertFalse(bad_hash.parity_ok)
        self.assertTrue(any("power_status_sha256" in m for m in bad_hash.mismatches))

        # Plant 2: changed tally in projected record.
        bad_tally = check(replace(record, binding_total=9))
        self.assertFalse(bad_tally.parity_ok)
        self.assertTrue(any("tally" in m for m in bad_tally.mismatches))

        # Plant 3: changed embedded power_status payload while hashes stay clean.
        bad_status = check(
            replace(
                record,
                power_status={**record.power_status, "status": "NOT_MET"},
            )
        )
        self.assertFalse(bad_status.parity_ok)
        self.assertTrue(any("power_status does not match" in m for m in bad_status.mismatches))

        # Plant 4: swap two gate outcomes without changing the number of rows.
        swapped_rows = [dict(row) for row in record.gate_rows]
        true_row = next(row for row in swapped_rows if row["passed"])
        false_row = next(row for row in swapped_rows if not row["passed"])
        true_row["passed"] = False
        false_row["passed"] = True
        bad_rows = check(replace(record, gate_rows=swapped_rows))
        self.assertFalse(bad_rows.parity_ok)
        self.assertTrue(any("gate row" in m for m in bad_rows.mismatches))


if __name__ == "__main__":
    unittest.main()
