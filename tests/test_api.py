"""API endpoint and HTML dashboard smoke tests."""

import json
import sys
import threading
import unittest
from pathlib import Path
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from pearleye.api import PearleyeAppContext, create_server
from pearleye.config import AppConfig
from pearleye.domain.models import MarketSnapshot
from pearleye.orchestrator import PortfolioOrchestrator
from pearleye.storage import PearleyeRepository, init_db
from pearleye.strategies import EarningsYieldSleeve, StrategyRegistry, TreasurySweepSleeve


class TestApiServer(unittest.TestCase):
    def setUp(self) -> None:
        config = AppConfig(db_path=Path(":memory:"))
        self.conn = init_db(":memory:")
        repo = PearleyeRepository(self.conn)
        registry = StrategyRegistry()
        registry.register(TreasurySweepSleeve())
        registry.register(EarningsYieldSleeve())
        orch = PortfolioOrchestrator(config, repo, registry)
        orch.run_tick(
            MarketSnapshot(
                "2026-12-01T15:00:00+00:00",
                {"SGOV": 100.0, "RSP": 180.0, "BRK-B": 460.0, "JPM": 240.0, "UNH": 580.0},
            )
        )
        ctx = PearleyeAppContext(repo=repo, orchestrator=orch)
        self.server = create_server(ctx, host="127.0.0.1", port=0)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.conn.close()

    def test_endpoints_and_dashboard(self) -> None:
        with urlopen(f"http://127.0.0.1:{self.port}/") as resp:
            self.assertEqual(resp.status, 200)
            html = resp.read().decode("utf-8")
            self.assertIn("Pearleye", html)

        with urlopen(f"http://127.0.0.1:{self.port}/styles.css") as resp:
            self.assertEqual(resp.status, 200)
            self.assertIn("--accent", resp.read().decode("utf-8"))

        with urlopen(f"http://127.0.0.1:{self.port}/app.js") as resp:
            self.assertEqual(resp.status, 200)
            self.assertIn("openPromptModal", resp.read().decode("utf-8"))

        with urlopen(f"http://127.0.0.1:{self.port}/api/overview") as resp:
            ov = json.loads(resp.read().decode("utf-8"))
            self.assertEqual(ov["execution_mode"], "simulated")
            self.assertFalse(ov["allow_live_trading"])
            self.assertEqual(ov["counts"]["sleeves_active"], 2)

        # Closed-family hypothesis must be rejected with HTTP 400
        bad_req = Request(
            f"http://127.0.0.1:{self.port}/api/rd/hypotheses",
            data=json.dumps({
                "hyp_id": "HYP-BAD",
                "title": "RSI Bollinger Crypto Bot",
                "family": "ta_price_only",
                "tier": "tactical_alpha",
                "payer_mechanism": "Technical oversold bounce",
                "data_route": "Yahoo",
                "guardrail": "None",
            }).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with self.assertRaises(Exception):
            urlopen(bad_req)

        # Valid structural carry hypothesis succeeds and exposes prompt endpoint
        good_req = Request(
            f"http://127.0.0.1:{self.port}/api/rd/hypotheses",
            data=json.dumps({
                "hyp_id": "HYP-OK",
                "title": "Spot-Perp Funding Carry",
                "family": "structural_carry",
                "tier": "carry_income",
                "payer_mechanism": "Levered perp longs pay positive funding",
                "data_route": "OKX funding history",
                "guardrail": "Rules out zero net carry",
                "expected_trades": 180,
            }).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urlopen(good_req) as resp:
            self.assertEqual(resp.status, 201)
            created = json.loads(resp.read().decode("utf-8"))
            self.assertIn("HYP-OK", created["prompt"])

        blank_req = Request(
            f"http://127.0.0.1:{self.port}/api/rd/hypotheses",
            data=json.dumps({
                "hyp_id": "HYP-BLANK-POWER",
                "title": "Delta-Neutral Spot-Perp Carry",
                "family": "structural_carry",
                "tier": "carry_income",
                "payer_mechanism": "Levered perp longs pay positive funding",
                "data_route": "OKX funding history",
                "guardrail": "Rules out zero net carry",
                "expected_trades": "",
            }).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urlopen(blank_req) as resp:
            created_blank = json.loads(resp.read().decode("utf-8"))
            self.assertEqual(created_blank["hypothesis"]["expected_trades"], 0)
            self.assertEqual(created_blank["hypothesis"]["expected_monthly_cycles"], 0)
            self.assertFalse(created_blank["hypothesis"]["tail_bounds_defined"])

        with urlopen(f"http://127.0.0.1:{self.port}/api/rd/prompt?hyp_id=HYP-OK") as resp:
            prompt_data = json.loads(resp.read().decode("utf-8"))
            self.assertEqual(prompt_data["hyp_id"], "HYP-OK")

        req = Request(
            f"http://127.0.0.1:{self.port}/api/orchestrator/tick",
            data=b"{}",
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urlopen(req) as resp:
            tick = json.loads(resp.read().decode("utf-8"))
            self.assertIn("snapshot", tick)


if __name__ == "__main__":
    unittest.main()
