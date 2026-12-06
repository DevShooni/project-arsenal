"""Ruler v2 statistical gate and placebo evaluator for strategy admission."""

import math
from dataclasses import dataclass, field
from typing import Dict, List, Literal, Optional, Sequence

from pearleye.domain.enums import Verdict
from pearleye.research.power.contracts import PowerBasisStatus, PowerStatusArtifact
from pearleye.research.power.status import PowerVerificationResult, validate_gate_report_invariants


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


@dataclass(frozen=True)
class PowerQualificationBlock:
    """Separate Stage 0 power-qualification block adjacent to the nine-row tally."""

    declared_basis: Optional[str]
    observed_raw_count: Optional[int]
    effective_count: Optional[int]
    confidence_bound_lcb95: Optional[int]
    tail_accepted: Optional[bool]
    status: PowerBasisStatus
    gate_power_disposition: Literal["VERIFIED", "NOT_VERIFIED"]
    artifact_links: List[Dict[str, str]]
    reason: str
    underpowered_raw_diagnostic: bool


@dataclass
class GateV3Evaluation:
    """Gate-v3 evaluation preserving the nine-row tally with a separate power block."""

    verdict: Verdict
    binding_passed: int
    binding_total: int
    checks: Dict[str, bool]
    t_stat: float
    hhi: float
    denominator_guard_active: bool
    underpowered: bool
    placebo_void: bool
    power_block: PowerQualificationBlock
    promotable_to_paper_admission_deployment: bool
    notes: List[str] = field(default_factory=list)
    gate_version: str = "v3"
    run_id: Optional[str] = None


def _build_power_block(
    *,
    run_id: Optional[str],
    gate_version: str,
    raw_trade_count: int,
    underpowered_raw: bool,
    power_status: Optional[PowerStatusArtifact],
    verification: Optional[PowerVerificationResult],
) -> PowerQualificationBlock:
    effective_status: Optional[PowerStatusArtifact] = power_status
    override_reason: Optional[str] = None

    if verification is not None:
        if not verification.verified or not verification.gate_can_use_verified:
            effective_status = verification.resolved_status
            override_reason = f"power verification failed: {verification.reason}"
        else:
            effective_status = verification.resolved_status

    if effective_status is None:
        return PowerQualificationBlock(
            declared_basis=None,
            observed_raw_count=raw_trade_count,
            effective_count=None,
            confidence_bound_lcb95=None,
            tail_accepted=None,
            status=PowerBasisStatus.NOT_VERIFIED,
            gate_power_disposition="NOT_VERIFIED",
            artifact_links=[],
            reason=override_reason or "no run-linked power_status artifact provided",
            underpowered_raw_diagnostic=underpowered_raw,
        )

    if not run_id or effective_status.run_id != run_id or effective_status.gate_version != gate_version:
        return PowerQualificationBlock(
            declared_basis=effective_status.declared_basis,
            observed_raw_count=raw_trade_count,
            effective_count=None,
            confidence_bound_lcb95=None,
            tail_accepted=None,
            status=PowerBasisStatus.NOT_VERIFIED,
            gate_power_disposition="NOT_VERIFIED",
            artifact_links=[
                {"artifact_id": ref.artifact_id, "sha256": ref.sha256, "uri": ref.uri}
                for ref in effective_status.evidence_artifacts
            ],
            reason=(
                f"power_status run/gate linkage mismatch: expected run_id={run_id!r}, "
                f"gate_version={gate_version!r}, got run_id={effective_status.run_id!r}, "
                f"gate_version={effective_status.gate_version!r}"
            ),
            underpowered_raw_diagnostic=underpowered_raw,
        )

    is_verified = (
        override_reason is None
        and effective_status.status in (PowerBasisStatus.MET_EFFECTIVE_EPISODES, PowerBasisStatus.MET_MONTHLY_CYCLES)
        and effective_status.gate_power_verified
    )
    summary = effective_status.selected_route_summary
    return PowerQualificationBlock(
        declared_basis=effective_status.declared_basis,
        observed_raw_count=summary.raw_count if summary is not None else raw_trade_count,
        effective_count=summary.effective_count if summary is not None else None,
        confidence_bound_lcb95=summary.lcb95 if summary is not None else None,
        tail_accepted=summary.tail_accepted if summary is not None else None,
        status=effective_status.status if override_reason is None else PowerBasisStatus.NOT_VERIFIED,
        gate_power_disposition="VERIFIED" if is_verified else "NOT_VERIFIED",
        artifact_links=[
            {"artifact_id": ref.artifact_id, "sha256": ref.sha256, "uri": ref.uri}
            for ref in effective_status.evidence_artifacts
        ],
        reason=override_reason or effective_status.reason,
        underpowered_raw_diagnostic=underpowered_raw,
    )


def evaluate_gate_v3(
    inp: Optional[GateInput],
    *,
    run_id: Optional[str],
    gate_version: str = "v3",
    power_status: Optional[PowerStatusArtifact] = None,
    verification: Optional[PowerVerificationResult] = None,
    missing_required_evidence: bool = False,
    invalid_required_evidence: bool = False,
) -> GateV3Evaluation:
    """Apply ratified Gate v3 verdict precedence with a separate power-qualification block."""
    # Precedence 1: missing or invalid required evidence -> BLOCKED or NOT_EVALUABLE
    invalid_input = (
        inp is None
        or not inp.per_trade_net_returns_pct
        or len(inp.per_trade_net_returns_pct) != len(inp.per_trade_net_pnl)
        or inp.total_blocks <= 0
    )
    if missing_required_evidence or invalid_required_evidence or invalid_input:
        raw_n = len(inp.per_trade_net_returns_pct) if inp is not None else 0
        power_block = _build_power_block(
            run_id=run_id,
            gate_version=gate_version,
            raw_trade_count=raw_n,
            underpowered_raw=(raw_n < 150),
            power_status=power_status,
            verification=verification,
        )
        verdict = Verdict.NOT_EVALUABLE if (invalid_required_evidence or (inp is not None and invalid_input)) else Verdict.BLOCKED
        return GateV3Evaluation(
            verdict=verdict,
            binding_passed=0,
            binding_total=0,
            checks={},
            t_stat=0.0,
            hhi=0.0,
            denominator_guard_active=False,
            underpowered=(raw_n < 150),
            placebo_void=False,
            power_block=power_block,
            promotable_to_paper_admission_deployment=False,
            notes=["Required gate evidence is missing or invalid"],
            gate_version=gate_version,
            run_id=run_id,
        )

    assert inp is not None
    base = evaluate_ruler_v2(inp)
    report_rows = [
        {"name": name, "passed": passed}
        for name, passed in base.checks.items()
        if not name.endswith("_nonbinding") and not (base.denominator_guard_active and name == "7_concentration")
    ]
    # Validate the nine-row structure and unchanged binding tally arithmetic.
    if len(base.checks) != 9:
        raise ValueError(f"Gate v3 must preserve exactly 9 rows, got {len(base.checks)}")
    validate_gate_report_invariants(
        report_rows,
        binding_passed=base.binding_passed,
        binding_total=base.binding_total,
        expected_binding_total=len(report_rows),
    )

    power_block = _build_power_block(
        run_id=run_id,
        gate_version=gate_version,
        raw_trade_count=len(inp.per_trade_net_returns_pct),
        underpowered_raw=base.underpowered,
        power_status=power_status,
        verification=verification,
    )

    all_binding_passed = base.binding_passed == base.binding_total
    notes = list(base.notes)

    # Precedence 2: any binding-row failure -> FAIL_INCONCLUSIVE / FAIL_NULL (power cannot rescue)
    if not all_binding_passed:
        verdict = base.verdict
    # Precedence 3: all binding rows pass and placebo triggers -> VOID_PLACEBO
    elif base.placebo_void:
        verdict = Verdict.VOID_PLACEBO
    # Precedence 4: binding pass, clean placebo, power NOT_MET or NOT_VERIFIED -> PASS_PROVISIONAL
    elif power_block.gate_power_disposition != "VERIFIED":
        verdict = Verdict.PASS_PROVISIONAL
        notes.append(f"PASS_PROVISIONAL: power basis is {power_block.status.value} (paper/admission/deployment blocked)")
    # Precedence 5: binding pass, clean placebo, verified power, F > 0 -> PASS_FRAGILE
    elif inp.fragility_count > 0:
        verdict = Verdict.PASS_FRAGILE
    # Precedence 6: binding pass, clean placebo, verified power, F = 0 -> PASS
    else:
        verdict = Verdict.PASS

    promotable = (
        verdict == Verdict.PASS
        and power_block.gate_power_disposition == "VERIFIED"
        and not base.placebo_void
        and inp.fragility_count == 0
    )

    return GateV3Evaluation(
        verdict=verdict,
        binding_passed=base.binding_passed,
        binding_total=base.binding_total,
        checks=base.checks,
        t_stat=base.t_stat,
        hhi=base.hhi,
        denominator_guard_active=base.denominator_guard_active,
        underpowered=base.underpowered,
        placebo_void=base.placebo_void,
        power_block=power_block,
        promotable_to_paper_admission_deployment=promotable,
        notes=notes,
        gate_version=gate_version,
        run_id=run_id,
    )


def render_power_qualification_block(evaluation: GateV3Evaluation) -> str:
    """Render the separate power-qualification summary adjacent to the nine-row tally."""
    pb = evaluation.power_block
    raw_flag = f"UNDERPOWERED ({pb.observed_raw_count} < 150)" if evaluation.underpowered else f"raw={pb.observed_raw_count}"
    tail_text = f" · tail_accepted={pb.tail_accepted}" if pb.tail_accepted is not None else ""
    return (
        f"Binding tally {evaluation.binding_passed}/{evaluation.binding_total} · "
        f"raw-trade diagnostic {raw_flag} · "
        f"power basis {pb.status.value} ({pb.gate_power_disposition}){tail_text} · "
        f"disposition {evaluation.verdict.value}"
    )
