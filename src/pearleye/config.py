"""Core portfolio, risk, and execution configuration with paper-first safety defaults."""

from dataclasses import dataclass, field
from pathlib import Path

from pearleye.domain.enums import ExecutionMode


@dataclass
class GovernorPolicy:
    """Parameters for graduated drawdown scaling and automatic recovery."""

    throttle_drawdown_pct: float = 10.0
    stand_down_drawdown_pct: float = 18.0
    throttle_trail_lag_pp: float = 12.0   # Trailing 12m underperformance vs benchmark (pp)
    cooldown_ticks: int = 2               # Minimum evaluation ticks in STAND_DOWN before recovery check
    recovery_drawdown_pct: float = 8.0    # Max drawdown threshold to begin recovery
    recovery_trail_lag_pp: float = 5.0    # Benchmark lag must narrow inside this band
    recovering_steps: int = 2             # Number of healthy ticks at RECOVERING before NORMAL


@dataclass
class PortfolioPolicy:
    """Portfolio-wide exposure caps and operational safety rails."""

    initial_capital: float = 100_000.0
    execution_mode: ExecutionMode = ExecutionMode.SIMULATED
    allow_live_trading: bool = False  # Live execution disabled by default; explicit gate checked by broker
    min_cash_reserve_pct: float = 5.0
    max_gross_exposure_pct: float = 120.0
    max_net_exposure_pct: float = 100.0
    max_single_symbol_pct: float = 25.0
    max_sleeve_weight_pct: float = 45.0
    rebalance_min_notional: float = 100.0
    simulated_fee_bps: float = 2.5        # 2.5 bps per side (~5 bps round trip)
    simulated_slippage_bps: float = 2.5


@dataclass
class AppConfig:
    """Top-level configuration for the Pearleye backend."""

    db_path: Path = Path("data/pearleye.db")
    host: str = "127.0.0.1"
    port: int = 8420
    portfolio: PortfolioPolicy = field(default_factory=PortfolioPolicy)
    governor: GovernorPolicy = field(default_factory=GovernorPolicy)
