"""Test harness for the options sleeve (options_sleeve.py).

Run:  .venv/bin/python test_options_sleeve.py
       (system python3 also works — the sleeve has no third-party imports.)

Proves, with assertions (not vibes):
  1. Intrinsic value: ITM / ATM / OTM puts and calls.
  2. 30/10-delta spread selection on the saved REAL fixture (SPY
     2026-12-18, fetched live 2026-12-03) via options_data.
  3. Entry accounting: credit in, $2.60/spread cost out, max-loss margin
     reserved; cash + open intrinsic == equity (conservation).
  4. Bid/ask fill direction: the short leg sells at the bid, the long
     leg buys at the ask — credit = short bid - long ask.
  5. Settlement at expiry: full credit (close above short strike),
     partial loss (close between strikes), max loss (close below long
     strike) — each against hand-computed P&L.
  6. R1 re-entry ban: set by a max-loss settlement, consumed by one
     skipped entry.
  7. Margin: an entry that cannot reserve its max loss is skipped, not
     half-opened. Naked exposure is impossible: long strike >= short
     strike raises, single-leg shorts are rejected.
  8. Kill switch K6: a non-fresh chain is refused at entry.
  9. K3 governor (25% sleeve DD): latches, refuses release above 15%
     DD, releases below it. K2 kill (40%): latches, holds open spreads
     to expiry (nothing flattened), releases only with a written reason.
     Time-based release (Phase 2A re-run rule): releases after
     release_months have passed since the pause; the default
     "permanent" rule never auto-releases; a released governor
     re-latches at the next mark while DD is still >= 25%.
 10. Broker bridge: book equity identity with a PaperBroker.
 11. Sizing: #84's unit — 1 spread per $10,000 per underlying.

Nothing here touches the network. All numbers below are hand-computed
from the fixture (short 728 put bid 5.57, long 701 put ask 1.89,
credit $368.00/spread, width $27, max loss $2,332.00/spread).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import options_data as od
from engine import PaperBroker
from options_sleeve import (
    OptionsSleeve, intrinsic_value,
)

PASS = []


def check(name, cond, detail=""):
    assert cond, f"FAIL: {name} {detail}"
    PASS.append(name)


def load_fixture():
    path = Path(__file__).parent / "data" / "options_fixtures" / "spy_2026-12-18.json"
    snap = od.ChainSnapshot.from_dict(json.loads(path.read_text()))
    sel = od.select_put_spread(snap)
    assert sel is not None, "fixture must yield a 30/10 spread"
    return snap, sel


def test_intrinsic():
    check("put ITM", intrinsic_value("put", 728, 700) == 28.0)
    check("put ATM", intrinsic_value("put", 728, 728) == 0.0)
    check("put OTM", intrinsic_value("put", 728, 750) == 0.0)
    check("call ITM", intrinsic_value("call", 700, 750) == 50.0)
    check("call ATM", intrinsic_value("call", 700, 700) == 0.0)
    check("call OTM", intrinsic_value("call", 700, 650) == 0.0)
    try:
        intrinsic_value("straddle", 700, 700)
        check("bad option_type raises", False)
    except ValueError:
        check("bad option_type raises", True)


def test_fixture_selection():
    _, sel = load_fixture()
    check("short strike 728", sel["short"].strike == 728.0, f"got {sel['short'].strike}")
    check("long strike 701", sel["long"].strike == 701.0, f"got {sel['long'].strike}")
    check("credit $368/spread",
          abs(sel["credit_per_spread"] - 368.00) < 0.01,
          f"got {sel['credit_per_spread']}")
    check("width 27", sel["width"] == 27.0)
    check("max loss $2,332/spread",
          abs(sel["max_loss_per_spread"] - 2332.00) < 0.01,
          f"got {sel['max_loss_per_spread']}")
    check("credit = short bid - long ask",
          abs((sel["short"].bid - sel["long"].ask) * 100 - 368.00) < 0.01,
          f"bid {sel['short'].bid} ask {sel['long'].ask}")


def test_entry_accounting():
    _, sel = load_fixture()
    sl = OptionsSleeve(capital=30_000.0)
    pos = sl.open_spread_from_selection(sel, "2026-12-03")
    check("spread opened", pos is not None)
    # cash = 30,000 + 368.00 credit - 2.60 cost
    check("cash after entry", abs(sl.cash - 30365.40) < 0.01, f"got {sl.cash}")
    check("reserved margin = max loss", abs(sl.reserved_margin - 2332.00) < 0.01)
    check("available cash", abs(sl.available_cash - 28033.40) < 0.01)
    # both puts OTM at the entry underlying 739.18: intrinsic 0
    check("equity at entry", abs(sl.equity() - 30365.40) < 0.01, f"got {sl.equity()}")
    check("trade log entry recorded",
          sl.trade_log[0]["kind"] == "entry"
          and abs(sl.trade_log[0]["credit_per_spread"] - 368.00) < 0.01)


def test_settlement_full_credit():
    _, sel = load_fixture()
    sl = OptionsSleeve(capital=30_000.0)
    sl.open_spread_from_selection(sel, "2026-12-03")
    recs = sl.settle("2026-12-18", {"SPY": 739.18})  # above short strike 728
    check("one settlement", len(recs) == 1)
    # both expire worthless: keep credit 368.00 - cost 2.60
    check("realised +$365.40", abs(recs[0]["realised_pnl"] - 365.40) < 0.01,
          f"got {recs[0]['realised_pnl']}")
    check("no max loss", recs[0]["max_loss_hit"] is False)
    check("cash after settle", abs(sl.cash - 30365.40) < 0.01)
    check("margin released", sl.reserved_margin == 0.0)
    check("no open spreads", len(sl.spreads) == 0)
    check("R1 not banned", not sl.r1_banned("SPY"))


def test_settlement_partial():
    _, sel = load_fixture()
    sl = OptionsSleeve(capital=30_000.0)
    sl.open_spread_from_selection(sel, "2026-12-03")
    recs = sl.settle("2026-12-18", {"SPY": 720.0})  # between 728 and 701
    # short put intrinsic 8, long 0: payoff -800; 368 - 2.60 - 800
    check("realised -$434.60", abs(recs[0]["realised_pnl"] - (-434.60)) < 0.01,
          f"got {recs[0]['realised_pnl']}")
    check("cash after partial", abs(sl.cash - 29565.40) < 0.01, f"got {sl.cash}")
    check("no max loss between strikes", recs[0]["max_loss_hit"] is False)
    check("R1 not banned on partial", not sl.r1_banned("SPY"))


def test_settlement_max_loss_and_r1():
    _, sel = load_fixture()
    sl = OptionsSleeve(capital=30_000.0)
    sl.open_spread_from_selection(sel, "2026-12-03")
    recs = sl.settle("2026-12-18", {"SPY": 690.0})  # below long strike 701
    # payoff (11 - 38) * 100 = -2,700; 368 - 2.60 - 2,700
    check("realised -$2,334.60", abs(recs[0]["realised_pnl"] - (-2334.60)) < 0.01,
          f"got {recs[0]['realised_pnl']}")
    check("max loss hit", recs[0]["max_loss_hit"] is True)
    check("R1 ban set", sl.r1_banned("SPY") is True)
    allowed, reason = sl.can_enter("SPY")
    check("cannot enter while R1 banned", allowed is False and "R1" in reason)
    check("other tickers unaffected", sl.can_enter("QQQ")[0] is True)
    check("ban consumed by one skip", sl.note_r1_skip("SPY") is True)
    check("entry allowed after ban consumed", sl.can_enter("SPY")[0] is True)
    check("second consume is a no-op", sl.note_r1_skip("SPY") is False)


def test_margin_and_naked():
    _, sel = load_fixture()
    small = OptionsSleeve(capital=1_000.0)  # max loss 2,332 > available
    pos = small.open_spread_from_selection(sel, "2026-12-03")
    check("entry skipped: insufficient margin", pos is None)
    check("no position opened", len(small.spreads) == 0)
    check("skip logged",
          any(e["kind"] == "skip" and "margin" in e["reason"]
              for e in small.trade_log))
    sl = OptionsSleeve(capital=30_000.0)
    try:
        sl.open_spread("SPY", "2026-12-18", 701, 728, 5.57, 1.89)
        check("long >= short strike raises", False)
    except ValueError:
        check("long >= short strike raises", True)
    try:
        sl.open_option("SPY", "2026-12-18", "put", 700, -1, 5.00)
        check("naked short single raises", False)
    except ValueError:
        check("naked short single raises", True)


def test_stale_chain_refused():
    _, sel = load_fixture()
    sl = OptionsSleeve(capital=30_000.0)
    pos = sl.open_spread_from_selection(sel, "2026-12-03", chain_status="stale")
    check("stale chain refused", pos is None)
    check("no position on stale", len(sl.spreads) == 0)
    check("K6 skip logged",
          any(e["kind"] == "skip" and "K6" in e["reason"] for e in sl.trade_log))
    pos2 = sl.open_spread_from_selection(sel, "2026-12-03", chain_status="fetch_failed")
    check("fetch_failed refused", pos2 is None)


def test_single_options():
    # Long call ITM at expiry: pay 40.00, settle at 750 vs strike 700.
    sl = OptionsSleeve(capital=10_000.0)
    leg = sl.open_option("SPY", "2026-12-18", "call", 700, +1, 40.00,
                         entry_date="2026-12-03", underlying_price=739.18)
    check("long call opened", leg is not None)
    check("cash after call buy", abs(sl.cash - 5997.40) < 0.01, f"got {sl.cash}")
    recs = sl.settle("2026-12-18", {"SPY": 750.0})
    # payoff 50*100=5,000; 5,000 - 4,000 premium - 2.60 cost
    check("call realised +$997.40", abs(recs[0]["realised_pnl"] - 997.40) < 0.01,
          f"got {recs[0]['realised_pnl']}")
    check("cash after call settle", abs(sl.cash - 10997.40) < 0.01)
    # Long put OTM at expiry: premium lost.
    sl2 = OptionsSleeve(capital=10_000.0)
    sl2.open_option("SPY", "2026-12-18", "put", 700, +1, 5.00,
                    entry_date="2026-12-03", underlying_price=739.18)
    recs2 = sl2.settle("2026-12-18", {"SPY": 739.18})
    check("put expires worthless -$502.60",
          abs(recs2[0]["realised_pnl"] - (-502.60)) < 0.01,
          f"got {recs2[0]['realised_pnl']}")


def test_governor_k3():
    _, sel = load_fixture()
    sl = OptionsSleeve(capital=9_000.0)
    sl.open_spread_from_selection(sel, "2026-12-03")
    # entry equity 9,000 + 368 - 2.60 = 9,365.40 (peak). Mark at 650:
    # spread intrinsic (51 - 78) * 100 = -2,700 -> equity 6,665.40.
    eq, dd = sl.mark({"SPY": 650.0})
    check("equity at 650", abs(eq - 6665.40) < 0.01, f"got {eq}")
    check("drawdown 28.83%", abs(dd - 28.83) < 0.05, f"got {dd}")
    check("governor latched at 25%", sl.governor_latched is True)
    check("kill NOT latched below 40%", sl.kill_latched is False)
    check("cannot enter under governor", sl.can_enter("SPY")[0] is False)
    check("governor refuses release above 15%", sl.release_governor() is False)
    sl.mark({"SPY": 739.18})  # back to peak, DD 0%
    check("governor releases below 15%", sl.release_governor() is True)
    check("entry allowed after release", sl.can_enter("SPY")[0] is True)


def test_governor_k3_time_release():
    _, sel = load_fixture()
    # Latch under the time rule: the pause date is the mark date.
    # (Dates run past the fixture expiry 2026-12-18 by design — the
    # clock is date arithmetic; the spread is never settled here.)
    sl = OptionsSleeve(capital=9_000.0, release_rule="time", release_months=3)
    sl.open_spread_from_selection(sel, "2026-12-03")
    eq, dd = sl.mark({"SPY": 650.0}, as_of="2026-12-03")
    check("time rule: governor latched at 25%", sl.governor_latched is True)
    check("time rule: pause date recorded",
          sl._governor_pause_date == "2026-12-03",
          str(sl._governor_pause_date))
    check("time rule: no release before 3 months",
          sl.maybe_release_governor("2027-02-03") is False)
    check("time rule: still latched at 2 months", sl.governor_latched is True)
    check("time rule: release at 3 months",
          sl.maybe_release_governor("2027-03-03") is True)
    check("time rule: entry allowed after release", sl.can_enter("SPY")[0] is True)
    # Known property of the rule as chosen: DD still >= 25% at the
    # next mark -> re-latch, pause clock restarts from the new date.
    sl.mark({"SPY": 650.0}, as_of="2027-03-04")
    check("time rule: re-latch while DD still >= 25%",
          sl.governor_latched is True)
    check("time rule: pause date restarts",
          sl._governor_pause_date == "2027-03-04",
          str(sl._governor_pause_date))
    check("time rule: release again after 3 more months",
          sl.maybe_release_governor("2027-06-04") is True)
    # Default rule: permanent — no automatic release, ever.
    sl2 = OptionsSleeve(capital=9_000.0)
    sl2.open_spread_from_selection(sel, "2026-12-03")
    sl2.mark({"SPY": 650.0}, as_of="2026-12-03")
    check("permanent rule: latched", sl2.governor_latched is True)
    check("permanent rule: no release after 12 months",
          sl2.maybe_release_governor("2027-12-03") is False)
    check("permanent rule: still latched", sl2.governor_latched is True)
    check("permanent rule: explicit release still needs DD < 15%",
          sl2.release_governor() is False)


def test_months_between():
    from options_sleeve import months_between
    check("months_between 12", months_between("2017-01-31", "2018-01-31") == 12)
    check("months_between 3", months_between("2026-12-03", "2027-03-03") == 3)
    check("months_between 0", months_between("2015-01-31", "2015-01-31") == 0)
    check("months_between ignores day-of-month",
          months_between("2016-01-29", "2016-02-01") == 1)


def test_kill_k2():
    _, sel = load_fixture()
    sl = OptionsSleeve(capital=9_000.0)
    sl.open_spread_from_selection(sel, "2026-12-03", qty=2)
    # entry equity 9,000 + 736 - 5.20 = 9,730.80 (peak). Mark at 650:
    # 2 spreads * -2,700 = -5,400 -> equity 4,330.80.
    eq, dd = sl.mark({"SPY": 650.0})
    check("equity at 650 (x2)", abs(eq - 4330.80) < 0.01, f"got {eq}")
    check("drawdown 55.49%", abs(dd - 55.49) < 0.05, f"got {dd}")
    check("kill latched at 40%", sl.kill_latched is True)
    check("governor latched too", sl.governor_latched is True)
    check("no new entries under kill",
          sl.open_spread_from_selection(sel, "2026-12-03") is None)
    check("open spreads HELD to expiry (not flattened)",
          len(sl.spreads) == 1 and sl.spreads[0].qty == 2)
    try:
        sl.release_kill("")
        check("kill release needs a reason", False)
    except ValueError:
        check("kill release needs a reason", True)
    check("kill released with reason",
          sl.release_kill("reviewed: 2022-style episode, spreads defined-risk") is True)
    check("governor still latched after kill release",
          sl.governor_latched is True)
    sl.mark({"SPY": 739.18})
    check("governor releases at 0% DD", sl.release_governor() is True)
    check("entry allowed after both releases", sl.can_enter("SPY")[0] is True)


def test_broker_bridge():
    _, sel = load_fixture()
    broker = PaperBroker(capital=100_000.0)
    sl = OptionsSleeve(capital=30_000.0)
    sl.attach(broker, "VOL")
    check("book equity at inception",
          abs(sl.book_equity({}) - 100_000.0) < 0.01, f"got {sl.book_equity({})}")
    sl.open_spread_from_selection(sel, "2026-12-03")
    # broker 100,000 - 30,000 allocation + 30,365.40 sleeve equity
    check("book equity after entry",
          abs(sl.book_equity({}) - 100_365.40) < 0.01, f"got {sl.book_equity({})}")
    sl.settle("2026-12-18", {"SPY": 739.18})
    check("book equity after full-credit settle",
          abs(sl.book_equity({}) - 100_365.40) < 0.01)
    bare = OptionsSleeve(capital=30_000.0)
    try:
        bare.book_equity({})
        check("book_equity without attach raises", False)
    except ValueError:
        check("book_equity without attach raises", True)


def test_sizing():
    check("1 spread per $10k", OptionsSleeve.spreads_for_allocation(10_000.0) == 1)
    check("3 spreads per $30k", OptionsSleeve.spreads_for_allocation(30_000.0) == 3)
    check("0 spreads below $10k", OptionsSleeve.spreads_for_allocation(9_999.0) == 0)
    check("2 spreads per $25k", OptionsSleeve.spreads_for_allocation(25_000.0) == 2)


def test_cash_conservation():
    _, sel = load_fixture()
    sl = OptionsSleeve(capital=30_000.0)
    sl.open_spread_from_selection(sel, "2026-12-03")
    check("conservation at entry",
          abs(sl.cash + sl._open_value() - sl.equity()) < 0.01)
    sl.mark({"SPY": 720.0})
    check("conservation after mark",
          abs(sl.cash + sl._open_value() - sl.equity()) < 0.01)
    sl.settle("2026-12-18", {"SPY": 720.0})
    check("conservation after settle (cash == equity)",
          abs(sl.cash - sl.equity()) < 0.01)


if __name__ == "__main__":
    test_intrinsic()
    test_fixture_selection()
    test_entry_accounting()
    test_settlement_full_credit()
    test_settlement_partial()
    test_settlement_max_loss_and_r1()
    test_margin_and_naked()
    test_stale_chain_refused()
    test_single_options()
    test_governor_k3()
    test_governor_k3_time_release()
    test_months_between()
    test_kill_k2()
    test_broker_bridge()
    test_sizing()
    test_cash_conservation()
    print(f"\nALL {len(PASS)} CHECKS PASSED")
