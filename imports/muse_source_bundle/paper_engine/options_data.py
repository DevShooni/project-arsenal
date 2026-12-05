"""Live options data for the premium-harvesting portfolio's forward vol leg.

Source (user decision 2026-12-03): Yahoo Finance via yfinance. Free, no
key, no signup. Verified live 2026-12-03: SPY 28, QQQ 28, IWM 27 expiries,
bid/ask + implied vol + volume + open interest on every contract.
Yahoo carries NO delta column, so delta is computed here from IV by
Black-Scholes (the 30/10-delta put-spread selection in #84 depends on it).

Paper only. No live money. This module fetches and serves data; it never
places an order.

Fragility (same as the equities side): Yahoo is unofficial, 15-minute
delayed, rate-limits, and drops names. A fetch can fail or return a
partial chain at any time. The module therefore NEVER serves stale data
as fresh: every chain carries a fetch timestamp, and kill switch K6
(design §5) is enforced here — a cached chain older than 5 trading days,
or a failed fetch with no fresh cache, is reported as stale/failed so
the leg skips the rebalance/entry. Never trade on stale data.

Layout:
  options_data.py          this module
  test_options_data.py     harness (fixture-based, no network)
  options_data_README.md   how to fetch, how delta is computed, caveats
  data/options_cache/      disk cache, one JSON per ticker+expiry
  data/options_fixtures/   saved real chain snapshots for tests

Environment: system Python has no yfinance (PEP 668 blocks
`pip install --user`). Use the engine venv:
  paper_engine/.venv/bin/python
Set up once with:  python3 -m venv .venv && .venv/bin/pip install yfinance
Do NOT use --break-system-packages.
"""

from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass, field
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Optional

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

TICKERS = ("SPY", "QQQ", "IWM")

# Kill switch K6 (design §5): options data stale > 5 trading days means
# the affected leg skips the rebalance/entry. Trading days are counted as
# weekdays (Mon-Fri); market holidays are counted as trading days, which
# makes the staleness test fire *earlier*, never later — the safe direction.
STALE_AFTER_TRADING_DAYS = 5

# #84's spread filters (frozen construction, design §2 leg 3).
SHORT_DELTA_TARGET = -0.30
SHORT_DELTA_BAND = (-0.35, -0.25)
LONG_DELTA_TARGET = -0.10
LONG_DELTA_BAND = (-0.15, -0.05)
MAX_IV = 1.0

# Risk-free rate: 3-month T-bill from FRED, keyless CSV (no key, no signup).
FRED_TBILL_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv?id=DGS3MO"
# Fallback if FRED is unreachable: the last observed value, recorded here
# with its date so a stale fallback is visible, never silent. Updated only
# by hand when a fresh FRED pull is observed.
DEFAULT_RISK_FREE_RATE = 0.0433
DEFAULT_RISK_FREE_RATE_AS_OF = "2026-12-02"

BASE_DIR = Path(__file__).parent
CACHE_DIR = BASE_DIR / "data" / "options_cache"
FIXTURE_DIR = BASE_DIR / "data" / "options_fixtures"

# Chain freshness status values returned by get_chain().
STATUS_FRESH = "fresh"            # cache (or just-fetched) within K6 window
STATUS_STALE = "stale"            # data exists but is older than K6 allows
STATUS_FETCH_FAILED = "fetch_failed"  # no usable data at all (no cache)
STATUS_MISSING = "missing"        # no cache file for this ticker+expiry


# ---------------------------------------------------------------------------
# Black-Scholes delta (stdlib only — no scipy dependency)
# ---------------------------------------------------------------------------

def norm_cdf(x: float) -> float:
    """Standard normal CDF, via math.erf (stdlib)."""
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def bs_put_delta(S: float, K: float, T: float, r: float, sigma: float) -> float:
    """Black-Scholes put delta from implied vol.

    Put delta = N(d1) - 1, d1 = (ln(S/K) + (r + sigma^2/2) * T) / (sigma * sqrt(T)).
    S = underlying price, K = strike, T = time to expiry in years (ACT/365),
    r = risk-free rate (decimal), sigma = implied vol (decimal).

    Edge cases (no division by zero, no NaN):
      T <= 0: expiry reached — delta is intrinsic (-1 if ITM, 0 if OTM/ATM).
      sigma <= 0: no vol — delta is intrinsic on the same rule.
    """
    if T <= 0 or sigma <= 0:
        return -1.0 if S < K else 0.0
    d1 = (math.log(S / K) + (r + 0.5 * sigma * sigma) * T) / (sigma * math.sqrt(T))
    return norm_cdf(d1) - 1.0


def bs_call_delta(S: float, K: float, T: float, r: float, sigma: float) -> float:
    """Black-Scholes call delta = N(d1). Same edge-case rule as the put."""
    if T <= 0 or sigma <= 0:
        return 1.0 if S > K else 0.0
    d1 = (math.log(S / K) + (r + 0.5 * sigma * sigma) * T) / (sigma * math.sqrt(T))
    return norm_cdf(d1)


# ---------------------------------------------------------------------------
# Data types
# ---------------------------------------------------------------------------

@dataclass
class Contract:
    ticker: str
    expiry: str            # YYYY-MM-DD
    option_type: str       # "call" or "put"
    strike: float
    bid: float
    ask: float
    last: float
    iv: float              # implied volatility, decimal (Yahoo's impliedVolatility)
    volume: int
    open_interest: int
    delta: Optional[float] = None  # Black-Scholes delta from IV (None if IV missing)

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "Contract":
        return cls(**{k: d[k] for k in
                      ("ticker", "expiry", "option_type", "strike", "bid",
                       "ask", "last", "iv", "volume", "open_interest", "delta")})


@dataclass
class ChainSnapshot:
    ticker: str
    expiry: str            # YYYY-MM-DD
    underlying_price: float
    fetched_at: str        # ISO-8601 UTC timestamp of the fetch
    risk_free_rate: float  # rate used for delta (decimal)
    rate_source: str       # "fred" or "fallback"
    contracts: list = field(default_factory=list)

    @property
    def fetched_date(self) -> date:
        return datetime.fromisoformat(self.fetched_at).date()

    def puts(self) -> list:
        return [c for c in self.contracts if c.option_type == "put"]

    def calls(self) -> list:
        return [c for c in self.contracts if c.option_type == "call"]

    def to_dict(self) -> dict:
        d = asdict(self)
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "ChainSnapshot":
        return cls(
            ticker=d["ticker"],
            expiry=d["expiry"],
            underlying_price=d["underlying_price"],
            fetched_at=d["fetched_at"],
            risk_free_rate=d["risk_free_rate"],
            rate_source=d["rate_source"],
            contracts=[Contract.from_dict(c) for c in d["contracts"]],
        )


# ---------------------------------------------------------------------------
# Risk-free rate (FRED, keyless)
# ---------------------------------------------------------------------------

def fetch_risk_free_rate() -> tuple:
    """Return (rate_decimal, source). Tries FRED DGS3MO keyless CSV first;
    on any failure returns (DEFAULT_RISK_FREE_RATE, "fallback") — the
    fallback is a recorded observation, not a live rate, and the caller
    can see that from `source`."""
    try:
        import requests
        resp = requests.get(FRED_TBILL_URL, timeout=20)
        resp.raise_for_status()
        lines = [ln for ln in resp.text.strip().splitlines() if ln and not ln.startswith("observation_date")]
        last = lines[-1].split(",")[1].strip()
        if last in (".", ""):
            raise ValueError("FRED latest DGS3MO is missing")
        return float(last) / 100.0, "fred"
    except Exception:
        return DEFAULT_RISK_FREE_RATE, "fallback"


# ---------------------------------------------------------------------------
# Fetching (yfinance) and disk cache
# ---------------------------------------------------------------------------

def _cache_path(ticker: str, expiry: str) -> Path:
    return CACHE_DIR / f"{ticker}_{expiry}.json"


def list_expiries(ticker: str) -> list:
    """All expiries Yahoo currently lists for a ticker (YYYY-MM-DD strings)."""
    import yfinance as yf
    return list(yf.Ticker(ticker).options)


def _underlying_price(ticker_obj) -> float:
    """Last price, fast_info first, 1-day history as fallback."""
    try:
        price = float(ticker_obj.fast_info["lastPrice"])
        if price > 0:
            return price
    except Exception:
        pass
    hist = ticker_obj.history(period="1d")
    return float(hist["Close"].iloc[-1])


def _clean_float(value, default=0.0) -> float:
    """Coerce a Yahoo cell to float; NaN/None/missing -> default.
    (NaN is truthy, so `x or default` does NOT catch it.)"""
    try:
        v = float(value)
    except (TypeError, ValueError):
        return default
    return default if math.isnan(v) else v


def _clean_int(value, default=0) -> int:
    return int(_clean_float(value, default))


def _rows_to_contracts(ticker: str, expiry: str, df, option_type: str,
                       S: float, T: float, r: float) -> list:
    contracts = []
    for _, row in df.iterrows():
        iv = _clean_float(row.get("impliedVolatility"), 0.0)
        delta = None
        if iv > 0:
            delta = (bs_put_delta(S, float(row["strike"]), T, r, iv)
                     if option_type == "put"
                     else bs_call_delta(S, float(row["strike"]), T, r, iv))
        contracts.append(Contract(
            ticker=ticker,
            expiry=expiry,
            option_type=option_type,
            strike=float(row["strike"]),
            bid=_clean_float(row.get("bid")),
            ask=_clean_float(row.get("ask")),
            last=_clean_float(row.get("lastPrice")),
            iv=iv,
            volume=_clean_int(row.get("volume")),
            open_interest=_clean_int(row.get("openInterest")),
            delta=delta,
        ))
    return contracts


def fetch_chain(ticker: str, expiry: str) -> ChainSnapshot:
    """Fetch one expiry's chain live from Yahoo and write it to the disk
    cache. Raises on failure (network, unknown ticker/expiry, empty
    chain) — the caller decides what a failure means for K6."""
    import yfinance as yf
    t = yf.Ticker(ticker)
    if expiry not in list(t.options):
        raise ValueError(f"{ticker}: expiry {expiry} not listed by Yahoo")
    S = _underlying_price(t)
    expiry_date = datetime.strptime(expiry, "%Y-%m-%d").date()
    today = date.today()
    T = max((expiry_date - today).days, 0) / 365.0
    r, rate_source = fetch_risk_free_rate()
    oc = t.option_chain(expiry)
    contracts = []
    contracts += _rows_to_contracts(ticker, expiry, oc.calls, "call", S, T, r)
    contracts += _rows_to_contracts(ticker, expiry, oc.puts, "put", S, T, r)
    if not contracts:
        raise ValueError(f"{ticker} {expiry}: Yahoo returned an empty chain")
    snap = ChainSnapshot(
        ticker=ticker,
        expiry=expiry,
        underlying_price=S,
        fetched_at=datetime.now(timezone.utc).isoformat(),
        risk_free_rate=r,
        rate_source=rate_source,
        contracts=contracts,
    )
    save_to_cache(snap)
    return snap


def save_to_cache(snap: ChainSnapshot) -> Path:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    path = _cache_path(snap.ticker, snap.expiry)
    path.write_text(json.dumps(snap.to_dict(), indent=1))
    return path


def load_from_cache(ticker: str, expiry: str) -> Optional[ChainSnapshot]:
    path = _cache_path(ticker, expiry)
    if not path.exists():
        return None
    return ChainSnapshot.from_dict(json.loads(path.read_text()))


# ---------------------------------------------------------------------------
# Staleness (kill switch K6) and serving
# ---------------------------------------------------------------------------

def trading_days_between(d0: date, d1: date) -> int:
    """Weekdays (Mon-Fri) strictly after d0 up to and including d1.
    Market holidays count as weekdays here — the staleness test then fires
    earlier, never later (safe direction for K6)."""
    if d1 <= d0:
        return 0
    n = 0
    d = d0
    while d < d1:
        d = date.fromordinal(d.toordinal() + 1)
        if d.weekday() < 5:
            n += 1
    return n


def chain_age_trading_days(snap: ChainSnapshot, as_of: Optional[date] = None) -> int:
    """How many trading days old the snapshot is (0 = fetched today)."""
    as_of = as_of or date.today()
    return trading_days_between(snap.fetched_date, as_of)


def is_stale(snap: ChainSnapshot, as_of: Optional[date] = None) -> bool:
    """K6: True when the chain is older than STALE_AFTER_TRADING_DAYS."""
    return chain_age_trading_days(snap, as_of) > STALE_AFTER_TRADING_DAYS


def get_chain(ticker: str, expiry: str, max_age_days: int = STALE_AFTER_TRADING_DAYS,
              refresh: bool = True) -> tuple:
    """Serve a chain for (ticker, expiry), enforcing K6.

    Returns (snapshot_or_None, status) with status one of:
      fresh        — data within the K6 window (fetched live just now, or
                     a fresh cache hit when refresh=False / fetch failed
                     but the cache is still fresh)
      stale        — data exists but is older than the K6 window: the leg
                     must SKIP the entry. The snapshot is still returned
                     so the caller can log what it skipped, but it must
                     not be used to select spreads.
      fetch_failed — no cache exists and the live fetch failed: nothing
                     to trade on.
      missing      — no cache file and refresh=False: nothing fetched.

    With refresh=True (default) a live fetch is attempted first; on
    failure the cache is used if it exists (and its status is then
    judged honestly: fresh cache after a failed fetch is still fresh,
    stale cache after a failed fetch is still stale).
    """
    if refresh:
        try:
            snap = fetch_chain(ticker, expiry)
            return snap, STATUS_FRESH
        except Exception:
            pass  # fall through to cache
    snap = load_from_cache(ticker, expiry)
    if snap is None:
        return None, (STATUS_FETCH_FAILED if refresh else STATUS_MISSING)
    if trading_days_between(snap.fetched_date, date.today()) > max_age_days:
        return snap, STATUS_STALE
    return snap, STATUS_FRESH


# ---------------------------------------------------------------------------
# Spread selection — #84's construction (design §2 leg 3)
# ---------------------------------------------------------------------------

def _nearest_by_delta(puts: list, target: float, band: tuple) -> Optional[Contract]:
    """Nearest-delta put inside the band; None when no put qualifies.
    Filters (frozen #84): bid > 0, ask > bid, IV <= 1.0, delta computed."""
    cands = [p for p in puts
             if p.delta is not None
             and band[0] <= p.delta <= band[1]
             and p.bid > 0 and p.ask > p.bid and p.iv <= MAX_IV]
    if not cands:
        return None
    return min(cands, key=lambda p: abs(p.delta - target))


def select_put_spread(snap: ChainSnapshot) -> Optional[dict]:
    """Select the 30/10-delta put spread on a chain snapshot.

    Short leg: nearest 30-delta put (delta in [-0.35, -0.25]).
    Long leg:  nearest 10-delta put (delta in [-0.15, -0.05]).
    Same expiry; long strike strictly below short strike.
    Returns None when no qualifying pair exists (a skip, not an error —
    #84's rule is to skip months with no qualifying pair and record it).

    Credit is quoted per share (short bid - long ask); one spread is
    100 shares. Max loss per spread = (short strike - long strike) * 100
    - credit * 100, before commissions ($2.60/spread in #84).
    """
    puts = snap.puts()
    short = _nearest_by_delta(puts, SHORT_DELTA_TARGET, SHORT_DELTA_BAND)
    long = _nearest_by_delta(puts, LONG_DELTA_TARGET, LONG_DELTA_BAND)
    if short is None or long is None:
        return None
    if not long.strike < short.strike:
        return None
    credit = short.bid - long.ask
    return {
        "ticker": snap.ticker,
        "expiry": snap.expiry,
        "underlying_price": snap.underlying_price,
        "short": short,
        "long": long,
        "credit_per_share": credit,
        "credit_per_spread": credit * 100,
        "width": short.strike - long.strike,
        "max_loss_per_spread": (short.strike - long.strike) * 100 - credit * 100,
    }
