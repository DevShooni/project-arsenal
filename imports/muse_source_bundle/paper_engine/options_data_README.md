# Yahoo Options Data — forward vol leg (Phase 2B)

Module: `options_data.py`. Harness: `test_options_data.py` (54 checks,
fixture-based, no network). Fixture: `data/options_fixtures/spy_2026-12-18.json`
(a real SPY chain fetched live 2026-12-03). Live cache:
`data/options_cache/<TICKER>_<YYYY-MM-DD>.json`.

**Paper only. No live money. This module fetches and serves data; it
never places an order.**

## Decision

User decision 2026-12-03: the forward vol leg's live options data route
is **Yahoo Finance via yfinance** (design §7, §12 item 2 — resolved).
Free, no key, no signup. Verified live 2026-12-03 and again at build
time: SPY 28, QQQ 28, IWM 27 expiries; bid/ask + implied vol + volume +
open interest on every contract.

## Environment

System Python has no yfinance (PEP 668 blocks `pip install --user`).
Use the engine venv — set up once:

```
cd ~/workspace/projects/ai-trading/paper_engine
python3 -m venv .venv
.venv/bin/pip install yfinance
```

Run everything options-related with `.venv/bin/python`. Do NOT use
`--break-system-packages`.

## How to fetch

```python
import options_data as od

expiries = od.list_expiries("SPY")          # all expiries Yahoo lists
snap, status = od.get_chain("SPY", "2026-12-18")
# status: "fresh" | "stale" | "fetch_failed" | "missing"
spread = od.select_put_spread(snap)         # 30/10-delta put spread, or None
```

`get_chain()` fetches live first (refresh=True, the default) and writes
the chain to the disk cache with a UTC fetch timestamp. If the live
fetch fails it falls back to the cache — and judges the cache honestly:
a fresh cache after a failed fetch is still `fresh`; a stale cache
after a failed fetch is still `stale`. A stale snapshot is returned so
the caller can log what it skipped, but it must **never** be used to
select spreads.

## How delta is computed

Yahoo carries **no delta column**. Delta is computed here from IV by
Black-Scholes (stdlib only — `math.erf`, no scipy):

- put delta = N(d1) − 1, call delta = N(d1),
  d1 = (ln(S/K) + (r + σ²/2)·T) / (σ√T), T in years (ACT/365).
- Edge cases: T ≤ 0 or σ ≤ 0 → intrinsic delta (−1/0 for puts, 1/0
  for calls). No division by zero, no NaN.
- Risk-free rate r: 3-month T-bill from FRED, keyless CSV
  (`DGS3MO`, no key, no signup). Latest observed: 4.33% (2026-12-02).
  If FRED is unreachable the module falls back to that recorded value
  and reports `rate_source="fallback"` — a stale fallback is visible,
  never silent.

Verified against hand-computed cases (arithmetic in the test file, N(x)
from the standard normal table, cross-checked once against
`statistics.NormalDist`): ATM 1y put delta −0.3632, OTM 6m put delta
−0.6322, call−put delta parity = 1, plus expiry/zero-vol edges.

## Spread selection (#84's construction, design §2 leg 3)

`select_put_spread()` picks, on one expiry: short = nearest 30-delta
put (delta in [−0.35, −0.25]), long = nearest 10-delta put (delta in
[−0.15, −0.05]), long strike strictly below short strike; filters
bid > 0, ask > bid, IV ≤ 1.0 on both legs. Returns the legs, credit per
spread (short bid − long ask, ×100), width, and max loss per spread —
or `None` when no qualifying pair exists. `None` is a **skip, not an
error**: #84's rule is to skip months with no qualifying pair and
record the skip.

Live demo 2026-12-03, SPY 2026-12-18 (underlying $739.18):
short 728 put (delta −0.3026), long 701 put (delta −0.1000),
credit $368.00/spread, width $27, max loss $2,332.00/spread.
(Credit/max-loss ≈ 6.3× — the same shape as #84's median
$273.50 vs $1,593, ≈ 5.8×.)

## Kill switch K6 (design §5)

A cached chain older than **5 trading days** is stale: the affected leg
skips the rebalance/entry; no trading on stale data. Trading days are
counted as weekdays; market holidays count as weekdays, so the test
fires earlier, never later. Boundary: exactly 5 trading days old is
still fresh; 6 is stale. `get_chain()` is the enforcement point — any
caller that needs a chain must check its status and skip on anything
but `fresh`.

## Fragility caveats (read before Phase 2B)

1. **Yahoo is unofficial and 15-minute delayed.** It rate-limits and
   drops names without notice (the equities side lost 165/500 names
   in #88). A fetch can fail or return a partial chain at any time —
   the module reports that as `fetch_failed`/`stale`, it does not
   paper over it.
2. **Yahoo quotes can be junk at the extremes.** 12 deep-ITM puts in
   the fixture carry a token IV ~0.00001, giving delta exactly −1.0.
   Correct Black-Scholes for a certain put, but not a tradeable quote;
   the selection bands exclude them. Do not relax the bid/ask/IV
   filters to "use" more of the chain.
3. **Deltas are model deltas, not Yahoo deltas.** They inherit the
   IV's noise and the FRED rate's staleness. A delta within 0.01 of a
   band edge is a coin flip — the selection takes the *nearest* put
   inside the band, which is the frozen #84 rule, not a precision
   claim.
4. **15-minute delay** means the underlying price and quotes are not
   the live market. Fine for a monthly entry; not fine for intraday
   timing. The vol leg enters monthly — do not reuse this module for
   anything faster without re-examining that.
5. **The cache is the audit trail.** Every fetch writes a timestamped
   JSON. If a rebalance is skipped for staleness, the cache file that
   proves it is `data/options_cache/<TICKER>_<expiry>.json`.

## What Phase 2B still needs from this module

- **Conductor wiring (not this module).** No live loop calls
  `get_chain()` yet; the conductor must poll it, check the status,
  and skip on anything but `fresh` (K6). The module enforces
  staleness; the conductor must obey it.
- **Equities live feed (not this module).** The vol leg needs the
  underlying close at expiry for settlement; the engine's only live
  feed is Binance klines. Yahoo polling or a broker feed is Phase 2B
  work.
- **Options sleeve in the engine (not this module).** `engine.py`
  has no expiry/intrinsic/bid-ask concepts. The vol leg needs an
  options sleeve module that consumes these chains and reports sleeve
  equity into the book. This module supplies the data; it does not
  model fills, settlement, or margin.
- **Expiry selection helper (small).** The conductor will need
  "nearest monthly (third-Friday) expiry ≤ 45 DTE" (design §2) —
  currently the caller picks the expiry string. A one-function
  addition when the conductor is wired; not built here to avoid
  guessing its interface.
- **Rate-limit backoff.** `get_chain()` makes one live attempt per
  call. A forward loop that polls aggressively will get rate-limited;
  the conductor must fetch at most once per entry window (monthly
  for this leg) and rely on the cache between polls.
