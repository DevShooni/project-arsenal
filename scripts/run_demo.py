"""Run a finite, isolated, synthetic Pearleye DEMO through the sim broker."""

import hashlib
import json
import sys
import uuid
from dataclasses import asdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pearleye.config import AppConfig, PortfolioPolicy
from pearleye.domain.enums import ExecutionMode
from pearleye.domain.models import MarketSnapshot
from pearleye.execution.broker import SimulatedBroker
from pearleye.orchestrator import PortfolioOrchestrator
from pearleye.storage import PearleyeRepository, init_db
from pearleye.strategies.demo import build_demo_registry


RUN_LABEL = "DEMO — PLUMBING ONLY"
SYNTHETIC_MARKS = [
    {"RSP": 180.00, "BRK-B": 468.00, "JPM": 241.00, "UNH": 584.00,
     "MSFT": 420.00, "AAPL": 230.00, "V": 340.00, "MA": 550.00, "SPY": 600.00},
    {"RSP": 180.80, "BRK-B": 470.10, "JPM": 242.50, "UNH": 586.00,
     "MSFT": 422.00, "AAPL": 231.00, "V": 341.50, "MA": 552.00, "SPY": 602.10},
    {"RSP": 181.40, "BRK-B": 471.40, "JPM": 243.90, "UNH": 587.10,
     "MSFT": 424.00, "AAPL": 232.00, "V": 343.00, "MA": 554.00, "SPY": 603.40},
]


def append_event(path: Path, payload: dict) -> None:
    record = {
        "run_label": RUN_LABEL,
        "input_origin": "SYNTHETIC",
        "execution_mode": "SIMULATED",
        **payload,
    }
    with path.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(record, sort_keys=True, default=str) + "\n")


def main() -> None:
    run_id = f"demo-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}-{uuid.uuid4().hex[:8]}"
    run_dir = ROOT / "data" / "demo" / run_id
    run_dir.mkdir(parents=True, exist_ok=False)
    db_path = run_dir / "pearleye_demo.db"
    log_path = run_dir / "demo_run.jsonl"
    manifest_path = run_dir / "manifest.json"

    registry = build_demo_registry()
    policy = PortfolioPolicy(
        initial_capital=100_000.0,
        execution_mode=ExecutionMode.SIMULATED,
        allow_live_trading=False,
        min_cash_reserve_pct=5.0,
        max_gross_exposure_pct=100.0,
        max_net_exposure_pct=95.0,
        max_single_symbol_pct=25.0,
        max_sleeve_weight_pct=45.0,
        simulated_fee_bps=2.5,
        simulated_slippage_bps=2.5,
    )
    config_record = {
        "run_label": RUN_LABEL,
        "run_id": run_id,
        "execution_mode": ExecutionMode.SIMULATED.value,
        "allow_live_trading": False,
        "initial_capital": policy.initial_capital,
        "cash_reserve_pct": policy.min_cash_reserve_pct,
        "gross_exposure_cap_pct": policy.max_gross_exposure_pct,
        "net_exposure_cap_pct": policy.max_net_exposure_pct,
        "single_symbol_cap_pct": policy.max_single_symbol_pct,
        "fee_bps": policy.simulated_fee_bps,
        "slippage_bps": policy.simulated_slippage_bps,
        "weights": {strategy.definition.sleeve_id: strategy.definition.target_capital_weight
                    for strategy in registry.all()},
        "synthetic_marks": SYNTHETIC_MARKS,
        "options_model": "NONE — SPY proxy only",
        "kill_switches": "K1-K7 NOT WIRED IN THIS DEMO",
        "research_writes": False,
        "broker_access": False,
    }
    canonical_config = json.dumps(config_record, sort_keys=True, separators=(",", ":"))
    config_hash = hashlib.sha256(canonical_config.encode("utf-8")).hexdigest()
    manifest = {
        **config_record,
        "config_hash": config_hash,
        "db_path": str(db_path.relative_to(ROOT)),
        "log_path": str(log_path.relative_to(ROOT)),
        "status": "RUNNING",
    }
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    conn = init_db(db_path)
    repo = PearleyeRepository(conn)
    broker = SimulatedBroker(policy)
    config = AppConfig(db_path=db_path, portfolio=policy)
    orchestrator = PortfolioOrchestrator(config, repo, registry, broker=broker)

    start = datetime.now(timezone.utc).replace(microsecond=0)
    append_event(log_path, {
        "event": "RUN_START", "run_id": run_id, "timestamp": start.isoformat(),
        "config_hash": config_hash, "broker_access": False,
        "research_writes": False,
    })

    fill_count = 0
    last_report = None
    for index, marks in enumerate(SYNTHETIC_MARKS):
        timestamp = (start + timedelta(days=index)).isoformat()
        snapshot = MarketSnapshot(
            timestamp=timestamp,
            prices=marks,
            cash_yield_annual_pct=4.25,
            vix_level=16.0,
            metadata={"source": "embedded synthetic plumbing fixture", "demo": True},
        )
        report = orchestrator.run_tick(snapshot, accrue_days=1.0)
        last_report = report
        append_event(log_path, {
            "event": "TICK", "run_id": run_id, "tick_index": index + 1,
            "timestamp": timestamp, "snapshot": asdict(report.snapshot),
            "fill_count": len(report.fills), "warnings": report.warnings,
            "kill_switch_status": "K1-K7 NOT WIRED IN THIS DEMO",
            "governor_transitions": [asdict(item) for item in report.governor_transitions],
        })
        for fill in report.fills:
            fill_count += 1
            append_event(log_path, {
                "event": "FILL", "run_id": run_id, "tick_index": index + 1,
                "fill_origin": "SIMULATED", "fill": asdict(fill),
            })

    assert last_report is not None
    end_event = {
        "event": "RUN_END", "run_id": run_id,
        "timestamp": last_report.timestamp,
        "fill_count": fill_count,
        "equity": last_report.snapshot.total_equity,
        "cash": last_report.snapshot.cash_balance,
        "positions": last_report.snapshot.positions,
        "verdict": None,
        "admission": None,
        "broker_access": False,
    }
    append_event(log_path, end_event)
    manifest.update({
        "status": "COMPLETED",
        "end_timestamp": last_report.timestamp,
        "fill_count": fill_count,
        "end_equity": last_report.snapshot.total_equity,
    })
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    latest_path = ROOT / "data" / "demo" / "latest.json"
    latest_path.write_text(json.dumps({"manifest_path": str(manifest_path.relative_to(ROOT))}, indent=2) + "\n", encoding="utf-8")

    print(f"{RUN_LABEL}")
    print(f"run_id={run_id}")
    print(f"config_hash={config_hash}")
    print(f"db={db_path}")
    print(f"log={log_path}")
    print(f"ticks={len(SYNTHETIC_MARKS)} fills={fill_count}")
    print(f"end_equity=${last_report.snapshot.total_equity:,.2f}")
    print("K1-K7=NOT WIRED; VOL=SPY PROXY; broker=NONE; verdict=NONE")


if __name__ == "__main__":
    main()
