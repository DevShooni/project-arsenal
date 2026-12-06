"""Repository layer for reading and persisting Pearleye portfolio and research state."""

import json
import re
import sqlite3
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from pearleye.domain.enums import (
    ExecutionMode,
    GovernorState,
    IncomeCategory,
    LifecycleStage,
    LEGACY_RESEARCH_STAGE_MAP,
    RiskTier,
    Verdict,
    canonical_research_stage,
)
from pearleye.domain.models import (
    FillRecord,
    GovernorTransition,
    IncomeEntry,
    PortfolioSnapshot,
    RDHypothesis,
    SleeveDefinition,
    utc_now_iso,
)


def _bool_to_int(value: Optional[bool]) -> Optional[int]:
    if value is None:
        return None
    return 1 if value else 0


def _int_to_bool(value: Optional[int]) -> Optional[bool]:
    if value is None:
        return None
    return bool(value)


_SHA256_HEX = re.compile(r"^[0-9a-f]{64}$")
STAGE_RECORD_STAGES = (
    "first_window",
    "placebo_fragility",
    "second_window",
    "paper",
    "admission",
)


class StageRecordConflictError(ValueError):
    """Raised when an occupied (hyp_id, stage, run_id) key receives different content."""


@dataclass(frozen=True)
class HypothesisStageRecord:
    """Immutable G21 per-stage verdict and evidence projection record.

    Key resolution (AG-012 vs AG-015 §6): keyed by (hyp_id, stage, run_id)
    with first_window stored as a field on Stage 3 records.
    """

    hyp_id: str
    stage: str
    run_id: str
    first_window: str
    pass_id: str
    preregistration_id: str
    attempt_id: str
    gate_version: str
    stage_disposition: str
    research_verdict: Optional[str]
    binding_passed: int
    binding_total: int
    gate_rows: List[Dict[str, Any]]
    power_status: Dict[str, Any]
    power_status_sha256: str
    power_manifest_sha256: str
    evidence_artifacts: List[Dict[str, Any]]
    amendment_ref: str = ""
    created_at: str = field(default_factory=utc_now_iso)

    def canonical_payload(self) -> Dict[str, Any]:
        # created_at is insertion metadata, not adjudication content. It is
        # excluded so an identical resubmission without a timestamp is idempotent.
        return {
            "hyp_id": self.hyp_id,
            "stage": self.stage,
            "run_id": self.run_id,
            "first_window": self.first_window,
            "pass_id": self.pass_id,
            "preregistration_id": self.preregistration_id,
            "attempt_id": self.attempt_id,
            "gate_version": self.gate_version,
            "stage_disposition": self.stage_disposition,
            "research_verdict": self.research_verdict,
            "binding_passed": self.binding_passed,
            "binding_total": self.binding_total,
            "gate_rows": self.gate_rows,
            "power_status": self.power_status,
            "power_status_sha256": self.power_status_sha256,
            "power_manifest_sha256": self.power_manifest_sha256,
            "evidence_artifacts": self.evidence_artifacts,
            "amendment_ref": self.amendment_ref,
        }


class PearleyeRepository:
    """Data access object backed by SQLite."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn

    def upsert_sleeve(self, sleeve: SleeveDefinition) -> None:
        """Insert or update a strategy sleeve record."""
        self.conn.execute(
            """
            INSERT INTO sleeves (
                sleeve_id, name, tier, stage, target_capital_weight, max_drawdown_pct,
                description, grade, verdict, t_stat, sharpe, return_pct, trade_count,
                placebo_void, gate_score, source_ref, governor_state, governor_scale, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(sleeve_id) DO UPDATE SET
                name=excluded.name,
                tier=excluded.tier,
                stage=excluded.stage,
                target_capital_weight=excluded.target_capital_weight,
                max_drawdown_pct=excluded.max_drawdown_pct,
                description=excluded.description,
                grade=excluded.grade,
                verdict=excluded.verdict,
                t_stat=excluded.t_stat,
                sharpe=excluded.sharpe,
                return_pct=excluded.return_pct,
                trade_count=excluded.trade_count,
                placebo_void=excluded.placebo_void,
                gate_score=excluded.gate_score,
                source_ref=excluded.source_ref,
                governor_state=excluded.governor_state,
                governor_scale=excluded.governor_scale,
                updated_at=excluded.updated_at
            """,
            (
                sleeve.sleeve_id,
                sleeve.name,
                sleeve.tier.value,
                sleeve.stage.value,
                sleeve.target_capital_weight,
                sleeve.max_drawdown_pct,
                sleeve.description,
                sleeve.grade,
                sleeve.verdict.value,
                sleeve.t_stat,
                sleeve.sharpe,
                sleeve.return_pct,
                sleeve.trade_count,
                _bool_to_int(sleeve.placebo_void),
                sleeve.gate_score,
                sleeve.source_ref,
                sleeve.governor_state.value,
                sleeve.governor_scale,
                sleeve.updated_at,
            ),
        )
        self.conn.commit()

    def list_sleeves(self, stage: Optional[LifecycleStage] = None) -> List[SleeveDefinition]:
        """Return all registered sleeves, optionally filtered by lifecycle stage."""
        if stage is not None:
            rows = self.conn.execute(
                "SELECT * FROM sleeves WHERE stage = ? ORDER BY target_capital_weight DESC, sleeve_id",
                (stage.value,),
            ).fetchall()
        else:
            rows = self.conn.execute(
                "SELECT * FROM sleeves ORDER BY target_capital_weight DESC, sleeve_id"
            ).fetchall()
        return [self._row_to_sleeve(r) for r in rows]

    def get_sleeve(self, sleeve_id: str) -> Optional[SleeveDefinition]:
        """Fetch a single sleeve by ID."""
        row = self.conn.execute(
            "SELECT * FROM sleeves WHERE sleeve_id = ?", (sleeve_id,)
        ).fetchone()
        return self._row_to_sleeve(row) if row else None

    def update_sleeve_stage(self, sleeve_id: str, stage: LifecycleStage) -> bool:
        """Promote or retire a sleeve by updating its lifecycle stage."""
        cur = self.conn.execute(
            "UPDATE sleeves SET stage = ?, updated_at = ? WHERE sleeve_id = ?",
            (stage.value, utc_now_iso(), sleeve_id),
        )
        self.conn.commit()
        return cur.rowcount > 0

    def update_sleeve_governor(
        self, sleeve_id: str, state: GovernorState, scale: float
    ) -> None:
        """Persist updated governor state and allocation scale for a sleeve."""
        self.conn.execute(
            "UPDATE sleeves SET governor_state = ?, governor_scale = ?, updated_at = ? WHERE sleeve_id = ?",
            (state.value, scale, utc_now_iso(), sleeve_id),
        )
        self.conn.commit()

    def upsert_research_test(self, test: Dict[str, Any]) -> None:
        """Insert or update a research test entry in the ledger."""
        self.conn.execute(
            """
            INSERT INTO research_tests (
                test_id, title, family, tier, stage, grade, verdict, gate_score,
                return_pct, t_stat, max_drawdown_pct, trade_count, placebo_void,
                fragility, reason, source_ref, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(test_id) DO UPDATE SET
                title=excluded.title,
                family=excluded.family,
                tier=excluded.tier,
                stage=excluded.stage,
                grade=excluded.grade,
                verdict=excluded.verdict,
                gate_score=excluded.gate_score,
                return_pct=excluded.return_pct,
                t_stat=excluded.t_stat,
                max_drawdown_pct=excluded.max_drawdown_pct,
                trade_count=excluded.trade_count,
                placebo_void=excluded.placebo_void,
                fragility=excluded.fragility,
                reason=excluded.reason,
                source_ref=excluded.source_ref,
                updated_at=excluded.updated_at
            """,
            (
                test["test_id"],
                test.get("title", test["test_id"]),
                test.get("family", "unknown"),
                test.get("tier", RiskTier.TACTICAL_ALPHA.value),
                test.get("stage", LifecycleStage.BACKTESTED.value),
                test.get("grade", "UNGRADED"),
                test.get("verdict", Verdict.PENDING.value),
                test.get("gate_score", ""),
                test.get("return_pct"),
                test.get("t_stat"),
                test.get("max_drawdown_pct"),
                int(test.get("trade_count") or 0),
                _bool_to_int(test.get("placebo_void")),
                test.get("fragility"),
                test.get("reason", ""),
                test.get("source_ref", ""),
                test.get("updated_at", utc_now_iso()),
            ),
        )
        self.conn.commit()

    def list_research_tests(
        self,
        grade: Optional[str] = None,
        verdict: Optional[str] = None,
        family: Optional[str] = None,
        limit: int = 200,
    ) -> List[Dict[str, Any]]:
        """Query the research test ledger with optional filters."""
        clauses: List[str] = []
        params: List[Any] = []
        if grade:
            clauses.append("grade = ?")
            params.append(grade)
        if verdict:
            clauses.append("verdict = ?")
            params.append(verdict)
        if family:
            clauses.append("family = ?")
            params.append(family)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        sql = f"SELECT * FROM research_tests {where} ORDER BY test_id DESC LIMIT ?"
        params.append(limit)
        rows = self.conn.execute(sql, params).fetchall()
        result: List[Dict[str, Any]] = []
        for r in rows:
            item = dict(r)
            item["placebo_void"] = _int_to_bool(item.get("placebo_void"))
            result.append(item)
        return result

    def get_research_test(self, test_id: str) -> Optional[Dict[str, Any]]:
        """Fetch a single research test record by ID."""
        row = self.conn.execute(
            "SELECT * FROM research_tests WHERE test_id = ?", (test_id,)
        ).fetchone()
        if not row:
            return None
        item = dict(row)
        item["placebo_void"] = _int_to_bool(item.get("placebo_void"))
        return item

    def research_summary(self) -> Dict[str, Any]:
        """Compute aggregate counts across grades and verdicts in the research ledger."""
        total = self.conn.execute("SELECT COUNT(*) FROM research_tests").fetchone()[0]
        grade_rows = self.conn.execute(
            "SELECT grade, COUNT(*) AS cnt FROM research_tests GROUP BY grade"
        ).fetchall()
        verdict_rows = self.conn.execute(
            "SELECT verdict, COUNT(*) AS cnt FROM research_tests GROUP BY verdict"
        ).fetchall()
        return {
            "total": total,
            "by_grade": {r["grade"]: r["cnt"] for r in grade_rows},
            "by_verdict": {r["verdict"]: r["cnt"] for r in verdict_rows},
        }

    def record_snapshot(self, snap: PortfolioSnapshot) -> None:
        """Persist a portfolio valuation snapshot."""
        self.conn.execute(
            """
            INSERT INTO portfolio_snapshots (
                timestamp, total_equity, cash_balance, invested_notional,
                gross_exposure_pct, net_exposure_pct, realized_income_total,
                unrealized_pnl, drawdown_pct, monthly_income_run_rate,
                mode, positions_json, sleeve_equities_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                snap.timestamp,
                snap.total_equity,
                snap.cash_balance,
                snap.invested_notional,
                snap.gross_exposure_pct,
                snap.net_exposure_pct,
                snap.realized_income_total,
                snap.unrealized_pnl,
                snap.drawdown_pct,
                snap.monthly_income_run_rate,
                snap.mode.value,
                json.dumps(snap.positions),
                json.dumps(snap.sleeve_equities),
            ),
        )
        self.conn.commit()

    def list_snapshots(self, limit: int = 120) -> List[PortfolioSnapshot]:
        """Return recent portfolio snapshots ordered oldest-to-newest."""
        rows = self.conn.execute(
            "SELECT * FROM portfolio_snapshots ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
        out: List[PortfolioSnapshot] = []
        for r in reversed(rows):
            out.append(
                PortfolioSnapshot(
                    timestamp=r["timestamp"],
                    total_equity=r["total_equity"],
                    cash_balance=r["cash_balance"],
                    invested_notional=r["invested_notional"],
                    gross_exposure_pct=r["gross_exposure_pct"],
                    net_exposure_pct=r["net_exposure_pct"],
                    realized_income_total=r["realized_income_total"],
                    unrealized_pnl=r["unrealized_pnl"],
                    drawdown_pct=r["drawdown_pct"],
                    monthly_income_run_rate=r["monthly_income_run_rate"],
                    mode=ExecutionMode(r["mode"]),
                    positions=json.loads(r["positions_json"]),
                    sleeve_equities=json.loads(r["sleeve_equities_json"]),
                )
            )
        return out

    def latest_snapshot(self) -> Optional[PortfolioSnapshot]:
        """Return the most recent portfolio snapshot, if any."""
        snaps = self.list_snapshots(limit=1)
        return snaps[-1] if snaps else None

    def record_fill(self, fill: FillRecord) -> None:
        """Persist an executed broker fill."""
        self.conn.execute(
            """
            INSERT OR REPLACE INTO fills (
                order_id, timestamp, symbol, side, quantity,
                fill_price, notional, fee, slippage_cost, mode
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                fill.order_id,
                fill.timestamp,
                fill.symbol,
                fill.side,
                fill.quantity,
                fill.fill_price,
                fill.notional,
                fill.fee,
                fill.slippage_cost,
                fill.mode.value,
            ),
        )
        self.conn.commit()

    def list_fills(self, limit: int = 50) -> List[FillRecord]:
        """Return recent fills newest-first."""
        rows = self.conn.execute(
            "SELECT * FROM fills ORDER BY timestamp DESC, order_id DESC LIMIT ?", (limit,)
        ).fetchall()
        return [
            FillRecord(
                order_id=r["order_id"],
                timestamp=r["timestamp"],
                symbol=r["symbol"],
                side=r["side"],
                quantity=r["quantity"],
                fill_price=r["fill_price"],
                notional=r["notional"],
                fee=r["fee"],
                slippage_cost=r["slippage_cost"],
                mode=ExecutionMode(r["mode"]),
            )
            for r in rows
        ]

    def record_income(self, entry: IncomeEntry) -> None:
        """Persist a realized income or cost entry."""
        self.conn.execute(
            """
            INSERT INTO income_entries (timestamp, sleeve_id, category, amount, description)
            VALUES (?, ?, ?, ?, ?)
            """,
            (entry.timestamp, entry.sleeve_id, entry.category.value, entry.amount, entry.description),
        )
        self.conn.commit()

    def income_breakdown(self) -> Dict[str, Any]:
        """Return realized income totals by category and sleeve plus recent ledger items."""
        cat_rows = self.conn.execute(
            "SELECT category, SUM(amount) AS total FROM income_entries GROUP BY category"
        ).fetchall()
        sleeve_rows = self.conn.execute(
            "SELECT sleeve_id, SUM(amount) AS total FROM income_entries GROUP BY sleeve_id"
        ).fetchall()
        recent_rows = self.conn.execute(
            "SELECT * FROM income_entries ORDER BY id DESC LIMIT 30"
        ).fetchall()
        total = sum(r["total"] for r in cat_rows)
        return {
            "total": round(total, 2),
            "by_category": {r["category"]: round(r["total"], 2) for r in cat_rows},
            "by_sleeve": {r["sleeve_id"]: round(r["total"], 2) for r in sleeve_rows},
            "recent": [dict(r) for r in recent_rows],
        }

    def record_governor_event(self, event: GovernorTransition) -> None:
        """Persist a governor state transition."""
        self.conn.execute(
            """
            INSERT INTO governor_events (
                timestamp, sleeve_id, from_state, to_state, scale, reason, metrics_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                event.timestamp,
                event.sleeve_id,
                event.from_state.value,
                event.to_state.value,
                event.scale,
                event.reason,
                json.dumps(event.metrics),
            ),
        )
        self.conn.commit()

    def list_governor_events(self, limit: int = 40) -> List[Dict[str, Any]]:
        """Return recent governor transitions newest-first."""
        rows = self.conn.execute(
            "SELECT * FROM governor_events ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
        out = []
        for r in rows:
            item = dict(r)
            item["metrics"] = json.loads(item.pop("metrics_json"))
            out.append(item)
        return out

    def record_alert(self, level: str, source: str, message: str) -> None:
        """Persist a system alert."""
        self.conn.execute(
            "INSERT INTO system_alerts (timestamp, level, source, message, resolved) VALUES (?, ?, ?, ?, 0)",
            (utc_now_iso(), level, source, message),
        )
        self.conn.commit()

    def list_alerts(self, include_resolved: bool = False, limit: int = 30) -> List[Dict[str, Any]]:
        """Return system alerts newest-first."""
        where = "" if include_resolved else "WHERE resolved = 0"
        rows = self.conn.execute(
            f"SELECT * FROM system_alerts {where} ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
        return [dict(r) for r in rows]

    def upsert_hypothesis(self, hyp: RDHypothesis) -> None:
        """Insert or update an R&D hypothesis in the pipeline table."""
        self.conn.execute(
            """
            INSERT INTO rd_hypotheses (
                hyp_id, title, family, tier, stage, payer_mechanism, data_route,
                guardrail, expected_trades, expected_monthly_cycles, tail_bounds_defined,
                cost_model, benchmark, assigned_to,
                verdict, t_stat, return_pct, notes, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(hyp_id) DO UPDATE SET
                title=excluded.title,
                family=excluded.family,
                tier=excluded.tier,
                stage=excluded.stage,
                payer_mechanism=excluded.payer_mechanism,
                data_route=excluded.data_route,
                guardrail=excluded.guardrail,
                expected_trades=excluded.expected_trades,
                expected_monthly_cycles=excluded.expected_monthly_cycles,
                tail_bounds_defined=excluded.tail_bounds_defined,
                cost_model=excluded.cost_model,
                benchmark=excluded.benchmark,
                assigned_to=excluded.assigned_to,
                verdict=excluded.verdict,
                t_stat=excluded.t_stat,
                return_pct=excluded.return_pct,
                notes=excluded.notes,
                updated_at=excluded.updated_at
            """,
            (
                hyp.hyp_id,
                hyp.title,
                hyp.family,
                hyp.tier.value,
                canonical_research_stage(hyp.stage),
                hyp.payer_mechanism,
                hyp.data_route,
                hyp.guardrail,
                hyp.expected_trades,
                hyp.expected_monthly_cycles,
                _bool_to_int(hyp.tail_bounds_defined),
                hyp.cost_model,
                hyp.benchmark,
                hyp.assigned_to,
                hyp.verdict.value,
                hyp.t_stat,
                hyp.return_pct,
                hyp.notes,
                hyp.updated_at,
            ),
        )
        self.conn.commit()

    def list_hypotheses(self, stage: Optional[str] = None) -> List[RDHypothesis]:
        """Return R&D hypotheses, optionally filtered by stage."""
        if stage:
            canonical = canonical_research_stage(stage)
            legacy = [old for old, new in LEGACY_RESEARCH_STAGE_MAP.items() if new == canonical]
            candidates = [canonical, *legacy]
            placeholders = ", ".join("?" for _ in candidates)
            rows = self.conn.execute(
                f"SELECT * FROM rd_hypotheses WHERE stage IN ({placeholders}) ORDER BY updated_at DESC, hyp_id",
                candidates,
            ).fetchall()
        else:
            rows = self.conn.execute(
                "SELECT * FROM rd_hypotheses ORDER BY updated_at DESC, hyp_id"
            ).fetchall()
        return [self._row_to_hypothesis(r) for r in rows]

    def get_hypothesis(self, hyp_id: str) -> Optional[RDHypothesis]:
        """Fetch one R&D hypothesis by ID."""
        row = self.conn.execute(
            "SELECT * FROM rd_hypotheses WHERE hyp_id = ?", (hyp_id,)
        ).fetchone()
        return self._row_to_hypothesis(row) if row else None

    @staticmethod
    def _row_to_hypothesis(row: sqlite3.Row) -> RDHypothesis:
        return RDHypothesis(
            hyp_id=row["hyp_id"],
            title=row["title"],
            family=row["family"],
            tier=RiskTier(row["tier"]),
            stage=canonical_research_stage(row["stage"]),
            payer_mechanism=row["payer_mechanism"],
            data_route=row["data_route"],
            guardrail=row["guardrail"],
            expected_trades=row["expected_trades"],
            expected_monthly_cycles=row["expected_monthly_cycles"],
            tail_bounds_defined=bool(row["tail_bounds_defined"]),
            cost_model=row["cost_model"],
            benchmark=row["benchmark"],
            assigned_to=row["assigned_to"],
            verdict=Verdict(row["verdict"]),
            t_stat=row["t_stat"],
            return_pct=row["return_pct"],
            notes=row["notes"],
            updated_at=row["updated_at"],
        )

    @staticmethod
    def _row_to_sleeve(row: sqlite3.Row) -> SleeveDefinition:
        return SleeveDefinition(
            sleeve_id=row["sleeve_id"],
            name=row["name"],
            tier=RiskTier(row["tier"]),
            stage=LifecycleStage(row["stage"]),
            target_capital_weight=row["target_capital_weight"],
            max_drawdown_pct=row["max_drawdown_pct"],
            description=row["description"],
            grade=row["grade"],
            verdict=Verdict(row["verdict"]),
            t_stat=row["t_stat"],
            sharpe=row["sharpe"],
            return_pct=row["return_pct"],
            trade_count=row["trade_count"],
            placebo_void=_int_to_bool(row["placebo_void"]),
            gate_score=row["gate_score"],
            source_ref=row["source_ref"],
            governor_state=GovernorState(row["governor_state"]),
            governor_scale=row["governor_scale"],
            updated_at=row["updated_at"],
        )

    def insert_stage_record(self, record: HypothesisStageRecord) -> str:
        """Append-only insert for (hyp_id, stage, run_id); idempotent or fail-closed conflict."""
        key = (record.hyp_id, record.stage, record.run_id)
        if any(not item or not str(item).strip() for item in key):
            raise ValueError("stage record requires a complete (hyp_id, stage, run_id) key")

        # Occupied keys fail closed before any new row is considered.
        existing = self.get_stage_record(record.hyp_id, record.stage, record.run_id)
        if existing is not None:
            if json.dumps(existing.canonical_payload(), sort_keys=True) == json.dumps(
                record.canonical_payload(), sort_keys=True
            ):
                return "idempotent"
            raise StageRecordConflictError(
                f"conflict under occupied key ({record.hyp_id}, {record.stage}, {record.run_id})"
            )

        required = (
            record.pass_id,
            record.preregistration_id,
            record.attempt_id,
            record.gate_version,
            record.stage_disposition,
            record.power_status_sha256,
            record.power_manifest_sha256,
        )
        if any(not item or not str(item).strip() for item in required):
            raise ValueError("stage record requires complete D2 identity, gate_version, and artifact hashes")
        if record.stage not in STAGE_RECORD_STAGES:
            raise ValueError(f"unknown stage record stage {record.stage!r}")
        if record.stage == "first_window" and not record.first_window.strip():
            raise ValueError("Stage 3 record requires a non-empty first_window field")
        if not _SHA256_HEX.match(record.power_status_sha256 or ""):
            raise ValueError("power_status_sha256 must be a lowercase 64-character SHA-256 digest")
        if not _SHA256_HEX.match(record.power_manifest_sha256 or ""):
            raise ValueError("power_manifest_sha256 must be a lowercase 64-character SHA-256 digest")
        if not isinstance(record.power_status, dict) or not record.power_status:
            raise ValueError("stage record requires the run-linked power_status artifact")
        if not isinstance(record.gate_rows, list) or len(record.gate_rows) != 9:
            raise ValueError("stage record requires the nine-row gate evaluation")
        for row in record.gate_rows:
            if not isinstance(row, dict) or not str(row.get("name", "")).strip():
                raise ValueError("each gate row requires a non-empty name")
            if "power" in str(row.get("name", "")).lower():
                raise ValueError("power cannot be represented as a gate row")
            if not isinstance(row.get("passed"), bool):
                raise ValueError("each gate row requires a boolean passed flag")
        if record.binding_total <= 0 or not 0 <= record.binding_passed <= record.binding_total:
            raise ValueError("binding tally must satisfy 0 <= binding_passed <= binding_total")
        if not isinstance(record.evidence_artifacts, list) or not record.evidence_artifacts:
            raise ValueError("stage record requires linked evidence_artifacts")
        seen_artifact_ids = set()
        for ref in record.evidence_artifacts:
            if not isinstance(ref, dict) or not str(ref.get("artifact_id", "")).strip():
                raise ValueError("each evidence artifact requires a non-empty artifact_id")
            if not _SHA256_HEX.match(str(ref.get("sha256", ""))):
                raise ValueError("each evidence artifact requires a lowercase 64-character SHA-256 digest")
            artifact_id = str(ref["artifact_id"])
            if artifact_id in seen_artifact_ids:
                raise ValueError(f"duplicate evidence artifact reference {artifact_id!r}")
            seen_artifact_ids.add(artifact_id)

        try:
            self.conn.execute(
                """
                INSERT INTO hypothesis_stage_records (
                    hyp_id, stage, run_id, first_window, pass_id, preregistration_id,
                    attempt_id, gate_version, stage_disposition, research_verdict,
                    binding_passed, binding_total, gate_rows_json, power_status_json,
                    power_status_sha256, power_manifest_sha256, evidence_artifacts_json,
                    amendment_ref, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record.hyp_id,
                    record.stage,
                    record.run_id,
                    record.first_window,
                    record.pass_id,
                    record.preregistration_id,
                    record.attempt_id,
                    record.gate_version,
                    record.stage_disposition,
                    record.research_verdict,
                    record.binding_passed,
                    record.binding_total,
                    json.dumps(record.gate_rows, sort_keys=True),
                    json.dumps(record.power_status, sort_keys=True),
                    record.power_status_sha256,
                    record.power_manifest_sha256,
                    json.dumps(record.evidence_artifacts, sort_keys=True),
                    record.amendment_ref,
                    record.created_at,
                ),
            )
            self.conn.commit()
        except sqlite3.IntegrityError as exc:
            self.conn.rollback()
            raise StageRecordConflictError(
                f"conflict under occupied key ({record.hyp_id}, {record.stage}, {record.run_id})"
            ) from exc
        return "created"

    def get_stage_record(
        self, hyp_id: str, stage: str, run_id: str
    ) -> Optional[HypothesisStageRecord]:
        row = self.conn.execute(
            """
            SELECT * FROM hypothesis_stage_records
            WHERE hyp_id = ? AND stage = ? AND run_id = ?
            """,
            (hyp_id, stage, run_id),
        ).fetchone()
        return self._row_to_stage_record(row) if row else None

    def list_stage_records(
        self, *, hyp_id: Optional[str] = None, stage: Optional[str] = None
    ) -> List[HypothesisStageRecord]:
        clauses: List[str] = []
        params: List[Any] = []
        if hyp_id:
            clauses.append("hyp_id = ?")
            params.append(hyp_id)
        if stage:
            clauses.append("stage = ?")
            params.append(stage)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        rows = self.conn.execute(
            f"""
            SELECT * FROM hypothesis_stage_records
            {where}
            ORDER BY pass_id ASC, stage ASC, run_id ASC, created_at ASC
            """,
            params,
        ).fetchall()
        return [self._row_to_stage_record(r) for r in rows]

    @staticmethod
    def _row_to_stage_record(row: sqlite3.Row) -> HypothesisStageRecord:
        return HypothesisStageRecord(
            hyp_id=row["hyp_id"],
            stage=row["stage"],
            run_id=row["run_id"],
            first_window=row["first_window"],
            pass_id=row["pass_id"],
            preregistration_id=row["preregistration_id"],
            attempt_id=row["attempt_id"],
            gate_version=row["gate_version"],
            stage_disposition=row["stage_disposition"],
            research_verdict=row["research_verdict"],
            binding_passed=row["binding_passed"],
            binding_total=row["binding_total"],
            gate_rows=json.loads(row["gate_rows_json"]),
            power_status=json.loads(row["power_status_json"]),
            power_status_sha256=row["power_status_sha256"],
            power_manifest_sha256=row["power_manifest_sha256"],
            evidence_artifacts=json.loads(row["evidence_artifacts_json"]),
            amendment_ref=row["amendment_ref"],
            created_at=row["created_at"],
        )
