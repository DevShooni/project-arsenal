"""Historical options data for the Phase 2A replay — the dataset the #84/#89
backtests used, served in the shapes the paper engine consumes.

DATASET (documented here so the replay is reproducible):
  Location: ~/workspace/projects/ai-trading/arsenal/research/options_data/
  Source:   GitHub mirror anahatsingh-ui/options-dataset-hist (MIT), verified
            in #84 (research/options_data_feasibility.md §5) and validated by
            validate_options_data.py. No key, no signup, already on disk.
  Files:    {spy,qqq,iwm}_options_{2015..2024}.parquet (one per ticker/year)
            {spy,qqq,iwm}_underlying_prices.parquet (daily OHLCV)
  Rows:     SPY 18.4M, QQQ 11.9M, IWM 9.6M; options 2008/2015-2024-12-31.
  Columns (options): contract_id, symbol, expiration, strike, type, last,
            mark, bid, bid_size, ask, ask_size, volume, open_interest,
            date, implied_volatility, delta, gamma, theta, vega, rho,
            in_the_money.
  Columns (underlying): id, symbol, date, open, high, low, close,
            adjusted_close, volume, dividend_amount, split_coefficient.

REPLAY RULES (frozen #84 construction, design §2 leg 3):
  * Calendar: monthly third-Friday expiries (with the two holiday moves
    2019-04-19 -> 04-18 and 2022-04-15 -> 04-14); entry = first trading
    day on/after expiry - 45 days. 120 (entry, expiry) pairs per
    underlying, 2015-2024; pairs are identical across underlyings
    (asserted, as in #84).
  * Chains are POINT-IN-TIME: chain_at() returns the rows quoted on the
    ENTRY date for that expiry — never a later date. No look-ahead by
    construction: the query is WHERE date = entry AND expiration = expiry.
  * Delta is the DATASET's delta, used verbatim (frozen #84 rule). The
    forward leg uses Black-Scholes-from-IV delta (options_data.py); the
    two are different estimators and the replay is judged against #84's
    own numbers, so dataset delta is correct here.
  * Settlement uses the underlying CLOSE at expiry from the underlying
    prices file. The expiry close is a trading-day close (third Fridays
    are trading days; the two holiday moves land on trading days).

Environment: duckdb (installed in paper_engine/.venv; the system Python
has neither duckdb nor pyarrow). Run with .venv/bin/python.

Paper only. No live money. This module serves data; it never trades.
"""

from __future__ import annotations

import json
from datetime import date, timedelta
from pathlib import Path

import duckdb

from options_data import (DEFAULT_RISK_FREE_RATE, ChainSnapshot, Contract)

ARSENAL = Path("/home/hatch/workspace/projects/ai-trading/arsenal")
DATA_DIR = ARSENAL / "research" / "options_data"
TICKERS = ("SPY", "QQQ", "IWM")
YEARS = list(range(2015, 2025))

# Third-Friday expiries moved for Good Friday (same map as #84).
HOLIDAY_EXPIRY = {date(2019, 4, 19): date(2019, 4, 18),
                  date(2022, 4, 15): date(2022, 4, 14)}

MAX_DTE = 45  # design §2 leg 3: next monthly expiry is <= 45 DTE at entry


# ---------------------------------------------------------------------------
# Calendar (pure — no data access)
# ---------------------------------------------------------------------------

def third_friday(year: int, month: int) -> date:
    """Third Friday of a month, with the two Good-Friday moves."""
    d = date(year, month, 1)
    while d.weekday() != 4:  # Friday
        d += timedelta(days=1)
    return HOLIDAY_EXPIRY.get(d + timedelta(days=14),
                              d + timedelta(days=14))


def monthly_expiries(start_year: int = 2015, end_year: int = 2024) -> list:
    """Sorted monthly third-Friday expiries for the window."""
    return sorted(third_friday(y, m)
                  for y in range(start_year, end_year + 1)
                  for m in range(1, 13))


def select_expiry(entry: date, expiries: list) -> date | None:
    """Nearest monthly (third-Friday) expiry with 0 < DTE <= 45.

    The expiry-selection helper deferred from the options-data module:
    given an entry date, the next monthly expiry inside the 45-DTE
    window. Returns None when the next monthly expiry is more than 45
    days out (no entry that month) or no expiry remains. DTE is counted
    in calendar days, expiry - entry.
    """
    for exp in sorted(expiries):
        dte = (exp - entry).days
        if dte <= 0:
            continue
        if dte <= MAX_DTE:
            return exp
        return None  # the nearest future expiry is already past the window
    return None


# ---------------------------------------------------------------------------
# Historical dataset provider
# ---------------------------------------------------------------------------

class HistoricalOptions:
    """Point-in-time chains + underlying closes from the #84 dataset."""

    def __init__(self, data_dir: Path | str = DATA_DIR):
        self.data_dir = Path(data_dir)
        if not self.data_dir.exists():
            raise ValueError(f"historical options dataset not found: {self.data_dir}")
        self._con = duckdb.connect()
        self._trading_days: dict = {}
        self._closes: dict = {}
        self._calendar: list | None = None

    # -- underlying prices -------------------------------------------------
    def trading_days(self, ticker: str) -> list:
        """Sorted trading-day date strings for a ticker (underlying file)."""
        if ticker not in self._trading_days:
            rows = self._con.execute(
                "SELECT DISTINCT date FROM read_parquet(?) ORDER BY date",
                [str(self.data_dir / f"{ticker.lower()}_underlying_prices.parquet")],
            ).fetchall()
            self._trading_days[ticker] = [r[0] for r in rows]
        return self._trading_days[ticker]

    def underlying_closes(self, ticker: str) -> dict:
        """{date string: close} for a ticker."""
        if ticker not in self._closes:
            rows = self._con.execute(
                "SELECT date, close FROM read_parquet(?)",
                [str(self.data_dir / f"{ticker.lower()}_underlying_prices.parquet")],
            ).fetchall()
            self._closes[ticker] = {r[0]: float(r[1]) for r in rows}
        return self._closes[ticker]

    def underlying_close(self, ticker: str, day: str | date) -> float:
        """Close on an exact date. Raises KeyError when missing — a
        settlement must never silently use a wrong close."""
        key = day if isinstance(day, str) else day.isoformat()
        closes = self.underlying_closes(ticker)
        if key not in closes:
            raise KeyError(f"{ticker}: no underlying close on {key}")
        return closes[key]

    def close_asof(self, ticker: str, day: str | date) -> float:
        """Last close on or before a date (marking safety net)."""
        key = day if isinstance(day, str) else day.isoformat()
        days = self.trading_days(ticker)
        import bisect
        i = bisect.bisect_right(days, key) - 1
        if i < 0:
            raise KeyError(f"{ticker}: no underlying close on or before {key}")
        return self.underlying_closes(ticker)[days[i]]

    # -- calendar ------------------------------------------------------------
    def monthly_calendar(self) -> list:
        """[(entry, expiry), ...] — #84's calendar verbatim: 120 pairs,
        entry = first trading day on/after expiry - 45 days, identical
        across underlyings (asserted)."""
        if self._calendar is not None:
            return self._calendar
        exps = monthly_expiries()
        pairs_by_sym = {}
        for sym in TICKERS:
            tdays = self.trading_days(sym)
            pairs = []
            for e in exps:
                target = (e - timedelta(days=MAX_DTE)).isoformat()
                entry = next(d for d in tdays if d >= target)
                pairs.append((entry, e))
            pairs_by_sym[sym] = pairs
        base = pairs_by_sym["SPY"]
        for sym in ("QQQ", "IWM"):
            if pairs_by_sym[sym] != base:
                raise ValueError(f"{sym} calendar differs from SPY")
        if len(base) != 120:
            raise ValueError(f"calendar has {len(base)} pairs, expected 120")
        self._calendar = base
        return base

    # -- chains --------------------------------------------------------------
    def chain_at(self, ticker: str, entry: str | date,
                 expiry: str | date) -> ChainSnapshot:
        """The chain quoted on the ENTRY date for an expiry, as an
        options_data.ChainSnapshot (so select_put_spread() consumes it
        unchanged). Delta is the dataset's delta; IV is the dataset's
        implied_volatility. fetched_at is the entry date (provenance:
        dataset row, not a live fetch); rate_source is "hist_dataset"
        because the dataset delta is precomputed and no live rate is
        used. An empty contracts list means no rows quoted that day —
        the driver records that as a skip, not an error."""
        entry_s = entry if isinstance(entry, str) else entry.isoformat()
        expiry_s = expiry if isinstance(expiry, str) else expiry.isoformat()
        rows = self._con.execute(
            "SELECT strike, bid, ask, last, implied_volatility, delta, "
            "volume, open_interest, type FROM read_parquet(?) "
            "WHERE date = ? AND expiration = ?",
            [str(self.data_dir / f"{ticker.lower()}_options_*.parquet"),
             entry_s, expiry_s],
        ).fetchall()
        contracts = []
        for strike, bid, ask, last, iv, delta, vol, oi, otype in rows:
            contracts.append(Contract(
                ticker=ticker, expiry=expiry_s,
                option_type=otype, strike=float(strike),
                bid=float(bid) if bid is not None else 0.0,
                ask=float(ask) if ask is not None else 0.0,
                last=float(last) if last is not None else 0.0,
                iv=float(iv) if iv is not None else 0.0,
                volume=int(vol) if vol is not None else 0,
                open_interest=int(oi) if oi is not None else 0,
                delta=float(delta) if delta is not None else None,
            ))
        return ChainSnapshot(
            ticker=ticker,
            expiry=expiry_s,
            underlying_price=self.underlying_close(ticker, entry_s),
            fetched_at=f"{entry_s}T00:00:00+00:00",
            risk_free_rate=DEFAULT_RISK_FREE_RATE,
            rate_source="hist_dataset",
            contracts=contracts,
        )

    def dataset_summary(self) -> dict:
        """Row counts / ranges, for the README and the run log."""
        out = {}
        for sym in TICKERS:
            low = sym.lower()
            n = self._con.execute(
                "SELECT COUNT(*) FROM read_parquet(?)",
                [str(self.data_dir / f"{low}_options_*.parquet")]).fetchone()[0]
            rng = self._con.execute(
                "SELECT MIN(date), MAX(date) FROM read_parquet(?)",
                [str(self.data_dir / f"{low}_options_*.parquet")]).fetchone()
            out[sym] = {"rows": int(n), "first": rng[0], "last": rng[1]}
        return out
