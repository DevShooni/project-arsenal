"""Order planning and netting from constrained target weights to OrderIntents."""

from typing import Dict, List

from pearleye.config import PortfolioPolicy
from pearleye.domain.models import MarketSnapshot, OrderIntent
from pearleye.risk.portfolio_limits import ConstrainedTargets


def plan_rebalance_orders(
    targets: ConstrainedTargets,
    current_positions: Dict[str, float],
    total_equity: float,
    snapshot: MarketSnapshot,
    policy: PortfolioPolicy,
) -> List[OrderIntent]:
    """Diff desired target weights against current holdings and emit netted OrderIntents.

    Sells are ordered before buys so freed cash is available in the same cycle.
    """
    all_symbols = set(current_positions.keys()) | set(targets.symbol_weights.keys())
    sells: List[OrderIntent] = []
    buys: List[OrderIntent] = []

    for sym in sorted(all_symbols):
        px = snapshot.prices.get(sym)
        if not px or px <= 0:
            continue
        desired_weight = targets.symbol_weights.get(sym, 0.0)
        desired_notional = desired_weight * total_equity
        current_qty = current_positions.get(sym, 0.0)
        current_notional = current_qty * px
        delta_notional = desired_notional - current_notional

        if abs(delta_notional) < policy.rebalance_min_notional:
            continue

        qty = abs(delta_notional) / px
        side = "BUY" if delta_notional > 0 else "SELL"
        intent = OrderIntent(
            symbol=sym,
            side=side,
            quantity=round(qty, 6),
            estimated_price=px,
            notional=round(abs(delta_notional), 2),
            contributing_sleeves=targets.contributing_sleeves.get(sym, {}),
        )
        if side == "SELL":
            sells.append(intent)
        else:
            buys.append(intent)

    return sells + buys
