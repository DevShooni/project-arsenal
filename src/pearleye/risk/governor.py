"""Graduated 4-state sleeve governor with explicit cooldown and re-entry recovery.

Fixes the Phase 2A permanent stand-down bug (K3/K4) by pairing drawdown and
benchmark-lag de-risking with deterministic recovery rules.
"""

from dataclasses import dataclass
from typing import Dict, Optional

from pearleye.config import GovernorPolicy
from pearleye.domain.enums import GovernorState
from pearleye.domain.models import GovernorTransition, utc_now_iso


@dataclass
class SleeveRiskMetrics:
    """Point-in-time risk metrics evaluated by the governor for one sleeve."""

    sleeve_id: str
    drawdown_pct: float
    trailing_12m_lag_pp: float = 0.0  # benchmark_12m - leg_12m (positive = lagging)


@dataclass
class _GovernorTracker:
    state: GovernorState = GovernorState.NORMAL
    scale: float = 1.0
    cooldown_ticks: int = 0
    recovery_streak: int = 0


class GraduatedGovernor:
    """Stateful per-sleeve governor transitioning NORMAL <-> THROTTLED <-> STAND_DOWN <-> RECOVERING."""

    SCALE_BY_STATE = {
        GovernorState.NORMAL: 1.0,
        GovernorState.THROTTLED: 0.5,
        GovernorState.STAND_DOWN: 0.0,
        GovernorState.RECOVERING: 0.25,
    }

    def __init__(self, policy: GovernorPolicy) -> None:
        self.policy = policy
        self._trackers: Dict[str, _GovernorTracker] = {}

    def set_state(self, sleeve_id: str, state: GovernorState, scale: Optional[float] = None) -> None:
        """Initialize or restore a sleeve tracker state (e.g. from persisted DB)."""
        resolved_scale = self.SCALE_BY_STATE[state] if scale is None else scale
        self._trackers[sleeve_id] = _GovernorTracker(state=state, scale=resolved_scale)

    def get_scale(self, sleeve_id: str) -> float:
        """Return current allocation multiplier for a sleeve."""
        tracker = self._trackers.get(sleeve_id)
        return tracker.scale if tracker else 1.0

    def get_state(self, sleeve_id: str) -> GovernorState:
        """Return current governor state for a sleeve."""
        tracker = self._trackers.get(sleeve_id)
        return tracker.state if tracker else GovernorState.NORMAL

    def evaluate(
        self, metrics: SleeveRiskMetrics, timestamp: Optional[str] = None
    ) -> Optional[GovernorTransition]:
        """Evaluate metrics and update state; returns GovernorTransition only if state/scale changed."""
        ts = timestamp or utc_now_iso()
        tracker = self._trackers.setdefault(metrics.sleeve_id, _GovernorTracker())
        prev_state = tracker.state
        prev_scale = tracker.scale

        dd = metrics.drawdown_pct
        lag = metrics.trailing_12m_lag_pp
        severe_breach = dd >= self.policy.stand_down_drawdown_pct
        moderate_breach = (
            dd >= self.policy.throttle_drawdown_pct
            or lag >= self.policy.throttle_trail_lag_pp
        )
        recovered = (
            dd <= self.policy.recovery_drawdown_pct
            and lag <= self.policy.recovery_trail_lag_pp
        )

        reason = ""
        if tracker.state == GovernorState.NORMAL:
            if severe_breach:
                tracker.state = GovernorState.STAND_DOWN
                tracker.scale = 0.0
                tracker.cooldown_ticks = 0
                tracker.recovery_streak = 0
                reason = f"Drawdown {dd:.2f}% >= stand-down bar {self.policy.stand_down_drawdown_pct:.2f}%"
            elif moderate_breach:
                tracker.state = GovernorState.THROTTLED
                tracker.scale = 0.5
                tracker.recovery_streak = 0
                reason = f"Throttle triggered (dd={dd:.2f}%, lag={lag:.2f}pp)"

        elif tracker.state == GovernorState.THROTTLED:
            if severe_breach:
                tracker.state = GovernorState.STAND_DOWN
                tracker.scale = 0.0
                tracker.cooldown_ticks = 0
                tracker.recovery_streak = 0
                reason = f"Escalated to stand-down (dd={dd:.2f}%)"
            elif recovered:
                tracker.recovery_streak += 1
                if tracker.recovery_streak >= self.policy.recovering_steps:
                    tracker.state = GovernorState.NORMAL
                    tracker.scale = 1.0
                    tracker.recovery_streak = 0
                    reason = "Recovered inside healthy band across required consecutive ticks"
            else:
                tracker.recovery_streak = 0

        elif tracker.state == GovernorState.STAND_DOWN:
            tracker.cooldown_ticks += 1
            if tracker.cooldown_ticks >= self.policy.cooldown_ticks and recovered:
                tracker.state = GovernorState.RECOVERING
                tracker.scale = 0.25
                tracker.recovery_streak = 1
                reason = (
                    f"Cooldown ({tracker.cooldown_ticks} ticks) complete and recovery criteria met "
                    f"(dd={dd:.2f}%, lag={lag:.2f}pp)"
                )

        elif tracker.state == GovernorState.RECOVERING:
            if severe_breach:
                tracker.state = GovernorState.STAND_DOWN
                tracker.scale = 0.0
                tracker.cooldown_ticks = 0
                tracker.recovery_streak = 0
                reason = f"Relapsed to stand-down during recovery (dd={dd:.2f}%)"
            elif moderate_breach:
                tracker.state = GovernorState.THROTTLED
                tracker.scale = 0.5
                tracker.recovery_streak = 0
                reason = f"Held at throttle during recovery (dd={dd:.2f}%, lag={lag:.2f}pp)"
            elif recovered:
                tracker.recovery_streak += 1
                if tracker.recovery_streak >= self.policy.recovering_steps + 1:
                    tracker.state = GovernorState.NORMAL
                    tracker.scale = 1.0
                    tracker.recovery_streak = 0
                    reason = "Completed phased ramp back to NORMAL (100%)"
                elif tracker.scale < 0.5:
                    tracker.scale = 0.5
                    reason = "Stepped recovery allocation from 25% to 50%"

        if tracker.state != prev_state or abs(tracker.scale - prev_scale) > 1e-9:
            return GovernorTransition(
                timestamp=ts,
                sleeve_id=metrics.sleeve_id,
                from_state=prev_state,
                to_state=tracker.state,
                scale=tracker.scale,
                reason=reason,
                metrics={
                    "drawdown_pct": round(dd, 3),
                    "trailing_12m_lag_pp": round(lag, 3),
                    "cooldown_ticks": tracker.cooldown_ticks,
                    "recovery_streak": tracker.recovery_streak,
                },
            )
        return None
