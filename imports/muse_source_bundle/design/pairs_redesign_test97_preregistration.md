# Pairs redesign — Test #97 pre-registration

**Status: FROZEN 2026-11-30. No signal has been computed under this document.
Nothing here was tuned on numbers, because there are no numbers yet.**

**Design-only session:** this session drafts and freezes the design and writes
the data verification log. No engine is built, no signal is computed, no run
happens here. The run happens later, after user approval, from this frozen
design.

## Guardrail — one sentence

**If this comes back positive, it rules out that the pairs failure was the
screen — a one-window ADF/Johansen reading selecting non-persistent
cointegration — rather than pairs being structurally dead. If it fails or
voids, pairs closes.** A powered negative closes pairs as a lens: the
persistence + half-life screen is the redesign #92's report named, and
there is no further screen change queued behind it.

## 0. Context — what this test is and is not

**What it is.** One test: #92's broad, walk-forward book of cointegrated
pairs on the S&P 500 panel, with ONE change — the formation screen.
A pair must now show persistence (pass the cointegration screen on two
consecutive formation windows) and a tradeable spread half-life (inside a
pre-registered band). Judged under Protocol W + Ruler v2 (9 binding
checks, §5 temporal bars, §5.4 block-shuffle anchor, §5.3 compound rule,
fragility F), PLUS a pair-assignment-shuffle placebo (§6.5) with
pre-registered void triggers.

**What it is not.**

- Not a re-test of #92 at a different lag, z-window, or threshold. The
  trading machinery (z entry/exit, max hold, sizing, gross cap, costs)
  is #92 verbatim. The ONLY change is the screen.
- Not a re-test of BTC–ETH or AAPL–MSFT as standalone pairs. Those two
  pairs are NOT traded here as standalone pairs; they may appear inside
  the book only if the formation screen selects them among 50,086
  candidate pairs, and no pair is ever judged on its own. The single-pair
  verdicts stand, and #92's VOID stands.
- Not an ARGUS variant. No HMM governor, no Sharpe meta-allocator, no
  Kelly sizing, no vol targeting, no drawdown stand-down. Fixed
  equal-weight per-pair notional only.

## 1. Lessons carried from #92 (read before the run)

From `pairs_test92/results/report.md` + `numbers.json` (2026-11-30):

1. **The cointegration screen is anti-informative.** Screened pairs
   lose −2.87% while random pairs make +0.66% (median) through the
   identical machinery; the real book sits at the 21st percentile of
   the pair-assignment-shuffle placebo. In-sample cointegration
   selects pairs that mean-revert LESS out-of-sample than random
   pairs. This test answers that finding with §3.5 (persistence) and
   §3.6 (half-life): a one-window reading is no longer enough, and a
   spread that cannot revert inside the hold window is no longer
   traded.
2. **Spreads rarely revert inside the hold.** 79% of #92's 3,225
   trades exit on max-hold (20 bars), not on z-cross-0 — the same
   signature as the fitted pairs. The half-life filter (§3.6) is the
   direct answer: its upper bound equals the max hold, by design.
3. **The screen was not the binding constraint in #92.** The ADF
   pre-screen saturated at the 500-pair cap every block; Johansen
   rank-1 admitted 182–440 per block; the agreement screen removed
   only 4–33%. Cointegrated pairs (by that screen) are plentiful;
   they just do not make money. The redesign therefore ADDS screens
   rather than loosening any: the final set is the intersection of
   #92's screen with persistence and half-life, so the book can only
   shrink — §6.3 states the power consequences of that shrinkage
   before any formation runs.
4. **The hedge-ratio finding stands.** #92's dual-estimator agreement
   screen is carried verbatim (§3.4); the persistence halves apply
   the same agreement check on each half (§3.5).
5. **Concentration was not adjudicable in #92** (|pooled| $287 <
   $500 denominator guard). No lesson is drawn from it either way.

## 2. Universe and data — reused from #92/#88, not re-discovered

- **Universe: #92's 317-name qualified set** — S&P 500 constituents
  as of 2010-01-01 (frozen roster, `factor_breadth/data/roster2010.json`),
  with valid Yahoo prices (≥ 252 bars, first bar ≤ 2010-12-31) AND entry
  market cap ≥ $1B at 2010-01-01. The 317 list is #92's reproduced
  list (same 18 excluded names — listed in the data verification
  log). It is NOT re-derived in this test; the run reuses #92's
  verified panel.
- **Prices:** Yahoo daily closes from `factor_breadth/prices/` (335
  names + SPY), raw `Close` only, never adjusted close (round-11 rule).
  No new price fetch: the cached series cover 2009-12-01 → 2026-11-27.
  **If a cached series is corrupt or unreadable at run time, the run is
  BLOCKED on that name's exclusion only if the panel stays ≥ 300 names;
  below 300 the run is BLOCKED entirely** (same minimum as #88 §2.1
  and #92 §2).
- **Calendar:** the master calendar is the union of all series' trading
  days, exactly as #88's `load_prices` builds it (reused verbatim).
  Each name's series is reindexed to it; missing bars are NaN.
- **Delisting rule (frozen):** a name that stops trading is exited at
  its last available close; a trade open when either leg's price goes
  missing is closed at the last date both legs have prices, recorded
  as a delisting exit. No post-delisting price is fabricated. Names are
  never replaced after delisting.
- **Sectors:** GICS sector from the frozen 2010 roster, for the §5
  largest-sector bar only. No sector is excluded from formation.
- **Capital:** $10,000, single book. Costs 0.05% round-trip on traded
  notional (Protocol W realistic equities cost), charged in full at
  entry on the pair notional.

## 3. Pair formation — the rules, fixed before running

Formation is walk-forward: at the start of each of the 9 OOS blocks,
the book is re-formed from data strictly before the block. A pair
formed for block k trades only inside block k; positions open at a
block's last bar are force-closed at that bar's close.

### 3.1 Formation window

**Trailing 504 trading days (≈ 2 years) ending at the block start.**
Fixed length, not expanding — carried verbatim from #92 §3.1. A pair
is eligible only if both names have complete (non-NaN) closes over
the whole 504-bar window and non-zero return variance in it.

### 3.2 Stage 1 — Engle–Granger pre-screen (computational screen)

Carried verbatim from #92 §3.2. For every unordered eligible pair
{a, b} (317 choose 2 = 50,086 pairs), OLS of log P on log P with
intercept in BOTH orientations; the pair's screen statistic is the
MORE NEGATIVE of the two ADF t-stats. Keep pairs with **ADF t-stat <
−3.34** (the MacKinnon 5% Engle–Granger critical value for 2
variables). If more than 500 pairs pass, keep the **500 most
negative** t-stats. This stage is a computational screen only — it
admits nothing to the book.

### 3.3 Stage 2 — Johansen cointegration test (the admission test)

Carried verbatim from #92 §3.3. On the shortlist, Johansen
(`statsmodels` `coint_johansen`, det_order=0, k_ar_diff=1).
**Orientation (fixed): leg 1 is the alphabetically-first ticker of
the pair, leg 2 the other.** Rank by the **standard sequential trace
test at 99%**: rank 0 if the r=0 trace stat does not exceed its 99%
critical value; else rank 1 if the r≤1 stat does not exceed its 99%
cv; else rank 2. **Admit only rank 1.** β from the first
cointegrating vector, normalised so the coefficient on log(P1) is 1;
spread = log(P1) − β·log(P2). **Rank 0, rank 2, or β ≤ 0 → not
tradeable.** Johansen failures (singular matrices etc.) → rank 0.

### 3.4 Stage 3 — dual-estimator agreement screen (the stability treatment)

Carried verbatim from #92 §3.4. For each Johansen-admitted pair,
compute the Stage-1 OLS β (the slope of log P1 on log P2). Require

    |β_Johansen − β_OLS| / max(|β_Johansen|, |β_OLS|) ≤ 0.50

i.e. the two estimators agree within a factor of 2. A pair whose
hedge ratio is estimator-dependent is not traded at any size.

### 3.5 Stage 4 — NEW: persistence screen (K = 2 consecutive formation windows)

**K = 2, window step 252 trading days (≈ 1 year).** The two
consecutive formation windows are the non-overlapping halves of the
504-bar formation window:

- H1 = bars [start−504, start−252)
- H2 = bars [start−252, start)

A pair that passes Stages 1–3 on the full 504-bar window must ALSO
pass Stages 1–3 on H1 AND on H2 — each half with its own ADF
t-stats, its own Johansen rank-1 test at 99%, its own β_J and β_OLS,
and its own agreement check (same thresholds: ADF t < −3.34,
Johansen rank 1 at 99%, agreement ≤ 0.50). **Same thresholds on both
halves, stated pre-signal.** The ADF critical value −3.34 is NOT
adjusted for the shorter (252-bar) windows — stated simplification,
recorded here so it cannot be revisited after seeing which pairs it
keeps.

Why halves, not consecutive block formations: the two halves lie
inside the 504-bar formation window, so both are available for EVERY
block including block 0 (H1 = bars [96, 348), H2 = bars [348, 600)
for block 0 — both inside the 600-bar initial history). No block
needs a special case, and no extra history is needed. The halves are
non-overlapping, so passing both is a genuine two-window
requirement, not an artifact of overlapping data.

The persistence check applies ONLY to full-window survivors (≤ 440
per block in #92), so the 500-pair Stage-1 cap never binds inside
it, and compute is bounded (≈ 440 pairs × 2 halves × 9 blocks
Johansen tests). A pair failing either half is not traded, whatever
its full-window statistics.

### 3.6 Stage 5 — NEW: spread half-life filter (band 2–20 bars)

On the full-window spread S_t = log(P1) − β_J·log(P2), with β_J from
the full-window Johansen (§3.3), over the trailing 504-bar formation
window, fit OLS:

    S_t = α + ρ·S_{t−1} + ε_t        (503 transitions)

Half-life HL = −ln(2) / ln(ρ) bars, defined only for 0 < ρ < 1.
Require **2 ≤ HL ≤ 20 bars**. Reject otherwise, including every
degenerate case: spread std < 1e-8, fit failure, ρ ≤ 0, ρ ≥ 1.

Justification, stated pre-signal (no half-life has been computed):

- **HL > 20 bars:** the spread is unlikely to revert within the
  20-bar max hold — #92's failure signature (79% of trades exit on
  max-hold, not on reversion). A pair whose half-life exceeds the
  hold cannot, on average, produce a z-cross exit. The upper bound
  equals the max hold by design.
- **HL < 2 bars:** the spread reverts faster than the daily-close
  entry/exit rule can capture — the z-signal at the close is stale
  by the next close — and very short half-lives are estimation noise
  on a near-white-noise spread.

The band is set before any half-life is computed and is not moved
after seeing how many pairs it keeps.

### 3.7 Stage 6 — disjoint book, max 50 pairs

Carried verbatim from #92 §3.5, applied to the survivors of Stages
1–5. Sort survivors by full-window Johansen trace r=0 statistic,
descending. Greedy take: a pair enters the book only if **neither
name is already in the book**. Cap **50 pairs**. If a formation
yields fewer than 50 (including zero), the book is whatever it
yields — including an empty book, in which case the block stands
aside at 0 trades. **No minimum book size is imposed and no
threshold is loosened to fill the book.**

Screen order note: the final set is the intersection of the
full-window screen (§§3.2–3.4), the persistence screen (§3.5), and
the half-life filter (§3.6). The order above is presentational —
persistence and half-life are AND conditions, so ordering cannot
change the final set. The disjoint-book greedy order stays the
full-window trace statistic (as #92).

### 3.8 Sector matching

**None.** Carried verbatim from #92 §3.6. Pairs are selected purely
by the statistical screen across the whole 317-name universe,
cross-sector included. Sector composition is policed instead by the
§5 largest-sector bar (≤ 50% of pooled net P&L, dollar-weighted
attribution, §5). The sector mix of each formed book is reported as
a diagnostic.

## 4. Trading — entry, exit, sizing (fixed before running, #92 verbatim)

- **Spread:** spread = log(P1) − β·log(P2), β frozen at formation
  for the block (the full-window Johansen β from §3.3, NOT the halves'
  βs — the halves' βs are used only inside the persistence screen).
  Recomputed at each block start with the new β.
- **z-score:** z = (spread − trailing-100-bar mean) / trailing-100-bar
  std, trailing only (bars ≤ t, including bars before the block start
  under the new β). If the trailing std < 1e-8, no entry.
- **Entry:** at the close when |z| > 2.0. z > +2 → short spread
  (short leg 1, long leg 2); z < −2 → long spread (long leg 1, short
  leg 2). One position per pair at a time; re-entry allowed after an
  exit. Multiple pairs trade concurrently.
- **Exit:** at the close when z crosses 0 in the trade's favour
  (long spread: z ≥ 0; short spread: z ≤ 0) or at **max hold 20 bars**,
  whichever comes first. Positions open at a block's last bar are
  force-closed at that bar's close. Positions open at the window end
  (2026-11-27) are force-closed at the final close.
- **Sizing (hedge-ratio-weighted dollars):** per-pair notional at
  block start = $10,000 / N_formed (N_formed = pairs in that block's
  book, ≤ 50). Leg dollars: leg 1 = notional / (1 + β), leg 2 =
  notional · β / (1 + β). Gross exposure is ≤ $10,000 = 100% by
  construction (one position per pair at a time), inside the 150%
  gross cap — the cap is enforced by construction and verified in
  the run log.
- **P&L:** per-trade gross $ = direction · (w1·ΔlnP1 − w2·ΔlnP2),
  log returns from entry close to exit close. Net $ = gross $ −
  0.05% × notional (full round-trip cost at entry). Per-trade net %
  = net $ / notional. Every trade records entry/exit dates, pair,
  leg tickers, β, direction, notional, leg dollars, gross $, net $,
  net %, exit reason (z-cross / max-hold / block-end force-close /
  window-end force-close / delisting).
- **No performance-based sizing anywhere.** No Kelly, no trailing
  scaling, no vol targeting, no stand-down. Book size N_formed is
  set by the formation screen — a state variable — never by the
  book's own recent P&L.

## 5. Temporal spread — the clustering check this test must pass

Carried verbatim from #92 §5. Measured on the POOLED trade list
(the cross-pair rule: trades open on the same date across pairs are
one episode, not fifty):

- C10 max episode share, maximal simultaneously-open sets (Ruler v2
  §2.1). Binding under the revised C10: **diagnostic only** (see §6.2).
- Largest calendar-month close share (b): |net P&L of trades closing
  in a single calendar month| / |pooled net P&L|, excluding
  window-end forced closes. Binding: **≤ 25%**.
- Largest calendar-quarter close share (c): same, per quarter,
  excluding window-end forced closes. Binding: **≤ 40%**.
- Months with trades: distinct calendar months containing at least
  one OOS trade close. Binding: **≥ 24 months**.
- Largest asset-class (GICS sector) P&L share: |net P&L attributed
  to the largest sector| / |pooled net P&L|, attribution split by
  leg dollar weights (leg 1's sector gets w1/(w1+w2) of the trade's
  net $, leg 2's sector the rest). Binding: **≤ 50%**.
- Diagnostic (reported, not binding): top-3 months' combined share;
  per-block pair counts; sector mix of each formed book; β drift of
  pairs re-formed across blocks; per-stage formation counts (§7).

**What counts as failing it (binding).** A fail on ANY of: (b) > 25%,
(c) > 40%, months with trades < 24, or largest sector > 50% — fails
the test even if every other check passes. These bars are set here,
before any P&L exists, and are not adjusted after seeing which months
or sectors carry the result.

## 6. Test protocol — Protocol W + Ruler v2

### 6.1 Window, clock, capital

Carried verbatim from #92 §6.1.

- **Window:** 2010-01-01 → 2026-11-27, daily bars. Expanding
  walk-forward: **600-bar initial history (≈ 2.4 years, OOS starts
  2012-04-19)**, 9 OOS blocks (Protocol W). The first formation window
  is bars [96, 600). No initial-history reference trade set is run:
  the first formation IS the walk-forward, and the design is
  walk-forward from bar 600.
- **Clock:** trading days (daily bars). Signals and trades at the
  close. No look-ahead: every signal at bar t uses bars ≤ t only;
  every formation uses bars strictly before its block.
- **Capital:** $10,000, single book, not restarted per block.
  Fractional positions, never rounded to whole shares.

### 6.2 Gate — Ruler v2's nine checks

| # | Check | Threshold | Binding? |
|---|-------|-----------|----------|
| 1 | Pooled OOS return | > 0% | Yes |
| 2 | Beats random (seed 42, matched) | Strategy > random | Yes (seed 42 binding; 5-seed median reported) |
| 3 | Benchmark | Cash 0% (hedged / market-neutral, Ruler v2 §3) | **No — non-binding** |
| 4 | Avg gross / trade | > cost (0.05%) | Yes |
| 5 | Trade count | ≥ 30 pooled trades | Yes — and see the power rule in §5. The 30-trade minimum is NOT lowered. |
| 6 | Max drawdown | ≤ 15% (on the daily marked-to-market equity curve, §6.2a) | Yes |
| 7 | Concentration | HHI ≤ 0.08 AND largest month-close share ≤ 25% AND largest quarter-close share ≤ 40% (both excluding window-end forced closes; denominator guard §2.2; marginal-exceedance adjudication §2.3) | Yes — see §2 below. Literal C10 (largest episode share) is a reported diagnostic only. |
| 8 | Block consistency | Net return > 0 in ≥ 5/9 OOS blocks (trades attributed by exit date) | Yes |
| 9 | Significance | **t ≥ 2.0 on the mean per-trade NET OOS return** | **Yes — binding and primary. See §1.9 of the ruler.** |

**§6.2a Drawdown definition.** Daily equity curve: $10,000 +
cumulative realised trade P&L + mark-to-market of open positions
(each open pair marked at that day's closes, log-return P&L vs its
entry). Max DD = largest peak-to-trough decline of that curve, in %.
No other DD definition is used.

**§6.2b Denominator guard (Ruler v2 §2.2).** When |pooled net P&L| <
5% of capital ($500), the (b)/(c) shares — and literal C10 — are not
adjudicable: reported as diagnostics flagged "not adjudicable
(denominator)", and the concentration check is not read. The verdict
then rests on the other checks.

**§6.2c Marginal-exceedance adjudication (Ruler v2 §2.3).** If (b) or
(c) exceeds its fixed bar, run the §5.4 block-shuffle anchor
(12-month blocks, 200 shuffles, denominator guard applied to the
anchor shares). An exceedance **≤ 5pp over its fixed bar** that sits
**within the guarded anchor distribution (≤ p95)** does NOT fail the
check: reported as "within archetype distribution" and the
concentration finding goes to review. An exceedance **> 5pp over its
fixed bar** fails regardless of the anchor. The anchor is run ONLY
to adjudicate an exceedance, not for every test.

Bootstrap 95% CI on mean per-trade net reported alongside the t-stat
(10,000 resamples, seed 42). Top-5 P&L share is a reported diagnostic
only (Ruler v2 — it is not a check).

**Fragility (Ruler v2 §4):** V1–V6 computed from the saved trade
list. V1 cost stress 0.30% flat; V2 half costs; V3 DD limit 25%;
V4 tighter concentration (HHI ≤ 0.06, month ≤ 20%, quarter ≤ 32%);
V5 6 blocks (≥ 4/6 positive, re-bucketing trades by entry date into
6 equal time spans — the §7.4 approximation, stated here); V6 random
median of seeds {42, 7, 123}. A pass with F > 0 is fragile and earns
second-window validation (Protocol L), not admission. A robust pass
needs base pass AND F = 0.

**Verdict labels (Ruler v2 §6):** powered fail = **NULL** (≥ 150
pooled trades); thin fail = **INCONCLUSIVE** (< 150 pooled trades),
never a flat "rejected". Any verdict resting on < 150 pooled trades
is flagged UNDERPOWERED in the verdict line.

**Gate tally (recorded here so the landing cannot repeat #92's
tally error):** the score counts all nine rows of this table
(check 3 included when it passes — the #86/#90/#91/#93 convention).
Check 7 is ONE check (HHI + month + quarter together), not two
slots. A check that is not read under the denominator guard (§6.2b)
is not counted as a pass.

### 6.3 Power expectation — stated before the run

Two power numbers are stated here, before any formation runs:

- **Ruler v2 §5 baseline:** detecting a 0.30% per-trade edge at
  ~2% per-trade vol needs ≈ 350 trades at 80% power. Below 150
  pooled trades the verdict is INCONCLUSIVE by the ruler's flagging
  rule.
- **#92-calibrated:** #92's realised per-trade net vol was ≈ 4.7%
  (from its bootstrap CI on mean net: half-width 0.16pp at n =
  3,225 → SE ≈ 0.082% → sd ≈ 4.7%). At that vol, 80% power for a
  0.30% edge needs ≈ 1,900 trades. The verdict labels follow the
  ruler (≥ 150 = powered); the #92-calibrated number is the honest
  power context, not a second bar.

Trade-rate calibration (from #92): 3,225 trades / 430 formed
pair-blocks ≈ **7.5 trades per pair-block**. At that rate:

- 350 trades ≈ 47 pair-blocks (≈ 5 pairs/block on average) —
  powered under the ruler's §5 assumption.
- 1,900 trades ≈ 253 pair-blocks (≈ 28 pairs/block on average) —
  powered even at #92's realised vol.
- 150 trades = 20 pair-blocks — below this, INCONCLUSIVE.

**Minimum book size that keeps the test powered:** an average of
~5 pairs per block (≈ 47 pair-blocks pooled) under the ruler's §5
assumption; ~28 pairs per block to stay powered at #92's realised
vol. The 7.5 trades/pair-block rate is #92-calibrated and is
reported, not assumed, in the run — persistent pairs may trade at a
different rate. **If the pooled count lands below 150, the verdict
is INCONCLUSIVE by the ruler's flagging rule — the bar is not
lowered, no threshold is loosened to fill the book, and the test is
not re-run on a shorter window or a looser screen.** That outcome
would itself be the finding: persistent cointegration at breadth is
rare (with the per-stage formation log, §7, stating which screen
bound).

### 6.4 Falsification criteria — what kills it (numbered, pre-committed)

- **F1 — Combined pooled gross ≤ 0:** the breadth hypothesis fails.
  NULL if powered (≥ 150 pooled trades).
- **F2 — Formation admits ~nothing:** pooled trades < 30 (or < 150
  for the INCONCLUSIVE label). The persistence + half-life screens
  find no tradeable book at breadth. The per-stage formation log
  (§7) states which screen bound; no threshold is loosened to fill
  the book. Reported as the finding, not worked around.
- **F3 — Any §5 binding bar breached:** time-clustering kills it,
  even if return, t-stat, and random all pass. Read per §5.1/§5.2
  (block-shuffle anchor; compound-failure rule).
- **F4 — t < 2.0 on mean per-trade NET:** the sample cannot separate
  the edge from zero. Label per Ruler v2 §6.
- **F5 — Beats-random fails (seed 42):** the pairs machinery adds
  nothing over chance spread trades through the same sizing stack.
- **F6 — Placebo void (§6.5):** the real book's return does not
  exceed the pair-assignment-shuffle placebo median. The signal
  claim is VOID, not a pass.

### 6.5 Placebo controls and benchmark diagnostics

Carried verbatim from #92 §6.5 (same constructions, same triggers).

- **Pair-assignment shuffle placebo (the pairs placebo, per leg of
  the claim).** At each formation, take the formed book's leg-1
  names and leg-2 names; randomly permute the leg-2 assignment
  (one permutation per shuffle, same β attached to the shuffled
  pair, same z rules, same sizing, same blocks), run the identical
  engine, 200 shuffles. **Void condition (F6): if the real book's
  pooled return does not exceed the shuffle-placebo median, the
  signal claim is VOID** — the specific pairing adds nothing; any
  pairing through the same machinery would do as well. The placebo
  distribution (median, p95, real's percentile) is reported. The
  void is checked BEFORE any pass is claimed: a void overrides a
  gate pass (neither pass nor fail, per the #86/#90 shape).
- **Random-selection placebo (gate check 2).** Random spread trades
  on the actual formed pairs: matched to the real OOS trade count,
  hold = pooled median actual hold, random direction, random entry
  day uniform within the trade's block; seed 42 (binding) + 5-seed
  median {42, 1, 2, 3, 7} (reported). Same sizing and costs as the
  real trades.
- **No-signal ablation (A1, pre-registered, ARGUS-style).** Random
  pair assignment through the IDENTICAL trading stack (z rules,
  sizing, force-closes) — this is the same construction as the
  §6.5 placebo with a different seed set; it is reported as the A1
  ablation (seed 42 + 5-seed median). If A1 matches the real book's
  return, the pairing adds nothing and the sizing/trading stack is
  doing the work — the verdict is a fail on the signal, reported as
  such, not a pass. (In practice the placebo and A1 are the same
  200-shuffle distribution with the seed-42 draw singled out as A1;
  stated here so the two readings are not double-counted as two
  independent controls.)
- **Benchmark (non-binding, Ruler v2 §3):** cash 0% (market-neutral
  book). Equal-weight B&H of the 317-name panel reported as a
  diagnostic only.

### 6.6 The §5.3 compound-failure rule — pre-registered reading

Carried verbatim from #92 §6.6: if the book fails a concentration
dimension AND the drawdown/blocks dimension together, the two
dimensions are read independently — the concentration dimension
under the §5.3 rows (literal C10 diagnostic vs (b)/(c), with (b)/(c)
anchored to the §5.4 block-shuffle placebo), and the drawdown/blocks
dimension as a window statement only. The book carries two separate
readings; a compound failure licenses neither a general "gate
vindicated" nor a general "gate miscalibrated" claim. Because
literal C10 is diagnostic-only under the revised C10, the compound
rule here applies to (b)/(c) + DD/blocks.

### 6.7 The §5.4 block-shuffle anchor — pre-registered construction

Carried verbatim from #92 §6.7. Only run to adjudicate a (b)/(c)
exceedance (§6.2c). Construction: take the pooled per-trade list;
partition trades by entry date into contiguous 12-month blocks;
shuffle the blocks (reassigning each trade's entry/exit dates by
the block offset, preserving within-block structure and each trade's
net $); recompute (b)/(c) shares; 200 shuffles, seed 42;
denominator guard applied (shuffles with |pooled| < $500 excluded
from the anchor distribution). Report median and p95, with and
without window-end exits. **Sensitivity (reported, not binding):**
the same distribution under 24-month blocks. If the reading flips
between 12- and 24-month blocks, the reading is "sensitive to block
length" and goes to review, not to vindication.

### 6.8 Validation and the paper bar

Carried verbatim from #92 §6.8.

- **No second-window validation is triggered by a fail or a void.**
  A NULL, INCONCLUSIVE, or VOID verdict ends the test.
- **Protocol L is reserved for a passer.** The pre-registered second
  window is defined WHEN triggered, not now: the natural candidate
  is a fresh Yahoo fetch for 2000–2009 daily bars on the same 317
  names (the cached series start 2009-12-01, so a pre-2010 window
  does not exist on disk), or a split of the primary window defined
  at trigger time. Protocol L is validation, not a second chance to
  tune, and its exact window is recorded before any P&L is computed
  under it.
- **The paper bar sits above this ruler unchanged:** pass under at
  least two protocols AND survive second-window (or Protocol L)
  validation. A pass here earns Protocol L validation before any
  paper claim. Nothing in this design admits anything to paper.

## 7. Required outputs — what the run must record

- **Data verification log** (`pairs_redesign_test97/data_verification_log.md`):
  the reused 317-name list (and the 18 excluded names with reasons,
  carried from #92); price-file inventory (bar counts, first/last
  dates per name); anchors (SPY 2020-01-02 = 324.87, AAPL = 75.09);
  panel count vs the 300 minimum; persistence-window availability
  (both halves inside the initial history for block 0); code-validation
  of the vectorised ADF against `statsmodels` `adfuller`, of the
  Johansen sequential rank rule, and of the AR(1) half-life estimator
  on synthetic spreads with known half-life. Written BEFORE any signal
  is computed. (The log for this design session is already written;
  the run re-verifies it and appends any run-time finding.)
- **Per-trade list** (`pairs_redesign_test97/results/trades.csv`):
  every OOS trade with entry/exit dates, pair, leg tickers, β,
  direction, notional, leg dollars, gross $, net $, net %, exit
  reason, block.
- **Formation log** (`pairs_redesign_test97/results/formations.csv`):
  per block, per formation: pairs passing EACH stage (full-window
  ADF count, Johansen rank-1 count, agreement-screen count,
  persistence-H1 count, persistence-H2 count, half-life count, book
  size), the book itself (pairs, β_J, β_OLS, trace stats, per-half
  β_J/β_OLS/trace, half-life, pass/fail per stage), and blocks that
  stood aside. The per-stage counts are what attribute the finding
  if the screens bind.
- **Gate scores** (`pairs_redesign_test97/results/numbers.json` +
  `report.md`): Ruler v2's nine checks; fragility V1–V6 (F count);
  bootstrap 95% CI on mean per-trade net (10,000 resamples, seed
  42); HHI; literal C10 episode (diagnostic, with date and per-pair
  breakdown); (b)/(c) month/quarter shares with and without
  window-end exits; months with trades; largest-sector share; top-5
  share (diagnostic); per-block net $ and trade counts; daily equity
  curve + max DD; placebo distribution (median, p95, real's
  percentile) and the void reading; random baselines (seed 42 +
  5-seed median); A1.
- **ARSENAL.md entry** as Test #97, with the verdict and the
  decomposition stated plainly — written at run time by the run
  coordinator, not in this design session. No `tests_index.json` /
  `findings.json` edit (the parent adds the index row at landing).
  No dashboard update — the dashboard is abandoned (2026-11-29);
  the record is ARSENAL.md.
- **PROGRESS.md** in `pairs_redesign_test97/`: run log.

## 8. Decision log

| Date | Decision | Reason |
|---|---|---|
| 2026-11-30 | Universe = #92's 317-name qualified set, reused (not re-derived) | Same verified roster/prices as #92; no re-discovery of the EDGAR/split/CIK corrections |
| 2026-11-30 | Formation window trailing 504 bars, re-formed per block | Carried verbatim from #92 §3.1; recent cointegration only |
| 2026-11-30 | Stages 1–3 carried verbatim from #92 (EG-ADF t < −3.34 cap 500; Johansen sequential trace 99% rank 1; agreement ≤ 0.50) | The full-window screen is unchanged — the only change vs #92 is the ADDED persistence + half-life screens, so the final set is the intersection and the contrast is clean |
| 2026-11-30 | NEW Stage 4 — persistence: K = 2 consecutive formation windows, step 252 bars, the non-overlapping halves of the 504-bar formation window; same Stages 1–3 thresholds on each half | Direct answer to #92's anti-informative-screen finding; halves need no extra history and block 0 needs no special case; non-overlapping halves make it a genuine two-window requirement |
| 2026-11-30 | ADF critical value −3.34 NOT adjusted for the 252-bar halves | Stated simplification, recorded pre-signal so it cannot be revisited after seeing which pairs it keeps |
| 2026-11-30 | Persistence check applies only to full-window survivors (≤ 440/block in #92) | Bounds compute (~440 × 2 × 9 Johansen tests); the 500-cap never binds inside the persistence check |
| 2026-11-30 | NEW Stage 5 — half-life filter: AR(1) on the full-window spread, band 2 ≤ HL ≤ 20 bars; degenerate cases (spread std < 1e-8, fit failure, ρ ≤ 0, ρ ≥ 1) rejected | Direct answer to #92's 79%-max-hold exit signature; upper bound equals the max hold by design, lower bound is the daily-close capture limit |
| 2026-11-30 | Screen order: full-window Stages 1–3 → persistence → half-life → disjoint book; final set is the intersection | Ordering is presentational (AND conditions); the disjoint-book greedy order stays the full-window trace statistic, as #92 |
| 2026-11-30 | Disjoint book, greedy by full-window trace stat, cap 50 pairs; no minimum book size; no threshold loosening; empty book stands aside | Carried verbatim from #92 §3.5 |
| 2026-11-30 | No sector matching | Carried verbatim from #92 §3.6; sector mix policed by the §5 sector bar |
| 2026-11-30 | Trading machinery #92 verbatim (z trailing-100, \|z\| > 2.0, z-cross-0 or 20-bar max hold, β-weighted dollars, $10,000/N_formed, 0.05% costs, force-close at block ends) | The screen is what is being tested, not a new trade rule |
| 2026-11-30 | Power arithmetic stated with BOTH the ruler §5 baseline (~350 trades) and the #92-calibrated vol (~1,900 trades at 4.7% realised sd); minimum book ~5 pairs/block (ruler) / ~28 pairs/block (#92-calibrated); < 150 trades = INCONCLUSIVE | The added screens can only shrink the book; the power consequences are stated before any formation runs, and the bar is not lowered if the book is thin |
| 2026-11-30 | Placebo = pair-assignment shuffle, void if real ≤ placebo median; random-selection placebo (check 2); A1 ablation; fragility V1–V6 | Carried verbatim from #92 §6.5; the void is checked before any pass is claimed |
| 2026-11-30 | Gate tally convention recorded in §6.2 (all nine rows; check 7 is one check; a not-read check is not a pass) | #92's landing correction: the report's 4/9 double-counted concentration; this doc states the tally rule pre-run so the landing cannot repeat it |
| 2026-11-30 | Window 2010–2026, OOS from 2012-04-19 (600-bar initial history), 9 blocks; $10k; Protocol W + Ruler v2 | Carried verbatim from #92 §6.1; reuses #88's data window |
| 2026-11-30 | Benchmark cash 0% (non-binding); B&H panel diagnostic only | Market-neutral book (Ruler v2 §3) |
| 2026-11-30 | Literal C10 diagnostic only; binding concentration = HHI + (b) + (c) per revised C10 | Ruler v2 + ruler_c10_review.md; revised C10 is in force |
| 2026-11-30 | Protocol L reserved for a passer; window defined at trigger time; paper bar unchanged (≥ 2 protocols + second-window validation) | Carried verbatim from #92 §6.8 |
