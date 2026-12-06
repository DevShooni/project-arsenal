"""Monthly-route tail-bound and stress acceptance computation (AG-013 §4.2)."""

from __future__ import annotations

import math
import random
import statistics
from typing import Literal, Optional, Sequence

from pearleye.research.power.contracts import (
    ArtifactReference,
    CarryTailModelSpec,
    DefinedRiskPayoffSpec,
    MonthlyCycleIndependenceArtifact,
    MonthlyTailBoundArtifact,
    StressScenarioResult,
    TailAcceptanceOutcome,
    TailRouteType,
    serialize_artifact,
)
from pearleye.research.power.estimator import BOOTSTRAP_REPLICATES, PowerEstimationError


UCB_INDEX = 9499  # nearest-rank empirical 95th percentile of 10,000 replicates
ES_TAIL_FRACTION = 0.025  # 97.5% Expected Shortfall

DEFINED_RISK_REQUIRED_STRESSES = frozenset(
    {"gap", "volatility", "early_assignment", "settlement", "correlated_underlying"}
)
CARRY_UNCAPPED_REQUIRED_STRESSES = frozenset(
    {"venue", "funding_reversal", "liquidity", "basis_gap"}
)


def expected_shortfall_975(losses: Sequence[float]) -> float:
    """Compute empirical 97.5% Expected Shortfall (mean of worst 2.5% losses)."""
    if not losses:
        raise PowerEstimationError("at least one cycle loss is required for ES calculation")
    if any(not math.isfinite(x) for x in losses):
        raise PowerEstimationError("cycle losses must be finite")
    tail_count = max(1, math.ceil(ES_TAIL_FRACTION * len(losses)))
    worst_losses = sorted(losses, reverse=True)[:tail_count]
    return statistics.mean(worst_losses)


def bootstrap_es_ucb95(
    losses: Sequence[float],
    block_length_cycles: int,
    seed: int,
) -> tuple[float, float]:
    """Return (es_975_estimate, one-sided 95% UCB) via seeded moving-block bootstrap."""
    n = len(losses)
    if block_length_cycles < 1:
        raise PowerEstimationError("block_length_cycles must be at least 1")
    if n < 2 * block_length_cycles:
        raise PowerEstimationError(
            f"tail bootstrap is underidentified at {block_length_cycles} cycles: fewer than two blocks"
        )
    if seed < 0:
        raise PowerEstimationError("bootstrap seed must be nonnegative")

    point_es = expected_shortfall_975(losses)
    windows = [list(range(start, start + block_length_cycles)) for start in range(n - block_length_cycles + 1)]
    rng = random.Random(seed)
    replicates: list[float] = []
    for _ in range(BOOTSTRAP_REPLICATES):
        sample_indexes: list[int] = []
        while len(sample_indexes) < n:
            sample_indexes.extend(rng.choice(windows))
        sample = [losses[index] for index in sample_indexes[:n]]
        replicates.append(expected_shortfall_975(sample))
    ucb95 = sorted(replicates)[UCB_INDEX]
    return point_es, ucb95


def evaluate_monthly_tail_bound(
    cycle_independence: MonthlyCycleIndependenceArtifact,
    cycle_independence_ref: ArtifactReference,
    *,
    route_type: TailRouteType,
    loss_unit: str,
    per_cycle_loss_budget: float,
    book_risk_budget: float,
    stress_results: Sequence[StressScenarioResult],
    reviewer: str,
    loss_field: Literal["net_pnl", "net_return"] = "net_pnl",
    block_length_cycles: Optional[int] = None,
    seed: Optional[int] = None,
    defined_risk_payoff: Optional[DefinedRiskPayoffSpec] = None,
    carry_tail_model: Optional[CarryTailModelSpec] = None,
) -> MonthlyTailBoundArtifact:
    """Evaluate AG-013 §4.2 tail-bound acceptance for a monthly-cycle run."""
    serialized_cycles = serialize_artifact(cycle_independence)
    if cycle_independence_ref.sha256 != serialized_cycles.sha256:
        raise PowerEstimationError("cycle_independence_ref SHA-256 does not match canonical content")
    if cycle_independence_ref.artifact_id != serialized_cycles.artifact_id:
        raise PowerEstimationError("cycle_independence_ref artifact_id does not match canonical content")
    if cycle_independence_ref.schema_version != cycle_independence.schema_version:
        raise PowerEstimationError("cycle_independence_ref schema_version mismatch")
    if per_cycle_loss_budget <= 0 or not math.isfinite(per_cycle_loss_budget):
        raise PowerEstimationError("per_cycle_loss_budget must be finite and positive")
    if book_risk_budget <= 0 or not math.isfinite(book_risk_budget):
        raise PowerEstimationError("book_risk_budget must be finite and positive")
    if not loss_unit.strip():
        raise PowerEstimationError("loss_unit must be nonempty")
    if not reviewer.strip():
        raise PowerEstimationError("reviewer must be nonempty")

    eff_block = cycle_independence.block_length_cycles if block_length_cycles is None else block_length_cycles
    eff_seed = cycle_independence.seed if seed is None else seed

    losses = [-float(getattr(cycle, loss_field)) for cycle in cycle_independence.cycles]
    es_est, es_ucb95 = bootstrap_es_ucb95(losses, eff_block, eff_seed)

    stress_list = list(stress_results)
    max_stress_loss = max((item.stressed_loss for item in stress_list), default=0.0)
    within_book_budget = bool(stress_list) and max_stress_loss <= book_risk_budget and all(
        item.within_book_budget and item.stressed_loss <= book_risk_budget for item in stress_list
    )

    present_categories = {item.category for item in stress_list}
    outcome: TailAcceptanceOutcome
    reason: str
    within_cycle_budget = es_ucb95 <= per_cycle_loss_budget

    if route_type == "defined_risk_spread":
        missing_stresses = sorted(DEFINED_RISK_REQUIRED_STRESSES - present_categories)
        if defined_risk_payoff is None:
            outcome = "NOT_VERIFIED"
            reason = "defined_risk_payoff artifact is missing"
        elif not defined_risk_payoff.contracts_fully_identified:
            outcome = "NOT_VERIFIED"
            reason = "defined-risk contracts are not fully identified"
        elif not defined_risk_payoff.legs_bounded_and_verified:
            outcome = "NOT_VERIFIED"
            reason = "defined-risk legs, collateral, and costs are not bounded and verified"
        elif defined_risk_payoff.execution_can_exceed_bound:
            outcome = "NOT_VERIFIED"
            reason = "actual execution can exceed contractual model bound"
        elif defined_risk_payoff.total_defined_max_loss + 1e-12 < (
            defined_risk_payoff.contractual_max_loss + defined_risk_payoff.fees_and_execution_costs
        ):
            outcome = "NOT_VERIFIED"
            reason = "total_defined_max_loss omits contractual_max_loss or fees_and_execution_costs"
        elif missing_stresses:
            outcome = "NOT_VERIFIED"
            reason = f"missing required defined-risk stress scenarios: {', '.join(missing_stresses)}"
        else:
            within_cycle_budget = (
                es_ucb95 <= per_cycle_loss_budget
                and defined_risk_payoff.total_defined_max_loss <= per_cycle_loss_budget
            )
            if not within_cycle_budget:
                outcome = "NOT_MET"
                reason = "defined-risk ES UCB95 or total defined max loss exceeds per_cycle_loss_budget"
            elif not within_book_budget:
                outcome = "NOT_MET"
                reason = "portfolio stress loss exceeds book_risk_budget"
            else:
                outcome = "ACCEPTED"
                reason = "defined-risk payoff, stresses, and 95% ES UCB pass pre-registered budgets"
    elif route_type == "carry_uncapped":
        missing_stresses = sorted(CARRY_UNCAPPED_REQUIRED_STRESSES - present_categories)
        if carry_tail_model is None:
            outcome = "NOT_VERIFIED"
            reason = "carry_tail_model is missing"
        elif carry_tail_model.calibration_artifact is None and not carry_tail_model.structural_cap_evidenced:
            outcome = "NOT_VERIFIED"
            reason = "carry tail model lacks calibration artifact or evidenced structural cap"
        elif not carry_tail_model.independent_tail_support:
            outcome = "NOT_VERIFIED"
            reason = "carry tail model lacks independent tail support"
        elif not carry_tail_model.diagnostics_passed:
            outcome = "NOT_VERIFIED"
            reason = "carry tail model failed calibration/fit diagnostics"
        elif carry_tail_model.exceedance_count < carry_tail_model.min_exceedances_required:
            outcome = "NOT_VERIFIED"
            reason = "carry tail model exceedance_count is below min_exceedances_required"
        elif missing_stresses:
            outcome = "NOT_VERIFIED"
            reason = f"missing required carry stress scenarios: {', '.join(missing_stresses)}"
        elif not within_cycle_budget:
            outcome = "NOT_MET"
            reason = "97.5% ES 95% upper confidence bound exceeds per_cycle_loss_budget"
        elif not within_book_budget:
            outcome = "NOT_MET"
            reason = "portfolio stress loss exceeds book_risk_budget"
        else:
            outcome = "ACCEPTED"
            reason = "carry tail model diagnostics, stresses, and 95% ES UCB pass pre-registered budgets"
    else:
        raise PowerEstimationError(f"unsupported tail route_type: {route_type!r}")

    return MonthlyTailBoundArtifact(
        route_type=route_type,
        source_cycle_independence=cycle_independence_ref,
        loss_unit=loss_unit.strip(),
        per_cycle_loss_budget=per_cycle_loss_budget,
        book_risk_budget=book_risk_budget,
        block_length_cycles=eff_block,
        seed=eff_seed,
        es_975_estimate=es_est,
        es_975_ucb95=es_ucb95,
        defined_risk_payoff=defined_risk_payoff,
        carry_tail_model=carry_tail_model,
        stress_results=stress_list,
        max_stress_loss=max_stress_loss,
        within_cycle_budget=within_cycle_budget,
        within_book_budget=within_book_budget,
        acceptance_outcome=outcome,
        accepted=(outcome == "ACCEPTED"),
        reason=reason,
        reviewer=reviewer.strip(),
    )


def serialize_monthly_tail_bound(artifact: MonthlyTailBoundArtifact):
    """Return canonical JCS bytes and SHA-256 identity for monthly tail-bound evidence."""
    return serialize_artifact(artifact)
