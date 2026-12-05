"""Core typed domain objects for Pearleye."""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from pearleye.domain.enums import (
    ExecutionMode,
    GovernorState,
    IncomeCategory,
    LifecycleStage,
    RiskTier,
    Verdict,
)


def utc_now_iso() -> str:
    """Return current UTC timestamp in ISO-8601 format."""
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


@dataclass
class MarketSnapshot:
    """Point-in-time market prices and volatility regime inputs passed to sleeves."""

    timestamp: str
    prices: Dict[str, float]
    cash_yield_annual_pct: float = 4.25
    benchmark_return_12m_pct: float = 0.0
    vix_level: Optional[float] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class TargetAllocation:
    """Target weight emitted by a single sleeve for one instrument."""

    sleeve_id: str
    symbol: str
    target_weight: float  # Fraction of sleeve's allocated capital (-1.0 to 1.0)
    rationale: str = ""
    asset_class: str = "equity"


@dataclass
class OrderIntent:
    """Netted portfolio-level order ready for risk check and broker routing."""

    symbol: str
    side: str  # "BUY" or "SELL"
    quantity: float
    estimated_price: float
    notional: float
    contributing_sleeves: Dict[str, float] = field(default_factory=dict)


@dataclass
class FillRecord:
    """Executed fill returned by a broker adapter."""

    order_id: str
    symbol: str
    side: str
    quantity: float
    fill_price: float
    notional: float
    fee: float
    slippage_cost: float
    timestamp: str
    mode: ExecutionMode


@dataclass
class SleeveDefinition:
    """Registry record for an algorithm / portfolio sleeve."""

    sleeve_id: str
    name: str
    tier: RiskTier
    stage: LifecycleStage
    target_capital_weight: float
    max_drawdown_pct: float
    description: str = ""
    grade: str = "UNGRADED"
    verdict: Verdict = Verdict.PENDING
    t_stat: Optional[float] = None
    sharpe: Optional[float] = None
    return_pct: Optional[float] = None
    trade_count: int = 0
    placebo_void: Optional[bool] = None
    gate_score: str = ""
    source_ref: str = ""
    governor_state: GovernorState = GovernorState.NORMAL
    governor_scale: float = 1.0
    updated_at: str = field(default_factory=utc_now_iso)


@dataclass
class IncomeEntry:
    """Realized cash-flow / income attribution event."""

    timestamp: str
    sleeve_id: str
    category: IncomeCategory
    amount: float
    description: str = ""


@dataclass
class GovernorTransition:
    """Audit record when a sleeve governor changes state."""

    timestamp: str
    sleeve_id: str
    from_state: GovernorState
    to_state: GovernorState
    scale: float
    reason: str
    metrics: Dict[str, Any] = field(default_factory=dict)


@dataclass
class PortfolioSnapshot:
    """Persisted portfolio valuation and passive-income state at an orchestrator tick."""

    timestamp: str
    total_equity: float
    cash_balance: float
    invested_notional: float
    gross_exposure_pct: float
    net_exposure_pct: float
    realized_income_total: float
    unrealized_pnl: float
    drawdown_pct: float
    monthly_income_run_rate: float
    mode: ExecutionMode
    positions: Dict[str, float] = field(default_factory=dict)
    sleeve_equities: Dict[str, float] = field(default_factory=dict)


@dataclass
class RDHypothesis:
    """Tracked hypothesis moving through the eight-stage research curriculum."""

    hyp_id: str
    title: str
    family: str
    tier: RiskTier
    stage: str
    payer_mechanism: str
    data_route: str
    guardrail: str
    expected_trades: int = 150
    expected_monthly_cycles: int = 0
    tail_bounds_defined: bool = False
    cost_model: str = "0.05% RT (equities) / 0.10% RT (crypto spot)"
    benchmark: str = "RSP (point-in-time EW) or 0% cash for carry/hedged"
    assigned_to: str = "Quant-AI-Queue"
    verdict: Verdict = Verdict.PENDING
    t_stat: Optional[float] = None
    return_pct: Optional[float] = None
    notes: str = ""
    updated_at: str = field(default_factory=utc_now_iso)
