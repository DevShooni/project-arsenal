# Test #95 — The vol book, second attempt: #94's design with a pre-registered stand-down release valve (two tenors + stand-down + vol targeting), one $10k book: PRE-REGISTRATION

**Status: PRE-REGISTERED 2026-11-30, frozen before any signal is computed.**
Run once, no tuning, no filter changes after seeing numbers. If any
parameter is unimplementable as written, STOP and report — do not
substitute. Deviations, if any, are recorded in §10 BEFORE running.

## Guardrail question

If this comes back positive, it rules out that engineering fixed what
standalone could not — the vol premium's failures were engineering
failures (risk, concentration), not absence of edge. If it comes back
negative on drawdown/concentration again, it rules out the book
track for this design: the vol premium cannot be engineered into
admissibility at this construction, and the book track closes for
this design.

Test #94 left this question UNANSWERED: its pre-registered
drawdown stand-down deadlocked on 2016-01-08 and the book traded 0
OOS trades — a design flaw in the risk system, not a code bug, and
not a finding about the vol premium. This test is #94's design with
ONE change — the stand-down gains a pre-registered release valve
(§4.1) — so the comparison to #94 is clean and the guardrail
question is finally answered.

## The question

The vol premium is the only family in the record with a verified
edge, and every one of its failures is an engineering failure:

- Test #84 (defined-risk vertical put spreads, SPY+QQQ+IWM pooled,
  2015–2024): **+73.23%, t = 2.20** — the only vol significance
  pass — but **DD −50.63%** and episode **59.45%**, both from one
  event: the 2022 bear market, six trades (two consecutive monthly
  entries × three tickers), −$13,061.60. It also LOST to random
  spreads (+73.23% vs +74.35% seed 42, +79.16% median).
- Test #89 (two-sleeve portfolio, trend + vol at 1/6 scale):
  **FAIL — NULL, 6/8, +40.24%, t = 2.3084, DD −30.30%**, month-close
  **35.49%** / quarter-close **55.91%** ex window-end — the same
  2022 event surviving pooling intact. The vol sleeve is a
  CONTRIBUTOR (flipping it destroys the book's t) while the trend
  sleeve is not.

#84's failures were DD and concentration, both from one grinding
bear-market episode. #89 showed pooling against a flat sleeve does
not absorb it. This test engineers the vol premium into a book and
judges the BOOK as the primary admission unit. The engineering is
threefold, each aimed at a named failure:

1. **Two expiry tenors** (entry-date diversification) — aimed at the
   concentration failure: #84 committed a whole month's position on
   one entry date per underlying; the 2022 episode was two
   consecutive entries. Two tenors stagger entries through the
   month, so a single day's vol regime never sets a whole month's
   position, and the stand-down can intervene between the first and
   second tenor's entries.
2. **Drawdown stand-down (with release valve)** — aimed at the
   drawdown failure: the 2022 loss ground on for months because the
   strategy re-entered every month into the same falling market. A
   stand-down stops new entries once the book has lost 10%, so the
   bear market cannot keep adding losing vintages. The release valve
   (§4.1) is the ONE change from #94: #94's stand-down had no
   release except equity recovery, deadlocked on 2016-01-08, and the
   book traded 0 OOS trades. The valve guarantees the book can
   always resume trading, so the risk system is tested rather than
   the test being killed by it.
3. **Vol targeting** — aimed at the tail: entering full size into
   spiking realised vol is where the tail lives. Size is halved
   above 30% annualised trailing RV and skipped above 45%.

## §1 Universe, window, capital

- Capital **$10,000**, one book, one sleeve (vol only). No
  cross-sleeve split: the whole book is the vol book.
- Window **2015-01-02 → 2024-12-31**, the same window as #84, so
  the comparison to #84 is clean. History 2015–2016, OOS
  2017–2024 (Protocol W blocks, §5). No fitted parameters anywhere.
- The fresh window is held for Protocol L validation if the book
  passes; it is not used here.

## §2 Sleeve — #84 verbatim for Tenor A, plus Tenor B

### Tenor A (primary) — #84 verbatim

Replicate test #84 exactly (see
`volatility/short_strangle/put_write_defined_risk_design.md`):

- Universe: SPY, QQQ, IWM.
- ENTRY: first trading day the NEXT monthly (third-Friday) expiry is
  ≤ 45 DTE — identical calendar construction to #84 / strangle v2 /
  #73. Holiday rule: third Friday a market holiday (2019-04-19,
  2022-04-15) → preceding Thursday per OCC rule.
- SELECTION: short leg = nearest 30-delta put (delta −0.35 to −0.25)
  by dataset delta; long leg = nearest 10-delta put (delta −0.15 to
  −0.05) by dataset delta, same expiry, strike strictly below the
  short strike. Filters bid > 0, ask > bid, IV ≤ 1.0 on BOTH legs.
  If no qualifying pair exists on an entry date, SKIP that month and
  record the skip — do not substitute another delta or a different
  width.
- FILLS: sell the short leg at the bid, buy the long leg at the ask
  (4 PM EOD snapshot; the spread cost is inside the fill). Hold to
  expiry. Payoff at expiry vs the underlying close: short payoff
  max(0, K_short − S), long payoff max(0, K_long − S); net payoff =
  short − long. Net credit = (bid_short − ask_long) × 100.
- P&L per spread: net = net credit − net payoff − commissions.
  Commissions $0.65/leg, 2 legs, entry + exit = **$2.60 per full
  spread per trade** (pre-registered per #84); fractional trades pay
  commissions pro-rata by size (§3).
- Cash settlement at intrinsic assumed; early-assignment / pin risk
  unmodelled (same limitation as #84, stated not hidden).
- DATA: `research/options_data/` (GitHub mirror
  anahatsingh-ui/options-dataset-hist): SPY/QQQ/IWM yearly Parquet
  2015–2024 + underlying prices. Mandatory filters bid > 0, ask >
  bid, IV ≤ 1.0. Parquet is read with DuckDB (pyarrow is unusable on
  this VM).

### Tenor B (new) — the second tenor

- Same monthly (third-Friday) expiries as Tenor A, same underlyings.
- ENTRY: first trading day the NEXT monthly expiry is ≤ **21 DTE**
  (same construction as Tenor A, with 21 in place of 45).
- SELECTION, filters, fills, hold-to-expiry, commissions: identical
  to Tenor A. Skip rule identical (record each skip).
- Tenor B's entry for an expiry is strictly later than Tenor A's
  entry for the same expiry (21 < 45 DTE), and strictly earlier than
  Tenor A's entry for the NEXT expiry — entries are staggered
  through the month, never coincident. The calendar assertion (§9)
  verifies this.

### Changes from #84, stated pre-signal with reasons

The vol sleeve here is #84 VERBATIM except for the four changes
below. Each is stated here, before any signal, with its reason:

1. **Second tenor (Tenor B, §2).** Reason: entry-date
   diversification against #84/#89's concentration failure (one
   entry date per underlying per month; the 2022 episode was two
   consecutive entries). Halves the capital committed on any single
   entry date; doubles the number of independent entry decisions.
2. **Drawdown stand-down (§4) — with the release valve.** Reason:
   #84/#89's drawdown failure — the 2022 loss ground on for months
   because the strategy re-entered every month into the same falling
   market. The release valve is the ONE change from #94, whose
   valve-less stand-down deadlocked on 2016-01-08 (0 OOS trades).
3. **Vol targeting (§4).** Reason: tail control — entering full size
   into spiking realised vol is where the tail lives.
4. **Gross cap 150% enforced in code (§4).** Reason: the task brief
   requires it; #84 had no gross cap (its sizing was implicit).
   The cap is a safety bound on worst-case open loss, not a sizing
   choice.

## §3 Sizing — density-preserving (the #89 D-1 lesson)

#84's density: 3 spreads/month (1 per underlying) on $30k pooled
capital = **1 spread per $10k of capital per month**. This test's
book is $10,000, so the density-preserving monthly spread capacity
is **1 spread-equivalent per month TOTAL**, split equally across the
6 cells (3 underlyings × 2 tenors):

- **1/6 spread per cell per month** (per underlying per tenor).
- Per-trade net = (net credit − net payoff) × size − $2.60 × size,
  where size = 1/6 (or 1/12 after a vol-targeting halve, §4).
- The spread's max loss ((strike width − net credit) × 100 × size)
  is the risk unit and is recorded per trade.
- No leverage, no scaling by premium, no additional contracts.
- Fractional spreads are legitimate in a backtest (the trend sleeve
  already trades fractional futures positions; #89's vol sleeve
  traded 1/6 spreads).

**Rejected alternative (recorded pre-signal):** the literal reading —
1 spread per underlying per month (3 spread-equivalents/month on
$10k) — runs the book at 3× #84's spreads-per-dollar density and is
rejected on the numbers: #84's 2022 episode (−$13,061.60 on $30k =
43.5%) would be ≈ −130% of the $10k book. The book would be ruined
by a sizing artifact, and the guardrail question would become
unanswerable — the same math as #89's Deviation D-1. The
density-preserving choice keeps the book's % economics directly
comparable to #84's % economics, so the ONLY differences from #84
are the tenor split and the risk system — which is exactly what this
test isolates.

## §4 Risk system — stand-down, vol targeting, gross cap

All three operate on information available at the entry date (no
look-ahead). All thresholds are fixed here, pre-signal.

### 4.1 Drawdown stand-down — state machine with release valve (THE ONE CHANGE FROM #94)

#94's §4.1 is REPLACED in full by the state machine below. This is
the ONLY design change from #94; everything else in this document
is #94 verbatim. The change is prescribed in the test brief, not
fitted to #94's outcome: the trigger (−10%), the recovery line
(−5%), and the 20-trading-day release are fixed here, before any
signal, and no value was chosen from #94's numbers.

- Driven by the book's **daily equity curve** (intrinsic marking, as
  in #84 — a LOWER BOUND on the true mark-to-market drawdown, same
  caveat, stated not hidden). The running peak starts at book
  inception (2015-01-02) and ratchets up; it is NOT reset at the
  history/OOS boundary — the stand-down state carries across it,
  as a live risk system would.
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
- **Counting convention (fixed here, pre-signal):** "20 trading days
  have elapsed since the stand-down triggered" means the current
  trading day's index in the simulation's trading-day list (SPY
  trading days, 2015-01-02 → 2024-12-31) minus the trigger day's
  index is ≥ 20. The trigger day counts as day 0. The release is
  evaluated at each entry decision on the same daily cadence as the
  trigger (the entry day's 4 PM close is available, as in #84's
  fills).
- The stand-down blocks NEW entries only. Open positions are held
  to expiry — never force-closed by the stand-down.
- Every stand-down episode is recorded: start date, end date,
  release reason ((a) recovery or (b) time), trough drawdown,
  entries skipped. The stand-down check at an entry date uses the
  equity-curve value on that date (4 PM snapshot — the entry day's
  close is available, as in #84's fills).

### 4.2 Vol targeting

- At each entry, compute the underlying's trailing **20-trading-day
  realised volatility** (log close-to-close returns, annualised by
  √252), using closes ending on the entry date inclusive (the entry
  day's close is available at the 4 PM snapshot). Computed
  per-underlying, from the underlying price series (which runs from
  1999, so the lookback is available from the first entry).
- **RV > 30% annualised → HALVE** that cell's size for that entry
  (1/6 → 1/12 spread).
- **RV > 45% annualised → SKIP** that cell's entry entirely (record
  as a vol-targeting skip).
- Thresholds: 30% is ~2× the long-run SPY realised vol (~15–18%);
  45% is crisis-level. Both are standard magnitudes, fixed
  pre-signal, not tuned to any window.

### 4.3 Gross cap 150%, enforced in code

- Book capital $10,000 → cap **$15,000**.
- Gross = Σ over open spreads of (max loss × size). At each entry,
  before trading, compute current open worst-case + the new spreads'
  worst-case. If it would exceed $15,000, scale the new entry down
  pro-rata so the total equals $15,000; if the remaining headroom is
  ≤ 0, skip the entry and record it as a cap-skip.
- Report the realised max gross and the number of entries scaled or
  skipped by the cap. Expected: with 1/6-size cells and ~9 open
  vintages, worst-case runs ~$2,400, so the cap should rarely bind
  — but it is enforced, and the count is reported either way.

## §5 Monthly alignment, book equity, blocks

- The book's equity curve is DAILY on $10,000: the sum of the
  intrinsic-marked spread values (as in #84): a spread's P&L is
  recognised at expiry (credit − payoff − commissions); intra-month
  the open spread contributes its worst-case loss to the gross (§4.3)
  but its intrinsic-marked value to the equity curve. The book's max
  drawdown is computed on this daily curve — a LOWER BOUND on the
  true mark-to-market drawdown, same caveat as #84.
- Monthly P&L = calendar-month change in book equity. The 120 months
  2015-01 → 2024-12 are the book's return series.
- Protocol W blocks (9), chronological, by expiry order over the
  traded OOS expiries (as in #84: 8 × 11 expiries, last block 6 —
  the two fully-skipped expiries drop out of the traded-expiry
  list): each block pools both tenors and all three underlyings.
  A block is positive if its net P&L > 0. Check 8 needs ≥ 5/9.
- Per-trade records: EVERY trade records net $ and net % = net $ /
  $10,000 (the book's capital), gross $, entry/exit dates, tenor tag,
  underlying tag, size. The pooled per-trade series is the basis of
  check 9 (t-stat) and the bootstrap CI. (The t-stat is invariant to
  the choice of common denominator, since mean and sd scale together;
  $10,000 is the book's capital, so the sum of per-trade net %
  equals the book's total return.)
- Expected pooled OOS trade count: 96 expiries × 3 underlyings × 2
  tenors = 576 cells, minus skips (no-qualifying-pair, stand-down,
  vol-targeting, cap) — expected ~500. Well above the 150-trade
  power line (§6), so a fail is NULL, not INCONCLUSIVE.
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
this test. A book pass does not admit any sleeve alone (there is one
sleeve here, and it is already a labelled CONTRIBUTOR from #89 —
portfolio-only, never alone — which this test does not change).

| # | Check | Book definition (frozen) |
|---|-------|--------------------------|
| 1 | Pooled return > 0% | Book return on $10,000 over the OOS window 2017–2024 > 0% |
| 2 | Beats random | Real book return > combined random, seed 42 matched; 5-seed median also reported. Random = #84's random-delta spreads verbatim (short target ~ U(−0.50, −0.10), long target ~ U(−0.20, −0.02), nearest by dataset delta, long strike strictly below short, same filters), extended to both tenors, MATCHED on the real book's traded cells (same entry/expiry/tenor/underlying, same sizes including vol-targeting halves — sizes are RV-driven and selection-independent), same commissions. The random does NOT run its own stand-down: it trades exactly the cells the real book traded, so check 2 isolates the SELECTION given the engineering. One seed drives the run. Seeds: 42 binding; 1–5 for the median; 7 and 123 for the V6 fragility median |
| 3 | Beats benchmark | NON-BINDING. Cash, 0% (the vol sleeve's benchmark per ruler §3). Reported, never a fail on its own |
| 4 | Avg gross/trade > cost | Avg net $/trade > 0 (spread + commissions inside net, #84's W4 adaptation) |
| 5 | ≥ 30 pooled trades | Pooled OOS trade list ≥ 30 |
| 6 | Max drawdown ≤ 15% | On the daily book equity curve (§5); intrinsic-marking lower-bound caveat applies |
| 7 | Concentration | HHI ≤ 0.08 AND largest month-close share ≤ 25% AND largest quarter-close share ≤ 40%, all computed on the POOLED OOS trade list (both tenors, all underlyings), ex window-end forced closes (none exist, §5); denominator guard §2.2 ($500 on $10,000); marginal-exceedance adjudication §2.3 (≤ 5pp over the bar within the guarded §5.4 anchor ≤ p95 does not fail; > 5pp fails regardless). Literal C10 (largest episode share, maximal simultaneously-open sets across BOTH tenors and all underlyings) reported as a diagnostic with its per-tenor/per-underlying breakdown |
| 8 | Blocks ≥ 5/9 | §5 block structure; block positive iff net P&L > 0 |
| 9 | Significance | **t ≥ 2.0 on the mean per-trade NET return, binding and primary.** t = mean / (sd / √n) on the pooled per-trade net % series (net $ / $10,000), sample sd (ddof=1), n = pooled OOS trades. Bootstrap 95% CI on the mean per-trade net return (10,000 resamples, seed 42) reported alongside, not binding |

- Power rule (ruler §5): ≥ 150 pooled OOS trades → powered, fail =
  NULL; < 150 → INCONCLUSIVE. Expected ~500 trades: a fail is NULL.
- Fragility F over V1–V6 (ruler §4, V4 tightened: HHI ≤ 0.06,
  month ≤ 20%, quarter ≤ 32%). Book adaptations, frozen:
  V1 cost stress — extra $30 per full-spread-equivalent (per-trade
  extra = $30 × size); V2 half costs — commissions $1.30 per full
  spread (per-trade extra = −$1.30 × size); V3 DD limit 25%;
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
- **No contributor-bar case arises**: this is a single-sleeve book,
  so there is no second sleeve to test as a contributor. The vol
  sleeve's CONTRIBUTOR label from #89 stands unchanged.
- Reading the result (§5.3 of `design/positive_control.md`,
  adapted — this is a test, not a control, so there is no control
  VOID; the verdict is per ruler §6, subject to the §8 placebo):
  - Fail on return or t → the book hypothesis shows no edge in this
    window; the book is NULL. The engineering did not create a
    passing book.
  - Fail on DD and/or concentration again (the #84/#89 failures) →
    the guardrail answer: the vol premium cannot be engineered into
    admissibility at this construction; the book track closes for
    this design.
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

## §7 Priors (stated before running)

- The vol premium's % economics at #84's density are known (+73.23%
  OOS, t = 2.20, DD −50.63%, episode 59.45%). The tenor split alone
  should change the % return only modestly (Tenor B is a new 21-DTE
  draw from the same premium); the risk system is where the
  difference must come from.
- The stand-down should cut the 2022 drawdown sharply IF the
  intrinsic-marked equity curve falls 10% before the worst entries:
  in 2022 the book's equity fell steadily from January, so the
  trigger should fire in the first half of 2022 and block the
  later, worst entries. Whether it fires early enough to bring DD
  under 15% is the open question — the 2022 episode's first two
  entries alone lost ~43% of #84's capital at full density, and at
  this book's density the same two entries are ~14.5% of the book,
  so even a perfectly timed stand-down may not save the DD bar if
  the first entries land before the trigger. No directional prior
  on the verdict.
- #94's lesson, carried forward (not a prior on this test's
  numbers): the valve-less stand-down triggered on 2016-01-08, the
  book's drawdown troughed at −14.37% (2016-02-11), and the equity
  froze at −11.86% of peak with no open positions left — the
  recovery line could never be reached. The release valve (§4.1)
  exists so that this failure mode cannot recur: a stand-down in
  this test releases after at most 20 trading days regardless of
  equity. The 73 history trades #94 did make (−5.33%, t = −1.38)
  are reported, not judged, and no number from them was used to
  set any threshold here.
- Vol targeting should trim the Mar-2020-type entries (RV spiked
  above 45% in March 2020) but cannot save the Feb-2020 entries
  (RV was low when they were placed). Its effect is expected to be
  small in this window.
- Beats-random is expected to FAIL again: #84 lost to random on
  both seed 42 and the median, and nothing in the engineering
  changes the selection. If the book passes everything else but
  fails check 2, that is the #84 finding reproduced at book level —
  the selection carries no edge over random spreads, and the book's
  return is the premium plus the risk system.

## §8 Placebo — risk-system shuffle (binding void, #86/#90 style)

The placebo tests the mechanism this test claims: the risk system
(stand-down + vol targeting). If random skip/halve months reproduce
the book's return, the risk system's TIMING is not doing the work
and the result is premium-plus-calendar, not engineering.

- **Risk-system shuffle placebo (binding).** Take the real book's
  OOS trade list. Let n_skip = the number of OOS cells skipped by
  the stand-down plus the number skipped by vol targeting
  (RV > 45%), and n_half = the number of OOS cells halved by vol
  targeting (30% < RV ≤ 45%). For each of 200 permutations
  (seed 42): draw a random subset of n_skip cells from the real
  book's TRADED OOS cells to skip, and a random subset of n_half
  cells from the remaining traded cells to halve (size 1/6 → 1/12);
  recompute the pooled OOS return and the t-stat on the resulting
  per-trade net % series. The placebo books trade the real
  selections on the non-skipped cells — only the risk system's
  entry-level decisions (which cells are skipped, which are halved)
  are shuffled, preserving their counts. The stand-down is NOT
  re-simulated inside a permutation (the skip pattern IS the
  shuffled variable); vol-targeting halves are shuffled as a set,
  not re-derived from RV.
- **VOID if** the median placebo pooled OOS return is ≥ 50% of the
  true pooled OOS return, **or** the placebo t ≥ 2.0 in ≥ 5% of
  permutations. A void is neither a pass nor a fail — the test is
  discarded as an artefact, per #86 §6.4 and #90 §7.5. The void
  supersedes the gate verdict (the #90 precedent: gate 7/9 + placebo
  fires → VOID, not FAIL).
- **Degenerate case (pre-registered):** if the risk system never
  engages (n_skip + n_half < 5), the placebo is not computable and
  is reported as "not applicable — risk system never engaged"; the
  verdict is then the gate verdict alone. If it engages only a few
  times, the placebo runs and its low power is noted in the report.
- **Sign clarification (pre-registered):** the return trigger is
  defined for a positive true pooled OOS return (the #86/#90 case).
  If the true pooled OOS return is ≤ 0, the return trigger is
  reported as not applicable — there is no positive return for the
  placebo to reproduce — and the t trigger remains the operative
  one. The t trigger applies regardless of the sign of the true
  return.
- **Diagnostic (reported, not a void trigger):** the placebo DD
  distribution (median, p5/p95) vs the real book DD — whether
  random skips reproduce the real drawdown. The void triggers are
  the two return/t triggers above; the DD diagnostic states whether
  the risk system is doing tail work even when the return triggers
  do not fire.
- The placebo is computed on the OOS window only, mirroring the
  gate. It runs regardless of the gate outcome.

## §9 Validation — BEFORE any signal is computed

- Data verification log (`vol_book_v2_test95/data_verification_log.md`)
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
- Environment: `~/workspace/.tf-venv/bin/python` with DuckDB
  installed (pyarrow is unusable on this VM — if DuckDB cannot be
  used, BLOCK, do not substitute a reader that changes the data).

## §10 Decision log

- 2026-11-30 — Test #94 spawned as the pivot test: the book is the
  admission unit; the vol premium is engineered, not re-selected.
- 2026-11-30 — Sleeve locked: #84 verbatim for Tenor A; Tenor B
  (21-DTE, same expiries/selection/fills) added for entry-date
  diversification. Capital split 1/6 spread per cell per month —
  density-preserving vs #84 (1 spread per $10k/month); the literal
  1-spread-per-underlying reading (3× density, 2022 episode ≈
  −130% of book) rejected pre-signal on the #89 D-1 math.
- 2026-11-30 — Risk system locked: stand-down trigger −10% /
  recovery −5% on the daily intrinsic-marked book equity curve,
  blocks new entries only, latched on new crossings; vol targeting
  trailing-20d RV per underlying, halve above 30%, skip above 45%;
  gross cap 150% ($15,000) enforced in code at entry with pro-rata
  scaling.
- 2026-11-30 — Book $10,000; window 2015–2024 (same as #84);
  history 2015–2016, OOS 2017–2024; 9 blocks by expiry order.
- 2026-11-30 — Judging locked (§6): Protocol W + Ruler v2 at the
  BOOK level, 9 binding checks, fragility V1–V6 with book
  adaptations; §5 temporal bars with the asset-class bar not
  adjudicated (100% options by construction) and per-underlying /
  per-tenor shares as the diversification diagnostics; §5.3 reading
  pre-registered.
- 2026-11-30 — Placebo locked (§8): risk-system shuffle, 200 perms,
  seed 42, the two #86/#90 void triggers; degenerate case
  (risk system never engages) pre-registered as not-applicable.
- 2026-11-30 — Paper path locked: a pass earns Protocol L
  second-window validation. Paper trading only after that (pass
  under ≥ 2 protocols + second window). Nothing here earns paper by
  itself.
- 2026-11-30 — No contributor-bar case arises (single-sleeve book);
  the vol sleeve's CONTRIBUTOR label from #89 stands unchanged.
- 2026-11-30 — Test #95 spawned as #94's second attempt: #94's
  design carried verbatim with ONE change — the §4.1 stand-down
  gains a pre-registered release valve (release on recovery to
  within −5% of peak OR 20 trading days elapsed since trigger,
  whichever comes first; re-arm rule disarms the trigger until
  drawdown recovers above −10% of peak). Reason: #94's valve-less
  stand-down deadlocked on 2016-01-08 (equity froze at −11.86% of
  peak with no open positions, recovery line unreachable, 0 OOS
  trades), leaving the guardrail question unanswered. The valve's
  values (−10% trigger, −5% recovery, 20 trading days) are
  prescribed in the task brief, not fitted to #94's numbers; the
  counting convention (trigger day = day 0, trading-day index
  difference ≥ 20) is fixed in §4.1 pre-signal.
- 2026-11-30 — Clarifications C-1–C-5 carried over unchanged from
  #94 (recorded pre-signal there; same calendar, same data, same
  engine base). No new clarification beyond §4.1's counting
  convention.
- 2026-11-30 — Paper path locked (as #94): a pass earns Protocol L
  second-window validation. Paper trading only after that (pass
  under ≥ 2 protocols + second window). Nothing here earns paper by
  itself.

## §11 Deviations

- (None at freeze. Further deviations, if any, must be added here by
  the run agent BEFORE running, or the test BLOCKS. No silent
  adjustments.)
- **D-1 — Latent report-rendering bug in the inherited engine,
  fixed BEFORE the run completed (recorded here before the re-run;
  no trading numbers had been seen — the first run attempt died in
  report formatting with a `KeyError: 'return_pct'` and printed
  nothing but a traceback).** #94's engine, inherited verbatim,
  builds the fragility table from the raw `frag` dict, whose values
  carry no top-level `return_pct` / `t_stat` / `failing_checks`
  keys — those live in `result["fragility"]`. #94 never executed
  that line (degenerate path, 0 OOS trades), so the bug was latent.
  Fix: `frag_rows` iterates over `result["fragility"].items()`
  instead of `frag.items()`, reading the already-computed values.
  No computation, threshold, or selection changed; this is a
  rendering fix only.
- **D-2 — Second latent bug in the inherited engine, fixed BEFORE
  the run completed (recorded here before the re-run; no trading
  numbers had been seen — the second run attempt died in the final
  print block with a `KeyError: 'n_oos_by_tenor'` and printed
  nothing but a traceback).** #94's engine final `print` reads
  `result["n_oos_by_tenor"]`; the result dict defines the key as
  `n_oos_trades_by_tenor`. Same latent class as D-1 (never executed
  in #94, degenerate path). Fix: the key name corrected to
  `n_oos_trades_by_tenor`. Rendering/printing fix only; no
  computation, threshold, or selection changed.
- Clarifications C-1–C-5 below are carried over unchanged from #94,
  where they were recorded before #94's run (mechanical
  generalizations of the frozen design, not changes); they apply
  identically here because the calendar, data, and engine base are
  unchanged. The release-valve counting convention is in §4.1, not
  a clarification.

### Pre-run clarifications (recorded before the run; mechanical
generalizations of the frozen design, not changes)

- **C-1 — Block grouping.** §5 states the blocks as "8 × 11 expiries,
  last block 6 — the two fully-skipped expiries drop out of the
  traded-expiry list", following #84's traded-expiry count (94).
  Tenor B may trade an expiry Tenor A skipped (different entry date,
  different snapshot), so the traded-expiry count may exceed 94. The
  rule applied is the same rule: the traded OOS expiries in order,
  first 8 groups of 11, last group = the remainder. If the count is
  94 the grouping is identical to #84's.
- **C-2 — Judged OOS equity curve vs live equity series.** The
  stand-down (§4.1) runs on the LIVE book equity series from
  inception (2015-01-02), carrying history P&L, with its running
  peak never reset at the history/OOS boundary — as §4.1 states.
  The JUDGED OOS equity curve (check 6, and the OOS return in
  check 1) starts fresh at $10,000 on the first OOS entry day, as
  in #84 — the OOS window is judged as a fresh book, per Protocol W.
  The two series serve different purposes (risk control vs judging)
  and are computed separately; the report states both.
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
  stated for completeness).
- **C-4 — RV lookback.** §4.2's "trailing 20-trading-day realised
  volatility (log close-to-close returns, annualised by √252), using
  closes ending on the entry date inclusive" is implemented as 20
  log returns from 21 closes (the entry date plus the 20 prior
  trading days). The underlying series runs from 1999, so the
  lookback is available from the first entry.
- **C-5 — Jan-2015 ordering exemption (recorded before the run, after
  the first run attempt died on the calendar assertion with NO signal
  computed).** The strict-ordering check (entry_B > entry_A for every
  expiry) fails for the 2015-01-16 expiry only: both true entry dates
  fall in Dec 2014, outside the 2015-01-01–truncated trading-day list,
  so both collapse to the window's first trading day, 2015-01-02.
  This is a window-boundary artifact, not a calendar violation — the
  2015-01-16 expiry is absent from the options dataset for all three
  underlyings (V4), so the cell is a recorded skip for both tenors
  regardless of the entry date, exactly as in #84 (whose Jan-2015
  skip is also dated 2015-01-02). The ordering check is therefore
  applied to the other 119 expiries; the Jan-2015 pair is exempted
  from the strict inequality only. The 120-pair counts and the
  cross-underlying identity are still asserted for all expiries.

## §12 Files and run procedure

- Data verification log (`vol_book_v2_test95/data_verification_log.md`)
  is written BEFORE any signal is computed (§9).
- Engine: `vol_book_v2_test95/run_vol_book_test95.py`, copied from
  `vol_book_test94/run_vol_book_test94.py` with ONLY the stand-down
  logic changed (§4.1 state machine), plus test-number/path
  identifiers. Run ONCE. No tuning after seeing numbers.
- Outputs (mirroring `portfolio_test89/`): `vol_book_v2_test95/`
  `results/report.md`, `results/numbers.json`, trade CSVs (pooled
  OOS list + per-tenor lists), `data_verification_log.md`, engine
  script, `PROGRESS.md`.
- ARSENAL.md entry appended as Test #95. The index row and findings
  are the parent's job at landing — the run agent does NOT touch
  `tests_index.json` / `findings.json`, and does NOT touch the
  dashboard Space.
