"""Portfolio-level exposure limits, sleeve scaling, and symbol netting."""

from dataclasses import dataclass
from typing import Dict, List, Tuple

from pearleye.config import PortfolioPolicy
from pearleye.domain.models import SleeveDefinition, TargetAllocation


@dataclass
class ConstrainedTargets:
    """Netted, risk-capped symbol weights across the total portfolio."""

    symbol_weights: Dict[str, float]
    contributing_sleeves: Dict[str, Dict[str, float]]
    gross_exposure_pct: float
    net_exposure_pct: float
    warnings: List[str]


def combine_and_constrain_targets(
    sleeves: List[SleeveDefinition],
    raw_targets: List[TargetAllocation],
    policy: PortfolioPolicy,
) -> ConstrainedTargets:
    """Scale sleeve targets by capital weight and governor, net by symbol, and apply portfolio caps."""
    sleeve_map = {s.sleeve_id: s for s in sleeves}
    warnings: List[str] = []

    symbol_weights: Dict[str, float] = {}
    contributors: Dict[str, Dict[str, float]] = {}

    max_sleeve_frac = policy.max_sleeve_weight_pct / 100.0
    for target in raw_targets:
        sleeve = sleeve_map.get(target.sleeve_id)
        if sleeve is None:
            warnings.append(f"Ignored target for unknown sleeve {target.sleeve_id}")
            continue
        effective_sleeve_weight = min(sleeve.target_capital_weight, max_sleeve_frac) * sleeve.governor_scale
        if sleeve.target_capital_weight > max_sleeve_frac:
            warnings.append(
                f"Capped sleeve {sleeve.sleeve_id} weight from {sleeve.target_capital_weight:.2%} to {max_sleeve_frac:.2%}"
            )
        if effective_sleeve_weight <= 0.0:
            continue

        portfolio_contrib = target.target_weight * effective_sleeve_weight
        if abs(portfolio_contrib) < 1e-9:
            continue
        symbol_weights[target.symbol] = symbol_weights.get(target.symbol, 0.0) + portfolio_contrib
        sym_contrib = contributors.setdefault(target.symbol, {})
        sym_contrib[target.sleeve_id] = sym_contrib.get(target.sleeve_id, 0.0) + portfolio_contrib

    # Cap single-symbol concentration
    max_sym_frac = policy.max_single_symbol_pct / 100.0
    for sym, w in list(symbol_weights.items()):
        if abs(w) > max_sym_frac:
            scale = max_sym_frac / abs(w)
            symbol_weights[sym] = max_sym_frac if w > 0 else -max_sym_frac
            for sid in contributors[sym]:
                contributors[sym][sid] *= scale
            warnings.append(f"Capped symbol {sym} weight from {w:.2%} to {symbol_weights[sym]:.2%}")

    # Enforce cash reserve floor and gross/net exposure caps
    max_investable = max(0.0, 1.0 - (policy.min_cash_reserve_pct / 100.0))
    max_gross = min(policy.max_gross_exposure_pct / 100.0, max_investable if policy.max_gross_exposure_pct <= 100.0 else policy.max_gross_exposure_pct / 100.0)
    max_net = min(policy.max_net_exposure_pct / 100.0, max_investable)

    gross = sum(abs(w) for w in symbol_weights.values())
    net = sum(symbol_weights.values())

    scale_factor = 1.0
    if gross > max_gross and gross > 0:
        scale_factor = min(scale_factor, max_gross / gross)
    if abs(net) > max_net and abs(net) > 0:
        scale_factor = min(scale_factor, max_net / abs(net))

    if scale_factor < 1.0:
        for sym in list(symbol_weights.keys()):
            symbol_weights[sym] *= scale_factor
            for sid in contributors[sym]:
                contributors[sym][sid] *= scale_factor
        warnings.append(f"Scaled portfolio exposures by {scale_factor:.3f} to satisfy cash/gross/net caps")

    # Drop near-zero residuals
    cleaned: Dict[str, float] = {}
    cleaned_contrib: Dict[str, Dict[str, float]] = {}
    for sym, w in symbol_weights.items():
        if abs(w) >= 1e-6:
            cleaned[sym] = w
            cleaned_contrib[sym] = contributors[sym]

    final_gross_pct = sum(abs(w) for w in cleaned.values()) * 100.0
    final_net_pct = sum(cleaned.values()) * 100.0
    return ConstrainedTargets(
        symbol_weights=cleaned,
        contributing_sleeves=cleaned_contrib,
        gross_exposure_pct=round(final_gross_pct, 2),
        net_exposure_pct=round(final_net_pct, 2),
        warnings=warnings,
    )
