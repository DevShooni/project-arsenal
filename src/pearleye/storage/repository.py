"""Repository layer for reading and persisting Pearleye portfolio and research state."""

import json
import sqlite3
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
