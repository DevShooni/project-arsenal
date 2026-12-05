"""Phase 2A scored replay — the ONE counted run.

Runs the full 2015-2024 three-leg book replay once under the frozen
pre-registration (arsenal/design/phase2a_replay_preregistration.md,
frozen 2026-12-04 03:41 UTC). Core replay only: reports P1, P2, P3
and P6. P4, P5, P7 are a separate later variation run.

Usage: .venv/bin/python run_phase2a.py
Outputs: phase2a_replay_report.md + phase2a_replay_numbers.json
"""

from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from book_metrics import (
    bootstrap_ci,
    max_drawdown,
    monthly_returns,
    report_metrics,
    t_stat,
    total_return,
)
from hist_options import HistoricalOptions
from qv_panel import QVPanel
from replay_driver import BookConfig, BookDriver

HERE = Path(__file__).parent


def main() -> None:
    t0 = time.time()
    hist = HistoricalOptions()
    qv = QVPanel()
    cfg = BookConfig()  # defaults are the frozen book (see prereg §6)
    assert cfg.capital == 100_000.0
    assert cfg.allocations == {"EY-LONG": 35_000.0, "ROE-LONG": 35_000.0,
                               "VOL": 30_000.0}
    assert cfg.legs == ("EY", "ROE", "VOL")
    assert (cfg.start, cfg.end) == ("2015-01-01", "2024-12-31")

    drv = BookDriver(cfg, hist, qv)
    res = drv.run()
    elapsed = time.time() - t0

    m = report_metrics(res.book_equities, res.leg_equities,
                       res.benchmark_monthly)

    # Per-leg returns and monthly t (diagnostic, not binding).
    leg_stats = {}
    for leg, curve in res.leg_equities.items():
        lm = monthly_returns(curve)
        leg_stats[leg] = {
            "total_return_pct": round(total_return(curve) * 100, 2),
            "monthly_t": round(t_stat(lm), 4),
            "max_drawdown_pct": round(max_drawdown(curve)["pct"], 2),
            "final_equity": round(curve[-1], 2),
            "n_months": len(lm),
        }

    # VOL leg-level honest null (design §9): cash/breakeven — monthly
    # sleeve t >= 2.0 and bootstrap CI excludes zero.
    vol_m = monthly_returns(res.leg_equities["VOL"])
    vol_t = t_stat(vol_m)
    vol_ci = bootstrap_ci(vol_m)
    vol_null_pass = bool(vol_t >= 2.0 and vol_ci[0] > 0.0)

    # Engine-fill vs backtest-cost reconciliation (design §3): QV fills
    # carry the engine fill model; the backtest assumption is 0.05%
    # round-trip. Execution cost per fill = adverse (price - mid) +
    # fee; compare the total against 0.05% of gross QV notional.
    qv_fills = [f for f in res.fills]
    gross_notional = sum(f.qty * f.mid for f in qv_fills)
    exec_cost = 0.0
    fees = 0.0
    for f in qv_fills:
        adverse = (f.price - f.mid) if f.side == "BUY" else (f.mid - f.price)
        exec_cost += f.qty * adverse + f.fee
        fees += f.fee
    backtest_assumed = 0.0005 * gross_notional

    # Vol entries / settlements / skips.
    entries = [e for e in res.trade_log if e["kind"] == "entry"]
    settles = [e for e in res.trade_log if e["kind"] == "settlement"]
    vol_realised = sum(e["realised_pnl"] for e in settles)
    max_loss_hits = sum(1 for e in settles
                        if e.get("realised_pnl", 0) < -2000)
    rec = drv.reconcile_book(None, res)

    numbers = {
        "preregistration": "arsenal/design/phase2a_replay_preregistration.md",
        "frozen_utc": "2026-12-04 03:41",
        "run_utc": "2026-12-04",
        "run_seconds": round(elapsed, 1),
        "window": ["2015-01-01", "2024-12-31"],
        "n_months": m["n_months"],
        "months": res.months,
        "book_equities": [round(x, 2) for x in res.book_equities],
        "leg_equities": {k: [round(x, 2) for x in v]
                         for k, v in res.leg_equities.items()},
        "benchmark_monthly": [round(r, 6) for r in res.benchmark_monthly],
        "metrics": m,
        "leg_stats": leg_stats,
        "vol_leg_null": {
            "monthly_t": round(vol_t, 4),
            "bootstrap_ci_95_pct": vol_ci,
            "passes_cash_breakeven": vol_null_pass,
        },
        "cost_reconciliation": {
            "qv_fills": len(qv_fills),
            "qv_gross_notional": round(gross_notional, 2),
            "engine_execution_cost": round(exec_cost, 2),
            "of_which_fees": round(fees, 2),
            "backtest_assumed_0_05pct": round(backtest_assumed, 2),
            "divergence_engine_minus_assumed": round(
                exec_cost - backtest_assumed, 2),
        },
        "vol_entries": len(entries),
        "vol_settlements": len(settles),
        "vol_realised_pnl": round(vol_realised, 2),
        "vol_max_loss_hits": max_loss_hits,
        "vol_skips": res.skips,
        "k1_latched": res.k1_latched,
        "k4_stood_down": res.k4_stood_down,
        "events": res.events,
        "reconcile_shape_check": rec,
        "p4_random": None,
        "p5_placebo": None,
        "p7_fragility": None,
        "deviations": [
            {
                "id": "D-1",
                "date": "2026-12-04",
                "what": "K4 look-ahead bug in replay_driver._check_k4: the "
                        "trailing-12m benchmark was taken as "
                        "bench_monthly[-12:], the last 12 of the FULL "
                        "120-month list, instead of the 12 months ending "
                        "at the check date.",
                "evidence": "Run 1 (voided): at the 2015-12-31 check the "
                            "K4 events record bench_12m_pct 15.84 — that "
                            "is 2024's trailing-12m benchmark, verified "
                            "independently. The correct 2015 trailing-12m "
                            "benchmark is +0.09%. Both QV legs were stood "
                            "down in year 1 on a benchmark from nine years "
                            "in the future (EY trailed by 10.31pp vs 2024, "
                            "only 5.44pp vs 2015; ROE 19.36pp vs 2024, "
                            "3.61pp vs 2015).",
                "fix": "Align the benchmark slice to the check date: "
                       "bench_monthly[n-12:n] with n = len(months)-1. "
                       "No frozen parameter changed (K4 still 10pp/12m). "
                       "All four harnesses re-run after the fix: driver "
                       "87/87, engine 26/26, options-data 54/54, sleeve "
                       "82/82.",
                "consequence": "Run 1 is VOIDED and preserved as "
                               "phase2a_replay_numbers_run1_voided.json / "
                               "phase2a_replay_report_run1_voided.md. "
                               "This execution is the single counted run. "
                               "Precedent: #111 D-0 (code fix, first run "
                               "discarded, single counted run post-fix).",
            }
        ],
        "findings": [
            {
                "id": "F-2A-1",
                "what": "The frozen benchmark compounds to +271.61% over "
                        "2015-2024, but the actual equal-weight S&P 500 "
                        "(RSP, Yahoo, verified live 2026-12-04) returned "
                        "+116.3% price / +156.2% total over Dec 2014 -> "
                        "Dec 2024. The frozen definition is an "
                        "equal-weight mean over the retrospective "
                        "price-file universe (655 files, 555 names priced "
                        "on 2014-12-31), not the S&P 500 as it was — "
                        "survivorship-tilted. The benchmark was computed "
                        "exactly as frozen (independent recompute "
                        "matches), so P1 is judged against it as frozen; "
                        "but P1 as frozen is nearly unwinnable and K4's "
                        "trailing comparisons inherit the same bias. "
                        "Recorded for the next pre-registration: the "
                        "benchmark needs a point-in-time universe or a "
                        "published EW index series. Not a reason to "
                        "change this run's benchmark — that would be "
                        "tuning after seeing numbers.",
            }
        ],
        "note": "P4/P5/P7 NOT RUN in this execution (separate later "
                "variation run under the same pre-registration). "
                "P1/P2/P3/P6 judged here; full Phase 2A verdict "
                "requires all of P1-P7.",
    }

    (HERE / "phase2a_replay_numbers.json").write_text(
        json.dumps(numbers, indent=2))
    _write_report(numbers, m, leg_stats)
    print(json.dumps({
        "book_return_pct": m["book_return_pct"],
        "benchmark_return_pct": m["benchmark_return_pct"],
        "monthly_t": m["monthly_t"],
        "max_drawdown_pct": m["max_drawdown_pct"],
        "contributor_bar": m["contributor_bar"],
        "verdicts": m["verdicts"],
        "vol_leg_null": numbers["vol_leg_null"],
        "k1_latched": res.k1_latched,
        "k4_stood_down": res.k4_stood_down,
        "vol_entries": len(entries),
        "vol_settlements": len(settles),
        "run_seconds": round(elapsed, 1),
    }, indent=2))


def _write_report(n: dict, m: dict, leg_stats: dict) -> None:
    v = m["verdicts"]
    lines = [
        "# Phase 2A Replay Report — Portfolio Test #1 (core run, P1–P3 + P6)",
        "",
        "Pre-registration: `arsenal/design/phase2a_replay_preregistration.md` "
        "(frozen 2026-12-04 03:41 UTC). One counted run; no tuning after "
        "seeing numbers. P4 (random book), P5 (placebo), P7 (fragility) "
        "were NOT run in this execution — separate later variation run "
        "under the same pre-registration. The R1 ablation is likewise "
        "deferred. This report never declares a full Phase 2A pass.",
        "",
        "## Headlines",
        "",
        f"- **Book return: {m['book_return_pct']}%** vs benchmark "
        f"{m['benchmark_return_pct']}% (P1: "
        f"{'PASS' if v['P1_beats_benchmark'] else 'FAIL'})",
        f"- **Monthly t: {m['monthly_t']}** over {m['n_months']} months "
        f"(P2: {'PASS' if v['P2_monthly_t'] else 'FAIL'})",
        f"- **Max drawdown: {m['max_drawdown_pct']}%** "
        f"(P3: {'PASS' if v['P3_drawdown'] else 'FAIL'})",
        f"- **Contributor bar (P6): "
        f"{'PASS' if v['P6_contributor_bar'] else 'FAIL'}** — "
        + "; ".join(
            f"{leg}: corr {c['correlation_to_book']}, real t "
            f"{c['real_book_t']} vs flipped p95 {c['flipped_p95_t']} "
            f"({'pass' if c['passes'] else 'FAIL'})"
            for leg, c in m["contributor_bar"].items()),
        f"- **K1 latched: {n['k1_latched']}** (latching = P3 fail by "
        f"construction); **K4 stood down: {', '.join(n['k4_stood_down']) or 'none'}**",
        "",
        "## Per-leg results",
        "",
    ]
    for leg, s in leg_stats.items():
        lines.append(
            f"- **{leg}**: total {s['total_return_pct']}%, monthly t "
            f"{s['monthly_t']}, max DD {s['max_drawdown_pct']}%, final "
            f"equity ${s['final_equity']:,.2f} (n={s['n_months']} months)")
    lines += [
        "",
        "### VOL leg-level honest null (cash/breakeven, design §9)",
        "",
        f"- Monthly sleeve t: {n['vol_leg_null']['monthly_t']} "
        f"(bar ≥ 2.0); bootstrap 95% CI of mean monthly return: "
        f"{n['vol_leg_null']['bootstrap_ci_95_pct']}% (bar: excludes "
        f"zero). **{'PASSES' if n['vol_leg_null']['passes_cash_breakeven'] else 'FAILS'}** "
        "its leg-level null.",
        f"- Vol entries: {n['vol_entries']}, settlements: "
        f"{n['vol_settlements']}, realised P&L: "
        f"${n['vol_realised_pnl']:,.2f}, max-loss hits: "
        f"{n['vol_max_loss_hits']}, skips: {len(n['vol_skips'])}.",
        "",
        "## Cost reconciliation (design §3)",
        "",
        f"- QV fills: {n['cost_reconciliation']['qv_fills']}; gross "
        f"notional ${n['cost_reconciliation']['qv_gross_notional']:,.2f}.",
        f"- Engine execution cost (adverse price-vs-mid + fees): "
        f"${n['cost_reconciliation']['engine_execution_cost']:,.2f} "
        f"(of which fees ${n['cost_reconciliation']['of_which_fees']:,.2f}).",
        f"- Backtest assumption (0.05% round-trip): "
        f"${n['cost_reconciliation']['backtest_assumed_0_05pct']:,.2f}.",
        f"- Divergence (engine − assumed): "
        f"${n['cost_reconciliation']['divergence_engine_minus_assumed']:,.2f}.",
        "",
        "## Concentration / blocks (diagnostic)",
        "",
        f"- C10: best month "
        f"{m['concentration']['month_share_pct']}% of positive monthly "
        f"P&L, best quarter "
        f"{m['concentration']['quarter_share_pct']}% (V4 bounds 20%/32% "
        "apply in P7).",
        f"- Blocks positive: {m['blocks']['n_positive']}/"
        f"{m['blocks']['n_blocks']} "
        f"({m['blocks']['block_returns']}).",
        "",
        "## Kill-switch events and skips",
        "",
        f"- Events: {len(n['events'])}.",
    ]
    for e in n["events"][:40]:
        lines.append(f"  - {e}")
    if len(n["events"]) > 40:
        lines.append(f"  - ... and {len(n['events']) - 40} more (see numbers JSON).")
    lines += [
        f"- Vol skips: {len(n['vol_skips'])}.",
    ]
    for s in n["vol_skips"][:40]:
        lines.append(f"  - {s}")
    if len(n["vol_skips"]) > 40:
        lines.append(f"  - ... and {len(n['vol_skips']) - 40} more (see numbers JSON).")
    lines += [
        "",
        "## Verdict (core only)",
        "",
        f"- P1 beats benchmark: {v['P1_beats_benchmark']}",
        f"- P2 monthly t ≥ 2.0: {v['P2_monthly_t']}",
        f"- P3 drawdown ≤ 30%: {v['P3_drawdown']}",
        f"- P6 contributor bar, every leg: {v['P6_contributor_bar']}",
        "- P4 beats random: NOT RUN",
        "- P5 placebo clean: NOT RUN",
        "- P7 fragility F = 0: NOT RUN",
        "",
        ("**Book verdict from this run: FAIL** — at least one core "
         "criterion failed, and any one fails = the book fails (§9). "
         "The variation run (P4/P5/P7) need not be run."
         if not (v["P1_beats_benchmark"] and v["P2_monthly_t"]
                 and v["P3_drawdown"] and v["P6_contributor_bar"])
         else "**Core verdict: CORE PASSES** — P1, P2, P3 and P6 all "
         "pass. Full Phase 2A verdict stays PENDING until P4, P5 and "
         "P7 land in the separate variation run."),
        "",
        "## Deviations and findings",
        "",
        "### D-1 — K4 look-ahead bug (fixed before this counted run)",
        "",
        "Run 1 of this replay (preserved as "
        "`phase2a_replay_numbers_run1_voided.json` / "
        "`phase2a_replay_report_run1_voided.md`) is VOIDED. Its K4 "
        "check took the trailing-12m benchmark as the last 12 of the "
        "FULL 120-month list — a look-ahead. At the 2015-12-31 check it "
        "used 2024's +15.84% (verified independently) instead of 2015's "
        "+0.09%, and stood down both QV legs in year 1 (EY trailed by "
        "10.31pp vs 2024 but only 5.44pp vs 2015; ROE 19.36pp vs 2024 "
        "but only 3.61pp vs 2015). The fix aligns the benchmark slice "
        "to the check date (`bench_monthly[n-12:n]`, n = len(months)-1). "
        "No frozen parameter changed. All four harnesses re-run after "
        "the fix: driver 87/87, engine 26/26, options-data 54/54, "
        "sleeve 82/82. Precedent: #111 D-0 (code fix, first run "
        "discarded, single counted run post-fix).",
        "",
        "### F-2A-1 — the frozen benchmark is survivorship-tilted",
        "",
        "The frozen benchmark compounds to +271.61% over 2015–2024, "
        "but the actual equal-weight S&P 500 (RSP, Yahoo, verified "
        "live 2026-12-04) returned +116.3% price / +156.2% total over "
        "the same window. The frozen definition is an equal-weight "
        "mean over the retrospective price-file universe (655 files, "
        "555 names priced on 2014-12-31), not the S&P 500 as it was. "
        "The benchmark was computed exactly as frozen (independent "
        "recompute matches), so P1 is judged against it as frozen — "
        "but P1 as frozen is nearly unwinnable and K4's trailing "
        "comparisons inherit the same bias. Recorded for the next "
        "pre-registration: the benchmark needs a point-in-time "
        "universe or a published EW index series. Not a reason to "
        "change this run's benchmark — that would be tuning after "
        "seeing numbers.",
        "",
        "## Equity curves (month-end, $)",
        "",
        "Months: " + ", ".join(n["months"]),
        "",
        "Book: " + ", ".join(f"{x:,.2f}" for x in n["book_equities"]),
        "",
    ]
    for leg, curve in n["leg_equities"].items():
        lines.append(f"{leg}: " + ", ".join(f"{x:,.2f}" for x in curve))
        lines.append("")
    lines += [
        "Benchmark monthly (%): "
        + ", ".join(f"{r * 100:.2f}" for r in n["benchmark_monthly"]),
        "",
        f"Run time: {n['run_seconds']}s. Numbers: "
        "`phase2a_replay_numbers.json`.",
        "",
    ]
    (HERE / "phase2a_replay_report.md").write_text("\n".join(lines))


if __name__ == "__main__":
    main()
