"""Book metrics for the Phase 2A portfolio test — design §9 pass criteria.

Pure functions (stdlib only) over monthly series. No data access, no
driver imports: the driver hands in leg/book/benchmark monthly returns
and equity curves, and these functions return the §9 numbers.

Pass criteria (design §9, all must pass; any one fails = the book fails):
  P1  Book return > EW benchmark return, net of all costs.
  P2  Monthly book-return t >= 2.0 (n = 120 months).
  P3  Book max drawdown <= 30% (the K1 kill level).
  P4  Book return > seed-42 random book (5-seed median reported).
  P5  Placebo clean: 200 perms; must NOT fire V-2 (median placebo book
      return >= 50% of real) or V-3 (placebo monthly t >= 2.0 in >= 5%
      of perms).
  P6  Contributor bar, per leg: correlations recorded BEFORE judging;
      sign-flip bootstrap (1,000 flips per leg, seed 42) — a leg passes
      iff the real book t exceeds the p95 of the flipped book t-stats.
  P7  Fragility F = 0: no variation flips the verdict. V1 cost stress,
      V2 half costs, V3 DD bar 25%, V4 tighter concentration (C10
      month/quarter <= 20%/32%), V5 6 blocks (>= 4/6 positive),
      V6 random median of seeds {42, 7, 123}.

Leg-level honest nulls (design §9): QV legs vs random decile through
the identical sizing stack; VOL leg vs cash/breakeven (monthly sleeve
t >= 2.0 and bootstrap CI excluding zero) — NOT random selection,
because the record shows the leg loses to random spreads.
"""

from __future__ import annotations

import math
import random
import statistics


def monthly_returns(equities: list) -> list:
    """Simple monthly returns between consecutive month-end equities."""
    return [equities[i] / equities[i - 1] - 1.0
            for i in range(1, len(equities)) if equities[i - 1] != 0]


def total_return(equities: list) -> float:
    """(final / initial - 1); 0.0 on a degenerate curve."""
    if len(equities) < 2 or equities[0] == 0:
        return 0.0
    return equities[-1] / equities[0] - 1.0


def t_stat(returns: list) -> float:
    """Mean / (sd / sqrt(n)), ddof=1. 0.0 when n < 2 or sd == 0 — a flat
    series carries no significance (same guard as #84's stats)."""
    n = len(returns)
    if n < 2:
        return 0.0
    sd = statistics.stdev(returns)
    if sd == 0:
        return 0.0
    return statistics.mean(returns) / (sd / math.sqrt(n))


def max_drawdown(equities: list) -> dict:
    """Max peak-to-trough drawdown, percent, with peak/trough indices."""
    peak = None
    worst = {"pct": 0.0, "peak_idx": 0, "trough_idx": 0}
    for i, eq in enumerate(equities):
        if peak is None or eq > peak:
            peak = eq
            peak_idx = i
        dd = (peak - eq) / peak * 100.0 if peak else 0.0
        if dd > worst["pct"]:
            worst = {"pct": dd, "peak_idx": peak_idx, "trough_idx": i}
    return worst


def blocks_positive(monthly: list, n_blocks: int = 6) -> dict:
    """Split monthly returns into n contiguous blocks; count positive
    blocks (design §9 P7 V5: >= 4/6 positive)."""
    if not monthly:
        return {"n_blocks": 0, "n_positive": 0, "block_returns": []}
    size = math.ceil(len(monthly) / n_blocks)
    blocks = [monthly[i * size:(i + 1) * size]
              for i in range(n_blocks) if monthly[i * size:(i + 1) * size]]
    rets = [math.prod(1.0 + r for r in b) - 1.0 for b in blocks]
    return {"n_blocks": len(blocks),
            "n_positive": sum(1 for r in rets if r > 0),
            "block_returns": [round(r * 100, 2) for r in rets]}


def concentration_shares(monthly_pnl: list) -> dict:
    """C10 diagnostic on monthly book P&L (dollars): share of total
    POSITIVE monthly P&L in the single best month and in the single
    best quarter (3 consecutive months). P7 V4 applies the tighter
    bounds (month <= 20%, quarter <= 32%); the base C10 bounds are
    25%/40% (grading system / ruler v2)."""
    wins = [p for p in monthly_pnl if p > 0]
    gross = sum(wins)
    if gross <= 0:
        return {"month_share_pct": None, "quarter_share_pct": None}
    month_share = max(monthly_pnl) / gross * 100.0
    best_q = 0.0
    for i in range(len(monthly_pnl) - 2):
        q = sum(monthly_pnl[i:i + 3])
        best_q = max(best_q, q)
    return {"month_share_pct": round(month_share, 2),
            "quarter_share_pct": round(best_q / gross * 100.0, 2)}


def contributor_bar(leg_monthly: dict, book_monthly: list,
                    seed: int = 42, n_flips: int = 1000) -> dict:
    """Design §9 P6 / #89 §7 contributor bar, per leg.

    Correlations of each leg's monthly returns to the book are recorded
    BEFORE judging. Then a sign-flip bootstrap (n_flips per leg, seed):
    flip the leg's monthly signs at random, rebuild the book as
    book - leg + flipped leg, and take the t-stat of the flipped book.
    A leg passes iff the real book t exceeds the p95 of its flipped
    book t-stats. A passenger leg — one whose contribution is noise —
    fails, because flipping its signs barely moves the book t.
    """
    real_t = t_stat(book_monthly)
    out = {}
    for leg, series in leg_monthly.items():
        corr = None
        if len(series) == len(book_monthly) and len(series) > 1:
            try:
                corr = statistics.correlation(series, book_monthly)
            except statistics.StatisticsError:
                corr = None
        rng = random.Random(seed)
        flipped_ts = []
        for _ in range(n_flips):
            flipped = [(-r if rng.random() < 0.5 else r) for r in series]
            rebuilt = [b - l + f for b, l, f in
                       zip(book_monthly, series, flipped)]
            flipped_ts.append(t_stat(rebuilt))
        flipped_ts.sort()
        p95 = flipped_ts[int(0.95 * len(flipped_ts))]
        out[leg] = {"correlation_to_book": (round(corr, 4)
                                            if corr is not None else None),
                    "real_book_t": round(real_t, 4),
                    "flipped_p95_t": round(p95, 4),
                    "passes": bool(real_t > p95)}
    return out


def bootstrap_ci(returns: list, n_resamples: int = 10000,
                 seed: int = 42) -> list:
    """Bootstrap 95% CI of the mean monthly return, percent (same
    construction as #84's bootstrap_ci, stdlib only)."""
    rng = random.Random(seed)
    n = len(returns)
    if n == 0:
        return [0.0, 0.0]
    means = []
    for _ in range(n_resamples):
        sample = [returns[rng.randrange(n)] for _ in range(n)]
        means.append(statistics.mean(sample))
    means.sort()
    lo = means[int(0.025 * len(means))] * 100.0
    hi = means[int(0.975 * len(means))] * 100.0
    return [round(lo, 4), round(hi, 4)]


def report_metrics(book_equities: list, leg_equities: dict,
                   benchmark_monthly: list,
                   random_book_return: float | None = None,
                   random_book_returns: dict | None = None,
                   placebo_median_return: float | None = None,
                   placebo_t_share: float | None = None,
                   fragility: dict | None = None) -> dict:
    """Assemble the §9 P1–P7 verdict inputs for a completed replay run.

    book_equities: month-end book equities, initial point first (n+1
    points for n months). leg_equities: {leg: same-length list}.
    benchmark_monthly: benchmark monthly returns (n values).
    random_book_return / placebo_* / fragility come from the driver's
    variation runs (replay_driver.run_variations); None means that
    check was not run, and its verdict field is None (not passed).
    """
    book_m = monthly_returns(book_equities)
    book_ret = total_return(book_equities)
    bench_ret = math.prod(1.0 + r for r in benchmark_monthly) - 1.0 \
        if benchmark_monthly else 0.0
    dd = max_drawdown(book_equities)
    leg_monthly = {leg: monthly_returns(eq)
                   for leg, eq in leg_equities.items()}
    contrib = contributor_bar(leg_monthly, book_m) if leg_monthly else {}
    monthly_pnl = [book_equities[i] - book_equities[i - 1]
                   for i in range(1, len(book_equities))]
    conc = concentration_shares(monthly_pnl)
    blocks = blocks_positive(book_m)
    p1 = book_ret > bench_ret
    p2 = t_stat(book_m) >= 2.0
    p3 = dd["pct"] <= 30.0
    p4 = (book_ret > random_book_return) if random_book_return is not None else None
    p5_v2 = (placebo_median_return >= 0.5 * book_ret) \
        if placebo_median_return is not None else None
    p5_v3 = (placebo_t_share >= 0.05) if placebo_t_share is not None else None
    p5 = (not p5_v2 and not p5_v3) if p5_v2 is not None else None
    p6 = all(v["passes"] for v in contrib.values()) if contrib else None
    f = None
    if fragility is not None:
        f = sum(1 for v in fragility.values() if v.get("flips_verdict"))
    p7 = (f == 0) if f is not None else None
    verdicts = {"P1_beats_benchmark": p1, "P2_monthly_t": p2,
                "P3_drawdown": p3, "P4_beats_random": p4,
                "P5_placebo_clean": p5, "P6_contributor_bar": p6,
                "P7_fragility_zero": p7}
    passed = all(v is True for v in verdicts.values())
    return {
        "book_return_pct": round(book_ret * 100, 2),
        "benchmark_return_pct": round(bench_ret * 100, 2),
        "monthly_t": round(t_stat(book_m), 4),
        "n_months": len(book_m),
        "max_drawdown_pct": round(dd["pct"], 2),
        "max_drawdown_peak_idx": dd["peak_idx"],
        "max_drawdown_trough_idx": dd["trough_idx"],
        "random_book_return_pct": (round(random_book_return * 100, 2)
                                   if random_book_return is not None else None),
        "placebo_median_return_pct": (round(placebo_median_return * 100, 2)
                                      if placebo_median_return is not None else None),
        "placebo_t_share": placebo_t_share,
        "contributor_bar": contrib,
        "concentration": conc,
        "blocks": blocks,
        "fragility_F": f,
        "fragility": fragility,
        "verdicts": verdicts,
        "book_passes": passed,
    }
