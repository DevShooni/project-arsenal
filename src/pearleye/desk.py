"""Director desk helpers: scratch gate scores, a read-only look list, and governor dry-runs.

None of these functions write research records, governor history, or orders.
"""

import re
from dataclasses import asdict
from typing import Any, Dict, List, Optional, Sequence

from pearleye.config import GovernorPolicy
from pearleye.domain.enums import GovernorState
from pearleye.domain.models import RDHypothesis
from pearleye.research.gates import GateInput, evaluate_ruler_v2
from pearleye.research.rd_pipeline import CLOSED_FAMILIES
from pearleye.risk.governor import GraduatedGovernor, SleeveRiskMetrics
from pearleye.storage.repository import PearleyeRepository

_NUMBER_SPLIT = re.compile(r"[\s,]+")

CHECK_ROWS = (
    ("1_pooled_return_gt_0", "Pooled return > 0", True),
    ("2_beats_random_seed42", "Beats seed-42 random", True),
    ("3_beats_benchmark_nonbinding", "Beats benchmark", False),
    ("4_avg_gross_gt_cost", "Average gross > cost", True),
    ("5_trade_count_ge_30", "At least 30 trades", True),
    ("6_max_drawdown", "Drawdown inside protocol limit", True),
    ("7_concentration", "Concentration", True),
    ("8_block_consistency", "Block consistency", True),
    ("9_significance_t_ge_2", "t-stat at least 2.0", True),
)

_LOOK_LINES = {
    "question": "Question is open. Declare power and clear the closed-family check before data.",
    "data": "Data is open. Keep construction closed until this stage is done.",
    "construction": "Construction is open. Freeze the config before a first-window run.",
    "first_window": "First window is open. A result here still needs placebo and a second window.",
    "placebo_fragility": "Placebo and fragility are open. A placebo void replaces a full gate pass.",
    "second_window": "Second window is open. Keep it an untouched window on the frozen config.",
    "paper": "Paper is open. Paper evidence is a separate approval from admission.",
    "legacy_review": "Legacy label. It stays in the non-promotable lane until a new pass exists.",
}

_MAX_GOVERNOR_STEPS = 24
_GRADE_B_SHOWN = 12


def parse_number_list(value: Any, field_name: str) -> List[float]:
    """Parse a list of floats from a JSON array or a comma/whitespace-separated string."""
    if isinstance(value, list):
        raw: Sequence[Any] = value
    elif isinstance(value, str):
        raw = [part for part in _NUMBER_SPLIT.split(value.strip()) if part]
    else:
        raise ValueError(f"{field_name} must be a list of numbers or a separated string.")
    if not raw:
        raise ValueError(f"{field_name} needs at least one number.")
    parsed: List[float] = []
    for item in raw:
        try:
            parsed.append(float(item))
        except (TypeError, ValueError) as exc:
            raise ValueError(f"{field_name} contains a non-numeric value: {item}") from exc
    return parsed


def _required_float(body: Dict[str, Any], key: str) -> float:
    if key not in body or body[key] in ("", None):
        raise ValueError(f"{key} is required.")
    try:
        return float(body[key])
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{key} must be a number.") from exc


def _optional_float(body: Dict[str, Any], key: str) -> Optional[float]:
    if key not in body or body[key] in ("", None):
        return None
    try:
        return float(body[key])
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{key} must be a number.") from exc


def score_ruler_scratch(body: Dict[str, Any]) -> Dict[str, Any]:
    """Score one Ruler v2 worksheet. The result is not stored."""
    returns = parse_number_list(body.get("per_trade_net_returns_pct"), "per_trade_net_returns_pct")
    pnls = parse_number_list(body.get("per_trade_net_pnl"), "per_trade_net_pnl")
    if len(returns) != len(pnls):
        raise ValueError(
            f"Return and PnL lists must be the same length ({len(returns)} returns, {len(pnls)} PnLs)."
        )
    protocol = str(body.get("protocol") or "W").strip().upper()
    if protocol not in {"W", "B"}:
        raise ValueError("protocol must be W or B.")
    fragility = body.get("fragility_count", 0)
    try:
        fragility_count = int(fragility if fragility not in ("", None) else 0)
    except (TypeError, ValueError) as exc:
        raise ValueError("fragility_count must be an integer.") from exc
    if fragility_count < 0:
        raise ValueError("fragility_count cannot be negative.")

    evaluation = evaluate_ruler_v2(
        GateInput(
            per_trade_net_returns_pct=returns,
            per_trade_net_pnl=pnls,
            pooled_return_pct=_required_float(body, "pooled_return_pct"),
            random_seed42_return_pct=_required_float(body, "random_seed42_return_pct"),
            benchmark_return_pct=_required_float(body, "benchmark_return_pct"),
            avg_gross_pct_per_trade=_required_float(body, "avg_gross_pct_per_trade"),
            cost_assumption_pct=_required_float(body, "cost_assumption_pct"),
            max_drawdown_pct=_required_float(body, "max_drawdown_pct"),
            positive_blocks=int(_required_float(body, "positive_blocks")),
            total_blocks=int(_required_float(body, "total_blocks")),
            month_close_share_pct=_required_float(body, "month_close_share_pct"),
            quarter_close_share_pct=_required_float(body, "quarter_close_share_pct"),
            capital=float(body.get("capital") or 10_000.0),
            protocol=protocol,
            placebo_median_return_pct=_optional_float(body, "placebo_median_return_pct"),
            placebo_t_ge_2_share=_optional_float(body, "placebo_t_ge_2_share"),
            fragility_count=fragility_count,
        )
    )

    rows = []
    for key, label, binding in CHECK_ROWS:
        passed = bool(evaluation.checks[key])
        if key == "7_concentration" and evaluation.denominator_guard_active:
            status = "GUARDED"
            counts = False
        elif binding:
            status = "PASS" if passed else "FAIL"
            counts = True
        else:
            status = "INFO_PASS" if passed else "INFO_FAIL"
            counts = False
        rows.append({"key": key, "label": label, "binding": counts, "status": status})

    return {
        "saved": False,
        "kind": "scratch",
        "trade_count": len(returns),
        "verdict": evaluation.verdict.value,
        "binding_passed": evaluation.binding_passed,
        "binding_total": evaluation.binding_total,
        "t_stat": evaluation.t_stat,
        "hhi": evaluation.hhi,
        "underpowered": evaluation.underpowered,
        "placebo_void": evaluation.placebo_void,
        "denominator_guard_active": evaluation.denominator_guard_active,
        "notes": list(evaluation.notes),
        "rows": rows,
        "plain": _ruler_plain(evaluation.verdict.value, evaluation.binding_passed, evaluation.binding_total),
    }


def _ruler_plain(verdict: str, passed: int, total: int) -> str:
    tally = f"Binding tally {passed}/{total}."
    if verdict == "VOID_PLACEBO":
        return f"{tally} The binding checks passed, and a placebo void replaced that pass."
    if verdict == "PASS":
        return f"{tally} Binding checks passed with fragility at zero. Scratch only."
    if verdict == "PASS_FRAGILE":
        return f"{tally} Binding checks passed with fragility above zero. Scratch only."
    if verdict == "FAIL_INCONCLUSIVE":
        return f"{tally} The tally failed, and the sample is under the 150-trade power flag."
    return f"{tally} The binding tally failed."


def _power_declared(hyp: RDHypothesis) -> bool:
    enough_episodes = hyp.expected_trades >= 150
    enough_cycles = hyp.expected_monthly_cycles >= 60 and hyp.tail_bounds_defined
    return enough_episodes or enough_cycles


def build_next_look(repo: PearleyeRepository) -> Dict[str, Any]:
    """List hypotheses and Grade B tests that still need a human look. Read-only."""
    hypotheses = repo.list_hypotheses()
    summary = repo.research_summary()
    grade_b_count = int(summary["by_grade"].get("B", 0))
    grade_b = repo.list_research_tests(grade="B", limit=_GRADE_B_SHOWN)
    admitted = sum(1 for hyp in hypotheses if hyp.stage == "admission")

    items: List[Dict[str, str]] = []
    for hyp in hypotheses:
        if hyp.stage in {"admission", "rejected", "blocked"}:
            continue
        line = _LOOK_LINES.get(hyp.stage, "This record is waiting on a human look.")
        if hyp.stage == "question" and not _power_declared(hyp):
            line = (
                "Question is open, and the declared power floor is short: "
                "150 episodes, or 60 monthly cycles with tail bounds."
            )
        items.append(
            {
                "kind": "hypothesis",
                "id": hyp.hyp_id,
                "title": hyp.title,
                "line": line,
            }
        )
    for test in grade_b:
        items.append(
            {
                "kind": "grade_b",
                "id": str(test["test_id"]),
                "title": str(test.get("title") or ""),
                "line": "Grade B is a second-window queue before any paper use.",
            }
        )

    return {
        "saved": False,
        "headline": (
            f"{summary['total']} ledger tests. {admitted} hypotheses sit at admission. "
            f"{grade_b_count} Grade B tests wait on a second window."
        ),
        "admitted_hypotheses": admitted,
        "grade_b_count": grade_b_count,
        "grade_b_shown": len(grade_b),
        "research_total": summary["total"],
        "by_grade": summary["by_grade"],
        "items": items,
        "closed_families": sorted(CLOSED_FAMILIES.keys()),
    }


def dry_run_governor(policy: GovernorPolicy, body: Dict[str, Any]) -> Dict[str, Any]:
    """Walk a throwaway governor. The portfolio governor is not updated."""
    start = str(body.get("start_state") or GovernorState.NORMAL.value).strip().lower()
    try:
        start_state = GovernorState(start)
    except ValueError as exc:
        raise ValueError("start_state must be normal, throttled, stand_down, or recovering.") from exc

    raw_steps = body.get("steps")
    if not isinstance(raw_steps, list) or not raw_steps:
        raise ValueError("steps must be a non-empty list of drawdown and lag pairs.")
    if len(raw_steps) > _MAX_GOVERNOR_STEPS:
        raise ValueError(f"steps is limited to {_MAX_GOVERNOR_STEPS} ticks.")

    sleeve_id = str(body.get("sleeve_id") or "dry-run").strip() or "dry-run"
    governor = GraduatedGovernor(policy)
    governor.set_state(sleeve_id, start_state)
    walked: List[Dict[str, Any]] = []
    for index, step in enumerate(raw_steps, start=1):
        if not isinstance(step, dict):
            raise ValueError(f"Step {index} must be an object with drawdown_pct.")
        try:
            drawdown = float(step.get("drawdown_pct"))
            lag = float(step.get("trailing_12m_lag_pp") or 0.0)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"Step {index} needs numeric drawdown_pct and trailing_12m_lag_pp.") from exc
        transition = governor.evaluate(
            SleeveRiskMetrics(sleeve_id=sleeve_id, drawdown_pct=drawdown, trailing_12m_lag_pp=lag),
            timestamp=f"dry-run-{index}",
        )
        walked.append(
            {
                "step": index,
                "drawdown_pct": drawdown,
                "trailing_12m_lag_pp": lag,
                "state": governor.get_state(sleeve_id).value,
                "scale": governor.get_scale(sleeve_id),
                "changed": transition is not None,
                "reason": transition.reason if transition else "No state change on this tick.",
            }
        )

    return {
        "saved": False,
        "policy_note": (
            "This walk uses the tick-based cooldown governor in the current code. "
            "It does not apply a calendar K3/K4 release, and it does not change the portfolio."
        ),
        "start_state": start_state.value,
        "policy": asdict(policy),
        "steps": walked,
    }
