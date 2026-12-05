"""Launch the Pearleye monitoring dashboard and REST API."""

import argparse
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


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Pearleye API and monitoring dashboard.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8420)
    parser.add_argument("--db", default=str(ROOT / "data" / "pearleye.db"))
    args = parser.parse_args()

    config = AppConfig(db_path=Path(args.db), host=args.host, port=args.port)
    conn = init_db(config.db_path)
    repo = PearleyeRepository(conn)

    registry = StrategyRegistry()
    registry.register(TreasurySweepSleeve(target_weight=0.25))
    registry.register(EarningsYieldSleeve(target_weight=0.40))
    registry.register(ROELongSleeve(target_weight=0.25))
    registry.register(VolPutSpreadIncomeSleeve(target_weight=0.25))

    orchestrator = PortfolioOrchestrator(config, repo, registry)
    ctx = PearleyeAppContext(repo=repo, orchestrator=orchestrator)
    server = create_server(ctx, host=args.host, port=args.port)
    print(f"Pearleye dashboard listening on http://{args.host}:{args.port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down Pearleye server.")
        server.server_close()


if __name__ == "__main__":
    main()
