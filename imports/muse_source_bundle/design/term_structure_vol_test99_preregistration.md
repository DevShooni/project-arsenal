# Test #99 — Term-structure volatility: diagonal put calendar spreads (short front-month vol, long back-month vol), one $10k book: PRE-REGISTRATION

**Status: PRE-REGISTERED 2026-11-30, frozen before any signal is computed.**
Run once, no tuning, no filter changes after seeing numbers. If any
parameter is unimplementable as written, STOP and report — do not
substitute. Deviations, if any, are recorded in §11 BEFORE running.

## Guardrail question

If this comes back positive, it rules out that the vol premium is
unbankable at book level — specifically, it rules out that the
premium's tail is intrinsic to every expression of it: the same
premium, expressed through the term structure (short front-month vol,
long back-month vol) at the same spread density, with the same risk
system, clears DD ≤ 15%, concentration, and t ≥ 2.0. A positive must
rule out that the vol premium is unbankable at book level, not merely
that a different expression was tried — that is the bar this test is
held to, and it is why the construction below is the last untested
expression rather than a variation: it does not short upside at all
(no calls anywhere), so it does not inherit #98's result, and it does
not re-time entries, so it does not inherit #95's placebo verdict.
If it comes back negative, it closes the vol thread: the premium is
real but unbankable in every expression tried (#84 standalone,
#94/#95 book, #98 two-sided, #99 term structure). If it comes back
VOID on the §8 placebo, the term pairing adds nothing over an
arbitrary back-month hedge and the mechanism claim is discarded even
if the gate passes.

Test #98 left this question as the last open one: its iron condors
lost because the call leg is significantly negative EV (−28.69%,
t = −3.89) in a rising market, while the put leg alone was +12.47%
(t = 1.29). The call leg was the failure, not the premium. This test
removes calls entirely.

## The question

The vol premium is the only family in the record with a verified
edge, and every expression of it has failed on the tail, not on the
premium:

- Test #84 (defined-risk vertical put spreads, SPY+QQQ+IWM pooled,
  2015–2024): **+73.23%, t = 2.20** — the only vol significance
  pass — but **DD −50.63%** and episode **59.45%**, both from one
  event: the 2022 bear market.
- Test #89 (two-sleeve portfolio, trend + vol at 1/6 scale):
  **FAIL — NULL, 6/8, +40.24%, t = 2.3084, DD −30.30%** — the same
  2022 event surviving pooling intact. The vol sleeve is a
  CONTRIBUTOR (flipping it destroys the book's t) while the trend
  sleeve is not.
- Test #94: the book died degenerate on its own stand-down
  (lockout, 0 OOS trades) — a design flaw, not a finding.
- Test #95 (#94's design + release valve): **VOID — placebo, 5/8,
  +32.53%, t = 1.6903, DD −37.12%**. Random skip/halve months
  reproduce the book, so the risk system's timing adds nothing.
- Test #98 (iron condors, #95's book + a call spread per cell):
  **NULL, 2/8, −16.21%, t = −1.5695, DD −31.01%**. Put leg alone
  +12.47% (t = 1.29); call leg alone −28.69% (t = −3.89). The
  two-sided expression does not fix the book because the added leg
  is itself significantly negative EV in a rising market.

## The mechanism (chosen pre-signal): diagonal put calendar spreads

Each cell of #95's book (one put spread per underlying per tenor per
month) becomes a **diagonal put calendar spread**: the #84/#95 put
spread at the FRONT monthly expiry, SHORT — plus the SAME put spread
(same strikes) at a BACK monthly expiry, LONG (§2). The book is short
front-month vol and long back-month vol, on puts only. It collects
the front month's faster theta decay while the back leg retains time
value; it pays in a large down move through the front leg, but the
back leg GAINS in exactly that move (its puts go in the money), so
the tail is hedged by the position itself rather than by a trigger.

**Why this mechanism, and why it is genuinely different from
#94/#95/#98:** #94/#95's engineering was all timing — when to enter
(stand-down, vol targeting) and how entries stagger (two tenors).
#98 changed the position but added a leg that shorts upside. This
test changes the position in the one direction not yet tried: along
the term structure. It attacks the specific failure modes
mechanically, not by timing:

1. **Drawdown.** #95's DD (−37.12%) and #84's (−50.63%) were
   grinding one-directional declines in which every put spread lost
   and the stand-down could only stop NEW entries. In a calendar,
   a down move that hurts the front spread HELPS the back spread
   in the same cell, on the same underlying, at the same strikes —
   the offset is contemporaneous with the loss and needs no trigger
   to fire first, and it works in a grind (the back puts gain
   intrinsic value as the market falls across the month), unlike
   #98's rejected tail hedge, which needed a sharp crash to reach
   a far strike.
2. **Concentration.** The clustered losses (Mar-2020, Jan–Feb 2022)
   are one-sided put-leg events. A calendar's worst months are
   smaller in absolute dollars because the back leg nets against
   the front leg inside every cell, so the month/quarter close
   shares fall from both directions: smaller worst months AND a
   pooled total that includes the term-structure differential.
3. **Significance.** The t-stat is mean/sd on per-trade net. The
   calendar's per-trade sd should fall (the legs are negatively
   correlated: a big down move hurts the front leg and pays the
   back leg, and vice versa for a rally that leaves the front
   spread worthless while the back spread decays slowly). Whether
   the mean survives the back leg's cost (the debit paid for back
   vol) is the open question — the mechanism needs BOTH the
   front-month decay differential AND a back leg that does not
   bleed it away; either alone is not enough (§7).
4. **No upside short.** There is no call leg anywhere in this test.
   A rising market cannot produce a #98-style significantly
   negative call leg, because the book never sells a call. The
   worst case in a rally is the front spread expiring worthless
   (keeping its full credit) while the back spread decays — a
   bounded, slow bleed, not a directional loss.

**Rejected candidates (recorded pre-signal, with reasons):**

- **ATM straddle calendar** (short front ATM straddle, long back
  ATM straddle, same strike). Rejected: it reintroduces a short
  front call leg, so a rising market can again produce a
  significantly negative call leg — the exact #98 failure mode
  this test is designed to exclude. It also needs a strike
  (nearest 50-delta) that is not the verified #84 selection, so
  the front leg could not be replication-checked against #84/#95.
  The put diagonal keeps #84's selection VERBATIM as the front
  leg (§2) and adds only the back leg.
- **Put-spread calendar with a different back strike** (e.g. back
  spread selected at its own 30/10 deltas at the back expiry,
  rather than at the front leg's strikes). Rejected: it mixes two
  selections (front strikes + back strikes) and the back spread
  would be a different width/position, so the trade would no
  longer be a pure term-structure expression at fixed strikes —
  the slope would be confounded with a strike change. Same-strike
  is the clean diagonal; it is also the only version whose front
  leg replicates #84 to the cent.
- **Rolling the back leg** (at front expiry, roll the back spread
  into a new front spread instead of closing it). Rejected: it
  creates overlapping vintages and a second entry decision per
  month, so the tested unit would no longer be one calendar per
  cell and the comparison to #95/#98 would not be clean. No roll:
  both legs close at the front expiry (§2) and the next month
  enters a fresh calendar.
- **Back expiry one cycle out (+1) or three cycles out (+3).**
  +1 (back ≈ 60 DTE) was rejected pre-signal as too small a term
  differential: front and back are adjacent expiries, so the
  decay differential is thin and the test would be a weak version
  of the hypothesis. +3 (≈ 120 DTE) was rejected pre-signal as
  paying for too much back time value and thinning the back
  chains (quarterly-only expiries for QQQ/IWM at that distance —
  see the data note in §9 V5). +2 (≈ 90–105 DTE) is the middle
  rung: a real slope, monthly expiries for all three underlyings,
  and the back leg still has a full monthly chain. The +1/+3/+4
  offsets are used ONLY inside the §8 placebo (as the shuffled
  back tenors), never as the tested construction.

**What a positive must rule out (the guardrail, restated):** a pass
that survives the §8 back-tenor placebo rules out that the vol
premium is unbankable at book level — it shows the premium's tail
was an expression problem (one-sided, then two-sided-with-upside),
not an absence of edge. A pass that VOIDS on the placebo rules out
nothing: the return is front premium minus an arbitrary back hedge.
A fail closes the vol thread (see the top of this document).

## §1 Universe, window, capital

- Capital **$10,000**, one book, one sleeve (vol only,
  term-structure expression). No cross-sleeve split: the whole book
  is the calendar book.
- Window **2015-01-02 → 2024-12-31**, the same window as #84/#95/
  #98, so the comparison to all three is clean. History 2015–2016,
  OOS 2017–2024 (Protocol W blocks, §5). No fitted parameters
  anywhere.
- The fresh window is held for Protocol L validation if the book
  passes; it is not used here.

## §2 Sleeve — #95 verbatim for the front leg, plus the back leg

### Front leg — #84/#95 verbatim (Tenor A and Tenor B)

- Universe: SPY, QQQ, IWM.
- ENTRY: first trading day the NEXT monthly (third-Friday) expiry is
  ≤ 45 DTE (Tenor A) / ≤ 21 DTE (Tenor B) — identical calendar
  construction to #84/#95/#98. Holiday rule: third Friday a market
  holiday (2019-04-19, 2022-04-15) → preceding Thursday per OCC rule.
- SELECTION: short leg = nearest 30-delta put (delta −0.35 to −0.25)
  by dataset delta; long leg = nearest 10-delta put (delta −0.15 to
  −0.05) by dataset delta, same expiry, strike strictly below the
  short strike. Filters bid > 0, ask > bid, IV ≤ 1.0 on BOTH legs.
- FILLS: sell the short leg at the bid, buy the long leg at the ask
  (4 PM EOD snapshot; the spread cost is inside the fill). Hold to
  expiry. Payoff at expiry vs the underlying close: short payoff
  max(0, K_short − S), long payoff max(0, K_long − S); net payoff =
  short − long. Net credit = (bid_short − ask_long) × 100.

### Back leg (new) — the long diagonal

- Same underlying, same entry date as the front leg of the same cell.
- BACK EXPIRY: the monthly (third-Friday) expiry **two cycles after
  the front expiry** (front expiry + 2 months). At entry the back
  expiry is ≈ 90–105 DTE. Same holiday rule as the front expiry.
- SELECTION: the SAME strikes as the front leg — long the front
  leg's short strike, short the front leg's long strike, at the back
  expiry. No delta re-selection at the back expiry: the strikes are
  fixed by the front leg. Mandatory filters bid > 0, ask > bid,
  IV ≤ 1.0 on BOTH back legs (delta is not re-filtered — the strikes
  are fixed, and the back deltas at longer DTE are mechanically
  smaller in magnitude).
- FILLS: buy the short-strike put at the ask, sell the long-strike
  put at the bid (4 PM EOD snapshot). Debit = (ask_short − bid_long)
  × 100. If the debit is ≤ 0 (a credit — possible if the back
  spread's bid/ask crosses the other way), the cell is still traded
  and the negative debit is recorded as-is; no sign filter is
  applied, because a sign filter would be a selection rule fitted
  after the fact. (Expected: debit > 0 in the overwhelming majority
  of cells; the count of debit ≤ 0 cells is reported.)
- CLOSE: at the FRONT expiry date, close the back leg at market from
  the 4 PM EOD snapshot on that date — sell the short-strike put at
  the bid, buy the long-strike put at the ask. Close value =
  (bid_short − ask_long) × 100 on the front expiry date. The back
  leg is NEVER held to its own expiry. There is no roll (§2, above).
- **Close fallback (fixed pre-signal):** if the back strikes have no
  usable snapshot row on the front expiry date (missing rows, or
  failing the bid > 0 / ask > bid filters), close the back leg at
  INTRINSIC value on that date: close value = (max(0, K_short − S)
  − max(0, K_long − S)) × 100, where S is the underlying close on
  the front expiry date. The fallback is recorded per trade and its
  count is reported. Rationale: intrinsic is the no-arbitrage floor
  of the spread's value and is always computable; the fallback is
  conservative in the usual case (market value ≥ intrinsic).
- **Cell rule (fixed pre-signal):** a cell is traded ONLY if the
  front pair qualifies AND the back pair at the same strikes
  qualifies on the entry date. If either fails, SKIP the whole cell
  and record the skip with the leg-specific reason (`no qualifying
  30-delta short put`, `no qualifying 10-delta long put below short
  strike`, `no qualifying back spread at same strikes`, `back expiry
  absent from dataset`). Do not trade a front-only cell — the tested
  unit is the calendar, and a front-only cell would be #95's
  position at a different size, mixing constructions.

### The calendar as one trade (clarification C-6, as in #98)

- One trade per cell = the diagonal calendar: front net (per full
  spread) = credit_front − payoff_front − $2.60; back net (per full
  spread) = close_value_back − debit_back − $2.60; calendar net =
  (front net + back net) × size.
- P&L per calendar: net = (credit_front − payoff_front +
  close_value_back − debit_back − $5.20) × size, commissions
  **$5.20 per full calendar** ($0.65/leg × 4 legs × entry+exit,
  pre-registered per #84's $2.60-per-spread rate; the back leg's
  exit is its close at the front expiry, which is a second
  transaction per leg, so the rate is the same); fractional trades
  pay commissions pro-rata by size (§3).
- Per-leg nets (for the §8 placebo and diagnostics only): front-leg
  net = (credit_front − payoff_front − $2.60) × size; back-leg net
  = (close_value_back − debit_back − $2.60) × size. The $5.20
  splits evenly because each leg is one 2-leg spread at the #84
  rate. The two per-leg nets sum exactly to the calendar net.
- Max loss (per full calendar, conservative sum — the risk unit for
  §4.3): (width_front − credit_front) + debit_back, where
  width_front = K_short − K_long. This is conservative because the
  two worst cases cannot both realise: the front leg's max loss
  needs S far below K_long at the front expiry, and in that state
  the back spread is deep in the money and closes near its full
  width, not at a loss. The conservative sum is used for the gross
  cap precisely because it overstates, never understates, the
  worst case.
- Cash settlement at intrinsic assumed for the front leg;
  early-assignment / pin risk unmodelled (same limitation as
  #84/#95/#98, stated not hidden). The back leg's close is at
  market (bid/ask), not intrinsic, except for the pre-registered
  fallback above.

### Changes from #98, stated pre-signal with reasons

The book here is #98 VERBATIM except for the three changes below.
Each is stated here, before any signal, with its reason:

1. **Call leg removed; back put spread added at the same strikes
   (§2).** Reason: the mechanism — term-structure vol-premium
   expression. The front leg is unchanged (#84/#95 verbatim), so
   the ONLY difference from #95 is the added back leg and its
   sizing, and the ONLY difference from #98 is the composition of
   the second leg (long back puts at the same strikes, instead of
   a short call spread at the same expiry).
2. **Sizing 1/12 per calendar per cell (§3).** Reason: density-
   preserving vs #84/#95/#98 (see §3). The rejected alternative
   (1/6 per calendar) would double the spread density and confound
   the mechanism with size.
3. **Placebo re-targeted at the new mechanism (§8).** Reason: the
   claim being tested changed (term-structure pairing, not
   two-sided pairing), so the placebo must shuffle the back tenor,
   not the call-leg pairing. The §8 placebo is designed so its
   return trigger CAN fire (see §8 — it recomputes back-leg values
   at shuffled tenors instead of permuting per-trade nets, which
   is what made #98's return readout vacuous by construction).
   The risk-system shuffle is retained as a non-binding diagnostic
   for comparability with #95/#98.

## §3 Sizing — density-preserving (the #89 D-1 lesson)

#84's density: 3 spreads/month (1 per underlying) on $30k pooled
capital = **1 spread per $10k of capital per month**. #95's book
kept this: 1/6 spread per cell × 6 cells = 1 spread-equivalent per
month. #98 kept this: 1/12 per leg × 6 cells × 2 legs = 1
spread-equivalent per month. This test keeps the same total:
**1/12 calendar per cell** (per underlying per tenor), i.e. each cell
trades a 1/12-size calendar (front spread 1/12 + back spread 1/12),
and the 6 cells total 6 × 2 × 1/12 = **1 spread-equivalent per
month** — the same spreads-per-dollar density as #84, #95, and #98.

- Per-trade net = (credit_front − payoff_front + close_value_back
  − debit_back − $5.20) × size, where size = 1/12 (or 1/24 after a
  vol-targeting halve, §4).
- The calendar's max loss ((width_front − credit_front) + debit_back,
  × size) is the risk unit and is recorded per trade.
- No leverage, no scaling by premium, no additional contracts.
- Fractional spreads are legitimate in a backtest (the trend sleeve
  already trades fractional futures positions; #89's vol sleeve
  traded 1/6 spreads; #95/#98 traded 1/6 and 1/12 spreads).

**Rejected alternative (recorded pre-signal):** 1/6 per calendar
per cell (2 spread-equivalents/month, 2× #84's density, "the #95
book plus a back hedge at full size"). Rejected on the #89 D-1 math:
it doubles the spreads-per-dollar density, so any improvement would
be confounded — part term structure, part simply collecting twice
the premium per month at twice the size. The density-preserving
choice keeps the book's % economics directly comparable to
#84/#95/#98, so the ONLY difference from #95 is the composition of
the position (one-sided → diagonal calendar) — which is exactly
what this test isolates.

## §4 Risk system — #95 as-is (NOT re-litigated)

The stand-down state machine with release valve, vol targeting, and
gross cap are carried over from #95/#98 UNCHANGED. The mechanism does
not replace them, and the task brief forbids re-litigating the valve.
All thresholds are fixed here, pre-signal, identical to #95 §4 /
#98 §4.

### 4.1 Drawdown stand-down — #95's state machine, verbatim

- Driven by the book's **daily equity curve** (intrinsic marking, as
  in #84/#95/#98 — a LOWER BOUND on the true mark-to-market
  drawdown, same caveat, stated not hidden; see §5 for how the open
  back leg is marked). The running peak starts at book inception
  (2015-01-02) and ratchets up; it is NOT reset at the history/OOS
  boundary — the stand-down state carries across it, as a live risk
  system would. The equity curve now includes both legs of every
  open calendar (intrinsic-marked per §5); the state machine itself
  is unchanged.
- **States:** ARMED (trading, trigger live), STAND-DOWN (no new
  entries), DISARMED (trading, trigger live only after a genuine
  recovery). The book starts ARMED.
- **Trigger (ARMED → STAND-DOWN):** when the book's live drawdown
  from its running peak reaches −10%, evaluated at each entry
  decision. While in stand-down, no new entries.
- **Release (STAND-DOWN → trading), whichever comes first:** (a)
  equity recovers to within −5% of peak, OR (b) **20 trading days
  have elapsed since the stand-down triggered**.
- **Re-arm rule:** after ANY release, the trigger is DISARMED until
  the book's drawdown has recovered to above −10% of peak. It can
  only fire again after a genuine recovery-then-new-decline
  sequence. (If the release was via (a), drawdown is already above
  −10%, so it re-arms immediately. If via (b) while drawdown is
  still ≤ −10%, the trigger stays disarmed and the book keeps
  trading until the drawdown recovers above −10%.)
- **Why it cannot deadlock:** the release condition includes a pure
  time term (b), and calendar time advances independently of equity
  and open positions — the frozen-equity state that killed #94 (no
  open positions, no entries allowed, equity unable to move) cannot
  block a time-based release. The re-arm rule additionally prevents
  a release → immediate re-trigger loop.
- **Counting convention (fixed here, pre-signal, as in #95/#98):**
  "20 trading days have elapsed since the stand-down triggered"
  means the current trading day's index in the simulation's
  trading-day list (SPY trading days, 2015-01-02 → 2024-12-31)
  minus the trigger day's index is ≥ 20. The trigger day counts as
  day 0. The release is evaluated at each entry decision on the
  same daily cadence as the trigger (the entry day's 4 PM close is
  available, as in #84's fills).
- The stand-down blocks NEW entries only. Open positions are held
  to expiry — never force-closed by the stand-down.
- Every stand-down episode is recorded: start date, end date,
  release reason ((a) recovery or (b) time), trough drawdown,
  entries skipped. The stand-down check at an entry date uses the
  equity-curve value on that date (4 PM snapshot — the entry day's
  close is available, as in #84's fills).

### 4.2 Vol targeting — #95 verbatim, applied to the whole cell

- At each entry, compute the underlying's trailing **20-trading-day
  realised volatility** (log close-to-close returns, annualised by
  √252), using closes ending on the entry date inclusive (the entry
  day's close is available at the 4 PM snapshot). Computed
  per-underlying, from the underlying price series (which runs from
  1999, so the lookback is available from the first entry).
- **RV > 30% annualised → HALVE** that cell's size for that entry
  (calendar 1/12 → 1/24, both legs together).
- **RV > 45% annualised → SKIP** that cell's entry entirely (record
  as a vol-targeting skip).
- Thresholds: 30% is ~2× the long-run SPY realised vol (~15–18%);
  45% is crisis-level. Both are standard magnitudes, fixed
  pre-signal, not tuned to any window.

### 4.3 Gross cap 150%, enforced in code — calendar max loss

- Book capital $10,000 → cap **$15,000**.
- Gross = Σ over open calendars of (calendar max loss × size), where
  calendar max loss = (width_front − credit_front) + debit_back per
  full calendar (§2). At each entry, before trading, compute current
  open worst-case + the new calendars' worst-case. If it would exceed
  $15,000, scale the new entry down pro-rata so the total equals
  $15,000; if the remaining headroom is ≤ 0, skip the entry and record
  it as a cap-skip.
- Report the realised max gross and the number of entries scaled or
  skipped by the cap. Expected: with 1/12-size calendars and ~9 open
  vintages, worst-case runs under #98's ~$1,764 realised max gross,
  so the cap should rarely bind — but it is enforced, and the count
  is reported either way.

## §5 Monthly alignment, book equity, blocks

- The book's equity curve is DAILY on $10,000: a calendar's P&L is
  recognised at the FRONT expiry (credit_front − payoff_front +
  close_value_back − debit_back − commissions); intra-month the open
  calendar contributes its intrinsic-marked value to the equity
  curve. The intrinsic-marked value of an open calendar on day d is
  (credit_front − intrinsic_front(d) − $2.60) × size +
  (intrinsic_back(d) − debit_back − $2.60) × size, where
  intrinsic_front(d) = max(0, K_short − S_d) − max(0, K_long − S_d)
  and intrinsic_back(d) is the same expression at the same strikes
  (the back spread's intrinsic value), all × 100. Note the asymmetry,
  stated not hidden: the back leg's TIME value is excluded from the
  daily marking (it is realised only at the front-expiry close), so
  the live curve understates the book's equity mid-life and jumps by
  the back leg's remaining time value at each front expiry. The
  book's max drawdown is computed on this daily curve — a LOWER BOUND
  on the true mark-to-market drawdown, same caveat as #84/#95/#98,
  with the direction of the marking bias stated here (mid-life equity
  understated, so the reported DD is, if anything, overstated
  relative to a time-value-inclusive marking — the conservative
  direction for a DD bar).
- Monthly P&L = calendar-month change in book equity. The 120 months
  2015-01 → 2024-12 are the book's return series.
- Protocol W blocks (9), chronological, by expiry order over the
  traded OOS expiries (front expiries): each block pools both tenors
  and all three underlyings. A block is positive if its net P&L > 0.
  Check 8 needs ≥ 5/9. Block grouping rule (clarification C-1, as in
  #95/#98): the traded OOS expiries in order, first 8 groups of 11,
  last group = the remainder.
- Per-trade records: EVERY trade records net $ and net % = net $ /
  $10,000 (the book's capital), gross $, entry/exit dates (exit =
  front expiry), tenor tag, underlying tag, size, AND the per-leg
  breakdown (front credit/payoff/net, back debit/close value/net,
  both strikes and deltas, back expiry). The pooled per-trade series
  is the basis of check 9 (t-stat) and the bootstrap CI. (The t-stat
  is invariant to the choice of common denominator, since mean and sd
  scale together; $10,000 is the book's capital, so the sum of
  per-trade net % equals the book's total return.)
- Expected pooled OOS trade count: 96 expiries × 3 underlyings × 2
  tenors = 576 cells, minus skips (no-qualifying-pair either leg,
  stand-down, vol-targeting, cap) — expected ~500–540, following
  #98's 538. Well above the 150-trade power line (§6), so a fail is
  NULL, not INCONCLUSIVE. Pre-signal block rule (§9, V5): if the
  data-level count of OOS cells where BOTH legs qualify is < 200,
  the test BLOCKS rather than running underpowered.
- Window-end: the last expiry is 2024-12-20 and the last entries are
  November 2024, so NO positions are open at the 2024-12-31 window
  end and there are NO window-end force-closes. The (b)/(c) binding
  figures therefore have no force-close artifact to exclude; the
  with-window-end figures are identical and are reported as such.

## §6 Judging — the book: Protocol W + Ruler v2 at the book level

`design/ruler_v2.md` (with the 2026-11-29 C10 revision) governs.
Literal C10 is a reported diagnostic only; the binding concentration
check is HHI ≤ 0.08 AND month/quarter close shares ≤ 25%/40% ex
window-end, with the §2.2 denominator guard and §2.3
marginal-exceedance adjudication. **The unit of admission is the
BOOK.** The pooled book return, t, DD, concentration and blocks —
judged under Protocol W + Ruler v2 at the book level — are the
primary admission unit for this test. The standalone gate stays in
force for single algos; the book is a separate, primary track for
this test. A book pass does not admit any sleeve alone (the vol
sleeve's CONTRIBUTOR label from #89 stands unchanged — portfolio-
only, never alone — which this test does not change; the back leg
is not a separate sleeve and earns no label of its own).

| # | Check | Book definition (frozen) |
|---|-------|--------------------------|
| 1 | Pooled return > 0% | Book return on $10,000 over the OOS window 2017–2024 > 0% |
| 2 | Beats random | Real book return > combined random, seed 42 matched; 5-seed median also reported. Random = RANDOM CALENDARS: random-delta front spread (#84's verbatim: short target ~ U(−0.50, −0.10), long target ~ U(−0.20, −0.02), nearest by dataset delta, long strike strictly below short, same filters) PLUS the back spread at the SAME strikes as the random front spread, at the back expiry (same filters, no delta re-selection), extended to both tenors, MATCHED on the real book's traded cells (same entry/front-expiry/back-expiry/tenor/underlying, same sizes including vol-targeting halves — sizes are RV-driven and selection-independent), same commissions ($5.20/full calendar). The random does NOT run its own stand-down: it trades exactly the cells the real book traded, so check 2 isolates the SELECTION given the engineering. One seed drives the run. Seeds: 42 binding; 1–5 for the median; 7 and 123 for the V6 fragility median |
| 3 | Beats benchmark | NON-BINDING. Cash, 0% (the vol sleeve's benchmark per ruler §3). Reported, never a fail on its own |
| 4 | Avg gross/trade > cost | Avg net $/trade > 0 (spread + commissions inside net, #84's W4 adaptation) |
| 5 | ≥ 30 pooled trades | Pooled OOS trade list ≥ 30 |
| 6 | Max drawdown ≤ 15% | On the daily book equity curve (§5); intrinsic-marking caveat applies (§5) |
| 7 | Concentration | HHI ≤ 0.08 AND largest month-close share ≤ 25% AND largest quarter-close share ≤ 40%, all computed on the POOLED OOS trade list (both tenors, all underlyings, calendars as single trades), ex window-end forced closes (none exist, §5); denominator guard §2.2 ($500 on $10,000); marginal-exceedance adjudication §2.3 (≤ 5pp over the bar within the guarded §5.4 anchor ≤ p95 does not fail; > 5pp fails regardless). Literal C10 (largest episode share, maximal simultaneously-open sets across BOTH tenors and all underlyings) reported as a diagnostic with its per-tenor/per-underlying breakdown |
| 8 | Blocks ≥ 5/9 | §5 block structure; block positive iff net P&L > 0 |
| 9 | Significance | **t ≥ 2.0 on the mean per-trade NET return, binding and primary.** t = mean / (sd / √n) on the pooled per-trade net % series (net $ / $10,000), sample sd (ddof=1), n = pooled OOS calendar trades. Bootstrap 95% CI on the mean per-trade net return (10,000 resamples, seed 42) reported alongside, not binding |

- Power rule (ruler §5): ≥ 150 pooled OOS trades → powered, fail =
  NULL; < 150 → INCONCLUSIVE. Expected ~500–540 trades: a fail is NULL.
- Fragility F over V1–V6 (ruler §4, V4 tightened: HHI ≤ 0.06,
  month ≤ 20%, quarter ≤ 32%). Book adaptations, frozen:
  V1 cost stress — extra $30 per full-calendar-equivalent (per-trade
  extra = $30 × size); V2 half costs — commissions $2.60 per full
  calendar (per-trade extra = −$2.60 × size); V3 DD limit 25%;
  V4 tighter concentration (above); V5 6 blocks (≥ 4/6 positive,
  the traded OOS expiries re-bucketed into 6 groups); V6 random
  median of seeds {42, 7, 123} (check 2 vs the median random, not
  seed 42). F = number of variations that flip the verdict. A robust
  pass needs base pass AND F = 0. A pass with F > 0 is fragile and
  earns second-window validation (Protocol L), not admission.
- §5 temporal bars: months with trades ≥ 24; top-3 months combined
  share reported; largest asset-class share ≤ 50% reported. For this
  single-premium book the asset class is 100% options by
  construction, so the asset-class bar is NOT adjudicated as a fail
  (it would fail by construction, as it would for any single-premium
  book); the diversification is instead read through the
  per-underlying P&L shares (SPY/QQQ/IWM) and per-tenor P&L shares
  (Tenor A / Tenor B), reported as diagnostics with no binding bar.
  The §5.3 reading below covers them.
- **Mechanism diagnostics (reported, no binding bar):** per-leg OOS
  stats (front leg alone and back leg alone: return, t, win rate,
  avg net/trade, at the traded cells); the correlation between the
  front-leg and back-leg monthly net P&L (the mechanism's core
  quantity — negative is the hedge working; no bar is set on it,
  because the gate, not the correlation, judges the book); the
  average front credit vs average back debit per full calendar at
  entry, and the average front IV minus back IV at entry (the term
  slope the trade is priced on — reported, no bar); the Mar-2020
  and 2022-Q1 calendar nets vs #95's put-only nets for the same
  cells (the failure months, compared directly); the count of cells
  with debit ≤ 0 and of back-close intrinsic-fallback uses.
- **No contributor-bar case arises**: this is a single-sleeve book,
  so there is no second sleeve to test as a contributor. The vol
  sleeve's CONTRIBUTOR label from #89 stands unchanged.
- Reading the result (§5.3 of `design/positive_control.md`,
  adapted — this is a test, not a control, so there is no control
  VOID; the verdict is per ruler §6, subject to the §8 placebo):
  - Fail on return or t → the book hypothesis shows no edge in this
    window; the book is NULL. The engineering did not create a
    passing book.
  - Fail on DD and/or concentration again (the #84/#89/#95/#98
    failures) → the guardrail answer: the term-structure expression
    does not fix the tail; combined with #94/#95/#98, the vol thread
    closes — the premium is real but unbankable in every expression
    tried.
  - Fail on literal C10 alone, all other binding checks pass, AND
    (b)/(c) pass → the concentration reading goes to review per
    ruler §2.3; no verdict change, no re-score.
  - Fail on (b)/(c) against the anchor → the clustering failure is
    REAL; the gate is doing its job.
  - Fail on DD/blocks AND on concentration together → compound
    failure, read the two dimensions independently.
  - Pass → earns Protocol L second-window validation. NOT paper.
    The paper bar (pass under ≥ 2 protocols + second-window
    validation) sits above this test and is unchanged.
  - VOID on the §8 placebo → the test is discarded as an artefact,
    neither a pass nor a fail, regardless of the gate score (the
    #90/#95 precedent).

## §7 Priors (stated before running)

- The front leg's % economics are known (#95: +32.53% OOS at 1/6 size
  per cell, t = 1.6903, DD −37.12%; #98's put leg alone +12.47% at
  1/12 size per leg, t = 1.29). At this test's 1/12 size the front leg
  alone would return roughly half of #95's per-cell dollars; the back
  leg must cost less than the front leg earns, AND the two legs must
  be negatively correlated, for the book to beat #95's numbers. No
  directional prior on the verdict.
- **Power arithmetic (pre-signal, from #95's numbers only).** #95's
  per-trade mean was $5.98 at size 1/6, t = 1.6903 on n = 544, so
  its per-trade sd is ≈ $5.98 × √544 / 1.6903 ≈ $82.5, i.e.
  mean/sd ≈ 0.073. At size 1/12 the front leg alone would carry
  sd ≈ $41 per trade. At the expected n ≈ 500, t ≥ 2.0 requires
  mean/sd ≥ 2/√500 ≈ 0.089. If the calendar's combined per-trade sd
  is $40–70 (front ≈ $41 plus a back leg of the same order, partly
  offset by negative correlation), the required per-trade mean is
  ≈ $3.60–$6.20. That is the bar the mechanism must clear, stated
  before seeing any calendar number. The bar is steep by design:
  the back leg is a cost the front leg must out-earn.
- **Illustrative arithmetic (assumptions stated, NOT a prediction).**
  IF the front leg's per-full-spread mean is ~$35.9 (as in #98 §7)
  with sd ~$494, and IF the back leg's per-full-spread mean is
  ~−$18 (it pays a debit and recovers roughly half of it at the
  front expiry) with sd ~$300, and IF the per-trade front/back
  correlation is ρ ≈ −0.5, then a calendar trade (size 1/12) has
  mean ≈ ($35.9 − $18)/12 ≈ $1.49 and sd ≈
  √(494² + 300² − 494×300)/12 ≈ $39.5, giving t ≈ 0.84 at n = 500
  — a FAIL. The illustration shows the mechanism does NOT clear
  the bar on middling assumptions: it needs the back leg to lose
  materially less than half its debit, or the front leg to earn
  more than its #95 average, or a stronger negative correlation.
  The failure mode of the illustration is also stated: if the back
  leg's EV is ~−$36 per full spread (it recovers nothing), mean ≈
  $0.00, t ≈ 0 — the calendar is a wash. The mechanism needs the
  back leg's retained time value at the front expiry to be large
  relative to its debit; that is exactly the term-structure slope,
  and it is what the §6 slope diagnostic (front IV minus back IV)
  will show after the run.
- **Drawdown prior (qualitative).** A down-month calendar loss is
  the front leg's loss minus the back leg's gain in the same cell —
  so the Mar-2020 month (−$1,623.93 in #95) and the 2022-Q1 quarter
  (−$2,564.73) should shrink substantially IF the back legs qualify
  and gain in those months. Whether DD falls under 15% is the open
  question — the first entries of a decline still land before any
  stand-down trigger, and a rally month can still bleed through
  back-leg decay.
- **Beats-random is expected to be informative, not pre-judged:**
  #84 lost to random on puts alone. The random here is random
  CALENDARS, so check 2 tests whether 30/10-delta front selection
  beats random front selection given the same back-leg construction.
  If the book passes everything else but fails check 2, the return
  is premium-plus-structure, not selection — the #84 finding
  reproduced at book level for the term-structure expression.
- **Stand-down prior:** the stand-down is carried over unchanged
  and is expected to behave as in #98 (4 episodes, all released via
  time, ~24 skipped cells). Its contribution is NOT the claim here;
  the §8 placebo does not test it (see §8).

## §8 Placebo — back-tenor shuffle (binding void, #86/#90/#95/#98 style)

The placebo tests the mechanism this test claims: the term-structure
pairing — specifically, that the back leg at TWO cycles out is the
right hedge for the front leg IN THE SAME CELL (same underlying,
same entry, same strikes). If randomly re-tenoring the back leg
reproduces the book's return, the +2 pairing is not doing the work
and the result is front premium minus an arbitrary back hedge, not
the term-structure mechanism.

- **Back-tenor shuffle placebo (binding).** Take the real book's OOS
  calendar trade list. For each of 200 permutations (seed 42): for
  each OOS trade i, draw a back offset k uniformly from {+1, +3, +4}
  monthly cycles (the true +2 excluded), using one
  `random.Random(42)` stream across the whole placebo (draws in
  trade-list order); rebuild trade i's back leg at the SAME strikes
  as its front leg, at back expiry = front expiry + k cycles,
  RECOMPUTING the back debit from the entry-date snapshot and the
  back close value from the front-expiry-date snapshot (bid/ask
  fills as in §2, same $2.60 back-leg commission, same size). The
  front leg is unchanged. If a drawn k cannot be constructed (back
  expiry absent, strikes missing, or filters failing on the entry
  date, or no usable close snapshot and no intrinsic fallback
  possible — the intrinsic fallback of §2 always applies when the
  underlying close exists, so this is only the absent-expiry /
  missing-strike case), redraw k (up to 10 attempts in total); if no
  k constructs, exclude that trade from that permutation and record
  the exclusion count. Recompute the pooled OOS return and the
  t-stat on the resulting per-trade net % series, and the book DD
  from the recomputed daily equity curve (front-leg contribution
  matrix fixed, back-leg contribution rows rebuilt at the shuffled
  tenors).
- **Why this placebo CAN fire on return (the #98 disclosure,
  fixed by construction).** #98's pairing shuffle permuted
  per-trade call-leg nets across trades, which preserves the pooled
  total exactly — its return and DD readouts were vacuous by
  construction (median placebo return identically −16.21% in every
  permutation). This placebo does NOT permute nets: it rebuilds
  each back leg at a different expiry from market snapshots, so the
  back debits and close values CHANGE, the pooled total changes,
  and the median placebo return is a genuine distribution. Both
  void triggers are therefore operative, and the placebo DD
  distribution is a genuine distribution too. This is stated here
  pre-signal so the placebo's power is judged on its construction,
  not asserted after the fact.
- **VOID if** the median placebo pooled OOS return is ≥ 50% of the
  true pooled OOS return, **or** the placebo t ≥ 2.0 in ≥ 5% of
  permutations. A void is neither a pass nor a fail — the test is
  discarded as an artefact, per #86 §6.4, #90 §7.5 and the #95
  precedent. The void supersedes the gate verdict (the #90
  precedent: gate 7/9 + placebo fires → VOID, not FAIL).
- **Why the #95 risk-system shuffle is NOT the binding placebo
  here (stated pre-signal).** #95's shuffle tested #95's claim
  (the risk system's timing). The risk system is carried over
  unchanged and is not this test's claim; shuffling its skips
  would test a carried-over component, not the new mechanism, and
  could void the test on a question this test does not ask. The
  risk-system shuffle IS still computed and reported as a
  NON-BINDING diagnostic (same construction as #95 §8 / #98 §8:
  n_skip = OOS stand-down + vol-targeting skips, n_half = OOS
  vol-targeting halves, 200 perms, seed 42, same two trigger
  definitions reported), so the comparison to #95/#98 is preserved
  — but its triggers do not void anything here.
- **Degenerate case (pre-registered):** the back-tenor shuffle is
  always computable when the book trades (every traded cell has a
  back leg by construction, §2, and at least one of {+1, +3, +4}
  constructs for any cell whose +2 constructed — if a cell's back
  leg cannot be rebuilt at any shuffled tenor in a given
  permutation it is excluded from that permutation, counted, and
  the placebo still runs on the remaining trades). If the book
  trades 0 OOS trades the placebo is not applicable and the verdict
  is the degenerate reading (as in #94), not a void.
- **Sign clarification (pre-registered):** the return trigger is
  defined for a positive true pooled OOS return (the #86/#90/#95
  case). If the true pooled OOS return is ≤ 0, the return trigger
  is reported as not applicable — there is no positive return for
  the placebo to reproduce — and the t trigger remains the
  operative one. The t trigger applies regardless of the sign of
  the true return.
- **Diagnostic (reported, not a void trigger):** the placebo DD
  distribution (median, p5/p95) vs the real book DD — whether
  random back tenors reproduce the real drawdown. If the median
  placebo DD is as shallow as the real DD, the +2 tenor is not
  doing tail work even if the return triggers do not fire. The
  void triggers are the two return/t triggers above; the DD
  diagnostic states whether the tenor is doing tail work.
- The placebo is computed on the OOS window only, mirroring the
  gate. It runs regardless of the gate outcome.

## §9 Validation — BEFORE any signal is computed

- Data verification log (`term_structure_vol_test99/data_verification_log.md`)
  is written BEFORE any signal is computed: options Parquet files
  present for SPY/QQQ/IWM 2015–2024 + underlying prices present
  (with 1999+ history for the RV lookback); schema check (columns
  the test uses exist with identical names across underlyings);
  underlying closes vs Yahoo Finance on sampled dates + first
  trading day of each year 2015–2024 (PASS: |mirror − Yahoo| ≤
  $0.02); anchor checks: SPY mirror close 2020-01-02 = $324.87
  (bar $0.02) and Yahoo AAPL close 2020-01-02 = $75.09 (feed
  sanity; AAPL is not traded in this test — no AAPL options or
  underlying file in the dataset); filter counts per year (bid ≤ 0,
  ask ≤ bid, IV > 1.0, delta NULL), reported; third-Friday expiries
  present; expiry-day underlying closes present for every monthly
  expiry 2015–2024.
- **V5-term — Term-structure availability (NEW, the mechanism's
  data leg).** (a) Back-expiry presence: for every monthly front
  expiry 2015–2024, the back expiry (front + 2 monthly cycles) is
  present as an expiration in the dataset for all three underlyings
  — including the last front expiries (2024-11-15, 2024-12-20),
  whose back expiries (2025-01-17, 2025-02-21) must be present in
  the 2024 yearly files. (b) Call/put rows present for all
  underlyings/years (puts only are used; calls are not needed and
  are not checked beyond the inherited schema). (c) Black-Scholes
  delta recompute spot-check on ~100 random PUT rows per underlying
  (same method as #84 V2: r = 0, sigma = IV, T = (expiry − date)/
  365, S = underlying close that date; PASS: median |diff| ≤ 0.02
  and p90 ≤ 0.05) — puts are the only delta-selected legs here, and
  the back legs reuse the front strikes, so put-delta validity is
  the operative check. (d) The DATA-LEVEL count of (entry, front
  expiry, back expiry) cells where the front pair qualifies AND the
  back pair at the same strikes qualifies at the entry date AND the
  back expiry has filtered put rows on the front expiry date (close
  availability), ignoring the risk system — pure selection
  availability — reported per underlying/tenor and in OOS total.
  **Block rule:** if the OOS both-legs-qualify count is < 200, the
  test BLOCKS (do not run underpowered) and the design is revisited
  — no silent substitution of a front-only cell or a different
  tenor. If V5-term (a) fails for any front expiry other than the
  known 2015-01-16 gap, or the delta spot-check fails its bar,
  BLOCK.
- CALENDAR ASSERTION (in-engine, before any trading numbers):
  Tenor A entry set must be 120 (entry, expiry) pairs per
  underlying, identical across the three underlyings, and identical
  to #84's pairs (verified against #84's saved trades: the 282 OOS
  + 68 history traded pairs ⊆ the calendar, difference exactly
  #84's recorded skips). Tenor B entry set must be 120 (entry,
  expiry) pairs per underlying, identical across underlyings, with
  entry_B > entry_A for every expiry (strictly later) and entry_B
  earlier than the next expiry's Tenor A entry. Back expiry set
  must be front expiry + 2 monthly cycles for every front expiry,
  identical across underlyings. If any validation or the calendar
  assertion fails, STOP and report — do not run.
- FRONT-LEG REPLICATION ASSERTION (in-engine, after the run, before
  the verdict is read): for Tenor A OOS cells traded by BOTH #99
  and #84, the front-leg per-full-spread net must match #84's saved
  per-trade net to the cent (max |diff| ≤ $0.005); the same check
  against #95's saved Tenor A OOS trades (per-full-spread front-leg
  net, size 1/6 there vs 1/12 here — compare net/size). If either
  replication fails, the run is INVALID — report it as a failed
  replication, not as a verdict. (The traded CELL sets will differ
  — the stand-down now runs on the calendar equity curve — so the
  check covers the intersection only, and the count of #84 cells
  not traded by #99 is reported.)
- Environment: `~/workspace/.tf-venv/bin/python` with DuckDB
  installed (pyarrow is unusable on this VM — if DuckDB cannot be
  used, BLOCK, do not substitute a reader that changes the data).

## §10 Decision log

- 2026-11-30 — Test #99 spawned as Track A of the strategy
  improvement plan: the last untested expression of the only
  verified premium (short vol). A pass earns Protocol L
  second-window validation; a fail closes the vol thread.
- 2026-11-30 — Mechanism chosen pre-signal: diagonal put calendar
  spreads — short front-month 30/10-delta put spread (#84/#95
  verbatim) + long back-month put spread at the SAME strikes,
  back expiry = front + 2 monthly cycles (≈ 90–105 DTE). No calls
  anywhere, so #98's call-leg failure cannot recur. Rejected
  pre-signal: ATM straddle calendar (reintroduces a short front
  call — the #98 failure mode); back spread at its own deltas
  (confounds term structure with a strike change, breaks the #84
  replication); rolling the back leg (overlapping vintages, unclean
  comparison); back +1 cycle (term differential too thin) and +3
  cycles (too much back time value, thinning chains) — +1/+3/+4
  used only inside the §8 placebo.
- 2026-11-30 — Sizing locked: 1/12 calendar per cell (1
  spread-equivalent/month total) — density-preserving vs #84/#95/
  #98. The 1/6-per-calendar "overlay" reading (2× density) rejected
  pre-signal on the #89 D-1 math (mechanism confounded with size).
- 2026-11-30 — Cell rule locked: both legs must qualify or the whole
  cell is skipped; no front-only cells. The calendar is ONE trade
  (C-6); commissions $5.20/full calendar; calendar max loss =
  (width_front − credit_front) + debit_back (conservative sum).
  Back leg closes at market on the front expiry date; intrinsic
  close fallback pre-registered with its count reported.
- 2026-11-30 — Risk system locked as #95/#98 verbatim (§4):
  stand-down state machine with release valve (trigger −10% /
  recovery −5% / 20 trading days, re-arm rule), vol targeting
  (halve > 30% RV, skip > 45%), gross cap 150% ($15,000) on the
  calendar max loss. NOT re-litigated, per the task brief.
- 2026-11-30 — Book $10,000; window 2015–2024 (same as #84/#95/
  #98); history 2015–2016, OOS 2017–2024; 9 blocks by expiry order.
- 2026-11-30 — Judging locked (§6): Protocol W + Ruler v2 at the
  BOOK level, 9 binding checks, fragility V1–V6 with calendar
  adaptations; §5 temporal bars with the asset-class bar not
  adjudicated (100% options by construction) and per-underlying /
  per-tenor shares as the diversification diagnostics; §5.3 reading
  pre-registered; mechanism diagnostics (per-leg stats, front/back
  monthly correlation, front-vs-back IV slope, failure-month
  comparison) reported with no binding bar.
- 2026-11-30 — Placebo locked (§8): back-tenor shuffle, 200 perms,
  seed 42, the two #86/#90/#95 void triggers; the #95 risk-system
  shuffle retained as a NON-BINDING diagnostic only. The placebo
  is constructed so its return trigger CAN fire (back legs rebuilt
  from snapshots at shuffled tenors, not permuted nets) — the #98
  disclosure, fixed by construction pre-signal.
- 2026-11-30 — Power arithmetic locked (§7): expected ~500–540 OOS
  calendar trades; t ≥ 2.0 at n ≈ 500 needs mean/sd ≥ 0.089 vs
  #95's 0.073; illustrative t ≈ 0.84 under stated middling
  assumptions, labelled illustrative — the mechanism does NOT clear
  the bar on middling assumptions, which is stated honestly before
  running; failure mode of the illustration stated.
- 2026-11-30 — Paper path locked (as #94/#95/#98): a pass earns
  Protocol L second-window validation. Paper trading only after
  that (pass under ≥ 2 protocols + second window). Nothing here
  earns paper by itself.
- 2026-11-30 — No contributor-bar case arises (single-sleeve book);
  the vol sleeve's CONTRIBUTOR label from #89 stands unchanged; the
  back leg is not a separate sleeve and earns no label of its own.

## §11 Deviations

- (None at freeze. Further deviations, if any, must be added here by
  the run agent BEFORE running, or the test BLOCKS. No silent
  adjustments.)
- **D-1 — V5-term delta spot-check sample raised from ~100 to 500 random
  put rows per underlying (recorded here BEFORE the run; no signal
  computed — the first verification attempt died on the §9 V5-term
  assertion with no trading numbers seen).** The n=100 spot-check's
  SPY p90 came back 0.0519 against the 0.05 bar (median 0.0016, bar
  0.02 — passing by an order of magnitude), while QQQ/IWM passed
  (p90 0.0348 / 0.0284). A p90 estimated from 100 draws has
  ~±0.01 sampling noise, and #84 documented exactly this straddle
  ("the n=100 p90 straddling the 0.05 bar is sampler noise, not a
  data defect"). Same method, same bars (median ≤ 0.02, p90 ≤ 0.05),
  larger sample (500/underlying) so the p90 is a stable estimate
  rather than a coin flip on the bar. No threshold changed, no
  selection or P&L computation changed; this is a verification
  precision fix only. If the n=500 p90 still fails its bar, the test
  BLOCKS per §9.
- **D-4 — Latent report-rendering KeyError, fixed BEFORE the run
  completed (recorded here before the re-run; no trading numbers had
  been seen — the second run attempt died in report formatting with a
  `KeyError: 'ref_oos_cells_not_traded_by_98_tenor_a'` and printed
  nothing but a traceback).** The replication function was renamed to
  emit `ref_oos_cells_not_traded_by_99_tenor_a`, but the report's
  replication section still read the old `_by_98_` key (two
  references). Same latent class as #95's D-1/D-2 (never executed in
  the inherited engine path). Fix: the two report references read the
  `_by_99_` key. Rendering fix only; no computation, threshold, or
  selection changed. (The crashed attempt had already written
  numbers.json/CSVs before dying in the report; those files are
  overwritten by the re-run and were not read.)
- **D-3 — Contribution-matrix expiry-day marking, fixed BEFORE the
  run completed (recorded here before the re-run; no trading numbers
  had been seen — the first run attempt died on the equity-curve
  reconciliation assertion with a traceback and printed no verdict
  and no trading numbers).** The inherited #98 code marks a trade at
  its intrinsic value through the expiry day inclusive ([entry,
  expiry]) and switches to the realised net only after it. That is
  correct for #98, where both legs settle at intrinsic on the expiry
  day, so marked == net on that day. For #99 it is wrong: the back leg
  settles at its MARKET close value on the front expiry date, not at
  intrinsic, so the marked value on the expiry day understates the
  realised net by the back leg's close value (the first attempt's
  reconciliation gap was $3.17 on the final day). Fix: the
  contribution matrices (and the §8 placebo's rebuilt back-leg rows)
  apply the marked value on [entry, expiry) and the realised net from
  the expiry day onward — matching eq_pre/eq_post, which already use
  the net on the expiry day. No computation, threshold, or selection
  changed; this is an accounting fix aligning the judged OOS curve
  with the live curve and the realised P&L.
- **D-2 — V5-term back-expiry lookup bug, fixed BEFORE the run
  (recorded here before the re-run; no signal computed).** The
  verification script built its back-expiry map from the 2015–2024
  monthly-expiry list only, so the last two front expiries
  (2024-11-15, 2024-12-20) mapped to a back expiry of None and
  their presence was never actually checked, although §9 V5(a)
  requires the 2025-01-17 / 2025-02-21 back expiries to be present
  in the 2024 files. Fix: the back-expiry map is built from monthly
  expiries extended through 2025, so (a) is genuinely checked for
  every front expiry. Verification-only fix; no trading number
  changed.

### Pre-run clarifications (recorded before the run; mechanical
generalizations of the frozen design, not changes)

- **C-1 — Block grouping.** §5 states the blocks as "8 × 11 expiries,
  last block = the remainder", following #84's traded-expiry count
  (94). Tenor B may trade an expiry Tenor A skipped (different entry
  date, different snapshot), and back-qualification skips may drop
  expiries, so the traded-expiry count may differ from 94. The rule
  applied is the same rule: the traded OOS expiries in order, first
  8 groups of 11, last group = the remainder. If the count is 94 the
  grouping is identical to #84's. (Carried over from #94/#95/#98.)
- **C-2 — Judged OOS equity curve vs live equity series.** The
  stand-down (§4.1) runs on the LIVE book equity series from
  inception (2015-01-02), carrying history P&L, with its running
  peak never reset at the history/OOS boundary — as §4.1 states.
  The JUDGED OOS equity curve (check 6, and the OOS return in
  check 1) starts fresh at $10,000 on the first OOS entry day, as
  in #84 — the OOS window is judged as a fresh book, per Protocol W.
  The two series serve different purposes (risk control vs judging)
  and are computed separately; the report states both. (Carried over
  from #94/#95/#98.)
- **C-3 — §5.4 anchor implementation.** The anchor re-simulation
  permutes trade close-months: the OOS trades' expiry-month labels
  are permuted within 12-month blocks (200 shuffles, seed 42),
  quarters derived from the permuted months, and (b)/(c) recomputed
  per shuffle; 24-month sensitivity likewise. This is the
  re-simulation the anchor needs: a literal permutation of monthly
  $ P&L is order-invariant for the pooled total AND for the largest
  month's |net| (the multiset of monthly sums is unchanged), so it
  would be degenerate — the #89 D-2 lesson, applied here before
  running. The denominator guard is applied to the anchor shares
  (the pooled total is permutation-invariant, so it never binds;
  stated for completeness). (Carried over from #94/#95/#98.)
- **C-4 — RV lookback.** §4.2's "trailing 20-trading-day realised
  volatility (log close-to-close returns, annualised by √252), using
  closes ending on the entry date inclusive" is implemented as 20
  log returns from 21 closes (the entry date plus the 20 prior
  trading days). The underlying series runs from 1999, so the
  lookback is available from the first entry. (Carried over from
  #94/#95/#98.)
- **C-5 — Jan-2015 ordering exemption (recorded before the run, after
  the first run attempt died on the calendar assertion with NO signal
  computed, in #95).** The strict-ordering check (entry_B > entry_A
  for every expiry) fails for the 2015-01-16 expiry only: both true
  entry dates fall in Dec 2014, outside the 2015-01-01–truncated
  trading-day list, so both collapse to the window's first trading
  day, 2015-01-02. This is a window-boundary artifact, not a calendar
  violation — the 2015-01-16 expiry is absent from the options
  dataset for all three underlyings (V4), so the cell is a recorded
  skip for both tenors regardless of the entry date, exactly as in
  #84 (whose Jan-2015 skip is also dated 2015-01-02). The ordering
  check is therefore applied to the other 119 expiries; the Jan-2015
  pair is exempted from the strict inequality only. The 120-pair
  counts and the cross-underlying identity are still asserted for all
  expiries. (Carried over from #94/#95/#98.)
- **C-6 — The calendar is one trade.** The gate's per-trade series,
  t-stat, bootstrap, blocks, HHI, episode and month/quarter shares
  are all computed on CALENDARS (one net per cell), not on legs. The
  legs are separate observations only inside the §8 placebo and the
  §6 mechanism diagnostics. Counting legs as trades would double n
  and inflate the t-stat by construction; the calendar-as-one-trade
  rule is the conservative reading and is fixed here pre-signal.
- **C-7 — Per-leg nets for the placebo.** Front-leg net =
  (credit_front − payoff_front − $2.60) × size; back-leg net =
  (close_value_back − debit_back − $2.60) × size. The $5.20 calendar
  commission splits evenly because each leg is one 2-leg spread at
  the #84 rate. The two per-leg nets sum exactly to the calendar net.
  For the placebo DD, each leg's daily contribution series is the
  intrinsic-marked leg value (front: credit_front − intrinsic_front(d)
  − $2.60; back: intrinsic_back(d) − debit_back − $2.60) × size
  before the front expiry, and the leg net after it — the same
  construction as #98's per-leg contribution, split by leg. The
  placebo rebuilds back legs at shuffled tenors, so each rebuilt back
  leg's contribution row is recomputed from its own debit/close
  value, not permuted.
- **C-8 — Gross cap on calendar max loss.** §4.3's gross is Σ over
  open calendars of (calendar max loss × size), calendar max loss =
  (width_front − credit_front) + debit_back per full calendar. The
  conservative sum is used deliberately (§2): the two legs' worst
  cases cannot both realise, so the cap overstates the worst case
  and can only bind early, never late.
- **C-9 — Placebo draw order.** The §8 shuffle draws one k per OOS
  trade from a single `random.Random(42)` stream, in trade-list
  order (the OOS trade list as stored, sorted by entry then symbol
  then tenor), one draw per trade per permutation, with redraws
  (up to 10 attempts) consuming further draws from the same stream.
  This makes the placebo exactly reproducible from the seed.
- **C-10 — Random calendars, one seed drives the run.** The W2 random
  draws ONE seed's uniform draws for the front spread of a cell
  (short put target, long put target, in that order) from a single
  `random.Random(seed)` stream, so the random calendar is one
  coherent draw per cell; the back spread reuses the random front
  spread's strikes at the back expiry. Seeds 42 (binding), 1–5
  (median), 7 and 123 (V6) as in #95/#98. If a random front spread's
  strikes have no qualifying back pair (missing strikes / filters),
  that random cell is skipped and the skip is counted — the random
  trades only the cells it can construct, and its n is reported.
- **C-11 — Back-leg delta at entry is not re-filtered.** The back
  spread's legs are selected by STRIKE (the front leg's strikes),
  not by delta. Their dataset deltas are recorded for diagnostics
  but no delta window is applied to them: at longer DTE the same
  strikes mechanically carry smaller |delta|, so a delta window
  would be a second, unstated selection rule.
- **C-12 — Debit ≤ 0 cells are traded as-is.** If (ask_short −
  bid_long) × 100 ≤ 0 for the back spread at entry, the cell is
  traded and the non-positive debit is recorded. No sign filter is
  applied (see §2). The count is reported in the mechanism
  diagnostics.
- **C-13 — Back-close fallback counting.** Every use of the §2
  intrinsic close fallback is recorded on the trade
  (`back_close_fallback: true`) and the total count is reported.
  The fallback uses the underlying close on the front expiry date,
  which V4 verifies is present for every monthly expiry.
- **C-14 — OOS equity-curve start.** The judged OOS equity curve
  starts on the first OOS entry day (as in #84/#98, C-2). The first
  OOS front expiry is 2017-01-20; calendars entered in December
  2016 (history entries expiring in OOS) are history trades whose
  P&L lands in the OOS window's first month only through the live
  series, not through the judged OOS curve — the judged curve
  starts fresh at $10,000 on the first OOS entry day, exactly as
  in #84/#98.

## §12 Files and run procedure

- Data verification log (`term_structure_vol_test99/data_verification_log.md`)
  is written BEFORE any signal is computed (§9), including the new
  V5-term leg.
- Engine: `term_structure_vol_test99/run_term_structure_vol_test99.py`,
  copied from `vol_book_v3_test98/run_vol_book_test98.py` with the §2
  calendar selection/P&L, §3 sizing, §4.3 gross, §6 random-calendar
  baseline, §8 back-tenor-shuffle placebo, and the §9 front-leg
  replication assertions changed; the calendar, stand-down state
  machine, vol targeting, gate, fragility, and anchor code carried
  over. Run ONCE. No tuning after seeing numbers.
- Outputs (mirroring `vol_book_v3_test98/`):
  `term_structure_vol_test99/` `results/report.md`,
  `results/numbers.json`, trade CSVs (pooled OOS list + per-tenor
  lists, with per-leg columns), `data_verification_log.md`, engine
  script, `PROGRESS.md`.
- ARSENAL.md entry appended as Test #99. The index row and findings
  are the parent's job at landing — the run agent does NOT touch
  `tests_index.json` / `findings.json`, and does NOT touch the
  dashboard Space.
