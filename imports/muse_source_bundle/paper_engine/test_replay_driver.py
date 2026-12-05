"""Harness for the Phase 2A replay driver — hist_options, qv_panel,
book_metrics, replay_driver.

Fixture-based where possible; the historical dataset is the only
network-free source, and the tests that touch it are marked [DATA].
Run: .venv/bin/python test_replay_driver.py (duckdb lives in the venv).

The full 2015-2024 book replay is NOT run here — this harness
smoke-tests a few months end-to-end and unit-tests the calendar,
kill switches, and metrics. The scored full replay is the
pre-registered Phase 2A run.
"""

from __future__ import annotations

import json
import math
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, __file__.rsplit("/", 1)[0])

from book_metrics import (blocks_positive, concentration_shares,
                          contributor_bar, max_drawdown, monthly_returns,
                          report_metrics, t_stat, total_return)
from engine import FillModel
from hist_options import (HistoricalOptions, monthly_expiries,
                          select_expiry, third_friday)
from options_data import select_put_spread
from options_sleeve import OptionsSleeve, months_between
from qv_panel import QVPanel
from replay_driver import (BookConfig, BookDriver, placebo_book,
                           random_book, random_spread, run_fragility)

CHECKS = []


def check(name, cond, detail=""):
    CHECKS.append((name, bool(cond), detail))
    print(f"  {'ok ' if cond else 'FAIL'} {name}"
          + (f" — {detail}" if detail and not cond else ""))


def main():
    print("== calendar (pure) ==")
    check("third_friday 2015-01", third_friday(2015, 1) == date(2015, 1, 16))
    check("third_friday 2024-12", third_friday(2024, 12) == date(2024, 12, 20))
    check("third_friday 2019-04 holiday", third_friday(2019, 4) == date(2019, 4, 18))
    check("third_friday 2022-04 holiday", third_friday(2022, 4) == date(2022, 4, 14))
    check("third_friday 2016-02 leap", third_friday(2016, 2) == date(2016, 2, 19))
    exps = monthly_expiries()
    check("monthly expiries 120", len(exps) == 120, f"got {len(exps)}")
    check("first expiry 2015-01-16", exps[0] == date(2015, 1, 16))
    check("last expiry 2024-12-20", exps[-1] == date(2024, 12, 20))
    check("select_expiry nearest in window",
          select_expiry(date(2024, 11, 1), exps) == date(2024, 11, 15))
    # The 45-DTE bound needs a custom list: monthly expiries are
    # 28-35 days apart, so the nearest future expiry is never > 45 DTE.
    check("select_expiry exactly 45 DTE",
          select_expiry(date(2024, 12, 3), [date(2025, 1, 17)])
          == date(2025, 1, 17))
    check("select_expiry 46 DTE -> None",
          select_expiry(date(2024, 12, 2), [date(2025, 1, 17)]) is None)
    check("select_expiry past last expiry",
          select_expiry(date(2025, 1, 1), exps) is None)
    check("select_expiry on expiry day -> next",
          select_expiry(date(2024, 11, 15), exps) == date(2024, 12, 20))

    print("== historical dataset [DATA] ==")
    hist = HistoricalOptions()
    summ = hist.dataset_summary()
    check("dataset SPY rows > 18M", summ["SPY"]["rows"] > 18_000_000,
          str(summ["SPY"]["rows"]))
    check("dataset ends 2024-12-31",
          all(summ[s]["last"] == "2024-12-31" for s in ("SPY", "QQQ", "IWM")))
    cal = hist.monthly_calendar()
    check("calendar 120 pairs", len(cal) == 120, f"got {len(cal)}")
    check("first pair entry 2014-12-02 expiry 2015-01-16",
          cal[0] == ("2014-12-02", date(2015, 1, 16)), str(cal[0]))
    check("last pair expiry 2024-12-20", cal[-1][1] == date(2024, 12, 20))
    check("calendar entries ascending",
          all(cal[i][0] < cal[i + 1][0] for i in range(len(cal) - 1)))
    # No look-ahead: the snapshot's contracts are the entry date's rows.
    snap = hist.chain_at("SPY", "2015-01-05", "2015-02-20")
    n_puts = len(snap.puts())
    check("chain_at returns entry-date puts", n_puts == 126, f"got {n_puts}")
    check("chain_at underlying = entry close",
          190.0 < snap.underlying_price < 220.0,
          f"got {snap.underlying_price}")
    check("chain_at provenance is dataset, not live",
          snap.rate_source == "hist_dataset" and
          snap.fetched_at.startswith("2015-01-05"))
    sel = select_put_spread(snap)
    check("select_put_spread works on hist chain", sel is not None)
    if sel is not None:
        check("spread short delta in band",
              -0.35 <= sel["short"].delta <= -0.25, str(sel["short"].delta))
        check("spread long delta in band",
              -0.15 <= sel["long"].delta <= -0.05, str(sel["long"].delta))
        check("spread long strike below short",
              sel["long"].strike < sel["short"].strike)
    # A different entry date gives a different chain (entry-dated, not static):
    # the underlying close moves and the (strike, bid, ask) set differs.
    snap2 = hist.chain_at("SPY", "2015-01-06", "2015-02-20")
    check("chain differs by entry date",
          snap2.underlying_price != snap.underlying_price or
          {(c.strike, c.bid, c.ask) for c in snap2.puts()} !=
          {(c.strike, c.bid, c.ask) for c in snap.puts()})
    check("underlying close sane",
          500.0 < hist.underlying_close("SPY", "2024-12-31") < 700.0,
          str(hist.underlying_close("SPY", "2024-12-31")))
    try:
        hist.underlying_close("SPY", "2024-12-32")
        check("underlying close missing raises", False)
    except (KeyError, ValueError):
        check("underlying close missing raises", True)

    print("== QV panel adapter [DATA] ==")
    qv = QVPanel()
    psum = qv.panel_summary()
    check("panel rows 165034", psum["rows"] == 165034, str(psum["rows"]))
    check("panel EY long trades 5759", psum["ey_long_trades"] == 5759,
          str(psum["ey_long_trades"]))
    check("panel ROE long trades 3350", psum["roe_long_trades"] == 3350,
          str(psum["roe_long_trades"]))
    ey_jan15 = qv.holdings("EY", "2015-01-30")
    check("EY 2015-01 decile 33 names", len(ey_jan15) == 33,
          f"got {len(ey_jan15)}")
    roe_jan15 = qv.holdings("ROE", "2015-01-30")
    check("ROE 2015-01 decile 16 names", len(roe_jan15) == 16,
          f"got {len(roe_jan15)}")
    check("holdings sorted", ey_jan15 == sorted(ey_jan15))
    check("close lookup AAPL 2015-01-30 (split-adjusted)",
          abs(qv.close("AAPL", "2015-01-30") - 29.29) < 1.0,
          str(qv.close("AAPL", "2015-01-30")))
    ends = qv.month_ends("2015-01-01", "2024-12-31")
    check("month-ends 2015-2024 = 120", len(ends) == 120, f"got {len(ends)}")
    check("first month-end 2015-01-30", ends[0] == "2015-01-30")
    check("last month-end 2024-12-31", ends[-1] == "2024-12-31")
    uni = qv.universe("EY", "2015-01-30")
    check("EY universe 2015-01-30 = 589", len(uni) == 589, f"got {len(uni)}")
    bench = qv.benchmark_monthly_returns("2014-12-01", "2015-06-30")
    check("benchmark 6 returns for 7 month-ends", len(bench) == 6,
          f"got {len(bench)}")
    check("benchmark returns sane", all(-0.2 < r < 0.2 for r in bench))

    print("== book construction ==")
    cfg = BookConfig(legs=("VOL",), start="2015-01-01", end="2015-06-30")
    drv = BookDriver(cfg, hist, None)
    check("broker capital 100k", drv.broker.initial_capital == 100_000.0)
    check("VOL-only allocations sum to leg capital 30k",
          abs(sum(drv.broker.allocations.values()) - 30_000.0) < 1e-9,
          str(drv.broker.allocations))
    drv3 = BookDriver(BookConfig(start="2015-01-01", end="2015-01-31"),
                      hist, qv)
    check("full allocations 35k/35k/30k",
          drv3.broker.allocations == {"EY-LONG": 35_000.0,
                                      "ROE-LONG": 35_000.0,
                                      "VOL": 30_000.0},
          str(drv3.broker.allocations))
    check("sleeve capital 30k", drv.sleeve.initial_capital == 30_000.0)
    check("spreads per month = 3 (1 per underlying)",
          OptionsSleeve.spreads_for_allocation(30_000.0) == 3)
    check("engine DD limits disabled for K1-K4",
          drv.broker.risk.portfolio_drawdown_limit_pct == 100.0 and
          drv.broker.risk.per_algo_drawdown_limit_pct == 100.0)

    print("== vol-only smoke replay Jan-Jun 2015 [DATA] ==")
    res = drv.run()
    check("smoke months = initial + 6", len(res.months) == 7,
          f"got {len(res.months)}: {res.months}")
    check("smoke book curve length 7", len(res.book_equities) == 7)
    check("smoke book starts at 100k", abs(res.book_equities[0] - 100_000.0) < 500,
          str(res.book_equities[0]))
    n_entries = sum(1 for e in res.trade_log if e["kind"] == "entry")
    n_settle = sum(1 for e in res.trade_log if e["kind"] == "settlement")
    check("smoke vol entries opened", n_entries >= 12, f"got {n_entries}")
    check("smoke settlements recorded", n_settle >= 9, f"got {n_settle}")
    check("smoke no K1", res.k1_latched is False)
    # All spreads entered in the window settle by its end (last expiry
    # 2015-06-19 < 2015-06-30), so reserved margin is 0 and sleeve
    # equity is exactly capital + realised P&L.
    total_realised = sum(e["realised_pnl"] for e in res.trade_log
                         if e["kind"] == "settlement")
    check("smoke sleeve cash conserved",
          abs(drv.sleeve.equity() - (30_000.0 + total_realised)) < 1.0
          and abs(drv.sleeve.reserved_margin) < 1e-9,
          f"equity {drv.sleeve.equity():.2f} realised {total_realised:.2f} "
          f"reserved {drv.sleeve.reserved_margin:.2f}")
    # Determinism: same config, same curve.
    res2 = BookDriver(cfg, hist, None).run()
    check("smoke deterministic",
          res.book_equities == res2.book_equities)
    print("   smoke book equities:", res.book_equities)

    print("== three-leg smoke Jan-Mar 2015 [DATA] ==")
    cfg3 = BookConfig(start="2015-01-01", end="2015-03-31")
    res3 = BookDriver(cfg3, hist, qv).run()
    check("3-leg months = initial + 3", len(res3.months) == 4,
          f"got {len(res3.months)}")
    check("3-leg benchmark aligned", len(res3.benchmark_monthly) == 3,
          f"got {len(res3.benchmark_monthly)}")
    check("3-leg QV fills exist", len(res3.fills) > 100,
          f"got {len(res3.fills)}")
    check("3-leg leg curves present",
          set(res3.leg_equities) == {"EY-LONG", "ROE-LONG", "VOL"})
    check("3-leg book starts at 100k",
          abs(res3.book_equities[0] - 100_000.0) < 1500,
          str(res3.book_equities[0]))
    print("   3-leg book equities:", res3.book_equities)
    print("   3-leg EY equities:", res3.leg_equities["EY-LONG"])
    print("   3-leg VOL equities:", res3.leg_equities["VOL"])

    print("== kill switches (unit) ==")
    d = BookDriver(BookConfig(legs=("VOL",), start="2015-01-01",
                              end="2015-01-31"), hist, None)
    d._check_k1(69_000.0, 100_000.0, "2015-01-30")
    check("K1 latches at 31% DD", d.k1_latched is True)
    check("K1 queues QV flatten", d._pending_flatten == [])
    d2 = BookDriver(BookConfig(start="2015-01-01", end="2015-01-31"),
                    hist, qv)
    d2._check_k1(69_000.0, 100_000.0, "2015-01-30")
    check("K1 queues QV flatten (3-leg)",
          sorted(d2._pending_flatten) == ["EY-LONG", "ROE-LONG"])
    d2._check_k1(69_000.0, 100_000.0, "2015-01-30")
    check("K1 does not double-queue",
          sorted(d2._pending_flatten) == ["EY-LONG", "ROE-LONG"])
    # K1 stops vol entries.
    d2._enter_vol("2015-01-05", date(2015, 2, 20))
    check("K1 blocks vol entries",
          all(s["reason"].startswith("K1 latched") for s in d2.skips))
    # R1: ban consumed after exactly one skipped entry.
    d3 = BookDriver(BookConfig(legs=("VOL",), start="2015-01-01",
                               end="2015-03-31"), hist, None)
    d3.sleeve._r1_ban["SPY"] = True
    d3._enter_vol("2015-01-05", date(2015, 2, 20))
    check("R1 skip recorded",
          any(s["ticker"] == "SPY" and s["reason"].startswith("R1 ban")
              for s in d3.skips))
    check("R1 ban consumed after one skip",
          d3.sleeve.r1_banned("SPY") is False)
    check("R1 other tickers still entered",
          any(e["kind"] == "entry" and e["ticker"] == "QQQ"
              for e in d3.sleeve.trade_log))
    # K4: synthetic trailing-12m test.
    d4 = BookDriver(BookConfig(start="2015-01-01", end="2015-01-31"),
                    hist, qv)
    leg_eq = {"EY-LONG": [35_000.0 * (1.0 + 0.005) ** i for i in range(13)],
              "ROE-LONG": [35_000.0 * (1.0 + 0.02) ** i for i in range(13)]}
    bench_m = [0.02] * 12  # benchmark +26.8% over 12m; EY +6.2% trails by >10pp
    d4._check_k4(leg_eq, bench_m, [f"2015-{i:02d}-28" for i in range(1, 14)],
                 "2016-01-29")
    check("K4 stands down trailing leg", "EY-LONG" in d4.k4_stood_down)
    check("K4 leaves leading leg alone", "ROE-LONG" not in d4.k4_stood_down)

    print("== time-based release (K4/K3) ==")
    # Default rule is permanent: a stood-down leg never comes back.
    d5 = BookDriver(BookConfig(start="2015-01-01", end="2015-01-31"),
                    hist, qv)
    d5._check_k4(leg_eq, bench_m, [f"2015-{i:02d}-28" for i in range(1, 14)],
                 "2016-01-29")
    check("permanent default: leg stood down", "EY-LONG" in d5.k4_stood_down)
    d5._check_k4_release("2018-01-29")
    check("permanent default: no release after 24 months",
          "EY-LONG" in d5.k4_stood_down)
    check("permanent default: no release event",
          not any(e["kind"] == "K4_release" for e in d5.events))
    # Time rule, short clock: release fires, event recorded.
    d6 = BookDriver(BookConfig(start="2015-01-01", end="2015-01-31",
                               release_rule="time", k4_release_months=1),
                    hist, qv)
    d6._check_k4(leg_eq, bench_m, [f"2015-{i:02d}-28" for i in range(1, 14)],
                 "2016-01-29")
    check("time rule: leg stood down", "EY-LONG" in d6.k4_stood_down)
    d6._check_k4_release("2016-01-30")
    check("time rule: no release before clock expires",
          "EY-LONG" in d6.k4_stood_down)
    d6._check_k4_release("2016-02-01")
    check("time rule: released after 1 month",
          "EY-LONG" not in d6.k4_stood_down)
    rel = [e for e in d6.events if e["kind"] == "K4_release"]
    check("time rule: release event recorded", len(rel) == 1,
          str(d6.events))
    check("time rule: release event months_in_cash == 1",
          rel[0]["months_in_cash"] == 1, str(rel[0]))
    check("time rule: stand-down date recorded",
          rel[0]["stood_down_date"] == "2016-01-29", str(rel[0]))
    check("months_between 12", months_between("2017-01-31", "2018-01-31") == 12)
    check("months_between 3", months_between("2026-12-03", "2027-03-03") == 3)
    # End-to-end smoke with short clocks: forced trips (trail_pp -100
    # trips any leg at the first check, window 2 months), 1-month
    # release clock. The time-rule run re-enters and rebalances; the
    # permanent twin stays down after the first trip.
    cfg_t = BookConfig(start="2015-01-01", end="2015-06-30",
                       k4_window_months=2, k4_trail_pp=-100.0,
                       release_rule="time", k4_release_months=1)
    res_t = BookDriver(cfg_t, hist, qv).run()
    k4s = [e for e in res_t.events if e["kind"] == "K4"]
    rels = [e for e in res_t.events if e["kind"] == "K4_release"]
    check("time smoke: K4 trips", len(k4s) >= 2, f"got {len(k4s)}")
    check("time smoke: K4 releases fire", len(rels) >= 2, f"got {len(rels)}")
    check("time smoke: releases 1 month in cash",
          all(e["months_in_cash"] == 1 for e in rels), str(rels[:2]))
    cfg_p = BookConfig(start="2015-01-01", end="2015-06-30",
                       k4_window_months=2, k4_trail_pp=-100.0)
    res_p = BookDriver(cfg_p, hist, qv).run()
    check("permanent twin: no releases",
          not any(e["kind"] == "K4_release" for e in res_p.events))
    check("time smoke: more QV fills than permanent twin",
          len(res_t.fills) > len(res_p.fills),
          f"time {len(res_t.fills)} vs permanent {len(res_p.fills)}")
    # Immediate re-trip (documented property of the rule as chosen):
    # a release is followed by another K4 for the same leg at the same
    # month-end, because its trailing-12m return includes its cash months.
    check("time smoke: re-trip follows release (documented property)",
          any(e["kind"] == "K4" and e["date"] == r["date"]
              and e["leg"] == r["leg"] for r in rels for e in k4s),
          f"K4 {[ (e['leg'], e['date']) for e in k4s ]} "
          f"releases {[ (r['leg'], r['date']) for r in rels ]}")
    # K3 time-based release at the driver level: a latched sleeve with
    # an old pause date resumes entries; under the permanent default it
    # stays blocked.
    cal = hist.monthly_calendar()
    # May pair: entry 2015-05-05 is 4 months after the 2015-01-05 pause.
    may_entry, may_expiry = [p for p in cal if p[0].startswith("2015-05")][0]
    d7 = BookDriver(BookConfig(legs=("VOL",), start="2015-01-01",
                               end="2015-06-30", release_rule="time",
                               k3_release_months=3), hist, None)
    d7.sleeve.governor_latched = True
    d7.sleeve._governor_pause_date = "2015-01-05"
    d7._enter_vol(may_entry, may_expiry)
    check("K3 time rule: entry resumes after 3 months",
          any(e["kind"] == "entry" for e in d7.sleeve.trade_log),
          str(d7.sleeve.trade_log[-3:]))
    check("K3 time rule: release event recorded",
          any(e["kind"] == "K3_release" for e in d7.events),
          str(d7.events))
    d8 = BookDriver(BookConfig(legs=("VOL",), start="2015-01-01",
                               end="2015-06-30"), hist, None)
    d8.sleeve.governor_latched = True
    d8.sleeve._governor_pause_date = "2015-01-05"
    d8._enter_vol(may_entry, may_expiry)
    check("K3 permanent default: entry still blocked",
          not any(e["kind"] == "entry" for e in d8.sleeve.trade_log))
    check("K3 permanent default: skip reason is governor",
          any(s["reason"] == "K3 governor latched" for s in d8.skips),
          str(d8.skips))

    print("== benchmark override (RSP) ==")
    rsp = json.loads(
        (Path(__file__).parent / "data" / "rsp_benchmark_monthly.json")
        .read_text())
    check("RSP series 120 returns", len(rsp["monthly_returns"]) == 120)
    check("RSP total +159.29%", abs(rsp["total_return_pct"] - 159.29) < 0.01,
          str(rsp["total_return_pct"]))
    cfg_b = BookConfig(start="2015-01-01", end="2015-03-31",
                       benchmark_monthly=rsp["monthly_returns"][:3])
    res_b = BookDriver(cfg_b, hist, qv).run()
    check("override benchmark used",
          res_b.benchmark_monthly == rsp["monthly_returns"][:3],
          str(res_b.benchmark_monthly))
    try:
        BookDriver(BookConfig(start="2015-01-01", end="2015-03-31",
                              benchmark_monthly=[0.01] * 5), hist, qv).run()
        check("wrong-length benchmark raises", False)
    except AssertionError:
        check("wrong-length benchmark raises", True)
    # Reconcile shape matches engine.reconcile().
    rec = d.reconcile_book(None, res)
    check("reconcile shape",
          set(rec) == {"bars_compared", "max_abs_diff", "mean_abs_diff",
                       "max_rel_diff_pct", "final_book_equity",
                       "final_predicted_equity"})
    check("reconcile self = zero divergence", rec["max_abs_diff"] == 0.0)

    print("== metrics (pure) ==")
    check("t_stat known", abs(t_stat([0.01, 0.02, 0.03, 0.04]) - 3.873) < 0.01,
          str(t_stat([0.01, 0.02, 0.03, 0.04])))
    check("t_stat flat = 0", t_stat([0.01, 0.01, 0.01]) == 0.0)
    check("total_return", abs(total_return([100, 110, 121]) - 0.21) < 1e-9)
    dd = max_drawdown([100, 120, 90, 110])
    check("max_drawdown 25%", abs(dd["pct"] - 25.0) < 1e-9, str(dd))
    mr = monthly_returns([100, 110, 99])
    check("monthly_returns",
          len(mr) == 2 and abs(mr[0] - 0.1) < 1e-12
          and abs(mr[1] - (-0.1)) < 1e-12, str(mr))
    bp = blocks_positive([0.01] * 12)
    check("blocks 6/6 positive", bp["n_positive"] == 6)
    conc = concentration_shares([100, 200, 50, 300])
    check("concentration month share",
          abs(conc["month_share_pct"] - 300 / 650 * 100) < 0.01, str(conc))
    # Contributor bar: a carrying leg passes, a noise leg fails.
    import random as _r
    rng = _r.Random(7)
    leg_a = [0.02 + rng.gauss(0, 0.01) for _ in range(60)]
    leg_b = [rng.gauss(0, 0.01) for _ in range(60)]
    book = [a + b for a, b in zip(leg_a, leg_b)]
    cb = contributor_bar({"A": leg_a, "B": leg_b}, book, seed=42, n_flips=200)
    check("contributor bar carrying leg passes", cb["A"]["passes"] is True,
          str(cb["A"]))
    check("contributor bar noise leg fails", cb["B"]["passes"] is False,
          str(cb["B"]))
    # report_metrics on the smoke run (machinery check, not a result).
    m = report_metrics(res3.book_equities, res3.leg_equities,
                       res3.benchmark_monthly)
    check("report_metrics returns verdicts",
          set(m["verdicts"]) == {"P1_beats_benchmark", "P2_monthly_t",
                                 "P3_drawdown", "P4_beats_random",
                                 "P5_placebo_clean", "P6_contributor_bar",
                                 "P7_fragility_zero"})
    check("report_metrics n_months 3", m["n_months"] == 3)

    print("== variation machinery (short window) [DATA] ==")
    cfg_s = BookConfig(legs=("VOL",), start="2015-01-01", end="2015-03-31")
    rb = random_book(hist, None, cfg_s, 42)
    check("random book runs", len(rb.book_equities) == 4)
    pb = placebo_book(hist, None, cfg_s, 42)
    check("placebo book runs", len(pb.book_equities) == 4)
    base_s = BookDriver(cfg_s, hist, None).run()
    ms = report_metrics(base_s.book_equities, base_s.leg_equities,
                        base_s.benchmark_monthly)
    frag = run_fragility(hist, None, cfg_s, base_s, ms)
    check("fragility returns V1-V6",
          set(frag) == {"V1_cost_stress", "V2_half_costs", "V3_dd_bar_25",
                        "V4_tight_concentration", "V5_blocks_6",
                        "V6_random_median_42_7_123"},
          str(sorted(frag)))
    print("   fragility (smoke):",
          {k: v["flips_verdict"] for k, v in frag.items()})

    failed = [c for c in CHECKS if not c[1]]
    print(f"\n{len(CHECKS) - len(failed)}/{len(CHECKS)} CHECKS PASSED")
    if failed:
        for name, _ok, detail in failed:
            print(f"  FAILED: {name} {detail}")
        raise SystemExit(1)
    print("ALL CHECKS PASSED")


if __name__ == "__main__":
    main()
