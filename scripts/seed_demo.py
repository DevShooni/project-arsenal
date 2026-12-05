"""Seed an isolated DEMO database with the committed research bundle and synthetic ticks."""

from __future__ import annotations

import argparse
import json
import os
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pearleye.config import AppConfig
from pearleye.domain.enums import IncomeCategory, RiskTier, Verdict
from pearleye.domain.models import IncomeEntry, MarketSnapshot
from pearleye.orchestrator import PortfolioOrchestrator
from pearleye.research import RDHypothesis, import_arsenal_bundle, import_grades_csv
from pearleye.storage import PearleyeRepository, init_db
from pearleye.strategies import (
    EarningsYieldSleeve,
    ROELongSleeve,
    StrategyRegistry,
    TreasurySweepSleeve,
    VolPutSpreadIncomeSleeve,
)


DEMO_ROOT = ROOT / "data" / "demo"
DEFAULT_BUNDLE = ROOT / "imports" / "arsenal" / "registry"
DEFAULT_GRADES = (
    ROOT / "imports" / "muse_handoff" / "projects" / "ai-trading" / "arsenal"
    / "gemini_app_data" / "grades_v9.csv"
)


def _checked_demo_db_path(db_path: Path) -> Path:
    """Reject any database outside the isolated data/demo tree."""
    resolved = db_path.resolve()
    demo_root = DEMO_ROOT.resolve()
    try:
        resolved.relative_to(demo_root)
    except ValueError as exc:
        raise ValueError(f"DEMO database must be inside {demo_root}: {resolved}") from exc
    if resolved == (ROOT / "data" / "pearleye.db").resolve():
        raise ValueError("Refusing to seed the main data/pearleye.db database.")
    return resolved


def _import_research_bundle(repo, grades_override: Path | None) -> None:
    if grades_override is not None:
        grades_path = grades_override.expanduser().resolve()
        if not grades_path.is_file():
            raise SystemExit(f"Grades CSV not found: {grades_path}")
        imported = import_grades_csv(repo, grades_path)
        print(f"Imported {imported} research records from {grades_path}")
        return

    index_path = DEFAULT_BUNDLE / "tests_index.json"
    bundle_grades = DEFAULT_BUNDLE / "grades_v9.csv"
    if index_path.is_file() and bundle_grades.is_file():
        counts = import_arsenal_bundle(repo, DEFAULT_BUNDLE)
        print(f"Imported Muse bundle: {counts['tests_index']} tests_index + {counts['grades_csv']} grades_v9 rows")
        return

    if DEFAULT_GRADES.is_file():
        imported = import_grades_csv(repo, DEFAULT_GRADES)
        print(f"Imported {imported} research records from {DEFAULT_GRADES}")
        return

    raise SystemExit(
        "No grades source available. Expected the committed repo-relative file "
        f"{DEFAULT_GRADES}, a complete bundle at {DEFAULT_BUNDLE}, or "
        "--grades PATH / PEARLEYE_GRADES_CSV."
    )


def bootstrap(db_path: Path, grades_path: Path | None = None) -> None:
    """Seed the isolated DEMO database; never write to the main database."""
    db_path = _checked_demo_db_path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    config = AppConfig(db_path=db_path)
    conn = init_db(config.db_path)
    repo = PearleyeRepository(conn)

    registry = StrategyRegistry()
    registry.register(TreasurySweepSleeve(target_weight=0.25))
    registry.register(EarningsYieldSleeve(target_weight=0.40))
    registry.register(ROELongSleeve(target_weight=0.25))
    registry.register(VolPutSpreadIncomeSleeve(target_weight=0.25))

    # Refresh code-defined sleeve metadata while preserving persisted governor state
    orch = PortfolioOrchestrator(config, repo, registry)
    for strat in registry.all():
        persisted = repo.get_sleeve(strat.definition.sleeve_id)
        if persisted:
            strat.definition.governor_state = persisted.governor_state
            strat.definition.governor_scale = persisted.governor_scale
        repo.upsert_sleeve(strat.definition)

    _import_research_bundle(repo, grades_path)

    if not repo.list_snapshots(limit=1):
        ticks = [
            MarketSnapshot("2026-12-01T14:30:00+00:00", {"SGOV": 100.20, "RSP": 180.00, "SPY": 600.00, "BRK-B": 468.00, "JPM": 241.00, "UNH": 584.00}, vix_level=15.2),
            MarketSnapshot("2026-12-02T14:30:00+00:00", {"SGOV": 100.25, "RSP": 180.80, "SPY": 602.10, "BRK-B": 470.10, "JPM": 242.50, "UNH": 586.00}, vix_level=15.5),
            MarketSnapshot("2026-12-03T14:30:00+00:00", {"SGOV": 100.30, "RSP": 181.40, "SPY": 603.40, "BRK-B": 471.40, "JPM": 243.90, "UNH": 587.10}, vix_level=15.8),
        ]
        for snap in ticks:
            orch.run_tick(snap, accrue_days=1.0)
        repo.record_income(
            IncomeEntry(
                timestamp="2026-12-03T16:00:00+00:00",
                sleeve_id="SLV-TBILL",
                category=IncomeCategory.DIVIDEND,
                amount=88.45,
                description="SGOV monthly distribution accrual (sample)",
            )
        )
        print("Seeded 3 initial simulated orchestrator ticks.")

    initial_hypotheses = [
        RDHypothesis(
            hyp_id="HYP-P2A-EY-ROE",
            title="Phase 2A Next: EY + ROE Book (Drop VOL) with GraduatedGovernor + Excess-Return Placebo",
            family="multi_sleeve_book",
            tier=RiskTier.CORE_YIELD,
            stage="data",
            payer_mechanism="Earnings-yield (+267.15%, t=2.43) + ROE (+130.95%, t=2.41) equity premia, dropping VOL (-9.7pp drag, P6 FAIL) and replacing 12m binary K4 release with GraduatedGovernor.",
            data_route="Point-in-time S&P/RSP equity universe + QV factor panel",
            guardrail="Tests whether dropping VOL and replacing binary K4 re-trips clears P1 (> RSP +159.3%), P2, P3, and P6 cleanly.",
            expected_trades=240,
            cost_model="0.05% RT equities",
            benchmark="RSP total return (+159.29%) + excess-return 200-perm placebo",
            assigned_to="Quant-AI-Alpha",
            notes="Directly follows Muse Phase 2A Re-run finding (2026-12-04): EY and ROE passed P6; VOL failed.",
        ),
        RDHypothesis(
            hyp_id="HYP-CARRY-PERP",
            title="Delta-Neutral Spot-Perp Funding Carry",
            family="structural_carry",
            tier=RiskTier.CARRY_INCOME,
            stage="question",
            payer_mechanism="Levered perpetual futures longs pay positive funding to delta-neutral spot-long / perp-short liquidity providers.",
            data_route="OKX / Deribit public historical funding + spot/perp bar series",
            guardrail="Rules out zero net carry after taker/maker fees, borrow, and basis rebalance costs.",
            expected_trades=180,
            cost_model="0.10% RT spot + 0.05% perp + funding settlement",
            benchmark="0% cash / T-bill hurdle",
            assigned_to="Quant-AI-Crypto",
            notes="Strictly delta-neutral carry; NOT closed directional funding-extreme betting.",
        ),
        RDHypothesis(
            hyp_id="HYP-B-T087",
            title="Grade B Second-Window Validation: T087c",
            family="gauntlet_validation",
            tier=RiskTier.TACTICAL_ALPHA,
            stage="second_window",
            payer_mechanism="Pre-registered T087c signal evaluated on untouched out-of-sample window under Protocol L.",
            data_route="Local Arsenal T087 dataset / untouched forward split",
            guardrail="Admits or kills Grade B candidate T087c with zero parameter changes.",
            expected_trades=150,
            verdict=Verdict.PENDING,
            assigned_to="Quant-AI-Validation",
            notes="Prior first-window metrics: t=2.07, return=48.35%. This assignment is awaiting its untouched second window; prior values are context, not second-window results.",
        ),
        RDHypothesis(
            hyp_id="HYP-B-T097",
            title="Grade B Second-Window Validation: T097",
            family="gauntlet_validation",
            tier=RiskTier.TACTICAL_ALPHA,
            stage="second_window",
            payer_mechanism="Pre-registered T097 signal evaluated on untouched second window + pairing-shuffle audit.",
            data_route="Local Arsenal T097 dataset / untouched forward split",
            guardrail="Tests whether T097 clears t >= 2.0 and beats pairing-shuffle A1.",
            expected_trades=150,
            verdict=Verdict.PENDING,
            assigned_to="Quant-AI-Validation",
            notes="Prior first-window metrics: t=1.18, return=30.49%. This assignment is awaiting its untouched second window; prior values are context, not second-window results.",
        ),
    ]
    for hyp in initial_hypotheses:
        repo.upsert_hypothesis(hyp)
    print(f"Seeded {len(initial_hypotheses)} R&D pipeline hypotheses.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Seed Pearleye's isolated DEMO database.")
    parser.add_argument("--demo", action="store_true", required=True,
                        help="required: seed only an isolated data/demo database")
    parser.add_argument("--grades", type=Path, default=os.environ.get("PEARLEYE_GRADES_CSV"),
                        help="optional grades CSV (also available as PEARLEYE_GRADES_CSV)")
    args = parser.parse_args()

    run_id = f"seed-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}-{uuid.uuid4().hex[:8]}"
    run_dir = DEMO_ROOT / run_id
    run_dir.mkdir(parents=True, exist_ok=False)
    db_path = run_dir / "pearleye_demo.db"
    manifest_path = run_dir / "manifest.json"
    manifest = {
        "run_id": run_id,
        "profile": "DEMO",
        "execution_mode": "SIMULATED",
        "allow_live_trading": False,
        "db_path": str(db_path.relative_to(ROOT)),
        "status": "RUNNING",
    }
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    bootstrap(db_path, args.grades)
    manifest["status"] = "COMPLETED"
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    latest_path = DEMO_ROOT / "latest.json"
    latest_path.write_text(
        json.dumps({"manifest_path": str(manifest_path.relative_to(ROOT))}, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"DEMO profile seeded: {run_id}")
    print(f"db={db_path}")
