"""Replay demonstration: one 30/10-delta put spread, entry to expiry,
on the saved SPY fixture (2026-12-18, fetched live 2026-12-03).

Run:  .venv/bin/python demo_options_sleeve.py
No network — everything comes from data/options_fixtures/spy_2026-12-18.json.

Scenario A (the fixture's own path): SPY closes at expiry at $739.18,
above the short strike — both puts expire worthless, the sleeve keeps
the full credit.
Scenario B (the tail): SPY closes at $690, below the long strike — the
spread hits max loss and the R1 re-entry ban is set for SPY.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import options_data as od
from options_sleeve import OptionsSleeve


def load_selection():
    path = Path(__file__).parent / "data" / "options_fixtures" / "spy_2026-12-18.json"
    snap = od.ChainSnapshot.from_dict(json.loads(path.read_text()))
    sel = od.select_put_spread(snap)
    assert sel is not None
    return snap, sel


def scenario_a():
    print("=== Scenario A: expiry above the short strike (full credit) ===")
    snap, sel = load_selection()
    print(f"chain: SPY {sel['expiry']}, underlying ${snap.underlying_price:.2f}")
    print(f"spread: short {sel['short'].strike:.0f} put @ bid "
          f"${sel['short'].bid:.2f} / long {sel['long'].strike:.0f} put @ ask "
          f"${sel['long'].ask:.2f}")
    print(f"credit ${sel['credit_per_spread']:.2f}/spread, "
          f"max loss ${sel['max_loss_per_spread']:,.2f}/spread")
    sl = OptionsSleeve(capital=30_000.0)
    sl.open_spread_from_selection(sel, "2026-12-03")
    print(f"entry: cash ${sl.cash:,.2f}, reserved margin "
          f"${sl.reserved_margin:,.2f}, equity ${sl.equity():,.2f}")
    eq, dd = sl.mark({"SPY": 720.0})
    print(f"mid-life mark at $720.00: equity ${eq:,.2f}, drawdown {dd:.2f}% "
          f"(intrinsic marking — a lower bound on true MTM drawdown)")
    recs = sl.settle("2026-12-18", {"SPY": 739.18})
    print(f"expiry close $739.18: realised P&L "
          f"${recs[0]['realised_pnl']:+,.2f}, final equity ${sl.equity():,.2f}")
    print(f"R1 ban: {sl.r1_banned('SPY')}, trade log entries: "
          f"{len(sl.trade_log)}")
    return sl


def scenario_b():
    print("\n=== Scenario B: expiry below the long strike (max loss, R1) ===")
    _, sel = load_selection()
    sl = OptionsSleeve(capital=30_000.0)
    sl.open_spread_from_selection(sel, "2026-12-03")
    recs = sl.settle("2026-12-18", {"SPY": 690.0})
    print(f"expiry close $690.00: realised P&L "
          f"${recs[0]['realised_pnl']:+,.2f} (max loss + $2.60 cost)")
    print(f"max loss hit: {recs[0]['max_loss_hit']}, final equity "
          f"${sl.equity():,.2f}")
    print(f"R1 ban on SPY: {sl.r1_banned('SPY')} — next monthly SPY entry "
          f"is banned; can_enter('SPY') = {sl.can_enter('SPY')}")
    print(f"ban consumed after one skipped entry: "
          f"{sl.note_r1_skip('SPY')}; can_enter('SPY') = {sl.can_enter('SPY')}")


if __name__ == "__main__":
    scenario_a()
    scenario_b()
