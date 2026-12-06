"""HTTP REST API and modular frontend dashboard server for Pearleye."""

import hashlib
import json
from dataclasses import asdict
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, Optional
from urllib.parse import parse_qs, urlparse

from pearleye.desk import build_next_look, dry_run_governor, score_ruler_scratch
from pearleye.domain.enums import LifecycleStage, ResearchStage, RiskTier, Verdict
from pearleye.domain.models import MarketSnapshot, utc_now_iso
from pearleye.orchestrator.engine import PortfolioOrchestrator
from pearleye.research.power.contracts import canonical_json_bytes
from pearleye.research.rd_pipeline import (
    CLOSED_FAMILIES,
    RD_STAGES,
    RD_STAGE_DETAILS,
    RDHypothesis,
    check_closed_family_guardrail,
    render_quant_ai_prompt,
    validate_stage_transition,
)
from pearleye.risk.governor import SleeveRiskMetrics
from pearleye.storage.repository import (
    HypothesisStageRecord,
    PearleyeRepository,
    StageRecordConflictError,
)

STATIC_DIR = Path(__file__).resolve().parent / "static"

MIME_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
}


class PearleyeAppContext:
    """Shared application services exposed to HTTP handlers."""

    def __init__(
        self,
        repo: PearleyeRepository,
        orchestrator: PortfolioOrchestrator,
        demo_mode: bool = False,
        demo_manifest: Optional[Dict[str, Any]] = None,
        replay_mode: bool = False,
        replay_numbers: Optional[Dict[str, Any]] = None,
    ) -> None:
        self.repo = repo
        self.orchestrator = orchestrator
        self.demo_mode = demo_mode
        self.demo_manifest = demo_manifest or {}
        self.replay_mode = replay_mode
        self.replay_numbers = replay_numbers


def build_overview_payload(ctx: PearleyeAppContext) -> Dict[str, Any]:
    """Assemble overview dashboard metrics from repository state."""
    latest = ctx.repo.latest_snapshot()
    snapshots = ctx.repo.list_snapshots(limit=90)
    sleeves = ctx.repo.list_sleeves()
    income = ctx.repo.income_breakdown()
    research = ctx.repo.research_summary()
    hypotheses = ctx.repo.list_hypotheses()
    alerts = ctx.repo.list_alerts(include_resolved=False, limit=10)

    active_sleeves = [
        s for s in sleeves if s.stage in {LifecycleStage.PAPER_SHADOW, LifecycleStage.LIVE_ACTIVE}
    ]
    testing_sleeves = [
        s for s in sleeves if s.stage in {
            LifecycleStage.IDEATION,
            LifecycleStage.PREREGISTERED,
            LifecycleStage.BACKTESTED,
            LifecycleStage.GAUNTLET_QUEUE,
        }
    ]

    tier_weights: Dict[str, float] = {}
    for s in active_sleeves:
        eff = round(s.target_capital_weight * s.governor_scale * 100.0, 2)
        tier_weights[s.tier.value] = round(tier_weights.get(s.tier.value, 0.0) + eff, 2)

    rd_by_stage: Dict[str, int] = {}
    for h in hypotheses:
        rd_by_stage[h.stage] = rd_by_stage.get(h.stage, 0) + 1

    portfolio = asdict(latest) if latest else {
        "total_equity": ctx.orchestrator.config.portfolio.initial_capital,
        "cash_balance": ctx.orchestrator.config.portfolio.initial_capital,
        "invested_notional": 0.0,
        "gross_exposure_pct": 0.0,
        "net_exposure_pct": 0.0,
        "realized_income_total": income["total"],
        "unrealized_pnl": 0.0,
        "drawdown_pct": 0.0,
        "monthly_income_run_rate": 0.0,
        "positions": {},
        "sleeve_equities": {},
    }

    return {
        "as_of": latest.timestamp if latest else utc_now_iso(),
        "execution_mode": ctx.orchestrator.config.portfolio.execution_mode.value,
        "allow_live_trading": ctx.orchestrator.config.portfolio.allow_live_trading,
        "demo_mode": ctx.demo_mode,
        "run_label": "DEMO — PLUMBING ONLY" if ctx.demo_mode else None,
        "demo_run_id": ctx.demo_manifest.get("run_id") if ctx.demo_mode else None,
        "demo_notice": (
            "SYNTHETIC INPUTS · SIMULATED FILLS · NO BROKER · NO RESEARCH VERDICT · "
            "K1–K7 NOT WIRED · VOL IS AN SPY PROXY"
            if ctx.demo_mode else None
        ),
        "replay_mode": ctx.replay_mode,
        "replay_notice": (
            "HISTORICAL FINISHED BACKTEST · NOT LIVE · NOT PAPER · NO RUNNING BOOK · NO NEW RESULT"
            if ctx.replay_mode else None
        ),
        "portfolio": portfolio,
        "income": {
            "total": income["total"],
            "by_category": income["by_category"],
            "by_sleeve": income["by_sleeve"],
        },
        "tier_allocation_pct": tier_weights,
        "counts": {
            "sleeves_total": len(sleeves),
            "sleeves_active": len(active_sleeves),
            "sleeves_in_testing": len(testing_sleeves),
            "research_tests": research["total"],
            "research_by_grade": research["by_grade"],
            "research_by_verdict": research["by_verdict"],
            "rd_hypotheses": len(hypotheses),
            "rd_by_stage": rd_by_stage,
        },
        "equity_curve": [
            {
                "timestamp": s.timestamp,
                "total_equity": s.total_equity,
                "realized_income_total": s.realized_income_total,
                "drawdown_pct": s.drawdown_pct,
            }
            for s in snapshots
        ],
        "alerts": alerts,
    }


def make_handler(ctx: PearleyeAppContext):
    """Create a ThreadingHTTPServer handler bound to the PearleyeAppContext."""

    class PearleyeHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:
            return

        def _send_json(self, status: int, payload: Any) -> None:
            body = json.dumps(payload, default=str).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _send_static(self, filename: str) -> None:
            file_path = (STATIC_DIR / filename).resolve()
            if not file_path.exists() or file_path.parent != STATIC_DIR.resolve():
                self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Asset not found: {filename}"})
                return
            mime = MIME_TYPES.get(file_path.suffix, "application/octet-stream")
            body = file_path.read_bytes()
            if ctx.demo_mode and filename == "index.html":
                page = body.decode("utf-8")
                page = page.replace(
                    'id="mode-pill" class="pill accent">SIMULATED',
                    'id="mode-pill" class="pill warn">DEMO · SIMULATED',
                )
                page = page.replace(
                    'id="live-lock-pill" class="pill good">LIVE LOCKED',
                    'id="live-lock-pill" class="pill good">BROKER DISABLED',
                )
                page = page.replace('class="demo-banner hidden"', 'class="demo-banner"')
                page = page.replace(
                    'id="tick-btn" class="btn primary"',
                    'id="tick-btn" class="btn primary hidden"',
                )
                page = page.replace(
                    'id="stress-btn" class="btn warn"',
                    'id="stress-btn" class="btn warn hidden"',
                )
                body = page.encode("utf-8")
            elif ctx.replay_mode and filename == "index.html":
                page = body.decode("utf-8")
                page = page.replace(
                    'id="mode-pill" class="pill accent">SIMULATED',
                    'id="mode-pill" class="pill accent">REPLAY',
                )
                page = page.replace(
                    'id="live-lock-pill" class="pill good">LIVE LOCKED',
                    'id="live-lock-pill" class="pill good">NO EXECUTION',
                )
                page = page.replace('class="replay-banner hidden"', 'class="replay-banner"')
                page = page.replace(
                    'id="tick-btn" class="btn primary"',
                    'id="tick-btn" class="btn primary hidden"',
                )
                page = page.replace(
                    'id="stress-btn" class="btn warn"',
                    'id="stress-btn" class="btn warn hidden"',
                )
                page = page.replace('<div class="controls">', '<div class="controls hidden">')
                page = page.replace('<button data-tab="overview">', '<button class="hidden" data-tab="overview">')
                for tab in ("rd", "sleeves", "research", "income", "desk"):
                    page = page.replace(f'<button data-tab="{tab}">', f'<button class="hidden" data-tab="{tab}">')
                page = page.replace('<button class="active" data-tab="overview">', '<button class="hidden" data-tab="overview">')
                page = page.replace('<section id="tab-overview">', '<section id="tab-overview" class="hidden">')
                page = page.replace('<section id="tab-replay" class="hidden">', '<section id="tab-replay">')
                body = page.encode("utf-8")
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _read_json_body(self) -> Dict[str, Any]:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0:
                return {}
            return json.loads(self.rfile.read(length).decode("utf-8"))

        def do_GET(self) -> None:
            parsed = urlparse(self.path)
            path = parsed.path
            qs = parse_qs(parsed.query)

            if path in {"/", "/index.html"}:
                self._send_static("index.html")
                return
            if path in {"/styles.css", "/app.js"}:
                self._send_static(path.lstrip("/"))
                return

            if path == "/api/health":
                self._send_json(HTTPStatus.OK, {"status": "ok", "timestamp": utc_now_iso()})
                return

            if path == "/api/overview":
                self._send_json(HTTPStatus.OK, build_overview_payload(ctx))
                return

            if path == "/api/replay/phase2a":
                if ctx.demo_mode or ctx.replay_numbers is None:
                    self._send_json(HTTPStatus.NOT_FOUND, {"error": "Replay display is unavailable in this profile."})
                    return
                self._send_json(
                    HTTPStatus.OK,
                    {
                        "display_label": "REPLAY — HISTORICAL FINISHED BACKTEST",
                        "source_path": "imports/muse_source_bundle/paper_engine/phase2a_rerun_numbers.json",
                        "numbers": ctx.replay_numbers,
                    },
                )
                return

            if path == "/api/sleeves":
                sleeves = [asdict(s) for s in ctx.repo.list_sleeves()]
                self._send_json(HTTPStatus.OK, {"sleeves": sleeves})
                return

            if path == "/api/income":
                income = ctx.repo.income_breakdown()
                fills = [asdict(f) for f in ctx.repo.list_fills(limit=40)]
                self._send_json(HTTPStatus.OK, {"income": income, "fills": fills})
                return

            if path == "/api/governor-events":
                events = ctx.repo.list_governor_events(limit=50)
                self._send_json(HTTPStatus.OK, {"events": events})
                return

            if path == "/api/tests":
                grade = qs.get("grade", [None])[0] or None
                verdict = qs.get("verdict", [None])[0] or None
                family = qs.get("family", [None])[0] or None
                limit = int(qs.get("limit", ["250"])[0])
                tests = ctx.repo.list_research_tests(
                    grade=grade, verdict=verdict, family=family, limit=limit
                )
                summary = ctx.repo.research_summary()
                self._send_json(HTTPStatus.OK, {"summary": summary, "tests": tests})
                return

            if path == "/api/rd/hypotheses":
                stage = qs.get("stage", [None])[0] or None
                hyps = []
                for h in ctx.repo.list_hypotheses(stage=stage):
                    payload = asdict(h)
                    payload["legacy_verdict"] = h.verdict.value
                    payload["stage_records"] = [
                        asdict(r) for r in ctx.repo.list_stage_records(hyp_id=h.hyp_id)
                    ]
                    hyps.append(payload)
                self._send_json(
                    HTTPStatus.OK,
                    {
                        "stages": RD_STAGES,
                        "stage_details": RD_STAGE_DETAILS,
                        "closed_families": sorted(CLOSED_FAMILIES.keys()),
                        "hypotheses": hyps,
                    },
                )
                return

            if path == "/api/rd/stage_records":
                hyp_id = qs.get("hyp_id", [None])[0] or None
                stage = qs.get("stage", [None])[0] or None
                records = [
                    asdict(r) for r in ctx.repo.list_stage_records(hyp_id=hyp_id, stage=stage)
                ]
                self._send_json(HTTPStatus.OK, {"stage_records": records})
                return

            if path == "/api/desk/digest":
                self._send_json(HTTPStatus.OK, build_next_look(ctx.repo))
                return

            if path == "/api/rd/prompt":
                hyp_id = qs.get("hyp_id", [None])[0]
                if not hyp_id:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": "hyp_id query param is required"})
                    return
                hyp = ctx.repo.get_hypothesis(hyp_id)
                if hyp is None:
                    self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Hypothesis {hyp_id} not found"})
                    return
                self._send_json(
                    HTTPStatus.OK,
                    {"hyp_id": hyp.hyp_id, "prompt": render_quant_ai_prompt(hyp)},
                )
                return

            self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Unknown endpoint: {path}"})

        def do_POST(self) -> None:
            parsed = urlparse(self.path)
            path = parsed.path
            if ctx.demo_mode or ctx.replay_mode:
                self._send_json(
                    HTTPStatus.FORBIDDEN,
                    {"error": "DEMO/REPLAY dashboard is read-only; research and portfolio writes are disabled."},
                )
                return
            try:
                body = self._read_json_body()
            except json.JSONDecodeError as exc:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": f"Invalid JSON: {exc}"})
                return

            if path == "/api/sleeves/promote":
                sleeve_id = body.get("sleeve_id")
                target = body.get("stage")
                if not sleeve_id or not target:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": "sleeve_id and stage are required"})
                    return
                try:
                    updated = ctx.orchestrator.promote_sleeve(sleeve_id, LifecycleStage(target))
                    self._send_json(HTTPStatus.OK, {"sleeve": asdict(updated)})
                except (KeyError, ValueError) as exc:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
                except PermissionError as exc:
                    self._send_json(HTTPStatus.FORBIDDEN, {"error": str(exc)})
                return

            if path == "/api/rd/hypotheses":
                required = ("hyp_id", "title", "family", "tier", "payer_mechanism", "data_route", "guardrail")
                missing = [k for k in required if not body.get(k)]
                if missing:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": f"Missing fields: {', '.join(missing)}"})
                    return
                violation = check_closed_family_guardrail(
                    body["family"], body["title"], body["payer_mechanism"]
                )
                if violation:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": f"Closed-family guardrail blocked proposal: {violation}"})
                    return
                try:
                    hyp = RDHypothesis(
                        hyp_id=str(body["hyp_id"]).strip(),
                        title=str(body["title"]).strip(),
                        family=str(body["family"]).strip(),
                        tier=RiskTier(body["tier"]),
                        stage="question",
                        payer_mechanism=str(body["payer_mechanism"]).strip(),
                        data_route=str(body["data_route"]).strip(),
                        guardrail=str(body["guardrail"]).strip(),
                        expected_trades=int(body.get("expected_trades") or 0),
                        expected_monthly_cycles=int(body.get("expected_monthly_cycles", 0)),
                        tail_bounds_defined=bool(body.get("tail_bounds_defined", False)),
                        cost_model=str(body.get("cost_model", "0.05% RT (equities) / 0.10% RT (crypto spot)")),
                        benchmark=str(body.get("benchmark", "RSP (point-in-time EW) or 0% cash")),
                        assigned_to=str(body.get("assigned_to", "Quant-AI-Queue")),
                        notes=str(body.get("notes", "")),
                    )
                except ValueError as exc:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
                    return
                ctx.repo.upsert_hypothesis(hyp)
                self._send_json(
                    HTTPStatus.CREATED,
                    {"hypothesis": asdict(hyp), "prompt": render_quant_ai_prompt(hyp)},
                )
                return

            if path == "/api/rd/hypotheses/advance":
                hyp_id = body.get("hyp_id")
                next_stage = body.get("next_stage")
                if not hyp_id or not next_stage:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": "hyp_id and next_stage are required"})
                    return
                hyp = ctx.repo.get_hypothesis(hyp_id)
                if hyp is None:
                    self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Hypothesis {hyp_id} not found"})
                    return
                if body.get("verdict"):
                    try:
                        requested_verdict = Verdict(body["verdict"])
                    except ValueError:
                        self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Unknown verdict."})
                        return
                    if requested_verdict == Verdict.PASS and hyp.verdict not in {Verdict.PENDING, Verdict.PASS}:
                        self._send_json(
                            HTTPStatus.BAD_REQUEST,
                            {"error": "A failed or fragile pass cannot be overwritten; start a new pass with a new hypothesis/config."},
                        )
                        return
                    hyp.verdict = requested_verdict
                if body.get("t_stat") is not None:
                    hyp.t_stat = float(body["t_stat"])
                if body.get("return_pct") is not None:
                    hyp.return_pct = float(body["return_pct"])
                if body.get("notes"):
                    hyp.notes = "\n".join(part for part in (hyp.notes, str(body["notes"])) if part).strip()
                try:
                    validate_stage_transition(hyp.stage, next_stage, hyp)
                except ValueError as exc:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
                    return
                hyp.stage = next_stage
                hyp.updated_at = utc_now_iso()
                ctx.repo.upsert_hypothesis(hyp)
                self._send_json(HTTPStatus.OK, {"hypothesis": asdict(hyp)})
                return

            if path == "/api/rd/stage_records":
                try:
                    record = HypothesisStageRecord(
                        hyp_id=str(body["hyp_id"]).strip(),
                        stage=str(body["stage"]).strip(),
                        run_id=str(body["run_id"]).strip(),
                        first_window=str(body.get("first_window") or "").strip(),
                        pass_id=str(body["pass_id"]).strip(),
                        preregistration_id=str(body["preregistration_id"]).strip(),
                        attempt_id=str(body["attempt_id"]).strip(),
                        gate_version=str(body["gate_version"]).strip(),
                        stage_disposition=str(body["stage_disposition"]).strip(),
                        research_verdict=(
                            str(body["research_verdict"]).strip()
                            if body.get("research_verdict") is not None
                            else None
                        ),
                        binding_passed=int(body["binding_passed"]),
                        binding_total=int(body["binding_total"]),
                        gate_rows=list(body["gate_rows"]),
                        power_status=dict(body["power_status"]),
                        power_status_sha256=str(body["power_status_sha256"]).strip(),
                        power_manifest_sha256=str(body["power_manifest_sha256"]).strip(),
                        evidence_artifacts=list(body["evidence_artifacts"]),
                        amendment_ref=str(body.get("amendment_ref") or "").strip(),
                        created_at=str(body.get("created_at") or utc_now_iso()).strip(),
                    )
                except (KeyError, TypeError, ValueError) as exc:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
                    return
                if record.stage != ResearchStage.FIRST_WINDOW.value:
                    self._send_json(
                        HTTPStatus.BAD_REQUEST,
                        {"error": "AG-021 write path accepts Stage 3 ('first_window') records only"},
                    )
                    return
                try:
                    projected_hash = hashlib.sha256(canonical_json_bytes(record.power_status)).hexdigest()
                except (TypeError, ValueError) as exc:
                    self._send_json(
                        HTTPStatus.BAD_REQUEST,
                        {"error": f"power_status is not canonical JSON: {exc}"},
                    )
                    return
                if projected_hash != record.power_status_sha256:
                    self._send_json(
                        HTTPStatus.BAD_REQUEST,
                        {"error": "power_status content does not match power_status_sha256"},
                    )
                    return
                try:
                    outcome = ctx.repo.insert_stage_record(record)
                except StageRecordConflictError as exc:
                    self._send_json(HTTPStatus.CONFLICT, {"error": str(exc)})
                    return
                except ValueError as exc:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
                    return
                if outcome == "idempotent":
                    stored = ctx.repo.get_stage_record(
                        record.hyp_id, record.stage, record.run_id
                    )
                    if stored is not None:
                        record = stored
                status_code = HTTPStatus.CREATED if outcome == "created" else HTTPStatus.OK
                self._send_json(
                    status_code,
                    {"outcome": outcome, "stage_record": asdict(record)},
                )
                return

            if path == "/api/desk/ruler":
                try:
                    payload = score_ruler_scratch(body)
                except ValueError as exc:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
                    return
                self._send_json(HTTPStatus.OK, payload)
                return

            if path == "/api/desk/governor":
                try:
                    payload = dry_run_governor(ctx.orchestrator.config.governor, body)
                except ValueError as exc:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
                    return
                self._send_json(HTTPStatus.OK, payload)
                return

            if path == "/api/orchestrator/tick":
                prices = body.get("prices") or {
                    "SGOV": 100.42,
                    "RSP": 182.10,
                    "SPY": 604.50,
                    "BRK-B": 472.30,
                    "JPM": 244.80,
                    "UNH": 588.20,
                }
                overrides = {}
                for sid, m in (body.get("sleeve_risk_overrides") or {}).items():
                    overrides[sid] = SleeveRiskMetrics(
                        sleeve_id=sid,
                        drawdown_pct=float(m.get("drawdown_pct", 0.0)),
                        trailing_12m_lag_pp=float(m.get("trailing_12m_lag_pp", 0.0)),
                    )
                snap = MarketSnapshot(
                    timestamp=body.get("timestamp") or utc_now_iso(),
                    prices=prices,
                    cash_yield_annual_pct=float(body.get("cash_yield_annual_pct", 4.25)),
                    vix_level=float(body.get("vix_level", 15.8)),
                )
                report = ctx.orchestrator.run_tick(
                    snap,
                    sleeve_risk_overrides=overrides or None,
                    accrue_days=float(body.get("accrue_days", 1.0)),
                )
                self._send_json(
                    HTTPStatus.OK,
                    {
                        "timestamp": report.timestamp,
                        "snapshot": asdict(report.snapshot),
                        "fills_count": len(report.fills),
                        "governor_transitions": [asdict(t) for t in report.governor_transitions],
                        "warnings": report.warnings,
                    },
                )
                return

            self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Unknown endpoint: {path}"})

    return PearleyeHandler


def create_server(
    ctx: PearleyeAppContext, host: str = "127.0.0.1", port: int = 8420
) -> ThreadingHTTPServer:
    """Instantiate the HTTP server without starting the blocking serve loop."""
    return ThreadingHTTPServer((host, port), make_handler(ctx))
