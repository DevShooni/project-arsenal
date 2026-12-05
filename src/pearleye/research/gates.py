"""Ruler v2 statistical gate and placebo evaluator for strategy admission."""

import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence

from pearleye.domain.enums import Verdict


@dataclass
class GateInput:
    """Metrics required to score a strategy under Ruler v2."""

    per_trade_net_returns_pct: Sequence[float]
    per_trade_net_pnl: Sequence[float]
    pooled_return_pct: float
    random_seed42_return_pct: float
    benchmark_return_pct: float
    avg_gross_pct_per_trade: float
    cost_assumption_pct: float
    max_drawdown_pct: float
    positive_blocks: int
    total_blocks: int
    month_close_share_pct: float
    quarter_close_share_pct: float
    capital: float = 10_000.0
    protocol: str = "W"                  # "W" (15% DD, >=5/9 blocks) or "B" (20% DD, all folds)
    placebo_median_return_pct: Optional[float] = None
    placebo_t_ge_2_share: Optional[float] = None
    fragility_count: int = 0


@dataclass
class GateEvaluation:
    """Structured Ruler v2 gate result."""

    verdict: Verdict
    binding_passed: int
    binding_total: int
    checks: Dict[str, bool]
    t_stat: float
    hhi: float
    denominator_guard_active: bool
    underpowered: bool
    placebo_void: bool
    notes: List[str] = field(default_factory=list)


def compute_t_stat(values: Sequence[float]) -> float:
    """Compute sample t-statistic (ddof=1) on per-trade net returns."""
    n = len(values)
    if n < 2:
        return 0.0
    mean = sum(values) / n
    var = sum((v - mean) ** 2 for v in values) / (n - 1)
    sd = math.sqrt(var)
    if sd <= 1e-12:
        return 0.0
    return mean / (sd / math.sqrt(n))


def compute_hhi(per_trade_net_pnl: Sequence[float]) -> float:
    """Herfindahl-Hirschman Index over positive winning trade PnLs (Ruler v2 §2)."""
    winners = [p for p in per_trade_net_pnl if p > 0.0]
    total_win = sum(winners)
    if total_win <= 1e-12:
        return 1.0 if per_trade_net_pnl else 0.0
    return sum((w / total_win) ** 2 for w in winners)


def evaluate_ruler_v2(inp: GateInput) -> GateEvaluation:
    """Score a strategy run against Ruler v2's 8 binding checks + non-binding benchmark + placebo."""
    n = len(inp.per_trade_net_returns_pct)
    t_stat = compute_t_stat(inp.per_trade_net_returns_pct)
    hhi = compute_hhi(inp.per_trade_net_pnl)
    pooled_pnl = sum(inp.per_trade_net_pnl)
    notes: List[str] = []

    dd_limit = 15.0 if inp.protocol.upper() == "W" else 20.0
    blocks_ok = (
        inp.positive_blocks >= 5
        if inp.protocol.upper() == "W" and inp.total_blocks == 9
        else inp.positive_blocks == inp.total_blocks and inp.total_blocks > 0
    )

    # Denominator guard (Ruler v2 §2.2): concentration is not adjudicable if |pooled| < 5% of capital
    denom_guard = abs(pooled_pnl) < (0.05 * inp.capital)
    if denom_guard:
        conc_ok = True
        notes.append("Concentration not adjudicable (denominator guard active: |pooled PnL| < 5% capital)")
    else:
        conc_ok = (
            hhi <= 0.08
            and inp.month_close_share_pct <= 25.0
            and inp.quarter_close_share_pct <= 40.0
        )

    checks: Dict[str, bool] = {
        "1_pooled_return_gt_0": inp.pooled_return_pct > 0.0,
        "2_beats_random_seed42": inp.pooled_return_pct > inp.random_seed42_return_pct,
        "3_beats_benchmark_nonbinding": inp.pooled_return_pct > inp.benchmark_return_pct,
        "4_avg_gross_gt_cost": inp.avg_gross_pct_per_trade > inp.cost_assumption_pct,
        "5_trade_count_ge_30": n >= 30,
        "6_max_drawdown": abs(inp.max_drawdown_pct) <= dd_limit,
        "7_concentration": conc_ok,
        "8_block_consistency": blocks_ok,
        "9_significance_t_ge_2": t_stat >= 2.0,
    }

    binding_keys = [k for k in checks if not k.endswith("_nonbinding") and not (denom_guard and k == "7_concentration")]
    binding_passed = sum(1 for k in binding_keys if checks[k])
    binding_total = len(binding_keys)
    all_binding_passed = binding_passed == binding_total

    underpowered = n < 150
    if underpowered:
        notes.append(f"UNDERPOWERED: {n} trades < 150 power threshold")

    # Placebo triggers V-2 (median >= 50% of real when real > 0) and V-3 (>= 5% perms at t >= 2.0)
    placebo_void = False
    if inp.pooled_return_pct > 0.0 and inp.placebo_median_return_pct is not None:
        if inp.placebo_median_return_pct >= 0.5 * inp.pooled_return_pct:
            placebo_void = True
            notes.append("Placebo V-2 triggered (median >= 50% of real return)")
    if inp.placebo_t_ge_2_share is not None and inp.placebo_t_ge_2_share >= 0.05:
        placebo_void = True
        notes.append(f"Placebo V-3 triggered ({inp.placebo_t_ge_2_share:.1%} perms >= t 2.0)")

    # Precedent (#106/#111/#112/#113): VOID only supersedes a full binding gate pass
    if all_binding_passed:
        if placebo_void:
            verdict = Verdict.VOID_PLACEBO
        elif inp.fragility_count > 0:
            verdict = Verdict.PASS_FRAGILE
        else:
            verdict = Verdict.PASS
    else:
        verdict = Verdict.FAIL_INCONCLUSIVE if underpowered else Verdict.FAIL_NULL

    return GateEvaluation(
        verdict=verdict,
        binding_passed=binding_passed,
        binding_total=binding_total,
        checks=checks,
        t_stat=round(t_stat, 4),
        hhi=round(hhi, 4),
        denominator_guard_active=denom_guard,
        underpowered=underpowered,
        placebo_void=placebo_void,
        notes=notes,
    )
