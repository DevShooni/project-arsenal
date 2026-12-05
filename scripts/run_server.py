"""Launch the Pearleye monitoring dashboard and REST API."""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pearleye.api import PearleyeAppContext, create_server
from pearleye.config import AppConfig
from pearleye.orchestrator import PortfolioOrchestrator
from pearleye.storage import PearleyeRepository, init_db
from pearleye.strategies import (
    EarningsYieldSleeve,
    ROELongSleeve,
    StrategyRegistry,
    TreasurySweepSleeve,
    VolPutSpreadIncomeSleeve,
)
from pearleye.strategies.demo import build_demo_registry


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Pearleye API and monitoring dashboard.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8420)
    parser.add_argument("--db", default=None)
    profile = parser.add_mutually_exclusive_group()
    profile.add_argument("--demo", action="store_true", help="serve the isolated, read-only DEMO database")
    profile.add_argument("--replay", action="store_true", help="serve the read-only historical REPLAY view")
    args = parser.parse_args()

    demo_manifest = {}
    replay_numbers = None
    if args.demo:
        if args.db:
            parser.error("--db cannot override the isolated database in --demo mode.")
        latest_path = ROOT / "data" / "demo" / "latest.json"
        if not latest_path.exists():
            parser.error("No DEMO run exists. Run scripts/run_demo.py first.")
        latest = json.loads(latest_path.read_text(encoding="utf-8"))
        manifest_path = (ROOT / latest["manifest_path"]).resolve()
        demo_root = (ROOT / "data" / "demo").resolve()
        if demo_root not in manifest_path.parents or not manifest_path.is_file():
            parser.error("The latest DEMO manifest path is invalid.")
        demo_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        db_path = (ROOT / demo_manifest["db_path"]).resolve()
        if db_path != (manifest_path.parent / "pearleye_demo.db").resolve():
            parser.error("The DEMO database must be inside its run directory.")
        if demo_manifest.get("status") != "COMPLETED":
            parser.error("The latest DEMO run is not complete; refusing dashboard startup.")
    elif args.replay:
        if args.db:
            parser.error("--db cannot override the isolated database in --replay mode.")
        db_path = ROOT / "data" / "replay" / "phase2a_display.db"
        numbers_path = ROOT / "imports" / "muse_source_bundle" / "paper_engine" / "phase2a_rerun_numbers.json"
        if not numbers_path.is_file():
            parser.error(f"Staged replay numbers are unavailable: {numbers_path}")
        replay_numbers = json.loads(numbers_path.read_text(encoding="utf-8"))
    else:
        db_path = Path(args.db) if args.db else ROOT / "data" / "pearleye.db"
        numbers_path = ROOT / "imports" / "muse_source_bundle" / "paper_engine" / "phase2a_rerun_numbers.json"
        if numbers_path.is_file():
            replay_numbers = json.loads(numbers_path.read_text(encoding="utf-8"))

    config = AppConfig(db_path=db_path, host=args.host, port=args.port)
    conn = init_db(config.db_path)
    repo = PearleyeRepository(conn)

    if args.demo:
        if config.portfolio.execution_mode.value != "simulated" or config.portfolio.allow_live_trading:
            parser.error("DEMO profile requires simulated execution and live trading disabled.")
        registry = build_demo_registry()
    elif args.replay:
        registry = StrategyRegistry()
    else:
        registry = StrategyRegistry()
        registry.register(TreasurySweepSleeve(target_weight=0.25))
        registry.register(EarningsYieldSleeve(target_weight=0.40))
        registry.register(ROELongSleeve(target_weight=0.25))
        registry.register(VolPutSpreadIncomeSleeve(target_weight=0.25))

    orchestrator = PortfolioOrchestrator(config, repo, registry)
    ctx = PearleyeAppContext(
        repo=repo,
        orchestrator=orchestrator,
        demo_mode=args.demo,
        demo_manifest=demo_manifest,
        replay_mode=args.replay,
        replay_numbers=replay_numbers,
    )
    server = create_server(ctx, host=args.host, port=args.port)
    print(f"Pearleye dashboard listening on http://{args.host}:{args.port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down Pearleye server.")
        server.server_close()


if __name__ == "__main__":
    main()
