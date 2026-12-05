"""Test harness for the Yahoo options-data module (options_data.py).

Run:  .venv/bin/python test_options_data.py
       (system python3 also works for the offline tests — the module's
       only third-party import, yfinance, is needed solely for live
       fetching, which no test here does.)

Proves, with assertions (not vibes):
  1. Black-Scholes put/call delta against HAND-COMPUTED cases (arithmetic
     shown in the comments; N(x) values from the standard normal table,
     cross-checked once against statistics.NormalDist — never against the
     module's own output).
  2. norm_cdf against published table values.
  3. Chain parsing on a saved REAL fixture (SPY 2026-12-18, fetched live
     2026-12-03) — no network in tests.
  4. 30/10-delta spread selection on the fixture (#84's construction).
  5. Staleness / kill switch K6: trading-day counting, fresh vs stale
     boundary, and get_chain() statuses (fresh / stale / fetch_failed /
     missing) with the live fetch stubbed out.
  6. Cache round-trip (save -> load -> identical).
  7. Risk-free-rate fallback when FRED is unreachable.

Nothing here touches the network. The live fetch is demonstrated
separately (see options_data_README.md).
"""

from __future__ import annotations

import json
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import options_data as od

PASS = []


def check(name, cond, detail=""):
    assert cond, f"FAIL: {name} {detail}"
    PASS.append(name)
    print(f"  ok  {name}" + (f" — {detail}" if detail else ""))


def test_norm_cdf():
    print("1. norm_cdf vs published table values")
    cases = [(0.0, 0.5000), (1.0, 0.8413), (-1.0, 0.1587),
             (1.96, 0.9750), (0.35, 0.6368), (-0.35, 0.3632)]
    for x, expected in cases:
        got = od.norm_cdf(x)
        check(f"N({x}) = {expected}", abs(got - expected) < 5e-4, f"got {got:.4f}")


def test_bs_delta_hand_computed():
    print("2. Black-Scholes delta vs hand-computed cases")
    # Case A: S=100, K=100, T=1, r=0.05, sigma=0.20 (ATM, 1y).
    #   d1 = (ln(1) + (0.05 + 0.02) * 1) / 0.20 = 0.07/0.20 = 0.35.
    #   N(0.35) = 0.6368 (table). Put delta = 0.6368 - 1 = -0.3632.
    #   Call delta = 0.6368.
    check("put delta ATM 1y = -0.3632",
          abs(od.bs_put_delta(100, 100, 1.0, 0.05, 0.20) + 0.3632) < 1e-3)
    check("call delta ATM 1y = 0.6368",
          abs(od.bs_call_delta(100, 100, 1.0, 0.05, 0.20) - 0.6368) < 1e-3)
    # Case B: S=100, K=110, T=0.5, r=0.04, sigma=0.25 (OTM put).
    #   d1 = (ln(100/110) + (0.04 + 0.03125) * 0.5) / (0.25 * sqrt(0.5))
    #      = (-0.09531 + 0.03563) / 0.17678 = -0.3376.
    #   N(-0.3376) = 0.3678 (table). Put delta = -0.6322.
    check("put delta OTM 6m = -0.6322",
          abs(od.bs_put_delta(100, 110, 0.5, 0.04, 0.25) + 0.6322) < 2e-3)
    # Put-call delta parity: call delta - put delta == 1, always.
    for (S, K, T, r, sig) in [(739.18, 728, 15 / 365, 0.0433, 0.168),
                              (100, 95, 0.25, 0.03, 0.30),
                              (50, 60, 2.0, 0.05, 0.40)]:
        diff = (od.bs_call_delta(S, K, T, r, sig)
                - od.bs_put_delta(S, K, T, r, sig))
        check(f"call-put delta parity ({S}/{K})", abs(diff - 1.0) < 1e-12,
              f"diff {diff:.12f}")
    # Edge cases: expiry reached / zero vol -> intrinsic delta.
    check("put delta at expiry, ITM = -1", od.bs_put_delta(90, 100, 0.0, 0.05, 0.2) == -1.0)
    check("put delta at expiry, OTM = 0", od.bs_put_delta(110, 100, 0.0, 0.05, 0.2) == 0.0)
    check("call delta at expiry, ITM = 1", od.bs_call_delta(110, 100, 0.0, 0.05, 0.2) == 1.0)
    check("put delta zero vol, ITM = -1", od.bs_put_delta(90, 100, 0.5, 0.05, 0.0) == -1.0)
    check("put delta zero vol, OTM = 0", od.bs_put_delta(110, 100, 0.5, 0.05, 0.0) == 0.0)
    # Monotonicity in strike, holding IV constant (real chains are NOT
    # monotone in strike — the vol smile breaks it — so this is checked
    # on synthetic inputs, not on the fixture).
    d90 = od.bs_put_delta(100, 90, 0.5, 0.04, 0.25)
    d100 = od.bs_put_delta(100, 100, 0.5, 0.04, 0.25)
    d110 = od.bs_put_delta(100, 110, 0.5, 0.04, 0.25)
    check("put delta decreases with strike (fixed IV)",
          d90 > d100 > d110, f"{d90:.4f} > {d100:.4f} > {d110:.4f}")


def _load_fixture() -> od.ChainSnapshot:
    path = od.FIXTURE_DIR / "spy_2026-12-18.json"
    assert path.exists(), f"fixture missing: {path}"
    return od.ChainSnapshot.from_dict(json.loads(path.read_text()))


def test_fixture_parsing():
    print("3. chain parsing on the saved real fixture (SPY 2026-12-18)")
    snap = _load_fixture()
    check("fixture ticker/expiry", snap.ticker == "SPY" and snap.expiry == "2026-12-18")
    check("underlying price sane", 500 < snap.underlying_price < 1000,
          f"${snap.underlying_price:.2f}")
    check("509 contracts in fixture", len(snap.contracts) == 509, f"got {len(snap.contracts)}")
    check("247 puts / 262 calls", len(snap.puts()) == 247 and len(snap.calls()) == 262)
    check("fetched 2026-12-03", snap.fetched_date == date(2026, 12, 3))
    check("rate from FRED", snap.rate_source == "fred" and abs(snap.risk_free_rate - 0.0433) < 1e-9)
    puts = snap.puts()
    # Closed interval: 12 deep-ITM puts (strikes 809-880 vs $739 underlying)
    # carry Yahoo's token IV ~0.00001, so N(d1) underflows and delta is
    # exactly -1.0. That is the correct Black-Scholes answer for an
    # essentially certain put, not a bug — and -1.0 is outside the
    # [-0.35, -0.25] selection band, so spread selection is unaffected.
    check("every put delta in [-1, 0]",
          all(p.delta is not None and -1.0 <= p.delta <= 0.0 for p in puts))
    check("every put strike positive, bid/ask non-negative",
          all(p.strike > 0 and p.bid >= 0 and p.ask >= 0 for p in puts))
    near30 = [p for p in puts if -0.35 <= p.delta <= -0.25]
    near10 = [p for p in puts if -0.15 <= p.delta <= -0.05]
    check("puts exist near 30-delta", len(near30) >= 1, f"{len(near30)} in band")
    check("puts exist near 10-delta", len(near10) >= 1, f"{len(near10)} in band")


def test_spread_selection():
    print("4. 30/10-delta spread selection on the fixture (#84)")
    snap = _load_fixture()
    sp = od.select_put_spread(snap)
    check("spread selected", sp is not None)
    check("short delta in [-0.35, -0.25]", -0.35 <= sp["short"].delta <= -0.25,
          f"delta {sp['short'].delta:.4f}")
    check("long delta in [-0.15, -0.05]", -0.15 <= sp["long"].delta <= -0.05,
          f"delta {sp['long'].delta:.4f}")
    check("long strike strictly below short strike",
          sp["long"].strike < sp["short"].strike,
          f"{sp['long'].strike} < {sp['short'].strike}")
    check("credit positive", sp["credit_per_spread"] > 0,
          f"${sp['credit_per_spread']:.2f}")
    check("max loss = width*100 - credit*100",
          abs(sp["max_loss_per_spread"]
              - (sp["width"] * 100 - sp["credit_per_spread"])) < 1e-6)
    # The live demo on the same chain: short 728 / long 701, credit $368.
    check("matches live demo (728/701, $368)",
          sp["short"].strike == 728 and sp["long"].strike == 701
          and abs(sp["credit_per_spread"] - 368.0) < 1e-6)
    # No-qualifying-pair -> None (a skip, not an error): empty the bands.
    empty = od.ChainSnapshot(
        ticker="SPY", expiry="2026-12-18", underlying_price=739.18,
        fetched_at=datetime.now(timezone.utc).isoformat(),
        risk_free_rate=0.0433, rate_source="fred",
        contracts=[od.Contract("SPY", "2026-12-18", "put", 700, 1.0, 1.1, 1.0,
                               0.20, 10, 10, delta=-0.50)])
    check("no qualifying pair -> None (skip)", od.select_put_spread(empty) is None)


def _snap_on(d: date) -> od.ChainSnapshot:
    return od.ChainSnapshot(
        ticker="SPY", expiry="2026-12-18", underlying_price=739.18,
        fetched_at=datetime(d.year, d.month, d.day, 12, 0, tzinfo=timezone.utc).isoformat(),
        risk_free_rate=0.0433, rate_source="fred", contracts=[])


def test_trading_days():
    print("5. trading-day counting (K6 clock)")
    # 2026-12-03 is a Thursday. Fri 12-04 -> Mon 12-07 is 1 trading day.
    check("Fri->Mon = 1", od.trading_days_between(date(2026, 12, 4), date(2026, 12, 7)) == 1)
    check("Mon->Fri = 4", od.trading_days_between(date(2026, 12, 7), date(2026, 12, 11)) == 4)
    check("same day = 0", od.trading_days_between(date(2026, 12, 3), date(2026, 12, 3)) == 0)
    check("Thu->next Thu = 5",
          od.trading_days_between(date(2026, 12, 3), date(2026, 12, 10)) == 5)
    check("weekend days add nothing",
          od.trading_days_between(date(2026, 12, 4), date(2026, 12, 6)) == 0)


def test_staleness_k6():
    print("6. staleness / kill switch K6")
    today = date(2026, 12, 10)  # a Thursday
    fresh = _snap_on(date(2026, 12, 10))
    check("fetched today: 0 days, fresh",
          od.chain_age_trading_days(fresh, today) == 0 and not od.is_stale(fresh, today))
    edge = _snap_on(date(2026, 12, 3))   # exactly 5 trading days before 12-10
    check("exactly 5 trading days: still fresh (older THAN 5 is stale)",
          od.chain_age_trading_days(edge, today) == 5 and not od.is_stale(edge, today))
    stale = _snap_on(date(2026, 12, 2))  # 6 trading days before 12-10
    check("6 trading days: stale",
          od.chain_age_trading_days(stale, today) == 6 and od.is_stale(stale, today))
    old = _snap_on(date(2026, 11, 20))
    check("3 weeks old: stale", od.is_stale(old, today))


def test_get_chain_statuses(tmp_path):
    print("7. get_chain() statuses with the live fetch stubbed out")
    od.CACHE_DIR = tmp_path  # point the cache at a scratch dir for this test
    real_fetch = od.fetch_chain
    try:
        # No cache, refresh off -> missing.
        snap, status = od.get_chain("SPY", "2026-12-18", refresh=False)
        check("no cache, no refresh -> missing", snap is None and status == od.STATUS_MISSING)
        # No cache, fetch stubbed to fail -> fetch_failed.
        od.fetch_chain = lambda ticker, expiry: (_ for _ in ()).throw(RuntimeError("no network"))
        snap, status = od.get_chain("SPY", "2026-12-18", refresh=True)
        check("no cache, fetch fails -> fetch_failed",
              snap is None and status == od.STATUS_FETCH_FAILED)
        # Fresh cache + failed fetch -> fresh (cache is still within K6).
        fresh = _snap_on(date.today())
        od.save_to_cache(fresh)
        snap, status = od.get_chain("SPY", "2026-12-18", refresh=True)
        check("fresh cache survives failed fetch -> fresh",
              snap is not None and status == od.STATUS_FRESH)
        # Stale cache + failed fetch -> stale (never served as fresh).
        stale = _snap_on(date.today() - timedelta(days=30))
        od.save_to_cache(stale)
        snap, status = od.get_chain("SPY", "2026-12-18", refresh=True)
        check("stale cache + failed fetch -> stale",
              snap is not None and status == od.STATUS_STALE)
        # Stale cache, no refresh -> stale.
        snap, status = od.get_chain("SPY", "2026-12-18", refresh=False)
        check("stale cache, no refresh -> stale",
              snap is not None and status == od.STATUS_STALE)
    finally:
        od.CACHE_DIR = od.BASE_DIR / "data" / "options_cache"
        od.fetch_chain = real_fetch


def test_cache_round_trip(tmp_path):
    print("8. cache round-trip (save -> load -> identical)")
    od.CACHE_DIR = tmp_path
    try:
        snap = _load_fixture()
        path = od.save_to_cache(snap)
        check("cache file written", path.exists())
        back = od.load_from_cache("SPY", "2026-12-18")
        check("round-trip identical",
              back is not None and back.to_dict() == snap.to_dict())
        check("missing ticker -> None", od.load_from_cache("QQQ", "2026-12-18") is None)
    finally:
        od.CACHE_DIR = od.BASE_DIR / "data" / "options_cache"


def test_rate_fallback():
    print("9. risk-free-rate fallback when FRED is unreachable")
    import requests
    real_get = requests.get
    try:
        requests.get = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("no network"))
        rate, source = od.fetch_risk_free_rate()
        check("fallback rate + source flagged",
              rate == od.DEFAULT_RISK_FREE_RATE and source == "fallback",
              f"{rate} ({source})")
    finally:
        requests.get = real_get


def main():
    import tempfile
    print("options_data harness — fixture-based, no network")
    test_norm_cdf()
    test_bs_delta_hand_computed()
    test_fixture_parsing()
    test_spread_selection()
    test_trading_days()
    test_staleness_k6()
    with tempfile.TemporaryDirectory() as td:
        test_get_chain_statuses(Path(td))
    with tempfile.TemporaryDirectory() as td:
        test_cache_round_trip(Path(td))
    test_rate_fallback()
    print(f"\nALL {len(PASS)} CHECKS PASSED")


if __name__ == "__main__":
    main()
