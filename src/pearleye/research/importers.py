"""Importers to ingest Muse / Project Arsenal artifacts into Pearleye's SQLite ledger."""

import csv
import json
from pathlib import Path
from typing import Any, Dict, Tuple

from pearleye.domain.enums import LifecycleStage, RiskTier, Verdict
from pearleye.storage.repository import PearleyeRepository


def _map_verdict(raw_verdict: str, grade: str, placebo_void: Any) -> Verdict:
    text = (raw_verdict or "").upper()
    if "FAIL NULL" in text or "FAIL — NULL" in text or "FAIL - NULL" in text:
        return Verdict.FAIL_NULL
    if "VOID" in text or placebo_void is True:
        return Verdict.VOID_PLACEBO
    if "BLOCKED" in text:
        return Verdict.BLOCKED
    if "PASS" in text and "WITHDRAWN" not in text:
        return Verdict.PASS_FRAGILE if "FRAGILE" in text else Verdict.PASS
    if "INCONCLUSIVE" in text:
        return Verdict.FAIL_INCONCLUSIVE
    if grade == "B":
        return Verdict.FAIL_INCONCLUSIVE
    return Verdict.FAIL_NULL


def import_grades_csv(repo: PearleyeRepository, csv_path: Path) -> int:
    """Import or overlay grades_v*.csv onto research_tests without wiping existing metadata."""
    count = 0
    with csv_path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            test_id = row["id"].strip()
            existing = repo.get_research_test(test_id) or {}
            grade = (row.get("grade") or "UNGRADED").strip()
            pv_raw = (row.get("placebo_void") or "").strip().lower()
            placebo_void = True if pv_raw == "true" else (False if pv_raw == "false" else None)
            t_raw = (row.get("t") or "").strip()
            t_stat = float(t_raw) if t_raw else existing.get("t_stat")
            frag_raw = (row.get("fragility") or "").strip()
            fragility = int(frag_raw) if frag_raw else existing.get("fragility")
            stage = (
                LifecycleStage.GAUNTLET_QUEUE.value
                if grade == "B"
                else LifecycleStage.REJECTED.value
            )
            reason = (row.get("reason") or "").strip()
            verdict = _map_verdict(reason or str(existing.get("reason", "")), grade, placebo_void)
            repo.upsert_research_test(
                {
                    "test_id": test_id,
                    "title": existing.get("title") or test_id,
                    "family": existing.get("family") or "arsenal_legacy",
                    "tier": existing.get("tier") or RiskTier.TACTICAL_ALPHA.value,
                    "stage": stage,
                    "grade": grade,
                    "verdict": verdict.value,
                    "gate_score": (row.get("gate") or "").strip() or existing.get("gate_score", ""),
                    "return_pct": existing.get("return_pct"),
                    "t_stat": t_stat,
                    "max_drawdown_pct": existing.get("max_drawdown_pct"),
                    "trade_count": existing.get("trade_count", 0),
                    "placebo_void": placebo_void,
                    "fragility": fragility,
                    "reason": reason or existing.get("reason", ""),
                    "source_ref": csv_path.name,
                }
            )
            count += 1
    return count


def import_tests_index_json(repo: PearleyeRepository, json_path: Path) -> int:
    """Import tests_index.json entries, enriching titles, families, returns, and trade counts."""
    payload = json.loads(json_path.read_text(encoding="utf-8"))
    tests = payload.get("tests", [])
    count = 0
    for item in tests:
        test_id = item["id"]
        numbers = item.get("numbers") or {}
        headline = item.get("headline") or {}
        raw_trades = numbers.get("trades")
        if raw_trades is None and isinstance(headline.get("trades"), int):
            raw_trades = headline.get("trades")
        grade = item.get("grade") or "UNGRADED"
        verdict = _map_verdict(item.get("verdict", ""), grade, item.get("placebo_void"))
        repo.upsert_research_test(
            {
                "test_id": test_id,
                "title": item.get("title", test_id),
                "family": item.get("family", "unknown"),
                "tier": RiskTier.TACTICAL_ALPHA.value,
                "stage": LifecycleStage.GAUNTLET_QUEUE.value if grade == "B" else LifecycleStage.BACKTESTED.value,
                "grade": grade,
                "verdict": verdict.value,
                "gate_score": item.get("gate", ""),
                "return_pct": numbers.get("return_pct"),
                "t_stat": numbers.get("t_stat"),
                "max_drawdown_pct": numbers.get("max_drawdown_pct"),
                "trade_count": int(raw_trades or 0),
                "placebo_void": item.get("placebo_void"),
                "reason": item.get("verdict", ""),
                "source_ref": json_path.name,
            }
        )
        count += 1
    return count


def import_arsenal_bundle(repo: PearleyeRepository, bundle_dir: Path) -> Dict[str, int]:
    """Import tests_index.json and overlay grades_v*.csv from a Muse gemini_app_data folder."""
    counts = {"tests_index": 0, "grades_csv": 0}
    idx_path = bundle_dir / "tests_index.json"
    if idx_path.exists():
        counts["tests_index"] = import_tests_index_json(repo, idx_path)
    grade_files = sorted(bundle_dir.glob("grades_v*.csv"))
    if grade_files:
        counts["grades_csv"] = import_grades_csv(repo, grade_files[-1])
    return counts


def summarize_phase2a_json(json_path: Path) -> Tuple[Dict[str, Any], str]:
    """Read phase2a_replay_numbers.json or phase2a_rerun_numbers.json and return diagnostics."""
    data = json.loads(json_path.read_text(encoding="utf-8"))
    return data, f"Loaded Phase 2A metrics from {json_path.name}"
