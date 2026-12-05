"""Options sleeve for the simulated paper engine — premium-harvesting
portfolio, vol leg (Phase 2A replay).

Implements the #84 construction (design §2 leg 3, frozen): defined-risk
30/10-delta put spreads on SPY/QQQ/IWM, 1 spread per $10,000 of sleeve
capital per underlying, $2.60/spread cost, held to expiry, settled on
intrinsic value against the underlying close.

Paper only. No live money. This module holds positions and settles them;
it never places an order. Chain data comes from options_data.py
(select_put_spread); this module consumes the selection, it does not
fetch chains.

Accounting (per spread, qty spreads):
  * Entry:  cash += credit * 100 * qty - cost * qty
            reserved margin += max_loss * qty
            where credit = short bid - long ask (per share),
            max_loss = width * 100 - credit * 100  (before commissions).
            The credit is already in cash, so the margin reserved is the
            max loss, not the width — the standard defined-risk margin.
  * Mark:   sleeve equity = cash + open intrinsic value, where a spread's
            intrinsic value = (intrinsic(long) - intrinsic(short)) * 100
            * qty. Intrinsic marking is a LOWER BOUND on true
            mark-to-market drawdown (design §1.2.6) — the reported
            drawdown understates the real one; that caveat is carried,
            not fixed, here.
  * Expiry: cash += (intrinsic(long) - intrinsic(short)) * 100 * qty;
            reserved margin is released; realised P&L =
            credit * 100 * qty - cost * qty
            + (intrinsic(long) - intrinsic(short)) * 100 * qty.
            At max loss that is -max_loss * qty - cost * qty.

No naked exposure, ever: a spread's max loss is bounded by its width
by construction (long strike strictly below short strike, enforced
here as well as in options_data.select_put_spread). Single-leg SHORT
options are rejected outright — a lone short put/call is naked and has
no place in this sleeve. Single LONG options are allowed (max loss =
premium paid).

Kill switches (design §5) — the sleeve exposes them, the conductor
enforces them; nothing here auto-resumes:
  * K2: sleeve drawdown >= 40% from peak -> kill latched; no new
    entries; open spreads are HELD to expiry (defined risk — there is
    nothing to flatten). Release is explicit only, with a reason.
  * K3: sleeve drawdown >= 25% -> governor latched; no new entries
    until drawdown < 15% AND the conductor explicitly releases it.
    Under release_rule="time" (Phase 2A re-run rule, design
    governor_reentry_design.md §3B) the governor also releases
    automatically once 3 months have passed since the pause — see
    maybe_release_governor(). Under the default "permanent" rule
    there is no automatic release.
  * R1 (design §2, new rule, frozen here): after any spread hits max
    loss at expiry for an underlying, that underlying's next monthly
    entry is banned. The ban lives in the sleeve's own trade log:
    can_enter() reports it, note_r1_skip() consumes it after one
    skipped entry.
  * K6: a chain whose status is not "fresh" is refused at entry
    (recorded as a skip, not an error).

Book accounting: the sleeve keeps its OWN cash ledger, seeded with its
allocation (default $30,000 = 30% of the $100k book). If it is attached
to a PaperBroker (attach()), register the VOL algo with the same
allocation and make no equity orders for it; book equity is then
broker.equity(marks) - allocation + sleeve.equity(). The subtraction
removes the double-count of the idle allocation sitting in broker cash.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional

CONTRACT_MULTIPLIER = 100

# #84's frozen economics (design §2 leg 3 / §3).
COST_PER_SPREAD = 2.60        # dollars per spread, as tested in #84
COST_PER_CONTRACT = 2.60      # dollars per single-leg contract (paper-sim assumption)
CAPITAL_PER_SPREAD = 10_000.0  # 1 spread per $10k per underlying

# Kill switches (design §5).
K2_DRAWDOWN_PCT = 40.0        # vol sleeve drawdown kill
K3_PAUSE_PCT = 25.0           # vol governor: pause new entries
K3_RESUME_PCT = 15.0          # governor releases only below this drawdown


def months_between(d1: str, d2: str) -> int:
    """Calendar months from date d1 to date d2 (YYYY-MM-DD). Used by
    the time-based governor release: a pause starting 2017-01-31 has
    run 12 months by 2018-01-31. Day-of-month is ignored — the
    governors are checked at month-ends / monthly entries only."""
    y1, m1, _ = (int(p) for p in d1.split("-"))
    y2, m2, _ = (int(p) for p in d2.split("-"))
    return (y2 - y1) * 12 + (m2 - m1)


def intrinsic_value(option_type: str, strike: float, underlying: float) -> float:
    """Intrinsic value per share at expiry (or at any underlying price).

    Put:  max(K - S, 0).  Call: max(S - K, 0).  At-the-money is 0 either way.
    """
    if option_type == "put":
        return max(strike - underlying, 0.0)
    if option_type == "call":
        return max(underlying - strike, 0.0)
    raise ValueError(f"unknown option_type {option_type!r}")


@dataclass
class OptionPosition:
    """One option leg. side: +1 long, -1 short. qty: contracts."""
    ticker: str
    expiry: str               # YYYY-MM-DD
    option_type: str          # "put" or "call"
    strike: float
    side: int
    qty: int
    entry_price: float        # per share: ask if long (bought), bid if short (sold)
    entry_date: str = ""
    cost: float = 0.0         # dollars charged at entry (all contracts)
    entry_underlying: float = 0.0  # underlying price at entry (mark fallback)

    def intrinsic(self, underlying: float) -> float:
        """Signed intrinsic value of the whole leg, dollars."""
        return (self.side * self.qty * CONTRACT_MULTIPLIER
                * intrinsic_value(self.option_type, self.strike, underlying))


@dataclass
class SpreadPosition:
    """A defined-risk put spread: short a higher-strike put, long a
    lower-strike put, same ticker and expiry. qty: number of spreads."""
    ticker: str
    expiry: str
    short: OptionPosition    # side -1
    long: OptionPosition     # side +1
    credit_per_spread: float  # dollars per spread (short bid - long ask) * 100
    max_loss_per_spread: float  # dollars per spread, before commissions
    cost: float               # dollars charged at entry (all spreads)
    entry_date: str = ""
    qty: int = 1
    entry_underlying: float = 0.0

    def intrinsic(self, underlying: float) -> float:
        """Signed intrinsic value of the whole spread, dollars."""
        return self.long.intrinsic(underlying) + self.short.intrinsic(underlying)

    def max_loss_total(self) -> float:
        return self.max_loss_per_spread * self.qty


class OptionsSleeve:
    """The vol leg's book: cash ledger, open spreads, kill-switch state,
    and the trade log. One instance = one sleeve (default $30,000)."""

    def __init__(self, capital: float = 30_000.0,
                 cost_per_spread: float = COST_PER_SPREAD,
                 capital_per_spread: float = CAPITAL_PER_SPREAD,
                 r1_enabled: bool = True,
                 release_rule: str = "permanent",
                 release_months: int = 3):
        self.initial_capital = capital
        self.cash = capital
        self.reserved_margin = 0.0
        self.cost_per_spread = cost_per_spread
        self.capital_per_spread = capital_per_spread
        self.r1_enabled = r1_enabled
        # Governor release rule (Phase 2A re-run): "permanent" (default
        # — the frozen 2A behavior: no automatic release, explicit
        # release_governor() only) or "time" (automatic release once
        # release_months calendar months have passed since the pause).
        # K2 is unaffected by this switch: the kill stays latched until
        # an explicit release_kill(reason).
        self.release_rule = release_rule
        self.release_months = release_months
        self._governor_pause_date: str | None = None  # K3 latch date
        self._as_of: str | None = None  # current date, set by mark/settle/open
        # R1 ablation switch (Phase 2A diagnostics): False disables the
        # re-entry ban after a max-loss month. Default True = frozen rule.
        self.spreads: List[SpreadPosition] = []
        self.singles: List[OptionPosition] = []
        self.trade_log: List[dict] = []
        self.peak_equity = capital
        self._marks: Dict[str, float] = {}
        self.governor_latched = False   # K3
        self.kill_latched = False       # K2
        self._r1_ban: Dict[str, bool] = {}
        self._broker = None
        self._broker_algo: Optional[str] = None
        self._broker_allocation = 0.0

    # -- accounting ----------------------------------------------------
    @property
    def available_cash(self) -> float:
        """Cash not reserved as spread margin."""
        return self.cash - self.reserved_margin

    def _open_value(self) -> float:
        total = 0.0
        for sp in self.spreads:
            total += sp.intrinsic(self._marks.get(sp.ticker, sp.entry_underlying))
        for leg in self.singles:
            total += leg.intrinsic(self._marks.get(leg.ticker, leg.entry_underlying))
        return total

    def equity(self) -> float:
        """Sleeve equity = cash + open intrinsic value."""
        return self.cash + self._open_value()

    def drawdown_pct(self) -> float:
        """Drawdown from peak equity, percent (0 when at peak)."""
        if self.peak_equity <= 0:
            return 0.0
        return max((self.peak_equity - self.equity()) / self.peak_equity * 100.0, 0.0)

    def _update_peak_and_latches(self) -> None:
        eq = self.equity()
        self.peak_equity = max(self.peak_equity, eq)
        dd = self.drawdown_pct()
        if dd >= K2_DRAWDOWN_PCT and not self.kill_latched:
            self.kill_latched = True
            self.trade_log.append({"kind": "event", "event": "K2 kill",
                                   "drawdown_pct": round(dd, 2),
                                   "equity": round(eq, 2),
                                   "detail": "vol sleeve drawdown >= 40%; "
                                             "entries stopped, open spreads "
                                             "held to expiry"})
        if dd >= K3_PAUSE_PCT and not self.governor_latched:
            self.governor_latched = True
            self._governor_pause_date = self._as_of
            self.trade_log.append({"kind": "event", "event": "K3 governor",
                                   "drawdown_pct": round(dd, 2),
                                   "equity": round(eq, 2),
                                   "pause_date": self._governor_pause_date,
                                   "detail": "vol sleeve drawdown >= 25%; "
                                             "entries paused until DD < 15% "
                                             "and conductor re-enables"})

    # -- entry gates ----------------------------------------------------
    def can_enter(self, ticker: str) -> tuple:
        """(allowed, reason). False while K2/K3 latched or R1 bans the ticker."""
        if self.kill_latched:
            return False, "K2 kill latched"
        if self.governor_latched:
            return False, "K3 governor latched"
        if self.r1_enabled and self._r1_ban.get(ticker):
            return False, f"R1 ban: {ticker} hit max loss last expiry"
        return True, ""

    def r1_banned(self, ticker: str) -> bool:
        return bool(self.r1_enabled and self._r1_ban.get(ticker))

    def note_r1_skip(self, ticker: str) -> bool:
        """Consume an R1 ban after one skipped monthly entry. Returns True
        when a ban was consumed (the next entry may proceed)."""
        if not self._r1_ban.get(ticker):
            return False
        self._r1_ban[ticker] = False
        self.trade_log.append({"kind": "skip", "ticker": ticker,
                               "reason": "R1 ban consumed: one monthly "
                                         "entry skipped after max loss"})
        return True

    def release_governor(self) -> bool:
        """Explicit conductor release of the K3 governor. Only works when
        the sleeve drawdown is below 15% — otherwise it stays latched.
        No auto-resume, ever."""
        if not self.governor_latched:
            return True
        if self.drawdown_pct() >= K3_RESUME_PCT:
            return False
        self.governor_latched = False
        self.trade_log.append({"kind": "event", "event": "K3 governor released",
                               "drawdown_pct": round(self.drawdown_pct(), 2)})
        return True

    def maybe_release_governor(self, as_of: str) -> bool:
        """Time-based K3 release (Phase 2A re-run rule, design
        governor_reentry_design.md §3B): if the governor is latched
        under release_rule="time" and at least release_months calendar
        months have passed since the pause date, release it and return
        True. Under the default "permanent" rule this is a no-op
        (returns False) — the frozen 2A behavior. The explicit
        release_governor() path above is unchanged.
        Known property of the rule as chosen: after a time-based
        release the governor may re-latch at the next mark if sleeve
        DD is still >= 25% — the pause clock then restarts from the
        new latch date, so while DD stays high the sleeve trades
        roughly one month in every (release_months + 1)."""
        if not self.governor_latched or self.release_rule != "time":
            return False
        if self._governor_pause_date is None:
            return False
        months = months_between(self._governor_pause_date, as_of)
        if months < self.release_months:
            return False
        self.governor_latched = False
        self.trade_log.append({
            "kind": "event", "event": "K3 governor released (time-based)",
            "pause_date": self._governor_pause_date,
            "release_date": as_of, "months_paused": months,
            "drawdown_pct": round(self.drawdown_pct(), 2)})
        return True

    def release_kill(self, reason: str) -> bool:
        """Explicit conductor release of the K2 kill. A written reason is
        required (design §5: re-enabling after a kill needs a note, not a
        button press). Open spreads are unaffected — they were held."""
        if not reason:
            raise ValueError("release_kill requires a written reason")
        if not self.kill_latched:
            return True
        self.kill_latched = False
        self.trade_log.append({"kind": "event", "event": "K2 kill released",
                               "reason": reason})
        return True

    # -- entries ---------------------------------------------------------
    @staticmethod
    def spreads_for_allocation(allocation: float,
                               capital_per_spread: float = CAPITAL_PER_SPREAD) -> int:
        """#84's unit: 1 spread per $10,000 of capital per underlying."""
        return int(allocation // capital_per_spread)

    def _skip(self, ticker: str, reason: str, **extra) -> None:
        entry = {"kind": "skip", "ticker": ticker, "reason": reason}
        entry.update(extra)
        self.trade_log.append(entry)

    def open_spread(self, ticker: str, expiry: str, short_strike: float,
                    long_strike: float, short_bid: float, long_ask: float,
                    entry_date: str = "", chain_status: str = "fresh",
                    qty: int = 1, underlying_price: Optional[float] = None) -> Optional[SpreadPosition]:
        """Open a defined-risk put spread: sell the short put at its bid,
        buy the long put at its ask. Returns the position, or None when
        the entry is skipped (logged in the trade log).

        chain_status must be "fresh" (kill switch K6 — never trade on
        stale data). qty is the number of spreads.
        """
        if chain_status != "fresh":
            self._skip(ticker, f"K6: chain status {chain_status!r}, not fresh",
                       expiry=expiry)
            return None
        allowed, reason = self.can_enter(ticker)
        if not allowed:
            self._skip(ticker, reason, expiry=expiry)
            return None
        if not long_strike < short_strike:
            raise ValueError("spread requires long strike strictly below "
                             f"short strike (got long {long_strike}, short {short_strike})")
        if qty < 1:
            raise ValueError("qty must be >= 1 spread")
        if entry_date:
            self._as_of = entry_date
        credit_per_share = short_bid - long_ask
        credit = credit_per_share * CONTRACT_MULTIPLIER
        width = short_strike - long_strike
        max_loss = width * CONTRACT_MULTIPLIER - credit
        if max_loss <= 0:
            self._skip(ticker, "no max loss: credit >= width (not a credit spread)",
                       expiry=expiry)
            return None
        if self.available_cash + 1e-9 < max_loss * qty:
            self._skip(ticker, "insufficient available cash for margin",
                       expiry=expiry, max_loss=max_loss * qty,
                       available_cash=round(self.available_cash, 2))
            return None

        cost = self.cost_per_spread * qty
        self.cash += credit * qty - cost
        self.reserved_margin += max_loss * qty
        mark = underlying_price if underlying_price is not None else short_strike
        self._marks[ticker] = mark
        pos = SpreadPosition(
            ticker=ticker, expiry=expiry,
            short=OptionPosition(ticker, expiry, "put", short_strike, -1, qty,
                                 short_bid, entry_date,
                                 entry_underlying=mark),
            long=OptionPosition(ticker, expiry, "put", long_strike, +1, qty,
                                long_ask, entry_date,
                                entry_underlying=mark),
            credit_per_spread=credit, max_loss_per_spread=max_loss,
            cost=cost, entry_date=entry_date, qty=qty,
            entry_underlying=mark)
        self.spreads.append(pos)
        self.trade_log.append({"kind": "entry", "ticker": ticker, "expiry": expiry,
                               "short_strike": short_strike, "long_strike": long_strike,
                               "credit_per_spread": round(credit, 2),
                               "max_loss_per_spread": round(max_loss, 2),
                               "qty": qty, "cost": round(cost, 2)})
        self._update_peak_and_latches()
        return pos

    def open_spread_from_selection(self, selection: dict, entry_date: str = "",
                                   chain_status: str = "fresh",
                                   qty: int = 1) -> Optional[SpreadPosition]:
        """Open from an options_data.select_put_spread() dict (or None —
        a None selection is a skip, not an error, per #84's rule)."""
        if selection is None:
            return None
        short = selection["short"]
        long = selection["long"]
        return self.open_spread(
            ticker=selection["ticker"], expiry=selection["expiry"],
            short_strike=short.strike, long_strike=long.strike,
            short_bid=short.bid, long_ask=long.ask,
            entry_date=entry_date, chain_status=chain_status, qty=qty,
            underlying_price=selection.get("underlying_price"))

    def open_option(self, ticker: str, expiry: str, option_type: str,
                    strike: float, side: int, price: float, qty: int = 1,
                    entry_date: str = "",
                    underlying_price: Optional[float] = None) -> Optional[OptionPosition]:
        """Open a single-leg LONG option (buy at the given price per share).
        Short single legs are rejected outright: a lone short option is
        naked, and this sleeve carries no naked exposure. Max loss on a
        long leg is the premium paid."""
        if side != +1:
            raise ValueError("naked short single options are not allowed in "
                             "this sleeve — use a defined-risk spread")
        if qty < 1:
            raise ValueError("qty must be >= 1 contract")
        premium = price * CONTRACT_MULTIPLIER * qty
        cost = COST_PER_CONTRACT * qty
        if self.cash + 1e-9 < premium + cost:
            self._skip(ticker, "insufficient cash for long option premium",
                       expiry=expiry, premium=round(premium + cost, 2))
            return None
        allowed, reason = self.can_enter(ticker)
        if not allowed:
            self._skip(ticker, reason, expiry=expiry)
            return None
        self.cash -= premium + cost
        mark = underlying_price if underlying_price is not None else strike
        self._marks[ticker] = mark
        leg = OptionPosition(ticker, expiry, option_type, strike, +1, qty,
                             price, entry_date, cost=cost,
                             entry_underlying=mark)
        self.singles.append(leg)
        self.trade_log.append({"kind": "entry", "ticker": ticker, "expiry": expiry,
                               "option_type": option_type, "strike": strike,
                               "side": "long", "qty": qty,
                               "premium": round(premium, 2), "cost": round(cost, 2)})
        self._update_peak_and_latches()
        return leg

    # -- marking and settlement -----------------------------------------
    def mark(self, prices: Dict[str, float], as_of: str = "") -> tuple:
        """Mark open positions to intrinsic value at the given underlying
        prices. Returns (equity, drawdown_pct). Updates the peak and
        latches K2/K3 when their drawdowns are reached. as_of (YYYY-MM-DD)
        dates the mark, so a K3 latch records its pause date for the
        time-based release rule."""
        if as_of:
            self._as_of = as_of
        self._marks.update(prices)
        self._update_peak_and_latches()
        return self.equity(), self.drawdown_pct()

    def settle(self, expiry: str, closes: Dict[str, float]) -> List[dict]:
        """Settle everything expiring on `expiry` against the underlying
        closes. Spreads hitting max loss set the R1 ban for that ticker.
        Returns the settlement records."""
        out: List[dict] = []
        self._as_of = expiry
        for sp in list(self.spreads):
            if sp.expiry != expiry:
                continue
            S = closes[sp.ticker]
            payoff = sp.intrinsic(S)  # (long - short) intrinsic, dollars
            realised = (sp.credit_per_spread * sp.qty - sp.cost + payoff)
            self.cash += payoff
            self.reserved_margin -= sp.max_loss_total()
            self.spreads.remove(sp)
            max_loss_hit = S <= sp.long.strike + 1e-9
            if max_loss_hit:
                self._r1_ban[sp.ticker] = True
            rec = {"kind": "settlement", "ticker": sp.ticker, "expiry": expiry,
                   "short_strike": sp.short.strike, "long_strike": sp.long.strike,
                   "underlying_close": S, "qty": sp.qty,
                   "realised_pnl": round(realised, 2),
                   "max_loss_hit": max_loss_hit}
            self.trade_log.append(rec)
            out.append(rec)
        for leg in list(self.singles):
            if leg.expiry != expiry:
                continue
            S = closes[leg.ticker]
            payoff = leg.intrinsic(S)
            premium = leg.entry_price * CONTRACT_MULTIPLIER * leg.qty
            realised = payoff - premium - leg.cost
            self.cash += payoff
            self.singles.remove(leg)
            rec = {"kind": "settlement", "ticker": leg.ticker, "expiry": expiry,
                   "option_type": leg.option_type, "strike": leg.strike,
                   "underlying_close": S, "qty": leg.qty,
                   "realised_pnl": round(realised, 2),
                   "max_loss_hit": False}
            self.trade_log.append(rec)
            out.append(rec)
        self._update_peak_and_latches()
        return out

    def settle_due(self, as_of: str, closes: Dict[str, float]) -> List[dict]:
        """Settle every open position whose expiry is on or before `as_of`
        (YYYY-MM-DD strings compare lexicographically)."""
        out: List[dict] = []
        for expiry in sorted({sp.expiry for sp in self.spreads} |
                             {leg.expiry for leg in self.singles}):
            if expiry <= as_of:
                out.extend(self.settle(expiry, closes))
        return out

    # -- broker bridge (Phase 2A book accounting) -----------------------
    def attach(self, broker, algo_name: str) -> None:
        """Register the sleeve as an algo in a PaperBroker with allocation
        equal to the sleeve capital. Make NO equity orders for that algo:
        the sleeve keeps its own cash ledger. Book equity is then
        broker.equity(marks) - allocation + sleeve.equity() (see
        book_equity) — the subtraction removes the double-count of the
        idle allocation sitting in broker cash."""
        broker.register_algo(algo_name, self.initial_capital)
        self._broker = broker
        self._broker_algo = algo_name
        self._broker_allocation = self.initial_capital

    def book_equity(self, marks: Dict[str, float]) -> float:
        """Book equity with this sleeve attached: broker equity, minus the
        sleeve allocation (idle in broker cash), plus sleeve equity."""
        if self._broker is None:
            raise ValueError("sleeve is not attached to a broker (call attach() first)")
        return self._broker.equity(marks) - self._broker_allocation + self.equity()

    # -- reporting --------------------------------------------------------
    def summary(self) -> dict:
        realised = sum(r["realised_pnl"] for r in self.trade_log
                       if r["kind"] == "settlement")
        return {
            "initial_capital": round(self.initial_capital, 2),
            "cash": round(self.cash, 2),
            "reserved_margin": round(self.reserved_margin, 2),
            "available_cash": round(self.available_cash, 2),
            "equity": round(self.equity(), 2),
            "peak_equity": round(self.peak_equity, 2),
            "drawdown_pct": round(self.drawdown_pct(), 2),
            "open_spreads": len(self.spreads),
            "open_singles": len(self.singles),
            "realised_pnl": round(realised, 2),
            "kill_latched_K2": self.kill_latched,
            "governor_latched_K3": self.governor_latched,
            "governor_pause_date": self._governor_pause_date,
            "release_rule": self.release_rule,
            "release_months": self.release_months,
            "r1_banned": sorted(t for t, b in self._r1_ban.items() if b),
            "trade_log_entries": len(self.trade_log),
        }
