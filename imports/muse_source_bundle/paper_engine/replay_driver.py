"""Phase 2A replay driver — the premium-harvesting portfolio book, run in
the simulated paper engine on replayed 2015-2024 data.

DESIGN (premium_harvesting_portfolio_design.md §3/§4/§6/§9):
  Book: $100,000 paper. EY-LONG 35% ($35k), ROE-LONG 35% ($35k),
  VOL 30% ($30k). Fixed weights, monthly. VOL = #84's frozen
  construction (30/10-delta put spreads, SPY/QQQ/IWM, 1 spread per
  $10k per underlying per month, $2.60/spread, hold to expiry, R1
  re-entry ban). QV legs = hand-built top-decile sorts from the rebuilt
  QV panel (F-39 fixed), equal weight, 1-month holds, monthly
  rebalance at month-end close.
  Window: 2015-01-01 -> 2024-12-31 (120 months; the legs' own OOS
  window — the test validates the COMBINATION, sizing, and kill
  switches, not the legs afresh).

DRIVER SHAPE — legs are pluggable:
  The driver owns the calendar, the book, and the kill switches. Each
  leg is an adapter behind a small interface:
    VOL: HistoricalOptions chains + options_data.select_put_spread +
         OptionsSleeve. Runs end-to-end now.
    QV:  QVPanel.holdings(leg, month_end) + close/volume, traded
         through the PaperBroker. Plugs in when the panel lands — the
         panel HAS landed (qv_panel/, verified), so the driver wires
         all three legs; pass legs=("VOL",) for a vol-only smoke run.
  A leg is added by giving the driver its adapter and allocation; no
  other driver code changes. Alternate strategy iterations are config
  changes (BookConfig), not new code — see run_variations().

KILL SWITCHES (design §5) — enforced at the DRIVER level:
  The engine's own drawdown stand-downs are DISABLED here (RiskConfig
  limits set to 100%): the engine defaults (10% per-algo / 15%
  portfolio) are too tight for a market-beta book and would fire in
  every correction. Instead the driver enforces:
    K1 book DD >= 30%: latch; flatten QV legs at the next event's
       closes; stop all vol entries; book frozen (open spreads still
       settle at expiry). No auto-resume.
    K2/K3: sleeve-internal (OptionsSleeve latches; driver observes).
       Under release_rule="time" (Phase 2A re-run) the K3 governor
       releases once k3_release_months (default 3) have passed since
       the pause (OptionsSleeve.maybe_release_governor, called at each
       vol entry); K2 stays latched until an explicit release_kill.
    K4 QV leg trails EW benchmark >= 10pp over trailing 12m: stand
       the leg down (flatten at next event, no further rebalances,
       capital idle). Checked only once >= 12 months of history exist.
       Under release_rule="time" the leg re-enters automatically at
       the next monthly rebalance once k4_release_months (default 12)
       calendar months have passed since the stand-down date, at full
       weight; under the default "permanent" rule it never comes back
       (the frozen 2A behavior).
    R1: after a max-loss settlement the sleeve bans that underlying's
       next monthly entry; the driver records the skip and consumes
       the ban (sleeve.note_r1_skip) so the ban lasts exactly one entry.
    K6: replay chains are point-in-time dataset rows (the entry date's
       own quotes), so they are fresh by construction; the driver
       passes chain_status="fresh" and records the dataset provenance
       per entry. K6's live staleness rule applies to forward chains
       only (options_data.get_chain enforces it there).

NO LOOK-AHEAD (auditable):
  * Chains: WHERE date = entry AND expiration = expiry, only.
  * Settlement: underlying close AT the expiry date.
  * QV holdings: the rebuilt A2 trades, whose availability was
    enforced upstream (filed date + 1 trading day <= month-end).
  * Benchmark: month-end closes only.

RECONCILIATION: the engine's PaperBroker.reconcile() compares the
broker's equity curve against a predicted curve. The book curve lives
here (broker equity - VOL allocation + sleeve equity, monthly), so
reconcile_book() mirrors reconcile()'s math on the book curve and
returns the same output shape. The predicted curve for the scored
Phase 2A run is the backtest equity (to be supplied at run time).

This module BUILDS the driver and smoke-tests it (a few months
end-to-end). It does NOT run the full 2015-2024 book replay as a
scored result — that run is the pre-registered Phase 2A run, executed
once, after this driver is verified.

Paper only. No live money. No signups, no spending.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from datetime import date, timedelta

from engine import FillModel, PaperBroker, RiskConfig
from hist_options import HistoricalOptions, monthly_expiries, select_expiry
from options_data import select_put_spread
from options_sleeve import OptionsSleeve, months_between
from qv_panel import QVPanel

TICKERS = ("SPY", "QQQ", "IWM")
VOL_ALLOCATION = 30_000.0
QV_ALLOCATION = 35_000.0
BOOK_CAPITAL = 100_000.0
SPREADS_PER_UNDERLYING = 1  # #84's unit: 1 spread per $10k per underlying


@dataclass
class BookConfig:
    """Everything a replay run varies. A new test iteration is a new
    BookConfig, not new code."""
    capital: float = BOOK_CAPITAL
    allocations: dict = field(default_factory=lambda: {
        "EY-LONG": QV_ALLOCATION, "ROE-LONG": QV_ALLOCATION,
        "VOL": VOL_ALLOCATION})
    legs: tuple = ("EY", "ROE", "VOL")  # subset for smoke runs
    start: str = "2015-01-01"           # window, by expiry / month-end
    end: str = "2024-12-31"
    k1_dd_pct: float = 30.0
    k4_trail_pp: float = 10.0
    k4_window_months: int = 12
    vol_cost_per_spread: float = 2.60
    fill_model: FillModel = field(default_factory=FillModel)
    # Governor release rule (Phase 2A re-run): "permanent" (default —
    # the frozen 2A behavior: a stood-down leg never comes back) or
    # "time" (a stood-down QV leg re-enters automatically at the next
    # monthly rebalance once k4_release_months calendar months have
    # passed since its stand-down date, at full weight; a paused vol
    # sleeve resumes entries once k3_release_months calendar months
    # have passed since the pause). K1 is unaffected: a latched book
    # stays latched under either rule.
    release_rule: str = "permanent"
    k4_release_months: int = 12
    k3_release_months: int = 3
    # Benchmark override: when set, the driver uses these monthly
    # returns (one per window month, aligned with the book's months)
    # instead of qv.benchmark_monthly_returns(). The Phase 2A re-run
    # passes the frozen RSP total-return series here. Default None =
    # the frozen 2A benchmark (qv panel EW mean).
    benchmark_monthly: list | None = None
    # Variation hooks (P4 random book / P5 placebo / P7 fragility):
    random_vol_seed: int | None = None    # random delta targets (P4)
    random_qv_seed: int | None = None     # random decile per month (P4/P5)
    vol_shuffle_seed: int | None = None   # permute vol entry months (P5)
    r1_enabled: bool = True               # False = R1 ablation (diagnostics)


@dataclass
class ReplayResult:
    months: list             # month-end dates recorded (YYYY-MM-DD)
    book_equities: list      # book equity at each recorded month-end
    leg_equities: dict       # {leg name: [equity per recorded month-end]}
    benchmark_monthly: list  # EW benchmark monthly returns (n_months)
    events: list             # kill-switch / stand-down / skip records
    skips: list              # vol entry skips (ticker, month, reason)
    k1_latched: bool
    k4_stood_down: list
    fills: list              # broker fills (QV legs)
    trade_log: list          # sleeve trade log (VOL leg)
    config: BookConfig


def random_spread(chain, rng: random.Random) -> dict | None:
    """#84's random-run spread: random delta targets, nearest put below.
    Short target uniform(-0.50, -0.10); long target uniform(-0.20, -0.02),
    nearest put with strike below the short strike. Same frozen filters
    (bid > 0, ask > bid, IV <= 1.0, delta computed). Returns a
    select_put_spread-shaped dict, or None when no pair qualifies."""
    puts = [p for p in chain.puts()
            if p.delta is not None and p.bid > 0 and p.ask > p.bid
            and p.iv <= 1.0]
    if not puts:
        return None
    st = rng.uniform(-0.50, -0.10)
    short = min(puts, key=lambda p: (abs(p.delta - st), p.strike))
    lt = rng.uniform(-0.20, -0.02)
    cands = [p for p in puts if p.strike < short.strike]
    if not cands:
        return None
    long = min(cands, key=lambda p: (abs(p.delta - lt), p.strike))
    credit = short.bid - long.ask
    return {
        "ticker": chain.ticker,
        "expiry": chain.expiry,
        "underlying_price": chain.underlying_price,
        "short": short,
        "long": long,
        "credit_per_share": credit,
        "credit_per_spread": credit * 100,
        "width": short.strike - long.strike,
        "max_loss_per_spread": (short.strike - long.strike) * 100 - credit * 100,
    }


class BookDriver:
    """Walks the monthly calendar, runs the book, enforces K1-K4/R1."""

    def __init__(self, config: BookConfig | None = None,
                 hist: HistoricalOptions | None = None,
                 qv: QVPanel | None = None):
        self.config = config or BookConfig()
        self.hist = hist or HistoricalOptions()
        self.qv = qv
        if any(leg in ("EY", "ROE") for leg in self.config.legs) and self.qv is None:
            raise ValueError("QV legs need a QVPanel")
        # Engine drawdown stand-downs disabled (see module docstring):
        # K1-K4 are enforced here, at the book's own levels.
        risk = RiskConfig(per_algo_drawdown_limit_pct=100.0,
                          portfolio_drawdown_limit_pct=100.0)
        self.broker = PaperBroker(capital=self.config.capital,
                                  fill_model=self.config.fill_model,
                                  risk=risk)
        self.sleeve = OptionsSleeve(
            capital=self.config.allocations["VOL"],
            cost_per_spread=self.config.vol_cost_per_spread,
            r1_enabled=self.config.r1_enabled,
            release_rule=self.config.release_rule,
            release_months=self.config.k3_release_months)
        if "VOL" in self.config.legs:
            self.sleeve.attach(self.broker, "VOL")
        for leg, algo in (("EY", "EY-LONG"), ("ROE", "ROE-LONG")):
            if leg in self.config.legs:
                self.broker.register_algo(algo, self.config.allocations[algo])
        # Sanity: #84's unit — 3 spreads/month total, one per underlying.
        assert OptionsSleeve.spreads_for_allocation(
            self.config.allocations["VOL"]) == len(TICKERS)
        self.events: list = []
        self.skips: list = []
        self.k1_latched = False
        self.k4_stood_down: list = []
        self.k4_stood_down_dates: dict = {}  # algo -> stand-down month-end
        self._pending_flatten: list = []
        self._rng_vol = (random.Random(self.config.random_vol_seed)
                         if self.config.random_vol_seed is not None else None)
        self._rng_qv = (random.Random(self.config.random_qv_seed)
                        if self.config.random_qv_seed is not None else None)
        self._bar_index = 0

    # -- book accounting --------------------------------------------------
    def book_equity(self, marks: dict) -> float:
        """Book equity = broker equity - VOL allocation (idle in broker
        cash) + sleeve equity. Same identity as sleeve.book_equity()."""
        if "VOL" in self.config.legs:
            return self.sleeve.book_equity(marks)
        return self.broker.equity(marks)

    def _leg_equity(self, leg: str, marks: dict) -> float:
        if leg == "VOL":
            return self.sleeve.equity()
        algo = {"EY": "EY-LONG", "ROE": "ROE-LONG"}[leg]
        return self.broker.algo_equity(algo, marks)

    # -- calendar -----------------------------------------------------------
    def _month_ends(self) -> list:
        """Month-ends in the window, plus the initial point (the month-end
        before the window start, when the book is first invested)."""
        ends = self.qv.month_ends(self.config.start, self.config.end) \
            if self.qv is not None else self._spy_month_ends()
        return ends

    def _spy_month_ends(self) -> list:
        days = self.hist.trading_days("SPY")
        ends = []
        for d in days:
            if not (self.config.start <= d <= self.config.end):
                continue
            if not ends or ends[-1][:7] != d[:7]:
                ends.append(d)
            else:
                ends[-1] = d
        return ends

    def _calendar_pairs(self) -> list:
        """(entry, expiry) pairs with expiry inside the window. The first
        entry predates the window (2014-12-02 for the Jan 2015 expiry) —
        the pair belongs to the window by its expiry, as in #84."""
        pairs = self.hist.monthly_calendar()
        out = []
        for entry, expiry in pairs:
            if self.config.start <= expiry.isoformat() <= self.config.end:
                out.append((entry, expiry))
        if self.config.vol_shuffle_seed is not None:
            # P5 placebo: the real selection rule, run on the WRONG
            # month's chain. For each expiry, draw a random entry from
            # the entries strictly before that expiry (excluding its own
            # when any other exists). The draw is per-pair, not a global
            # permutation: a global permutation would put ~half the
            # shuffled entries after their expiry (no chain can exist
            # there) and halve the placebo's trade count, which would
            # make it a weaker shadow of the real leg. Every pair keeps
            # a valid entry, so the placebo trades the same cadence.
            rng = random.Random(self.config.vol_shuffle_seed)
            all_entries = [e for e, _x in out]
            shuffled = []
            for (entry, expiry) in out:
                valid = [e for e in all_entries
                         if e < expiry.isoformat() and e != entry]
                if valid:
                    shuffled.append((rng.choice(valid), expiry))
                else:
                    shuffled.append((entry, expiry))
            out = shuffled
        return out

    # -- QV rebalance ---------------------------------------------------------
    def _qv_holdings(self, leg: str, month_end: str) -> list:
        """Decile holdings, or a random decile of the same size when a
        random/shuffle seed is set (P4 random book / P5 placebo)."""
        holdings = self.qv.holdings(leg, month_end)
        if self._rng_qv is not None:
            universe = self.qv.universe(leg, month_end)
            rng = random.Random(
                f"{self.config.random_qv_seed}:{month_end}")
            holdings = rng.sample(universe, min(len(holdings), len(universe)))
        # Drop names with no price (recorded, not silently skipped).
        priced = []
        for t in holdings:
            try:
                self.qv.close(t, month_end)
                priced.append(t)
            except KeyError:
                self.events.append({"kind": "qv_price_gap", "leg": leg,
                                    "month_end": month_end, "ticker": t})
        return priced

    def _rebalance_qv(self, leg: str, month_end: str, marks: dict,
                      volumes: dict) -> None:
        """Monthly rebalance at month-end close: sell names leaving the
        decile, trim/buy the rest to equal weight on current leg equity.
        Continuing names are NOT sold and re-bought (the backtest only
        charges costs on closing names)."""
        algo = {"EY": "EY-LONG", "ROE": "ROE-LONG"}[leg]
        if algo in self.k4_stood_down or self.k1_latched:
            return
        target = self._qv_holdings(leg, month_end)
        if not target:
            self.events.append({"kind": "qv_empty_decile", "leg": leg,
                                "month_end": month_end})
            return
        target_set = set(target)
        # Marks for target names: _month_marks only carries HELD tickers,
        # and the new decile is not held yet — fetch what is missing.
        for sym in target:
            if sym not in marks:
                try:
                    marks[sym] = self.qv.close(sym, month_end)
                    volumes[sym] = self.qv.volume(sym, month_end)
                except KeyError:
                    self.events.append({"kind": "qv_price_gap", "leg": leg,
                                        "month_end": month_end, "ticker": sym})
        target = [t for t in target if t in marks]
        if not target:
            self.events.append({"kind": "qv_empty_decile", "leg": leg,
                                "month_end": month_end})
            return
        target_set = set(target)
        # Sell names leaving the decile.
        for sym, pos in list(self.broker.positions[algo].items()):
            if pos.qty > 1e-12 and sym not in target_set:
                if sym not in marks:
                    self.events.append({"kind": "qv_unpriced_sell_skip",
                                        "leg": leg, "month_end": month_end,
                                        "ticker": sym})
                    continue
                self.broker.order(algo, sym, "SELL", pos.qty, marks[sym],
                                  volumes.get(sym, 0.0), self._bar_index)
        # Equal weight on current leg equity (after sells).
        leg_eq = self.broker.algo_equity(algo, marks)
        per_name = leg_eq / len(target)
        cash_left = self.broker._algo_cash(algo)
        for sym in target:
            mid = marks[sym]
            cur_qty = self.broker.positions[algo].get(sym)
            cur_qty = cur_qty.qty if cur_qty is not None else 0.0
            cur_val = cur_qty * mid
            diff = per_name - cur_val
            if diff > 1.0:  # buy up to equal weight
                est_price = mid * (1.0 + self.config.fill_model.spread_bps / 2.0 / 10_000.0
                                   + self.config.fill_model.base_slippage_bps / 10_000.0)
                qty = diff / est_price
                # Clamp to what the leg's cash can pay (fill price + fee).
                fee_est = diff * self.config.fill_model.fee_bps / 10_000.0
                max_qty = max((cash_left - fee_est) / est_price, 0.0)
                qty = min(qty, max_qty)
                if qty > 1e-9:
                    fill = self.broker.order(algo, sym, "BUY", qty, mid,
                                             volumes.get(sym, 0.0),
                                             self._bar_index)
                    if fill is not None:
                        cash_left -= qty * fill.price + fill.fee
            elif diff < -1.0:  # trim down to equal weight
                qty = min((cur_val - per_name) / mid, cur_qty)
                if qty > 1e-9:
                    self.broker.order(algo, sym, "SELL", qty, mid,
                                      volumes.get(sym, 0.0), self._bar_index)

    def _flatten_qv(self, algos: list, day: str) -> None:
        """Kill-switch flatten at a date's closes (pending-flatten queue).
        Per-symbol forced sells (not broker.flatten): a name with no
        price that day is skipped and recorded, never a crash."""
        if self.qv is None:
            return
        for algo in algos:
            n_fills = 0
            for sym, pos in list(self.broker.positions[algo].items()):
                if abs(pos.qty) <= 1e-12:
                    continue
                try:
                    mid = self.qv.close(sym, day)
                    vol = self.qv.volume(sym, day)
                except KeyError:
                    self.events.append({"kind": "flatten_unpriced_skip",
                                        "algo": algo, "date": day,
                                        "ticker": sym})
                    continue
                fill = self.broker.order(algo, sym, "SELL", abs(pos.qty),
                                         mid, vol, self._bar_index, force=True)
                if fill is not None:
                    fill.reason = "kill-switch flatten"
                    n_fills += 1
            self.events.append({"kind": "flatten", "algo": algo, "date": day,
                                "fills": n_fills})

    # -- kill switches ---------------------------------------------------------
    def _check_k1(self, book_eq: float, book_peak: float, day: str) -> float:
        dd = (book_peak - book_eq) / book_peak * 100.0 if book_peak else 0.0
        if dd >= self.config.k1_dd_pct and not self.k1_latched:
            self.k1_latched = True
            self.events.append({"kind": "K1", "date": day,
                                "drawdown_pct": round(dd, 2),
                                "detail": "book DD >= 30%; QV legs flatten "
                                          "at next event, vol entries stopped"})
            self._pending_flatten.extend(
                a for a in ("EY-LONG", "ROE-LONG")
                if a in self.broker.allocations
                and a not in self._pending_flatten)
        return book_peak

    def _check_k4(self, leg_equities: dict, bench_monthly: list,
                  months: list, day: str) -> None:
        """Trailing-12m leg return vs benchmark; a leg trailing by >= 10pp
        is stood down (flatten at next event, no further rebalances)."""
        if self.qv is None or len(months) < self.config.k4_window_months + 1:
            return
        w = self.config.k4_window_months
        # D-1 (2026-12-04): the trailing-12m benchmark must be aligned
        # to the check date. The old code took bench_monthly[-w:], the
        # last 12 of the FULL 120-month list — a look-ahead: at the
        # 2015-12-31 check it used 2024's +15.84% and stood down both
        # QV legs in year 1. bench_monthly[i] is the return ending at
        # months[i+1], so the trailing w months ending at `day` are
        # bench_monthly[n-w:n] with n = len(months) - 1.
        n = len(months) - 1
        bench_12m = math.prod(1.0 + r for r in bench_monthly[n - w:n]) - 1.0
        for leg, algo in (("EY", "EY-LONG"), ("ROE", "ROE-LONG")):
            if leg not in self.config.legs or algo in self.k4_stood_down:
                continue
            series = leg_equities[algo]
            leg_12m = series[-1] / series[-1 - w] - 1.0
            if (bench_12m - leg_12m) * 100.0 >= self.config.k4_trail_pp:
                self.k4_stood_down.append(algo)
                self.k4_stood_down_dates[algo] = day
                self.events.append({"kind": "K4", "leg": leg, "date": day,
                                    "leg_12m_pct": round(leg_12m * 100, 2),
                                    "bench_12m_pct": round(bench_12m * 100, 2),
                                    "detail": "leg trails benchmark by "
                                              ">= 10pp over trailing 12m"})
                if algo not in self._pending_flatten:
                    self._pending_flatten.append(algo)

    def _check_k4_release(self, day: str) -> None:
        """Time-based K4 release (Phase 2A re-run rule, design
        governor_reentry_design.md §3B): a stood-down QV leg re-enters
        at the next monthly rebalance once k4_release_months calendar
        months have passed since its stand-down date, at full weight
        (the rebalance buys the full decile with the leg's idle cash).
        Under the default 'permanent' rule this is a no-op.
        Known property of the rule as chosen: a re-entered leg is
        subject to the K4 check at the SAME month-end, and its
        trailing-12m return includes its cash months — so it may
        re-trip immediately if the benchmark ran ahead over the
        stand-down year. The release is a re-entry, not a pardon:
        after release the leg must survive the check on live returns,
        and it has none yet."""
        if self.config.release_rule != "time":
            return
        for algo in list(self.k4_stood_down):
            sd = self.k4_stood_down_dates.get(algo)
            if sd is None:
                continue
            months = months_between(sd, day)
            if months >= self.config.k4_release_months:
                self.k4_stood_down.remove(algo)
                del self.k4_stood_down_dates[algo]
                leg = {"EY-LONG": "EY", "ROE-LONG": "ROE"}.get(algo, algo)
                self.events.append({
                    "kind": "K4_release", "leg": leg, "date": day,
                    "stood_down_date": sd, "months_in_cash": months,
                    "rule": f"time-based: {self.config.k4_release_months} months"})

    # -- the run ------------------------------------------------------------
    def run(self) -> ReplayResult:
        """Walk the calendar: entries, settlements, month-end marks and
        rebalances, in date order. Returns the curves and the event log.
        Deterministic given the config (all RNGs are seeded)."""
        pairs = self._calendar_pairs()
        entries_by_date: dict = {}
        expiries_by_date: dict = {}
        for entry, expiry in pairs:
            entries_by_date.setdefault(entry, []).append(expiry)
            # Keys are ISO strings throughout: event_dates must be
            # sortable, and str/date mixes raise TypeError.
            expiries_by_date.setdefault(expiry.isoformat(), []).append(expiry)
        month_ends = self._month_ends()
        # Initial point: the month-end before the window (book first
        # invested there — the QV legs' first rebalance, as in #102/#104).
        init_me = self._initial_month_end()
        all_month_ends = ([init_me] if init_me else []) + month_ends
        bench_monthly = []
        if self.config.benchmark_monthly is not None:
            # Phase 2A re-run: frozen RSP total-return series, one per
            # window month, aligned with the book's months.
            bench_monthly = list(self.config.benchmark_monthly)
            assert len(bench_monthly) == len(month_ends), (
                f"benchmark override has {len(bench_monthly)} returns for "
                f"{len(month_ends)} window months")
        elif self.qv is not None:
            # Benchmark returns must align with the book's monthly
            # returns: the book's first month runs from the initial
            # month-end (before the window) to the first window
            # month-end, so the benchmark starts one month earlier.
            bench_start = self._month_before(self.config.start)
            bench_monthly = self.qv.benchmark_monthly_returns(
                bench_start, self.config.end)
        event_dates = sorted(
            set(list(entries_by_date) + list(expiries_by_date)
                + [d for d in all_month_ends]))
        months: list = []
        book_curve: list = []
        leg_curves: dict = {leg: [] for leg in self.config.legs}
        book_peak = self.config.capital
        for day in event_dates:
            self._bar_index += 1
            # (1) Pending kill-switch flattens fire at this date's closes.
            if self._pending_flatten:
                algos = self._pending_flatten
                self._pending_flatten = []
                self._flatten_qv(algos, day)
            # (2) Settlements due (expiry closes from the dataset).
            if day in expiries_by_date:
                closes = {t: self.hist.underlying_close(t, day)
                          for t in TICKERS}
                self.sleeve.settle_due(day, closes)
            # (3) Vol entries due.
            if day in entries_by_date:
                for expiry in entries_by_date[day]:
                    self._enter_vol(day, expiry)
            # (4) Month-end: QV rebalance, mark, record, K1/K4 checks.
            if day in all_month_ends:
                marks, volumes = self._month_marks(day)
                self.sleeve.mark({t: marks[t] for t in TICKERS}, as_of=day)
                if not self.k1_latched:
                    self._check_k4_release(day)
                    for leg in ("EY", "ROE"):
                        if leg in self.config.legs:
                            self._rebalance_qv(leg, day, marks, volumes)
                    marks, volumes = self._month_marks(day)  # re-mark after fills
                    self.sleeve.mark({t: marks[t] for t in TICKERS}, as_of=day)
                book_eq = self.book_equity(marks)
                book_peak = max(book_peak, book_eq)
                months.append(day)
                book_curve.append(round(book_eq, 2))
                for leg in self.config.legs:
                    leg_curves[leg].append(
                        round(self._leg_equity(leg, marks), 2))
                self._check_k1(book_eq, book_peak, day)
                self._check_k4(
                    {{"EY": "EY-LONG", "ROE": "ROE-LONG"}.get(leg, leg): leg_curves[leg]
                     for leg in self.config.legs if leg in ("EY", "ROE")},
                    bench_monthly, months, day)
        return ReplayResult(
            months=months,
            book_equities=book_curve,
            leg_equities={{"EY": "EY-LONG", "ROE": "ROE-LONG"}.get(leg, leg): leg_curves[leg]
                          for leg in self.config.legs},
            benchmark_monthly=bench_monthly,
            events=self.events,
            skips=self.skips,
            k1_latched=self.k1_latched,
            k4_stood_down=self.k4_stood_down,
            fills=list(self.broker.fills),
            trade_log=list(self.sleeve.trade_log),
            config=self.config)

    @staticmethod
    def _month_before(day: str) -> str:
        """First day of the month before the month containing `day`."""
        y, m, _d = (int(p) for p in day.split("-"))
        if m == 1:
            return f"{y - 1}-12-01"
        return f"{y}-{m - 1:02d}-01"

    def _initial_month_end(self) -> str | None:
        """The month-end before the window start (first investment)."""
        if self.qv is not None:
            ends = self.qv.month_ends("2010-01-01", self.config.start)
            return ends[-1] if ends else None
        days = self.hist.trading_days("SPY")
        prev = [d for d in days if d < self.config.start]
        if not prev:
            return None
        # Last trading day of the month containing the latest prior day.
        month = prev[-1][:7]
        return [d for d in prev if d[:7] == month][-1]

    def _month_marks(self, day: str) -> tuple:
        """Marks + volumes for a month-end: QV closes (held tickers only)
        plus the three underlying closes (vol marking / book equity)."""
        marks, volumes = {}, {}
        if self.qv is not None:
            held = set()
            for algo_positions in self.broker.positions.values():
                held.update(s for s, p in algo_positions.items()
                            if abs(p.qty) > 1e-12)
            for sym in held:
                try:
                    marks[sym] = self.qv.close(sym, day)
                    volumes[sym] = self.qv.volume(sym, day)
                except KeyError:
                    continue
        for t in TICKERS:
            marks[t] = self.hist.underlying_close(t, day)
            volumes[t] = 0.0
        return marks, volumes

    def _enter_vol(self, entry: str, expiry: date) -> None:
        """One monthly vol entry round: one spread per underlying."""
        if self.k1_latched:
            for t in TICKERS:
                self.skips.append({"ticker": t, "entry": entry,
                                   "expiry": expiry.isoformat(),
                                   "reason": "K1 latched: book frozen"})
            return
        # Time-based K3 release (Phase 2A re-run rule): no-op under the
        # default "permanent" rule. A release is recorded as an event.
        if self.sleeve.maybe_release_governor(entry):
            self.events.append({
                "kind": "K3_release", "date": entry,
                "rule": f"time-based: {self.config.k3_release_months} months"})
        for ticker in TICKERS:
            if self.config.r1_enabled and self.sleeve.r1_banned(ticker):
                self.skips.append({"ticker": ticker, "entry": entry,
                                   "expiry": expiry.isoformat(),
                                   "reason": "R1 ban: max loss last expiry"})
                self.sleeve.note_r1_skip(ticker)
                continue
            allowed, reason = self.sleeve.can_enter(ticker)
            if not allowed:
                self.skips.append({"ticker": ticker, "entry": entry,
                                   "expiry": expiry.isoformat(),
                                   "reason": reason})
                continue
            chain = self.hist.chain_at(ticker, entry, expiry)
            if not chain.contracts:
                self.skips.append({"ticker": ticker, "entry": entry,
                                   "expiry": expiry.isoformat(),
                                   "reason": "no chain rows quoted on "
                                             "entry date"})
                continue
            if self._rng_vol is not None:
                selection = random_spread(chain, self._rng_vol)
            else:
                selection = select_put_spread(chain)
            if selection is None:
                self.skips.append({"ticker": ticker, "entry": entry,
                                   "expiry": expiry.isoformat(),
                                   "reason": "no qualifying 30/10 pair"})
                continue
            self.sleeve.open_spread_from_selection(
                selection, entry_date=entry, chain_status="fresh", qty=1)

    # -- reconciliation -------------------------------------------------------
    def reconcile_book(self, predicted_equity: list,
                       result: ReplayResult | None = None) -> dict:
        """Same math as PaperBroker.reconcile(), on the book curve:
        max/mean absolute divergence vs a predicted equity curve over
        the same months. The predicted curve for the scored Phase 2A
        run is the backtest equity; without one, pass None and compare
        against the book curve itself (zero divergence — a shape check
        only, not a result)."""
        curve = (result.book_equities if result is not None
                 else [self.config.capital])
        predicted = predicted_equity if predicted_equity is not None else curve
        n = min(len(curve), len(predicted))
        if n == 0:
            return {"bars_compared": 0, "max_abs_diff": None,
                    "max_rel_diff_pct": None, "mean_abs_diff": None}
        diffs = [abs(curve[i] - predicted[i]) for i in range(n)]
        rel = [diffs[i] / predicted[i] * 100.0
               for i in range(n) if predicted[i] != 0]
        return {"bars_compared": n,
                "max_abs_diff": round(max(diffs), 2),
                "mean_abs_diff": round(sum(diffs) / len(diffs), 2),
                "max_rel_diff_pct": (round(max(rel), 4) if rel else None),
                "final_book_equity": curve[-1] if curve else None,
                "final_predicted_equity": predicted[n - 1] if predicted else None}


# ---------------------------------------------------------------------------
# Variation runs — P4 random book, P5 placebo, P7 fragility (design §9)
# Each variation is a re-run of the same deterministic driver under a
# modified config. Nothing here is a scored result: these are the
# machinery the pre-registered Phase 2A run executes on the full window.
# ---------------------------------------------------------------------------

def random_book(hist: HistoricalOptions, qv: QVPanel | None,
                base: BookConfig, seed: int) -> ReplayResult:
    """P4 random book: random decile per month through the identical QV
    sizing stack + random-delta spreads through the identical vol
    stack, same weights, same calendar. Seed 42 is the deciding check;
    the 5-seed median is reported alongside."""
    cfg = BookConfig(
        capital=base.capital, allocations=dict(base.allocations),
        legs=base.legs, start=base.start, end=base.end,
        k1_dd_pct=base.k1_dd_pct, k4_trail_pp=base.k4_trail_pp,
        k4_window_months=base.k4_window_months,
        vol_cost_per_spread=base.vol_cost_per_spread,
        fill_model=base.fill_model,
        random_vol_seed=seed, random_qv_seed=seed,
        release_rule=base.release_rule,
        k4_release_months=base.k4_release_months,
        k3_release_months=base.k3_release_months,
        benchmark_monthly=base.benchmark_monthly)
    return BookDriver(cfg, hist, qv).run()


def placebo_book(hist: HistoricalOptions, qv: QVPanel | None,
                 base: BookConfig, seed: int) -> ReplayResult:
    """P5 placebo perm: QV ranks shuffled within month (random decile
    from the same month's universe) + vol entries shuffled across
    months (the real selection rule, run on the wrong month's chain).
    One perm = one driver run under shuffled inputs."""
    cfg = BookConfig(
        capital=base.capital, allocations=dict(base.allocations),
        legs=base.legs, start=base.start, end=base.end,
        k1_dd_pct=base.k1_dd_pct, k4_trail_pp=base.k4_trail_pp,
        k4_window_months=base.k4_window_months,
        vol_cost_per_spread=base.vol_cost_per_spread,
        fill_model=base.fill_model,
        random_qv_seed=seed, vol_shuffle_seed=seed,
        release_rule=base.release_rule,
        k4_release_months=base.k4_release_months,
        k3_release_months=base.k3_release_months,
        benchmark_monthly=base.benchmark_monthly)
    return BookDriver(cfg, hist, qv).run()


def run_fragility(hist: HistoricalOptions, qv: QVPanel | None,
                  base: BookConfig, base_result: ReplayResult,
                  base_metrics: dict, n_placebo: int = 0) -> dict:
    """P7 fragility: each variation re-runs the driver (or re-derives
    from the base run) and reports whether the verdict flips.
    F = number of variations that flip the verdict (F = 0 to pass).
    V4/V5 are derivations from the base run (no re-run needed).
    V6 re-checks P4 against the 3-seed random median instead of seed 42.
    n_placebo is accepted for interface symmetry and unused here —
    placebo perms belong to P5, not to fragility."""
    from book_metrics import (blocks_positive, concentration_shares,
                              total_return)
    # V1-V3 compare the deterministic CORE verdict (P1/P2/P3, computable
    # from a variation run alone) against the base run's core verdict.
    # P4/P5/P6 are properties of the base run's signal, not of the cost
    # or DD-bar variation, so they are not re-judged per variation.
    base_pass = _metrics_for(base_result)["book_passes"]
    out: dict = {}

    def _verdict_flipped(res_metrics: dict) -> bool:
        return res_metrics["book_passes"] != base_pass

    # V1 — cost stress: QV 0.30% round-trip (fee 15bps/fill), vol +$30/spread.
    cfg = BookConfig(capital=base.capital, allocations=dict(base.allocations),
                     legs=base.legs, start=base.start, end=base.end,
                     k1_dd_pct=base.k1_dd_pct, k4_trail_pp=base.k4_trail_pp,
                     k4_window_months=base.k4_window_months,
                     vol_cost_per_spread=30.0,
                     fill_model=FillModel(fee_bps=15.0),
                     release_rule=base.release_rule,
                     k4_release_months=base.k4_release_months,
                     k3_release_months=base.k3_release_months,
                     benchmark_monthly=base.benchmark_monthly)
    r1 = BookDriver(cfg, hist, qv).run()
    m1 = _metrics_for(r1)
    out["V1_cost_stress"] = {"flips_verdict": _verdict_flipped(m1),
                             "book_return_pct": m1["book_return_pct"]}
    # V2 — half costs.
    cfg = BookConfig(capital=base.capital, allocations=dict(base.allocations),
                     legs=base.legs, start=base.start, end=base.end,
                     k1_dd_pct=base.k1_dd_pct, k4_trail_pp=base.k4_trail_pp,
                     k4_window_months=base.k4_window_months,
                     vol_cost_per_spread=base.vol_cost_per_spread / 2.0,
                     fill_model=FillModel(fee_bps=2.5),
                     release_rule=base.release_rule,
                     k4_release_months=base.k4_release_months,
                     k3_release_months=base.k3_release_months,
                     benchmark_monthly=base.benchmark_monthly)
    r2 = BookDriver(cfg, hist, qv).run()
    m2 = _metrics_for(r2)
    out["V2_half_costs"] = {"flips_verdict": _verdict_flipped(m2),
                            "book_return_pct": m2["book_return_pct"]}
    # V3 — DD bar 25% (tighter, not looser).
    cfg = BookConfig(capital=base.capital, allocations=dict(base.allocations),
                     legs=base.legs, start=base.start, end=base.end,
                     k1_dd_pct=25.0, k4_trail_pp=base.k4_trail_pp,
                     k4_window_months=base.k4_window_months,
                     vol_cost_per_spread=base.vol_cost_per_spread,
                     fill_model=base.fill_model,
                     release_rule=base.release_rule,
                     k4_release_months=base.k4_release_months,
                     k3_release_months=base.k3_release_months,
                     benchmark_monthly=base.benchmark_monthly)
    r3 = BookDriver(cfg, hist, qv).run()
    m3 = _metrics_for(r3)
    out["V3_dd_bar_25"] = {"flips_verdict": _verdict_flipped(m3),
                           "book_return_pct": m3["book_return_pct"],
                           "k1_latched": r3.k1_latched}
    # V4 — tighter concentration (C10 month/quarter <= 20%/32%).
    pnl = [base_result.book_equities[i] - base_result.book_equities[i - 1]
           for i in range(1, len(base_result.book_equities))]
    conc = concentration_shares(pnl)
    v4_pass = ((conc["month_share_pct"] or 0) <= 20.0
               and (conc["quarter_share_pct"] or 0) <= 32.0)
    out["V4_tight_concentration"] = {"flips_verdict": not v4_pass,
                                     "concentration": conc}
    # V5 — 6 blocks, >= 4/6 positive.
    from book_metrics import monthly_returns
    blocks = blocks_positive(monthly_returns(base_result.book_equities))
    out["V5_blocks_6"] = {"flips_verdict": blocks["n_positive"] < 4,
                          "n_positive": blocks["n_positive"],
                          "block_returns": blocks["block_returns"]}
    # V6 — random median of seeds {42, 7, 123} instead of seed 42.
    rand_rets = []
    for seed in (42, 7, 123):
        rr = random_book(hist, qv, base, seed)
        rand_rets.append(total_return(rr.book_equities))
    rand_rets.sort()
    median_rand = rand_rets[1]
    base_ret = total_return(base_result.book_equities)
    p4_base = base_metrics["verdicts"]["P4_beats_random"]
    p4_v6 = base_ret > median_rand
    out["V6_random_median_42_7_123"] = {
        "flips_verdict": (p4_v6 != p4_base) if p4_base is not None else False,
        "median_random_return_pct": round(median_rand * 100, 2),
        "random_returns_pct": [round(r * 100, 2) for r in rand_rets]}
    return out


def _metrics_for(result: ReplayResult) -> dict:
    """§9 metrics for a variation run (P4/P5/P6/P7 inputs not recomputed
    inside a variation — the variation's verdict is its own P1/P2/P3,
    which is what 'flips the verdict' means for V1-V3)."""
    from book_metrics import (max_drawdown, monthly_returns, t_stat,
                              total_return)
    book_m = monthly_returns(result.book_equities)
    bench_ret = 0.0
    if result.benchmark_monthly:
        bench_ret = math.prod(1.0 + r for r in result.benchmark_monthly) - 1.0
    book_ret = total_return(result.book_equities)
    dd = max_drawdown(result.book_equities)
    verdicts = {"P1_beats_benchmark": book_ret > bench_ret,
                "P2_monthly_t": t_stat(book_m) >= 2.0,
                "P3_drawdown": dd["pct"] <= 30.0}
    return {"book_return_pct": round(book_ret * 100, 2),
            "monthly_t": round(t_stat(book_m), 4),
            "max_drawdown_pct": round(dd["pct"], 2),
            "verdicts": verdicts,
            "book_passes": all(verdicts.values())}
