# Options Sleeve — vol leg (Phase 2A replay)

Module: `options_sleeve.py`. Harness: `test_options_sleeve.py` (82 checks,
fixture-based, no network). Demo: `demo_options_sleeve.py` (one spread,
entry to expiry, on the fixture). Fixture:
`data/options_fixtures/spy_2026-12-18.json` (a real SPY chain fetched
live 2026-12-03).

**Paper only. No live money. This module holds positions and settles
them; it never places an order.** Chain data comes from
`options_data.py` (`select_put_spread`); this module consumes the
selection, it does not fetch chains.

## What it does

- **Option positions with expiry.** Long/short puts and calls, held in
  `OptionPosition` legs. Intrinsic value at any underlying price: put
  max(K − S, 0), call max(S − K, 0). Settlement is against the
  underlying close at expiry.
- **Defined-risk 30/10-delta put spreads** (#84's construction, design
  §2 leg 3): sell the short put at its bid, buy the long put at its
  ask. Credit = short bid − long ask; max loss = width × 100 − credit.
  One spread per $10,000 of sleeve capital per underlying; $2.60/spread
  cost (as tested in #84).
- **Cash/margin.** Entry: credit in, cost out, max loss reserved as
  margin. The credit is already in cash, so the margin reserved is the
  max loss, not the width — the standard defined-risk margin. An entry
  that cannot reserve its max loss is skipped, not half-opened.
- **No naked exposure.** A spread's max loss is bounded by its width
  by construction (long strike strictly below short strike, enforced
  here as well as in `options_data`). Single-leg SHORT options are
  rejected outright. Single LONG options are allowed (max loss =
  premium paid).
- **Kill-switch hooks (design §5).** `drawdown_pct()` exposes the
  sleeve drawdown from peak equity, so K2 (≥ 40%) and K3 (≥ 25%) can
  trip. Both latch — no auto-resume: K2 releases only with a written
  reason; K3 releases only when drawdown < 15% AND the conductor
  calls `release_governor()`. Open spreads are HELD to expiry under
  K2 (defined risk — there is nothing to flatten). The R1 re-entry
  ban lives in the sleeve's own trade log: a max-loss settlement bans
  that underlying's next monthly entry (`can_enter()` reports it,
  `note_r1_skip()` consumes it after one skipped entry). A chain whose
  status is not `"fresh"` is refused at entry (K6).
- **Broker bridge.** `attach(broker, algo_name)` registers the sleeve
  as an algo in a `PaperBroker` with allocation equal to sleeve
  capital; `book_equity(marks)` returns broker equity − allocation +
  sleeve equity, so the book counts the sleeve once. The sleeve keeps
  its own cash ledger; make no equity orders for the VOL algo.

## What it does not do

- **No conductor wiring.** Nothing calls this sleeve on a schedule;
  the Phase 2A replay driver (or the conductor in 2B) must call
  `open_spread_from_selection()`, `mark()`, and `settle()` / `settle_due()`.
- **No equities live feed.** Settlement needs the underlying close at
  expiry; the engine's only live feed is Binance klines. Yahoo polling
  or a broker feed is Phase 2B work.
- **No early exercise / assignment / pin risk.** Spreads are held to
  expiry and settled on intrinsic value only. Early assignment is
  unmodelled (design §1.2.6 caveat, carried not fixed).
- **No true mark-to-market.** Positions are marked on intrinsic value
  only — a LOWER BOUND on true drawdown (design §1.2.6). The reported
  drawdown understates the real one; margin pressure on the short legs
  is unmodelled.
- **No multi-leg orders beyond the spread.** The sleeve models one
  spread (or one long single) at a time; the monthly three-underlying
  entry loop is the replay driver's job.

## How to use it (Phase 2A replay shape)

```python
import options_data as od
from options_sleeve import OptionsSleeve

snap, status = od.get_chain("SPY", "2026-12-18")   # must be "fresh" (K6)
sleeve = OptionsSleeve(capital=30_000.0)            # 30% of the $100k book
sel = od.select_put_spread(snap)                    # None = skip the month
sleeve.open_spread_from_selection(sel, "2026-12-03", chain_status=status)
sleeve.mark({"SPY": 720.0})                         # intrinsic mark
sleeve.settle("2026-12-18", {"SPY": 739.18})        # expiry settlement
sleeve.summary()                                    # cash / equity / DD / latches
```

Demo (no network): `.venv/bin/python demo_options_sleeve.py` — one
spread, entry to expiry: full credit +$365.40 at a $739.18 close, and a
max-loss −$2,334.60 at a $690 close with the R1 ban set and consumed.

## What Phase 2A still needs from the engine

- **Replay driver for the vol leg.** A runner that walks the 2015–2024
  monthly calendar: picks the expiry (nearest monthly third-Friday ≤ 45
  DTE — the expiry-selection helper is still unbuilt), fetches the
  chain per month from the historical dataset (not Yahoo — Yahoo has no
  history), opens 1 spread per underlying, marks monthly, settles at
  expiry, and records the sleeve equity curve for `reconcile()`.
  The historical options dataset ends 2024; the replay needs its bars
  wired the way `replay.py` wires equity bars.
- **QV legs in the engine.** The EY/ROE long legs need their monthly
  panels rebuilt with the fixed extractor (F-39) before any book
  replay can run — the sleeve alone is one leg of three.
- **Book-level kill switches.** K1 (book DD ≥ 30%) needs the combined
  equity curve (broker + sleeve via `book_equity()`); the engine's
  `check_risk()` defaults (10%/15%) are too tight for this book and
  must be overridden to K1–K4 at the replay-driver level.
- **$100k capital.** The engine defaults to $10,000; the replay must
  construct `PaperBroker(capital=100_000)` and register the three legs
  at $35k/$35k/$30k.
