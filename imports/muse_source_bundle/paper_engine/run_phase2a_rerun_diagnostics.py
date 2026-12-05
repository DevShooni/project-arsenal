"""Phase 2A re-run variation run — P4, P5, P7 diagnostics + R1 ablation.

Separate later variation run under the SAME frozen re-run
pre-registration (arsenal/design/phase2a_rerun_preregistration.md,
frozen 2026-12-04 10:15 UTC). The counted re-run core already landed
(book +149.58% vs RSP benchmark +159.30%, t 2.3751, DD 22.12%,
contributor bar FAIL on VOL — core verdict FAIL); this run is
diagnostic only — it never re-runs the counted core and cannot change
its verdict.

Config: identical to the counted re-run — BookConfig(
release_rule="time", benchmark_monthly=<frozen RSP series from
data/rsp_benchmark_monthly.json>). The R1 ablation disables R1 only;
the release rule and benchmark stay as in the counted re-run.

Resumable: progress is checkpointed to
phase2a_rerun_diagnostics_checkpoint.json after each phase (and every
25 placebo perms). A relaunch resumes from the checkpoint instead of
redoing completed phases.

Seed conventions (the pre-registration names no seed sets beyond
seed 42 for P4 and 200 perms for P5; these choices are recorded here):
- P4: seeds {42, 7, 123, 2024, 99}; seed 42 decides, 5-seed median
  reported. The 3-seed median {42, 7, 123} is also reported (it is the
  set the driver README documents and P7 V6 uses).
- P5: 200 perms, seeds 0..199. Median is the UPPER median of the 200
  (project convention for placebo medians).
- Per-leg QV twins: single-leg runs (EY-only, ROE-only) with
  random_qv_seed=42, same $35k allocation — the identical sizing stack
  with only that leg randomized, as in #102/#104 A1.

Usage: .venv/bin/python run_phase2a_rerun_diagnostics.py
Outputs: fills p4_random / p5_placebo / p7_fragility in
phase2a_rerun_numbers.json (nothing else in that file is touched),
adds r1_ablation, appends a diagnostics section to
phase2a_rerun_report.md. Progress: phase2a_rerun_diagnostics.log
"""

from __future__ import annotations

import json
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from book_metrics import (
    max_drawdown,
    monthly_returns,
    report_metrics,
    t_stat,
    total_return,
)
from hist_options import HistoricalOptions
from qv_panel import QVPanel
from replay_driver import (
    BookConfig,
    BookDriver,
    ReplayResult,
    placebo_book,
    random_book,
    run_fragility,
)

HERE = Path(__file__).parent
LOG = HERE / "phase2a_rerun_diagnostics.log"
CHECKPOINT = HERE / "phase2a_rerun_diagnostics_checkpoint.json"
NUMBERS = HERE / "phase2a_rerun_numbers.json"
REPORT = HERE / "phase2a_rerun_report.md"
RSP_FILE = HERE / "data" / "rsp_benchmark_monthly.json"

P4_SEEDS = [42, 7, 123, 2024, 99]
P5_SEEDS = list(range(200))  # 200 perms, seeds 0..199


def log(msg: str) -> None:
    line = f"[{time.strftime('%H:%M:%S')}] {msg}"
    print(line, flush=True)
    with LOG.open("a") as f:
        f.write(line + "\n")


def save_checkpoint(cp: dict) -> None:
    CHECKPOINT.write_text(json.dumps(cp, indent=2))


def leg_return(curve: list) -> float:
    return total_return(curve)


def run_summary(res: ReplayResult) -> dict:
    m = monthly_returns(res.book_equities)
    legs = {}
    for leg, curve in res.leg_equities.items():
        legs[leg] = {
            "total_return_pct": round(leg_return(curve) * 100, 2),
            "monthly_t": round(t_stat(monthly_returns(curve)), 4),
            "final_equity": round(curve[-1], 2),
        }
    return {
        "book_return_pct": round(total_return(res.book_equities) * 100, 2),
        "monthly_t": round(t_stat(m), 4),
        "max_drawdown_pct": round(max_drawdown(res.book_equities)["pct"], 2),
        "k1_latched": res.k1_latched,
        "k4_stood_down": res.k4_stood_down,
        "legs": legs,
    }


def upper_median(values: list) -> float:
    s = sorted(values)
    return s[len(s) // 2]  # upper median of an even count


def main() -> None:
    t0 = time.time()
    cp: dict = json.loads(CHECKPOINT.read_text()) if CHECKPOINT.exists() else {}
    numbers = json.loads(NUMBERS.read_text())
    rsp = json.loads(RSP_FILE.read_text())["monthly_returns"]
    assert rsp == numbers["benchmark_monthly"], "RSP series != frozen benchmark"
    base = BookConfig(release_rule="time", benchmark_monthly=rsp)
    hist = HistoricalOptions()
    qv = QVPanel()
    log("hist+qv loaded; config release_rule=time, benchmark=frozen RSP")

    # Reconstruct the counted base result from the stored curves
    # (never re-run the counted core).
    base_result = ReplayResult(
        months=numbers["months"],
        book_equities=numbers["book_equities"],
        leg_equities=numbers["leg_equities"],
        benchmark_monthly=numbers["benchmark_monthly"],
        events=numbers["events"],
        skips=numbers["vol_skips"],
        k1_latched=numbers["k1_latched"],
        k4_stood_down=numbers["k4_stood_down"],
        fills=[],
        trade_log=[],
        config=base,
    )
    real_ret = total_return(base_result.book_equities)
    assert abs(real_ret * 100 - 149.58) < 0.01, real_ret
    assert abs(t_stat(monthly_returns(base_result.book_equities))
               - 2.3751) < 0.001
    log(f"base reconstructed: return {real_ret * 100:.2f}% "
        f"t {t_stat(monthly_returns(base_result.book_equities)):.4f} "
        f"DD {max_drawdown(base_result.book_equities)['pct']:.2f}%")

    # ---- P4: random book -------------------------------------------
    if "p4" in cp:
        log("P4: loaded from checkpoint")
        p4_runs = {int(k): v for k, v in cp["p4"]["runs"].items()}
        p4_exact = {int(k): v for k, v in cp["p4"]["exact"].items()}
        twins = cp["p4"]["twins"]
        seed42_ret = p4_exact[42]
        median5 = cp["p4"]["median5"]
        median3 = cp["p4"]["median3"]
        p4_pass = cp["p4"]["passes_seed42"]
    else:
        log("P4: random books")
        p4_runs, p4_exact = {}, {}
        for seed in P4_SEEDS:
            res = random_book(hist, qv, base, seed)
            assert len(res.book_equities) == 121, len(res.book_equities)
            p4_runs[seed] = run_summary(res)
            p4_exact[seed] = total_return(res.book_equities)
            log(f"  seed {seed}: book {p4_runs[seed]['book_return_pct']:.2f}% "
                f"t {p4_runs[seed]['monthly_t']:.2f} "
                f"DD {p4_runs[seed]['max_drawdown_pct']:.2f}% "
                f"legs { {k: v['total_return_pct'] for k, v in p4_runs[seed]['legs'].items()} }")
        seed42_ret = p4_exact[42]  # exact (unrounded) seed-42 return
        rets5 = sorted(p4_exact[s] * 100 for s in P4_SEEDS)
        median5 = rets5[2]
        rets3 = sorted(p4_exact[s] * 100 for s in (42, 7, 123))
        median3 = rets3[1]
        p4_pass = real_ret > seed42_ret
        log(f"P4: seed-42 {p4_runs[42]['book_return_pct']:.2f}% | 5-seed median "
            f"{median5:.2f}% | 3-seed median {median3:.2f}% | real "
            f"{real_ret * 100:.2f}% | P4 {'PASS' if p4_pass else 'FAIL'}")
        # Checkpoint the seeds now, before the twins, so a crash in the
        # twins does not redo the five random books.
        cp["p4"] = {
            "runs": {str(k): v for k, v in p4_runs.items()},
            "exact": {str(k): v for k, v in p4_exact.items()},
            "twins": None,
            "median5": median5,
            "median3": median3,
            "passes_seed42": p4_pass,
        }
        save_checkpoint(cp)
        twins = None

    if twins is None:
        # Per-leg QV random twins (single-leg runs, seed 42).
        log("P4 leg twins: single-leg random runs")
        twins = {}
        for leg, algo in (("EY", "EY-LONG"), ("ROE", "ROE-LONG")):
            cfg = BookConfig(legs=(leg,), allocations=dict(base.allocations),
                             random_qv_seed=42, release_rule="time",
                             benchmark_monthly=rsp)
            res = BookDriver(cfg, hist, qv).run()
            curve = res.leg_equities[algo]
            # Leg curves start a touch under the $35k allocation (first
            # rebalance costs): the counted legs start at ~$34,984.
            # The twin's own first point is its base.
            assert abs(curve[0] - 35_000.0) < 100.0, curve[0]
            twin_ret = leg_return(curve)
            real_leg = numbers["leg_stats"][algo]["total_return_pct"] / 100.0
            twins[algo] = {
                "twin_return_pct": round(twin_ret * 100, 2),
                "real_return_pct": round(real_leg * 100, 2),
                "beats_twin": bool(real_leg > twin_ret),
            }
            log(f"  {algo}: real {real_leg * 100:.2f}% vs twin "
                f"{twin_ret * 100:.2f}% -> "
                f"{'beats twin' if real_leg > twin_ret else 'LOSES to twin'}")
        # Cross-check: full random book's leg curves vs single-leg twins.
        for algo in ("EY-LONG", "ROE-LONG"):
            full_leg = p4_runs[42]["legs"][algo]["total_return_pct"]
            log(f"  cross-check {algo}: full-random-book leg "
                f"{full_leg:.2f}% vs single-leg twin "
                f"{twins[algo]['twin_return_pct']:.2f}%")
        cp["p4"]["twins"] = twins
        save_checkpoint(cp)

    # ---- P5: placebo, 200 perms ------------------------------------
    if "p5" in cp:
        log("P5: loaded from checkpoint")
        placebo_rets = cp["p5"]["returns"]
        placebo_ts = cp["p5"]["t_stats"]
    else:
        partial = cp.get("p5_partial", {})
        placebo_rets = list(partial.get("returns", []))
        placebo_ts = list(partial.get("t_stats", []))
        log(f"P5: 200 placebo perms"
            + (f" (resuming from perm {len(placebo_rets)}/200)"
               if placebo_rets else ""))
        for i, seed in enumerate(P5_SEEDS):
            if i < len(placebo_rets):
                continue  # already done before the interruption
            res = placebo_book(hist, qv, base, seed)
            assert len(res.book_equities) == 121
            m = monthly_returns(res.book_equities)
            placebo_rets.append(total_return(res.book_equities))
            placebo_ts.append(t_stat(m))
            if (i + 1) % 25 == 0:
                log(f"  perm {i + 1}/200 done")
                cp["p5_partial"] = {"returns": placebo_rets,
                                    "t_stats": placebo_ts}
                save_checkpoint(cp)
        cp.pop("p5_partial", None)
        cp["p5"] = {"returns": placebo_rets, "t_stats": placebo_ts}
        save_checkpoint(cp)
    # Spot-check: perms actually rebuild (vary).
    assert statistics.pstdev(placebo_rets) > 0.01, "perms do not vary"
    med_ret = upper_median(placebo_rets)
    t_share = sum(1 for t in placebo_ts if t >= 2.0) / len(placebo_ts)
    v2 = med_ret >= 0.5 * real_ret
    v3 = t_share >= 0.05
    p5_clean = not v2 and not v3
    log(f"P5: median placebo return {med_ret * 100:.2f}% "
        f"(real {real_ret * 100:.2f}%; V-2 threshold "
        f"{0.5 * real_ret * 100:.2f}%) | t>=2.0 in "
        f"{sum(1 for t in placebo_ts if t >= 2.0)}/200 perms "
        f"(share {t_share:.3f}; V-3 threshold 0.05) | "
        f"V-2 {'FIRES' if v2 else 'no'} V-3 {'FIRES' if v3 else 'no'} | "
        f"P5 {'CLEAN' if p5_clean else 'VOIDED'}")

    # ---- P7: fragility ---------------------------------------------
    if "p7" in cp:
        log("P7: loaded from checkpoint")
        frag = cp["p7"]
    else:
        log("P7: fragility")
        base_metrics = report_metrics(
            base_result.book_equities, base_result.leg_equities,
            base_result.benchmark_monthly, random_book_return=seed42_ret)
        assert base_metrics["verdicts"]["P4_beats_random"] == p4_pass
        frag = run_fragility(hist, qv, base, base_result, base_metrics)
        cp["p7"] = frag
        save_checkpoint(cp)
    f_count = sum(1 for v in frag.values() if v.get("flips_verdict"))
    for name, v in frag.items():
        log(f"  {name}: flips={v.get('flips_verdict')} "
            f"{ {k: val for k, val in v.items() if k != 'flips_verdict'} }")
    log(f"P7: F = {f_count}")

    # ---- R1 ablation ------------------------------------------------
    if "r1" in cp:
        log("R1 ablation: loaded from checkpoint")
        summ_off = cp["r1"]
    else:
        log("R1 ablation: full run with R1 disabled")
        cfg_off = BookConfig(r1_enabled=False, release_rule="time",
                             benchmark_monthly=rsp)
        res_off = BookDriver(cfg_off, hist, qv).run()
        assert len(res_off.book_equities) == 121
        summ_off = run_summary(res_off)
        entries_off = len([e for e in res_off.trade_log
                           if e["kind"] == "entry"])
        settles_off = [e for e in res_off.trade_log
                       if e["kind"] == "settlement"]
        r1_skips_off = sum(1 for s in res_off.skips
                           if "R1 ban" in s["reason"])
        assert r1_skips_off == 0
        summ_off["vol_entries"] = entries_off
        summ_off["vol_settlements"] = len(settles_off)
        summ_off["vol_realised_pnl"] = round(
            sum(e.get("realised_pnl", 0) for e in settles_off), 2)
        summ_off["vol_max_loss_hits"] = sum(
            1 for e in settles_off if e.get("max_loss_hit"))
        summ_off["r1_skips"] = r1_skips_off
        cp["r1"] = summ_off
        save_checkpoint(cp)
    log(f"  R1 OFF: book {summ_off['book_return_pct']:.2f}% "
        f"t {summ_off['monthly_t']:.2f} DD {summ_off['max_drawdown_pct']:.2f}% "
        f"| VOL entries {summ_off['vol_entries']} "
        f"(real run: {numbers['vol_entries']}) "
        f"realised ${summ_off['vol_realised_pnl']:,.2f} "
        f"(real run: ${numbers['vol_realised_pnl']:,.2f})")

    # ---- Write outputs (diagnostics fields only) --------------------
    numbers = json.loads(NUMBERS.read_text())
    assert numbers["p4_random"] is None and numbers["p5_placebo"] is None \
        and numbers["p7_fragility"] is None, "diagnostics already filled?"
    numbers["p4_random"] = {
        "seed_42": p4_runs[42],
        "seeds": {str(s): p4_runs[s] for s in P4_SEEDS},
        "median_5_seed_return_pct": round(median5, 2),
        "median_3_seed_return_pct": round(median3, 2),
        "real_return_pct": round(real_ret * 100, 2),
        "passes_seed42": p4_pass,
        "leg_twins_seed42": twins,
    }
    numbers["p5_placebo"] = {
        "n_perms": 200,
        "seeds": "0..199",
        "median_return_pct": round(med_ret * 100, 2),
        "median_return_upper_median": True,
        "t_share_ge_2": round(t_share, 4),
        "n_perms_t_ge_2": sum(1 for t in placebo_ts if t >= 2.0),
        "v2_fires": v2,
        "v3_fires": v3,
        "placebo_clean": p5_clean,
        "perm_returns_pct": [round(r * 100, 2) for r in placebo_rets],
        "perm_t_stats": [round(t, 4) for t in placebo_ts],
    }
    numbers["p7_fragility"] = dict(frag)
    numbers["p7_fragility"]["F"] = f_count
    numbers["r1_ablation"] = summ_off
    numbers["diagnostics_meta"] = {
        "run_utc": time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime()),
        "run_seconds": round(time.time() - t0, 1),
        "preregistration": numbers["preregistration"],
        "note": "Variation run under the same frozen re-run "
                "pre-registration. Counted re-run core NOT re-run; its "
                "numbers and verdict untouched. P4 seed set "
                "{42, 7, 123, 2024, 99} and P5 seeds 0..199 are recorded "
                "here because the pre-registration names no seed sets "
                "beyond seed 42. Config is the counted re-run's: "
                "release_rule=time, benchmark=frozen RSP series. "
                "Harnesses re-verified after the release-rule change "
                "(driver 112/112, sleeve 99/99) and the default "
                "(permanent) path is unchanged.",
    }
    NUMBERS.write_text(json.dumps(numbers, indent=2))

    # ---- Append diagnostics section to the report -------------------
    p4 = numbers["p4_random"]
    p5 = numbers["p5_placebo"]
    lines = [
        "",
        "## Diagnostics — variation run (P4/P5/P7 + R1 ablation)",
        "",
        "Run under the same frozen re-run pre-registration; the counted "
        "re-run core was NOT re-run and its verdict stands. Diagnostic only.",
        "",
        "### P4 — Beats random",
        "",
        f"- Seed-42 random book: **{p4['seed_42']['book_return_pct']:.2f}%** "
        f"(t {p4['seed_42']['monthly_t']:.2f}, "
        f"DD {p4['seed_42']['max_drawdown_pct']:.2f}%) vs real "
        f"**{p4['real_return_pct']:.2f}%** — "
        f"**{'PASS' if p4_pass else 'FAIL'}**",
        f"- 5-seed median (seeds 42/7/123/2024/99): "
        f"**{median5:.2f}%**; 3-seed median (42/7/123): **{median3:.2f}%**",
        f"- Per-seed random returns: "
        + ", ".join(f"{s}: {p4_runs[s]['book_return_pct']:.2f}%"
                    for s in P4_SEEDS),
        "- Leg-level random twins (seed 42, single-leg runs):",
    ]
    for algo, tw in twins.items():
        lines.append(
            f"  - {algo}: real {tw['real_return_pct']:.2f}% vs twin "
            f"{tw['twin_return_pct']:.2f}% — "
            f"{'beats twin' if tw['beats_twin'] else 'LOSES to twin'}")
    lines += [
        "",
        "### P5 — Placebo (200 perms, seeds 0..199)",
        "",
        f"- Median placebo book return: **{med_ret * 100:.2f}%** "
        f"(upper median; real {real_ret * 100:.2f}%; V-2 threshold "
        f"{0.5 * real_ret * 100:.2f}%) — "
        f"**{'V-2 FIRES' if v2 else 'V-2 does not fire'}**",
        f"- Placebo monthly t ≥ 2.0 in "
        f"**{sum(1 for t in placebo_ts if t >= 2.0)}/200 perms "
        f"(share {t_share:.3f}; V-3 threshold 0.05)** — "
        f"**{'V-3 FIRES' if v3 else 'V-3 does not fire'}**",
        f"- Placebo: **{'CLEAN' if p5_clean else 'VOIDED'}**",
        "",
        "### P7 — Fragility",
        "",
        f"- **F = {f_count}**",
    ]
    for name, v in frag.items():
        if name == "F":
            continue
        lines.append(f"- {name}: flips_verdict={v.get('flips_verdict')} "
                     f"{ {k: val for k, val in v.items() if k != 'flips_verdict'} }")
    lines += [
        "",
        "### R1 ablation (diagnostic, not binding; R1 stays in the design)",
        "",
        f"- R1 disabled: book **{summ_off['book_return_pct']:.2f}%** "
        f"(t {summ_off['monthly_t']:.2f}, "
        f"DD {summ_off['max_drawdown_pct']:.2f}%) vs R1 on "
        f"+{numbers['metrics']['book_return_pct']:.2f}% "
        f"(t {numbers['metrics']['monthly_t']:.2f}, "
        f"DD {numbers['metrics']['max_drawdown_pct']:.2f}%)",
        f"- VOL entries {summ_off['vol_entries']} "
        f"(vs {numbers['vol_entries']} with R1), R1 skips "
        f"{summ_off['r1_skips']}, realised P&L "
        f"${summ_off['vol_realised_pnl']:,.2f} "
        f"(vs ${numbers['vol_realised_pnl']:,.2f} with R1), "
        f"max-loss hits {summ_off['vol_max_loss_hits']} "
        f"(vs {numbers['vol_max_loss_hits']} with R1)",
        "",
    ]
    with REPORT.open("a") as f:
        f.write("\n".join(lines))
    log(f"DONE in {time.time() - t0:.0f}s — numbers.json + report updated")
    print(json.dumps({
        "p4_seed42_pct": p4_runs[42]["book_return_pct"],
        "p4_median5_pct": round(median5, 2),
        "p4_median3_pct": round(median3, 2),
        "p4_pass": p4_pass,
        "twins": twins,
        "p5_median_pct": round(med_ret * 100, 2),
        "p5_t_share": round(t_share, 4),
        "p5_v2": v2, "p5_v3": v3, "p5_clean": p5_clean,
        "p7_F": f_count,
        "fragility": frag,
        "r1_off": summ_off,
    }, indent=2))


if __name__ == "__main__":
    main()
