# Test #98 — The vol book, third attempt: a DIFFERENT MECHANISM — iron condors (two-sided vol-premium expression), one $10k book: PRE-REGISTRATION

**Status: PRE-REGISTERED 2026-11-30, frozen before any signal is computed.**
Run once, no tuning, no filter changes after seeing numbers. If any
parameter is unimplementable as written, STOP and report — do not
substitute. Deviations, if any, are recorded in §11 BEFORE running.

## Guardrail question

If this comes back positive, it rules out that the vol premium is
unbankable at book level — specifically, it rules out that the
one-sided put-write expression's tail is intrinsic to the premium:
the same premium, expressed two-sided at the same spread density,
with the same risk system, clears DD ≤ 15%, concentration, and
t ≥ 2.0. If it comes back negative on drawdown/concentration again,
it rules out the two-sided expression as the fix and, combined with
#94/#95, closes the book track for the put-write family at this
density — the premium's tail is not an expression problem. If it
comes back VOID on the pairing placebo (§8), the two-sidedness adds
nothing over independent premium collection and the mechanism claim
is discarded even if the gate passes.

Test #95 left this question UNANSWERED in the substantive sense: its
verdict was VOID — placebo, and the gate underneath (5/8) failed on
exactly the dimensions the book was engineered to fix. This test is
#95's book with ONE mechanism change — every put spread becomes an
iron condor — so the comparison to #95 is clean and the guardrail
question is finally answered at book level.

## The question

The vol premium is the only family in the record with a verified
edge, and every one of its failures is a tail/clustering failure:

- Test #84 (defined-risk vertical put spreads, SPY+QQQ+IWM pooled,
  2015–2024): **+73.23%, t = 2.20** — the only vol significance
  pass — but **DD −50.63%** and episode **59.45%**, both from one
  event: the 2022 bear market.
- Test #89 (two-sleeve portfolio, trend + vol at 1/6 scale):
  **FAIL — NULL, 6/8, +40.24%, t = 2.3084, DD −30.30%**, month-close
  **35.49%** / quarter-close **55.91%** ex window-end — the same
  2022 event surviving pooling intact. The vol sleeve is a
  CONTRIBUTOR (flipping it destroys the book's t) while the trend
  sleeve is not.
- Test #94: the book died degenerate on its own stand-down
  (lockout, 0 OOS trades) — a design flaw, not a finding.
- Test #95 (#94's design + release valve): **VOID — placebo, 5/8,
  +32.53%, t = 1.6903, DD −37.12%** (2022-06-16), month-close
  **49.92%** (2020-03), quarter-close **78.85%** (2022-Q1). The
  risk-system-shuffle placebo fired on both triggers (median
  placebo return +28.45% vs true +32.53%; placebo t ≥ 2.0 in 9.5%
  of perms; median placebo DD −35.40% vs real −37.12%): random
  skip/halve months reproduce the book, so the risk system's
  timing adds nothing, and the book failed on exactly the
  dimensions it was engineered to fix. The losses, not the wins,
  are clustered: Mar-2020 −$1,623.93, Jan-2022 −$1,539.60,
  Feb-2022 −$1,165.47; top-3 months 133.08% of pooled net.

The user's instruction after #95: a third attempt needs a DIFFERENT
MECHANISM, not a different valve. The #94/#95 risk system (stand-down
+ vol targeting) is therefore kept as-is (§4) and is NOT the thing
being tested here. The mechanism changes instead.

## The mechanism (chosen pre-signal): iron condors — candidate (b)

**Chosen: (b) a different vol-premium expression — iron condors.**
Each cell of #95's book (one put spread per underlying per tenor per
month) becomes an iron condor: the #84/#95 put spread PLUS a short
call vertical spread on the same underlying, same expiry, same entry
date (§2). The book collects vol premium on BOTH sides of the
surface instead of one.

**Why this mechanism, and why it is genuinely different from
#94/#95:** the #94/#95 engineering was all timing — when to enter
(stand-down, vol targeting) and how entries stagger (two tenors).
None of it changed what a position IS. The condor changes the
position itself, and it attacks the specific failure modes
mechanically, not by timing:

1. **Drawdown.** #95's DD (−37.12%) and #84's (−50.63%) were
   grinding one-directional declines: the market fell for months,
   every put spread lost, and the stand-down could only stop NEW
   entries — it could not repair the open ones, and the first
   entries of an episode landed before any trigger fired. A call
   spread WINS in exactly those months: in a down month the call
   leg expires worthless and keeps its full credit, offsetting the
   put leg's loss in the same cell, on the same expiry. The offset
   is contemporaneous with the loss, not gated on a trigger firing
   first. The 2022-Q1 quarter-close share (78.85%) is the
   sharpest statement of the failure — a quarter in which the put
   side lost almost everything; the call side of the same quarter
   is the only instrument in the dataset that pays in that quarter
   without needing to predict it.
2. **Concentration.** The clustered losses (Mar-2020, Jan–Feb
   2022) are one-sided events. A two-sided book's worst months
   are smaller in absolute dollars because the winning leg nets
   against the losing leg inside every cell, so the month/quarter
   close shares — which are shares of |pooled net| — fall from
   both directions: smaller worst months AND a pooled total that
   includes two premiums.
3. **Significance.** The t-stat is mean/sd on per-trade net. The
   condor's per-trade mean rises (two premiums) while its
   per-trade sd falls (the legs are negatively correlated: a big
   down move hurts the put leg and pays the call leg, and vice
   versa). Both effects push t up. This is variance reduction by
   construction, not by selection — the mechanism's core
   quantity, the correlation between the put-leg and call-leg
   monthly P&L, is reported as a diagnostic (§6) with no bar set
   on it.

**Rejected candidates (recorded pre-signal, with reasons):**

- **(a) Tail hedge — a small long-vol leg** (long OTM puts, or a
  VIX-linked hedge, sized to pay in the drawdown months). Rejected
  on the shape of the failure: the DD driver is the 2022 GRIND,
  not a sharp crash. A far-OTM put bought at a January-2022 entry
  (SPY ~470, 5-delta put ~400) is still worthless at the February
  expiry (S ~434) — the market fell steadily across many expiries,
  and a monthly far-OTM put mostly expires worthless in a grind
  while costing premium every month. The hedge pays in Mar-2020-type
  sharp crashes (one month of the record) and bleeds in the other
  95 months, including the 2022 grind that actually sets the DD.
  The condor's call leg, by contrast, pays in EVERY down month
  including grind months, because it does not need the market to
  reach a far strike — it needs it only to stay below the short
  call strike. The hedge is also a cost-drag design (pay every
  month, collect rarely); the condor is self-financing (both legs
  collect premium).
- **(c) Vol-regime-based sizing that is not #94/#95 vol targeting.**
  Rejected as not genuinely different: it is a third timing knob on
  the same one-sided position. #95's placebo already showed that
  timing decisions (which months to skip/halve) add nothing over
  random ones — a different timing rule is the exact shape of
  attempt the user ruled out ("not a different valve"). Any
  regime-sizing variant would also be unfalsifiable against #95's
  placebo result, since its placebo would be the same shuffle.
- **Term-structure expression** (short front-month vol, long
  back-month), considered under (b) and rejected for this test:
  it is a genuinely different expression, but it needs two
  expiries per position, its payoff depends on the vol term
  structure rather than the premium, and it cannot be built from
  the verified #84 put-spread economics — it would replace the
  verified sleeve rather than extend it. It stays a candidate for
  a later test if the condor fails. The condor is chosen because
  it keeps #84's defined-risk put-spread economics VERBATIM as
  one leg (§2) and adds the mirror leg, so the ONLY difference
  from #95 is the added call leg and its sizing.

**What a positive must rule out (the guardrail, restated):** a pass
that survives the §8 pairing placebo rules out that the vol
premium is unbankable at book level — it shows the premium's tail
was an expression problem (one-sided), not an absence of edge.
A pass that VOIDS on the placebo rules out nothing: the return is
premium-plus-calendar with the call leg's premium collected
independently of its pairing, and the mechanism claim is discarded.

## §1 Universe, window, capital

- Capital **$10,000**, one book, one sleeve (vol only, two-sided).
  No cross-sleeve split: the whole book is the condor book.
- Window **2015-01-02 → 2024-12-31**, the same window as #84/#95,
  so the comparison to both is clean. History 2015–2016, OOS
  2017–2024 (Protocol W blocks, §5). No fitted parameters anywhere.
- The fresh window is held for Protocol L validation if the book
  passes; it is not used here.

## §2 Sleeve — #95 verbatim for the put leg, plus the call leg

### Put leg — #84/#95 verbatim (Tenor A and Tenor B)

- Universe: SPY, QQQ, IWM.
- ENTRY: first trading day the NEXT monthly (third-Friday) expiry is
  ≤ 45 DTE (Tenor A) / ≤ 21 DTE (Tenor B) — identical calendar
  construction to #84/#95. Holiday rule: third Friday a market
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

### Call leg (new) — the mirror image

- Same underlying, same expiry, same entry date as the put leg of
  the same cell.
- SELECTION: short leg = nearest 30-delta call (delta +0.25 to
  +0.35) by dataset delta; long leg = nearest 10-delta call (delta
  +0.05 to +0.15) by dataset delta, same expiry, strike strictly
  ABOVE the short strike. Filters bid > 0, ask > bid, IV ≤ 1.0 on
  BOTH legs. Tie-breaks identical to the put side (nearest by
  |delta − target|, then lowest strike).
- FILLS: sell the short leg at the bid, buy the long leg at the ask
  (4 PM EOD snapshot). Hold to expiry. Payoff at expiry vs the
  underlying close: short payoff max(0, S − K_short), long payoff
  max(0, S − K_long); net payoff = short − long. Net credit =
  (bid_short − ask_long) × 100.
- **Cell rule (fixed pre-signal):** a cell is traded ONLY if BOTH
  legs have a qualifying pair on the entry date. If either leg has
  no qualifying pair, SKIP the whole cell and record the skip with
  the leg-specific reason (`no qualifying 30-delta short put`,
  `no qualifying 10-delta long put below short strike`,
  `no qualifying 30-delta short call`,
  `no qualifying 10-delta long call above short strike`). Do not
  trade a put-only or call-only cell — the tested unit is the
  condor, and a one-legged cell would mix constructions.
  Reason: the comparison to #95 must be a comparison of
  constructions, not of partially-filled cells.

### The condor as one trade (clarification C-6)

- One trade per cell = the iron condor: credit = credit_put +
  credit_call; payoff = payoff_put + payoff_call (at most one leg
  has a positive payoff at expiry, since S cannot be both below
  the short put strike and above the short call strike);
  max loss (per full condor) = max(width_put, width_call) −
  credit_put − credit_call, i.e. the worse of the two one-directional
  losses net of the other leg's credit.
- P&L per condor: net = (credit − payoff − commissions) × size,
  commissions **$5.20 per full condor** ($0.65/leg × 4 legs ×
  entry+exit, pre-registered per #84's $2.60-per-spread rate);
  fractional trades pay commissions pro-rata by size (§3).
- Per-leg nets (for the §8 placebo and diagnostics only): put-leg
  net = (credit_put − payoff_put − $2.60) × size; call-leg net =
  (credit_call − payoff_call − $2.60) × size. The $5.20 splits
  evenly because each leg is one 2-leg spread at the #84 rate.
- Cash settlement at intrinsic assumed; early-assignment / pin risk
  unmodelled (same limitation as #84/#95, stated not hidden).
- DATA: `research/options_data/` (GitHub mirror
  anahatsingh-ui/options-dataset-hist): SPY/QQQ/IWM yearly Parquet
  2015–2024 + underlying prices. Mandatory filters bid > 0, ask >
  bid, IV ≤ 1.0 on ALL FOUR legs. Parquet is read with DuckDB
  (pyarrow is unusable on this VM).

### Changes from #95, stated pre-signal with reasons

The book here is #95 VERBATIM except for the three changes below.
Each is stated here, before any signal, with its reason:

1. **Call leg added to every cell (§2).** Reason: the mechanism —
   two-sided vol-premium expression. The put leg is unchanged, so
   the ONLY difference from #95 is the added leg and its sizing.
2. **Sizing 1/12 per leg per cell (§3).** Reason: density-preserving
   vs #84/#95 (see §3). The rejected alternative (1/6 per leg)
   would double the spread density and confound the mechanism with
   size.
3. **Placebo re-targeted at the new mechanism (§8).** Reason: the
   claim being tested changed (two-sided expression, not risk-system
   timing), so the placebo must shuffle the pairing, not the skips.
   The risk-system shuffle is retained as a non-binding diagnostic
   for comparability with #95.

## §3 Sizing — density-preserving (the #89 D-1 lesson)

#84's density: 3 spreads/month (1 per underlying) on $30k pooled
capital = **1 spread per $10k of capital per month**. #95's book
kept this: 1/6 spread per cell × 6 cells = 1 spread-equivalent per
month. This test keeps the same total: **1/12 spread per leg per
cell** (per underlying per tenor), i.e. each cell trades a 1/12-size
condor (put leg 1/12 + call leg 1/12), and the 6 cells total
6 × 2 × 1/12 = **1 spread-equivalent per month** — the same
spreads-per-dollar density as #84 and #95.

- Per-trade net = (credit − payoff) × size − $5.20 × size, where
  size = 1/12 (or 1/24 after a vol-targeting halve, §4).
- The condor's max loss (max(width_put, width_call) − credit_put −
  credit_call, × size) is the risk unit and is recorded per trade.
- No leverage, no scaling by premium, no additional contracts.
- Fractional spreads are legitimate in a backtest (the trend sleeve
  already trades fractional futures positions; #89's vol sleeve
  traded 1/6 spreads; #95 traded 1/6 and 1/12 spreads).

**Rejected alternative (recorded pre-signal):** keep the put leg at
#95's 1/6 and ADD the call leg at 1/6 (2 spread-equivalents/month,
2× #84's density, "the #95 book plus a call overlay"). Rejected on
the #89 D-1 math: it doubles the spreads-per-dollar density, so any
improvement would be confounded — part diversification, part simply
collecting twice the premium per month at twice the size. The
density-preserving choice keeps the book's % economics directly
comparable to #84/#95, so the ONLY difference from #95 is the
composition of the position (one-sided → two-sided) — which is
exactly what this test isolates. The per-month worst case also
stays bounded: a condor cell's max loss is (worse width − both
credits) at 1/12, so a month's worst case is ~0.5× #95's put-only
worst case minus the winning leg's credit, per cell.

## §4 Risk system — #95 as-is (NOT re-litigated)

The stand-down state machine with release valve, vol targeting, and
gross cap are carried over from #95 UNCHANGED. The mechanism does
not replace them, and the task brief forbids re-litigating the valve.
All thresholds are fixed here, pre-signal, identical to #95 §4.

### 4.1 Drawdown stand-down — #95's state machine, verbatim

- Driven by the book's **daily equity curve** (intrinsic marking, as
  in #84/#95 — a LOWER BOUND on the true mark-to-market drawdown,
  same caveat, stated not hidden). The running peak starts at book
  inception (2015-01-02) and ratchets up; it is NOT reset at the
  history/OOS boundary — the stand-down state carries across it,
  as a live risk system would. The equity curve now includes both
  legs of every open condor (intrinsic-marked per §5); the state
  machine itself is unchanged.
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
- **Counting convention (fixed here, pre-signal, as in #95):** "20
  trading days have elapsed since the stand-down triggered" means
  the current trading day's index in the simulation's trading-day
  list (SPY trading days, 2015-01-02 → 2024-12-31) minus the trigger
  day's index is ≥ 20. The trigger day counts as day 0. The release
  is evaluated at each entry decision on the same daily cadence as
  the trigger (the entry day's 4 PM close is available, as in #84's
  fills).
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
  (condor 1/12 → 1/24, both legs together).
- **RV > 45% annualised → SKIP** that cell's entry entirely (record
  as a vol-targeting skip).
- Thresholds: 30% is ~2× the long-run SPY realised vol (~15–18%);
  45% is crisis-level. Both are standard magnitudes, fixed
  pre-signal, not tuned to any window.

### 4.3 Gross cap 150%, enforced in code — condor max loss

- Book capital $10,000 → cap **$15,000**.
- Gross = Σ over open condors of (condor max loss × size), where
  condor max loss = max(width_put, width_call) − credit_put −
  credit_call (per full condor, §2). At each entry, before trading,
  compute current open worst-case + the new condors' worst-case.
  If it would exceed $15,000, scale the new entry down pro-rata so
  the total equals $15,000; if the remaining headroom is ≤ 0, skip
  the entry and record it as a cap-skip.
- Report the realised max gross and the number of entries scaled or
  skipped by the cap. Expected: with 1/12-size condors and ~9 open
  vintages, worst-case runs well under #95's ~$3,919, so the cap
  should rarely bind — but it is enforced, and the count is
  reported either way.

## §5 Monthly alignment, book equity, blocks

- The book's equity curve is DAILY on $10,000: the sum of the
  intrinsic-marked condor values (as in #84/#95): a condor's P&L is
  recognised at expiry (credit − payoff − commissions); intra-month
  the open condor contributes its worst-case loss to the gross
  (§4.3) but its intrinsic-marked value to the equity curve. The
  intrinsic-marked value of an open condor on day d is
  (credit_put + credit_call − intrinsic_put(d) − intrinsic_call(d)
  − $5.20) × size, where intrinsic_put(d) = max(0, K_ps − S_d) −
  max(0, K_pl − S_d) and intrinsic_call(d) = max(0, S_d − K_cs) −
  max(0, S_d − K_cl), all × 100. The book's max drawdown is computed
  on this daily curve — a LOWER BOUND on the true mark-to-market
  drawdown, same caveat as #84/#95.
- Monthly P&L = calendar-month change in book equity. The 120 months
  2015-01 → 2024-12 are the book's return series.
- Protocol W blocks (9), chronological, by expiry order over the
  traded OOS expiries: each block pools both tenors and all three
  underlyings. A block is positive if its net P&L > 0. Check 8 needs
  ≥ 5/9. Block grouping rule (clarification C-1, as in #95): the
  traded OOS expiries in order, first 8 groups of 11, last group =
  the remainder.
- Per-trade records: EVERY trade records net $ and net % = net $ /
  $10,000 (the book's capital), gross $, entry/exit dates, tenor tag,
  underlying tag, size, AND the per-leg breakdown (put credit/payoff/
  net, call credit/payoff/net, all four strikes and deltas). The
  pooled per-trade series is the basis of check 9 (t-stat) and the
  bootstrap CI. (The t-stat is invariant to the choice of common
  denominator, since mean and sd scale together; $10,000 is the
  book's capital, so the sum of per-trade net % equals the book's
  total return.)
- Expected pooled OOS trade count: 96 expiries × 3 underlyings × 2
  tenors = 576 cells, minus skips (no-qualifying-pair either leg,
  stand-down, vol-targeting, cap) — expected ~500–540, following
  #95's 544. Well above the 150-trade power line (§6), so a fail is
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
only, never alone — which this test does not change; the call leg
is not a separate sleeve and earns no label of its own).

| # | Check | Book definition (frozen) |
|---|-------|--------------------------|
| 1 | Pooled return > 0% | Book return on $10,000 over the OOS window 2017–2024 > 0% |
| 2 | Beats random | Real book return > combined random, seed 42 matched; 5-seed median also reported. Random = RANDOM CONDORS: random-delta put spread (#84's verbatim: short target ~ U(−0.50, −0.10), long target ~ U(−0.20, −0.02), nearest by dataset delta, long strike strictly below short, same filters) PLUS random-delta call spread (short target ~ U(+0.10, +0.50), long target ~ U(+0.02, +0.20), nearest by dataset delta, long strike strictly above short, same filters), extended to both tenors, MATCHED on the real book's traded cells (same entry/expiry/tenor/underlying, same sizes including vol-targeting halves — sizes are RV-driven and selection-independent), same commissions ($5.20/full condor). The random does NOT run its own stand-down: it trades exactly the cells the real book traded, so check 2 isolates the SELECTION given the engineering. One seed drives the run. Seeds: 42 binding; 1–5 for the median; 7 and 123 for the V6 fragility median |
| 3 | Beats benchmark | NON-BINDING. Cash, 0% (the vol sleeve's benchmark per ruler §3). Reported, never a fail on its own |
| 4 | Avg gross/trade > cost | Avg net $/trade > 0 (spread + commissions inside net, #84's W4 adaptation) |
| 5 | ≥ 30 pooled trades | Pooled OOS trade list ≥ 30 |
| 6 | Max drawdown ≤ 15% | On the daily book equity curve (§5); intrinsic-marking lower-bound caveat applies |
| 7 | Concentration | HHI ≤ 0.08 AND largest month-close share ≤ 25% AND largest quarter-close share ≤ 40%, all computed on the POOLED OOS trade list (both tenors, all underlyings, condors as single trades), ex window-end forced closes (none exist, §5); denominator guard §2.2 ($500 on $10,000); marginal-exceedance adjudication §2.3 (≤ 5pp over the bar within the guarded §5.4 anchor ≤ p95 does not fail; > 5pp fails regardless). Literal C10 (largest episode share, maximal simultaneously-open sets across BOTH tenors and all underlyings) reported as a diagnostic with its per-tenor/per-underlying breakdown |
| 8 | Blocks ≥ 5/9 | §5 block structure; block positive iff net P&L > 0 |
| 9 | Significance | **t ≥ 2.0 on the mean per-trade NET return, binding and primary.** t = mean / (sd / √n) on the pooled per-trade net % series (net $ / $10,000), sample sd (ddof=1), n = pooled OOS condor trades. Bootstrap 95% CI on the mean per-trade net return (10,000 resamples, seed 42) reported alongside, not binding |

- Power rule (ruler §5): ≥ 150 pooled OOS trades → powered, fail =
  NULL; < 150 → INCONCLUSIVE. Expected ~500–540 trades: a fail is NULL.
- Fragility F over V1–V6 (ruler §4, V4 tightened: HHI ≤ 0.06,
  month ≤ 20%, quarter ≤ 32%). Book adaptations, frozen:
  V1 cost stress — extra $30 per full-condor-equivalent (per-trade
  extra = $30 × size); V2 half costs — commissions $2.60 per full
  condor (per-trade extra = −$2.60 × size); V3 DD limit 25%;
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
  stats (put leg alone and call leg alone: return, t, win rate,
  avg net/trade, at the traded cells); the correlation between the
  put-leg and call-leg monthly net P&L (the mechanism's core
  quantity — negative is the offset working; no bar is set on it,
  because the gate, not the correlation, judges the book); the
  Mar-2020 and 2022-Q1 condor nets vs #95's put-only nets for the
  same cells (the failure months, compared directly).
- **No contributor-bar case arises**: this is a single-sleeve book,
  so there is no second sleeve to test as a contributor. The vol
  sleeve's CONTRIBUTOR label from #89 stands unchanged.
- Reading the result (§5.3 of `design/positive_control.md`,
  adapted — this is a test, not a control, so there is no control
  VOID; the verdict is per ruler §6, subject to the §8 placebo):
  - Fail on return or t → the book hypothesis shows no edge in this
    window; the book is NULL. The engineering did not create a
    passing book.
  - Fail on DD and/or concentration again (the #84/#89/#95 failures)
    → the guardrail answer: the two-sided expression does not fix
    the tail; combined with #94/#95, the book track closes for the
    put-write family at this density.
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

- The put leg's % economics are known (#95: +32.53% OOS at 1/6 size
  per cell, t = 1.6903, DD −37.12%). At this test's 1/12 size the
  put leg alone would return ~half of #95's per-cell dollars; the
  call leg must add premium AND negative correlation for the book
  to beat #95's numbers. No directional prior on the verdict.
- **Power arithmetic (pre-signal, from #95's numbers only).** #95's
  per-trade mean was $5.98 at size 1/6, t = 1.6903 on n = 544, so
  its per-trade sd is ≈ $5.98 × √544 / 1.6903 ≈ $82.5, i.e.
  mean/sd ≈ 0.073. At the expected n ≈ 540, t ≥ 2.0 requires
  mean/sd ≥ 2/√540 ≈ 0.086 — the condor must lift the
  mean-to-sd ratio ~18% above #95's. That is the bar the mechanism
  must clear, stated before seeing any condor number.
- **Illustrative arithmetic (assumptions stated, NOT a prediction).**
  IF the call leg's per-full-spread mean is ~$18 (about half the
  put leg's ~$35.9 per full spread) with sd ~$400, and IF the
  per-trade put/call correlation is ρ ≈ −0.5, then a condor trade
  (size 1/12) has mean ≈ ($35.9 + $18)/12 ≈ $4.49 and sd ≈
  √(494² + 400² − 494×400)/12 ≈ $37.9, giving t ≈ 2.7 at n = 540.
  The illustration shows the mechanism CAN clear the bar — it does
  not say it will. The failure mode of the illustration is also
  stated: if the call leg's EV is ~0 (no call vol premium) and
  ρ ≈ 0, mean ≈ $2.99, sd ≈ $53, t ≈ 1.3 — WORSE than #95. The
  mechanism needs BOTH the call premium AND the negative
  correlation; either alone is not enough.
- **Drawdown prior (qualitative).** A down-month condor loss is
  ~0.5× the put-only loss minus the call leg's credit, per cell —
  so the Mar-2020 month (−$1,623.93 in #95) and the 2022-Q1
  quarter (−$2,564.73) should shrink substantially IF the call
  legs qualify and pay in those months. Whether DD falls under
  15% is the open question — the first entries of a decline still
  land before any stand-down trigger, and the condor's worst case
  is still a large one-directional move past the far strike.
- **Beats-random is expected to be informative, not pre-judged:**
  #84 lost to random on puts alone. The random here is random
  CONDORS, so check 2 tests whether 30/10-delta selection on BOTH
  sides beats random selection on both sides. If the book passes
  everything else but fails check 2, the return is premium-plus-
  structure, not selection — the #84 finding reproduced at book
  level for the two-sided expression.
- **Stand-down prior:** the stand-down is carried over unchanged
  and is expected to behave as in #95 (7 episodes, all released via
  time, ~33 skipped cells). Its contribution is NOT the claim here;
  the §8 placebo does not test it (see §8).

## §8 Placebo — call-leg pairing shuffle (binding void, #86/#90/#95 style)

The placebo tests the mechanism this test claims: the two-sided
expression — specifically, that the call leg pays OFF against the
put leg IN THE SAME CELL (same underlying, same expiry, same
month). If randomly re-pairing call legs with put legs reproduces
the book's return, the pairing is not doing the work and the result
is premium-plus-calendar (put premium + call premium collected
independently), not the condor mechanism.

- **Call-leg pairing-shuffle placebo (binding).** Take the real
  book's OOS condor trade list, with each trade's put-leg net and
  call-leg net recorded separately (§2, C-7). For each of 200
  permutations (seed 42): draw a random permutation π of the OOS
  trade indices and reassign each trade's call-leg net to another
  trade — trade i keeps its own put-leg net and receives trade
  π(i)'s call-leg net. Recompute the pooled OOS return and the
  t-stat on the resulting per-trade net % series (net_i = put_net_i
  + call_net_π(i)), and the book DD from the recomputed daily
  equity curve (put-leg contribution matrix fixed, call-leg
  contribution rows permuted by π). The placebo books collect the
  same call premium in aggregate — only the PAIRING of call legs
  to put legs is shuffled, preserving the call leg's marginal
  distribution exactly. The stand-down is NOT re-simulated inside
  a permutation (the traded cells are the real book's cells); the
  risk system's decisions are not the shuffled variable.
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
  NON-BINDING diagnostic (same construction as #95 §8: n_skip =
  OOS stand-down + vol-targeting skips, n_half = OOS vol-targeting
  halves, 200 perms, seed 42, same two trigger definitions
  reported), so the comparison to #95 is preserved — but its
  triggers do not void anything here.
- **Degenerate case (pre-registered):** the pairing shuffle is
  always computable when the book trades (every traded cell has a
  call leg by construction, §2). If the book trades 0 OOS trades
  the placebo is not applicable and the verdict is the degenerate
  reading (as in #94/#95), not a void.
- **Sign clarification (pre-registered):** the return trigger is
  defined for a positive true pooled OOS return (the #86/#90/#95
  case). If the true pooled OOS return is ≤ 0, the return trigger
  is reported as not applicable — there is no positive return for
  the placebo to reproduce — and the t trigger remains the
  operative one. The t trigger applies regardless of the sign of
  the true return.
- **Diagnostic (reported, not a void trigger):** the placebo DD
  distribution (median, p5/p95) vs the real book DD — whether
  random pairings reproduce the real drawdown. If the median
  placebo DD is as shallow as the real DD, the pairing is not
  doing tail work even if the return triggers do not fire. The
  void triggers are the two return/t triggers above; the DD
  diagnostic states whether the pairing is doing tail work.
- The placebo is computed on the OOS window only, mirroring the
  gate. It runs regardless of the gate outcome.

## §9 Validation — BEFORE any signal is computed

- Data verification log (`vol_book_v3_test98/data_verification_log.md`)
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
- **V5 — Call-side availability (NEW, the mechanism's data leg).**
  Call rows present for all underlyings/years; dataset delta
  coverage for calls in +0.05..+0.35; Black-Scholes delta
  recompute spot-check on ~100 random call rows per underlying
  (same method as #84 V2: r = 0, sigma = IV, T = (expiry − date)/
  365, S = underlying close that date; PASS: median |diff| ≤ 0.02
  and p90 ≤ 0.05); and the DATA-LEVEL count of (entry, expiry)
  cells where BOTH a qualifying put pair AND a qualifying call
  pair exist (ignoring the risk system — pure selection
  availability), reported per underlying/tenor and in OOS total.
  **Block rule:** if the OOS both-legs-qualify count is < 200, the
  test BLOCKS (do not run underpowered) and the design is revisited
  — no silent substitution of a put-only cell or a different delta.
  If V5's delta spot-check fails its bar, BLOCK.
- CALENDAR ASSERTION (in-engine, before any trading numbers):
  Tenor A entry set must be 120 (entry, expiry) pairs per
  underlying, identical across the three underlyings, and identical
  to #84's pairs (verified against #84's saved trades: the 282 OOS
  + 68 history traded pairs ⊆ the calendar, difference exactly
  #84's recorded skips). Tenor B entry set must be 120 (entry,
  expiry) pairs per underlying, identical across underlyings, with
  entry_B > entry_A for every expiry (strictly later) and entry_B
  earlier than the next expiry's Tenor A entry. If any validation
  or the calendar assertion fails, STOP and report — do not run.
- PUT-LEG REPLICATION ASSERTION (in-engine, after the run, before
  the verdict is read): for Tenor A OOS cells traded by BOTH #98
  and #84, the put-leg per-full-spread net must match #84's saved
  per-trade net to the cent (max |diff| ≤ $0.005); the same check
  against #95's saved Tenor A OOS trades (per-full-spread put-leg
  net, size 1/6 there vs 1/12 here — compare net/size). If either
  replication fails, the run is INVALID — report it as a failed
  replication, not as a verdict. (The traded CELL sets will differ
  — the stand-down now runs on the condor equity curve — so the
  check covers the intersection only, and the count of #84 cells
  not traded by #98 is reported.)
- Environment: `~/workspace/.tf-venv/bin/python` with DuckDB
  installed (pyarrow is unusable on this VM — if DuckDB cannot be
  used, BLOCK, do not substitute a reader that changes the data).

## §10 Decision log

- 2026-11-30 — Test #98 spawned as the vol book's third attempt:
  the user's instruction after #95 is a DIFFERENT MECHANISM, not a
  different valve. The #94/#95 risk system is carried over as-is.
- 2026-11-30 — Mechanism chosen pre-signal: (b) iron condors —
  two-sided vol-premium expression. The put leg is #84/#95 verbatim;
  a short call vertical (30-delta short / 10-delta long, same expiry)
  is added to every cell. Rejected pre-signal: (a) tail hedge — pays
  in sharp crashes only, bleeds through the 2022 grind that sets the
  DD, and is a cost-drag design where the condor is self-financing;
  (c) regime-based sizing — a third timing knob, the exact shape the
  user ruled out, and unfalsifiable against #95's placebo; term
  structure (short front / long back) — genuinely different but
  replaces rather than extends the verified sleeve; kept as a later
  candidate if the condor fails.
- 2026-11-30 — Sizing locked: 1/12 spread per leg per cell (1
  spread-equivalent/month total) — density-preserving vs #84/#95.
  The 1/6-per-leg "overlay" reading (2× density) rejected pre-signal
  on the #89 D-1 math (mechanism confounded with size).
- 2026-11-30 — Cell rule locked: both legs must qualify or the whole
  cell is skipped; no put-only or call-only cells. The condor is ONE
  trade (C-6); commissions $5.20/full condor; condor max loss =
  max(width_put, width_call) − both credits.
- 2026-11-30 — Risk system locked as #95 verbatim (§4): stand-down
  state machine with release valve (trigger −10% / recovery −5% /
  20 trading days, re-arm rule), vol targeting (halve > 30% RV,
  skip > 45%), gross cap 150% ($15,000) on condor max loss.
  NOT re-litigated, per the task brief.
- 2026-11-30 — Book $10,000; window 2015–2024 (same as #84/#95);
  history 2015–2016, OOS 2017–2024; 9 blocks by expiry order.
- 2026-11-30 — Judging locked (§6): Protocol W + Ruler v2 at the
  BOOK level, 9 binding checks, fragility V1–V6 with condor
  adaptations; §5 temporal bars with the asset-class bar not
  adjudicated (100% options by construction) and per-underlying /
  per-tenor shares as the diversification diagnostics; §5.3 reading
  pre-registered; mechanism diagnostics (per-leg stats, put/call
  monthly correlation, failure-month comparison) reported with no
  binding bar.
- 2026-11-30 — Placebo locked (§8): call-leg pairing shuffle, 200
  perms, seed 42, the two #86/#90/#95 void triggers; the #95
  risk-system shuffle retained as a NON-BINDING diagnostic only.
  Guardrail answer pre-registered (top of this document).
- 2026-11-30 — Power arithmetic locked (§7): expected ~500–540 OOS
  condor trades; t ≥ 2.0 at n ≈ 540 needs mean/sd ≥ 0.086 vs #95's
  0.073; illustrative t ≈ 2.7 under stated assumptions, labelled
  illustrative; failure mode of the illustration stated.
- 2026-11-30 — Paper path locked (as #94/#95): a pass earns Protocol
  L second-window validation. Paper trading only after that (pass
  under ≥ 2 protocols + second window). Nothing here earns paper by
  itself.
- 2026-11-30 — No contributor-bar case arises (single-sleeve book);
  the vol sleeve's CONTRIBUTOR label from #89 stands unchanged; the
  call leg is not a separate sleeve and earns no label of its own.

## §11 Deviations

- (None at freeze. Further deviations, if any, must be added here by
  the run agent BEFORE running, or the test BLOCKS. No silent
  adjustments.)

### Pre-run clarifications (recorded before the run; mechanical
generalizations of the frozen design, not changes)

- **C-1 — Block grouping.** §5 states the blocks as "8 × 11 expiries,
  last block = the remainder", following #84's traded-expiry count
  (94). Tenor B may trade an expiry Tenor A skipped (different entry
  date, different snapshot), and call-qualification skips may drop
  expiries, so the traded-expiry count may differ from 94. The rule
  applied is the same rule: the traded OOS expiries in order, first
  8 groups of 11, last group = the remainder. If the count is 94 the
  grouping is identical to #84's. (Carried over from #94/#95.)
- **C-2 — Judged OOS equity curve vs live equity series.** The
  stand-down (§4.1) runs on the LIVE book equity series from
  inception (2015-01-02), carrying history P&L, with its running
  peak never reset at the history/OOS boundary — as §4.1 states.
  The JUDGED OOS equity curve (check 6, and the OOS return in
  check 1) starts fresh at $10,000 on the first OOS entry day, as
  in #84 — the OOS window is judged as a fresh book, per Protocol W.
  The two series serve different purposes (risk control vs judging)
  and are computed separately; the report states both. (Carried over
  from #94/#95.)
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
  stated for completeness). (Carried over from #94/#95.)
- **C-4 — RV lookback.** §4.2's "trailing 20-trading-day realised
  volatility (log close-to-close returns, annualised by √252), using
  closes ending on the entry date inclusive" is implemented as 20
  log returns from 21 closes (the entry date plus the 20 prior
  trading days). The underlying series runs from 1999, so the
  lookback is available from the first entry. (Carried over from
  #94/#95.)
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
  expiries. (Carried over from #94/#95.)
- **C-6 — The condor is one trade.** The gate's per-trade series,
  t-stat, bootstrap, blocks, HHI, episode and month/quarter shares
  are all computed on CONDORS (one net per cell), not on legs. The
  legs are separate observations only inside the §8 placebo and the
  §6 mechanism diagnostics. Counting legs as trades would double n
  and inflate the t-stat by construction; the condor-as-one-trade
  rule is the conservative reading and is fixed here pre-signal.
- **C-7 — Per-leg nets for the placebo.** Put-leg net =
  (credit_put − payoff_put − $2.60) × size; call-leg net =
  (credit_call − payoff_call − $2.60) × size. The $5.20 condor
  commission splits evenly because each leg is one 2-leg spread at
  the #84 rate. The two per-leg nets sum exactly to the condor net.
  For the placebo DD, each leg's daily contribution series is the
  intrinsic-marked leg value (credit_leg − intrinsic_leg(d) −
  $2.60) × size before expiry and the leg net after expiry — the
  same construction as #95's per-trade contribution, split by leg.
- **C-8 — Gross cap on condor max loss.** §4.3's gross is Σ over
  open condors of (condor max loss × size), condor max loss =
  max(width_put, width_call) − credit_put − credit_call per full
  condor. A leg-by-leg gross (summing both legs' max losses) would
  double-count: the two legs cannot both lose their max on the
  same expiry, so the condor max loss is the correct worst case.
- **C-9 — Placebo permutation unit.** The §8 shuffle permutes
  call-leg nets (and their daily contribution rows) across ALL OOS
  condor trades globally, not within month or underlying strata.
  This matches #95's global shuffle of skip/halve sets and tests
  the full pairing claim (same cell AND same month). A within-month
  variant was considered and rejected pre-signal: with ≤ 6 cells
  per expiry it has low permutation power, and the global shuffle
  is the stronger test of the mechanism as stated.
- **C-10 — Random condors, one seed drives the run.** The W2 random
  draws ONE seed's uniform draws for both legs of a cell (short put
  target, long put target, short call target, long call target, in
  that order) from a single `random.Random(seed)` stream, so the
  random condor is one coherent draw per cell. Seeds 42 (binding),
  1–5 (median), 7 and 123 (V6) as in #95.

## §12 Files and run procedure

- Data verification log (`vol_book_v3_test98/data_verification_log.md`)
  is written BEFORE any signal is computed (§9), including the new
  V5 call-side leg.
- Engine: `vol_book_v3_test98/run_vol_book_test98.py`, copied from
  `vol_book_v2_test95/run_vol_book_test95.py` with the §2 condor
  selection/P&L, §3 sizing, §4.3 gross, §6 random-condor baseline,
  §8 pairing-shuffle placebo, and the §9 put-leg replication
  assertions changed; the calendar, stand-down state machine, vol
  targeting, gate, fragility, and anchor code carried over. Run
  ONCE. No tuning after seeing numbers.
- Outputs (mirroring `vol_book_v2_test95/`): `vol_book_v3_test98/`
  `results/report.md`, `results/numbers.json`, trade CSVs (pooled
  OOS list + per-tenor lists, with per-leg columns), `data_verification_log.md`, engine script, `PROGRESS.md`.
- ARSENAL.md entry appended as Test #98. The index row and findings
  are the parent's job at landing — the run agent does NOT touch
  `tests_index.json` / `findings.json`, and does NOT touch the
  dashboard Space.
