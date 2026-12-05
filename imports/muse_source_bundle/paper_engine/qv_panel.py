"""QV panel adapter for the Phase 2A replay — the EY-LONG / ROE-LONG legs'
data interface, against the REBUILT QV panel (qv_panel/, F-39 fixed).

PANEL CONTRACT — what the replay driver expects from any QV panel:
  * holdings(leg, month_end) -> list of tickers: the leg's long decile
    for the month ending month_end (equal weight, 1-month hold).
    Holdings are the frozen hand-built A2 sorts (#104 EY, #102 ROE),
    taken from the rebuilt panel's verified reproduction — the driver
    does NOT re-rank; ranking lives in the panel build.
  * close(ticker, date) / volume(ticker, date): as-of prices from the
    #102 on-disk Yahoo closes (reused, not re-fetched; window ends
    Oct 2026, already on disk).
  * month_ends(start, end): last SPY trading day of each month.
  * universe(leg, month_end): tickers with the leg's core fields
    present in the panel that month (the random-decile / shuffle pool).
  * benchmark_monthly_returns(): equal-weight S&P 500 monthly returns
    (mean monthly return across all price-file tickers with closes at
    both month-ends). This is the driver's benchmark series; the
    pre-registered Phase 2A run freezes the benchmark definition, and
    this docstring is that definition for the driver.

PANEL (already built — this module READS it, never rebuilds it):
  qv_panel/data/panel_qv.parquet — per (ticker, month_end): TTM EPS
    diluted/basic, TTM NI/OCF/GP/R&D/Revenue, Assets, StockholdersEquity,
    each with _avail and _end. 165,034 rows, 817 tickers, 202 months
    (Jan 2010-Oct 2026). AMZN TTM-context defect (F-39) fixed: the
    rebuilt panel matches the audit's true values (verification.json).
  qv_panel/data/trades_a2_ey_rebuilt.csv / trades_a2_roe_rebuilt.csv —
    the rebuilt A2 trades (EY long leg n=5,759, net +$9,361.71; ROE long
    leg n=3,350, net +$8,157.81; both close to the published reference
    legs). Holdings are read from these files: long side, entry_date ==
    month_end. Availability was enforced upstream by the panel build
    (filed date + 1 trading day <= month-end); the driver therefore
    cannot look ahead through the panel.
  Prices: ml_fundamentals_test102/data/prices/*.csv (Yahoo closes,
    reused on disk). Ticker "." is "-" in filenames (BRK.B -> BRK-B).

Paper only. No live money. This module serves data; it never trades.
"""

from __future__ import annotations

import bisect
import csv
from datetime import date
from pathlib import Path

import duckdb

ARSENAL = Path("/home/hatch/workspace/projects/ai-trading/arsenal")
QV_DIR = ARSENAL / "qv_panel"
PRICES_DIR = ARSENAL / "ml_fundamentals_test102" / "data" / "prices"

LEGS = ("EY", "ROE")
TRADES_FILE = {"EY": "trades_a2_ey_rebuilt.csv",
               "ROE": "trades_a2_roe_rebuilt.csv"}
# Panel columns the leg's core fields need non-null to be in the universe.
CORE_COLUMNS = {"EY": ["ttm_EPSDiluted", "ttm_EPSBasic"],
                "ROE": ["ttm_NetIncomeLoss", "StockholdersEquity"]}


class QVPanel:
    """Read-only adapter over the rebuilt QV panel + on-disk prices."""

    def __init__(self, qv_dir: Path | str = QV_DIR,
                 prices_dir: Path | str = PRICES_DIR):
        self.qv_dir = Path(qv_dir)
        self.prices_dir = Path(prices_dir)
        self.panel_path = self.qv_dir / "data" / "panel_qv.parquet"
        if not self.panel_path.exists():
            raise ValueError(f"rebuilt QV panel not found: {self.panel_path}")
        self._holdings: dict = {}
        self._prices: dict = {}
        self._con = duckdb.connect()
        self._load_holdings()

    # -- holdings (from the rebuilt A2 trades) -----------------------------
    def _load_holdings(self) -> None:
        for leg, fname in TRADES_FILE.items():
            path = self.qv_dir / "data" / fname
            if not path.exists():
                raise ValueError(f"rebuilt A2 trades not found: {path}")
            with open(path, newline="") as fh:
                for row in csv.DictReader(fh):
                    if row["side"] != "long":
                        continue
                    self._holdings.setdefault((leg, row["entry_date"]), [])
                    self._holdings[(leg, row["entry_date"])].append(row["ticker"])

    def holdings(self, leg: str, month_end: str | date) -> list:
        """Long-decile tickers for the month ending month_end (YYYY-MM-DD)."""
        if leg not in LEGS:
            raise ValueError(f"unknown QV leg {leg!r}")
        key = month_end if isinstance(month_end, str) else month_end.isoformat()
        if (leg, key) not in self._holdings:
            raise KeyError(f"{leg}: no rebuilt A2 holdings for {key}")
        return sorted(self._holdings[(leg, key)])

    # -- prices ---------------------------------------------------------------
    def _load_prices(self, ticker: str):
        fname = ticker.replace(".", "-") + ".csv"
        path = self.prices_dir / fname
        if not path.exists():
            raise KeyError(f"no price file for {ticker} ({fname})")
        dates, closes, volumes = [], [], []
        with open(path, newline="") as fh:
            for row in csv.DictReader(fh):
                dates.append(row["Date"])
                closes.append(float(row["Close"]))
                volumes.append(float(row["Volume"]))
        self._prices[ticker] = (dates, closes, volumes)

    def _asof(self, ticker: str, day: str):
        if ticker not in self._prices:
            self._load_prices(ticker)
        dates, closes, volumes = self._prices[ticker]
        i = bisect.bisect_right(dates, day) - 1
        if i < 0:
            raise KeyError(f"{ticker}: no price on or before {day}")
        return closes[i], volumes[i], dates[i]

    def close(self, ticker: str, day: str | date) -> float:
        """As-of close on or before a date (month-ends are trading days;
        the as-of is a safety net, and the gap is visible via close_date)."""
        key = day if isinstance(day, str) else day.isoformat()
        return self._asof(ticker, key)[0]

    def volume(self, ticker: str, day: str | date) -> float:
        key = day if isinstance(day, str) else day.isoformat()
        return self._asof(ticker, key)[1]

    def close_date(self, ticker: str, day: str | date) -> str:
        """The actual trading day the as-of close came from."""
        key = day if isinstance(day, str) else day.isoformat()
        return self._asof(ticker, key)[2]

    # -- calendar + universe ----------------------------------------------------
    def month_ends(self, start: str = "2015-01-01",
                   end: str = "2024-12-31") -> list:
        """Last SPY trading day of each month in [start, end]."""
        if "SPY" not in self._prices:
            self._load_prices("SPY")
        dates = self._prices["SPY"][0]
        ends = []
        for d in dates:
            if not (start <= d <= end):
                continue
            y_m = d[:7]
            if not ends or ends[-1][:7] != y_m:
                ends.append(d)
            else:
                ends[-1] = d  # keep the last trading day of the month
        return ends

    def universe(self, leg: str, month_end: str | date) -> list:
        """Tickers with the leg's core panel fields present that month
        (the random-decile / shuffle pool)."""
        if leg not in LEGS:
            raise ValueError(f"unknown QV leg {leg!r}")
        key = month_end if isinstance(month_end, str) else month_end.isoformat()
        cond = " AND ".join(f"{c} IS NOT NULL" for c in CORE_COLUMNS[leg])
        rows = self._con.execute(
            f"SELECT DISTINCT ticker FROM read_parquet(?) "
            f"WHERE month_end = ? AND {cond}",
            [str(self.panel_path), key]).fetchall()
        return sorted(r[0] for r in rows)

    def benchmark_monthly_returns(self, start: str = "2015-01-01",
                                  end: str = "2024-12-31") -> list:
        """Equal-weight monthly returns, one per month-end after the first:
        for each consecutive month-end pair, the mean across all
        price-file tickers with closes at both ends of (close2/close1 - 1).
        Aligned with month_ends(start, end)[1:]."""
        ends = self.month_ends(start, end)
        tickers = sorted(p.stem for p in self.prices_dir.glob("*.csv"))
        rets = []
        for prev, cur in zip(ends, ends[1:]):
            rs = []
            for t in tickers:
                try:
                    c0 = self.close(t, prev)
                    c1 = self.close(t, cur)
                except KeyError:
                    continue
                # Only count names priced on both month-ends themselves
                # (as-of to an earlier day would smear the return).
                if self.close_date(t, prev) != prev or self.close_date(t, cur) != cur:
                    continue
                if c0 > 0:
                    rs.append(c1 / c0 - 1.0)
            rets.append(sum(rs) / len(rs) if rs else 0.0)
        return rets

    def panel_summary(self) -> dict:
        rows = self._con.execute(
            "SELECT COUNT(*), COUNT(DISTINCT ticker), "
            "MIN(month_end), MAX(month_end) FROM read_parquet(?)",
            [str(self.panel_path)]).fetchone()
        return {"rows": int(rows[0]), "tickers": int(rows[1]),
                "first": str(rows[2]), "last": str(rows[3]),
                "ey_long_trades": sum(len(v) for (leg, _d), v
                                      in self._holdings.items() if leg == "EY"),
                "roe_long_trades": sum(len(v) for (leg, _d), v
                                       in self._holdings.items() if leg == "ROE")}
