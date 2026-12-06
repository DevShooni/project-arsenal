"""Domain enumerations for Pearleye."""

from enum import Enum


class RiskTier(str, Enum):
    """Risk and consistency classification for portfolio sleeves."""

    CORE_YIELD = "core_yield"          # Tier 1: T-bills, cash sweep, defensive quality/value core
    CARRY_INCOME = "carry_income"      # Tier 2: Defined-risk VRP put-spreads, delta-neutral carry
    TACTICAL_ALPHA = "tactical_alpha"  # Tier 3: Higher-turnover / event / directional alpha


class LifecycleStage(str, Enum):
    """Sleeve deployment lifecycle, separate from the R&D ResearchStage."""

    IDEATION = "ideation"
    PREREGISTERED = "preregistered"
    BACKTESTED = "backtested"
    GAUNTLET_QUEUE = "gauntlet_queue"  # Grade B: requires untouched second-window validation
    PAPER_SHADOW = "paper_shadow"      # Simulated or broker paper account validation
    LIVE_ACTIVE = "live_active"        # Live capital (locked unless explicitly authorized)
    RETIRED = "retired"
    REJECTED = "rejected"


class ResearchStage(str, Enum):
    """Eight ordered research stages; separate from sleeve deployment lifecycle."""

    QUESTION = "question"
    DATA = "data"
    CONSTRUCTION = "construction"
    FIRST_WINDOW = "first_window"
    PLACEBO_FRAGILITY = "placebo_fragility"
    SECOND_WINDOW = "second_window"
    PAPER = "paper"
    ADMISSION = "admission"
    REJECTED = "rejected"
    BLOCKED = "blocked"
    LEGACY_REVIEW = "legacy_review"


LEGACY_RESEARCH_STAGE_MAP = {
    "ideation": ResearchStage.LEGACY_REVIEW.value,
    "preregistered": ResearchStage.LEGACY_REVIEW.value,
    "data_verified": ResearchStage.LEGACY_REVIEW.value,
    "backtested": ResearchStage.LEGACY_REVIEW.value,
    "gauntlet_queue": ResearchStage.LEGACY_REVIEW.value,
    "paper_shadow": ResearchStage.LEGACY_REVIEW.value,
}


def canonical_research_stage(stage: str) -> str:
    """Keep former stage labels visible in a non-promotable legacy lane."""
    return LEGACY_RESEARCH_STAGE_MAP.get(stage, stage)


class GovernorState(str, Enum):
    """Stateful graduated risk-control states with explicit re-entry."""

    NORMAL = "normal"          # 100% allocated weight
    THROTTLED = "throttled"    # 50% allocated weight after drawdown/underperformance trigger
    STAND_DOWN = "stand_down"  # 0% allocated weight; holds cooldown before re-entry evaluation
    RECOVERING = "recovering"  # 25% -> 50% ramp once recovery criteria hold


class ExecutionMode(str, Enum):
    """Execution environment mode. Paper/simulated is the safe default."""

    SIMULATED = "simulated"
    PAPER = "paper"
    LIVE = "live"


class Verdict(str, Enum):
    """Research evaluation outcomes aligned with Ruler v2 and Gate v3."""

    PASS = "PASS"
    PASS_PROVISIONAL = "PASS_PROVISIONAL"
    PASS_FRAGILE = "PASS_FRAGILE"
    FAIL_NULL = "FAIL_NULL"
    FAIL_INCONCLUSIVE = "FAIL_INCONCLUSIVE"
    VOID_PLACEBO = "VOID_PLACEBO"
    BLOCKED = "BLOCKED"
    NOT_EVALUABLE = "NOT_EVALUABLE"
    PENDING = "PENDING"


class IncomeCategory(str, Enum):
    """Cash-flow attribution buckets for passive-income tracking."""

    CASH_YIELD = "cash_yield"
    DIVIDEND = "dividend"
    OPTION_PREMIUM = "option_premium"
    FUNDING_CARRY = "funding_carry"
    REALIZED_TRADING = "realized_trading"
    FEE_OR_SLIPPAGE = "fee_or_slippage"
