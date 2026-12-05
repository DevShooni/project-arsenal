# Pairs trading at breadth — Test #92 pre-registration

**Status: FROZEN 2026-11-30. No signal has been computed under this document.
Nothing here was tuned on numbers, because there are no numbers yet.**

## Guardrail — one sentence

**If this comes back positive, it rules out that the fitted-pairs failure
(0-for-2 under Gate W + t-stat) was single-pair idiosyncrasy — it would
show a broad book of cointegrated pairs survives the same gate, i.e. the
failure was about two specific pairs, not about pairs as a structure. If
it fails, pairs close at breadth.** A powered negative closes pairs as a
lens at breadth — the last untried pairs construction at this scale.

## 0. Context — what this test is and is not

**What it is.** One test: a broad, walk-forward book of cointegrated
pairs on the S&P 500 panel, judged under Protocol W + Ruler v2
(9 binding checks, §5 temporal bars, §5.4 block-shuffle anchor,
§5.3 compound rule, fragility F), PLUS a pair-assignment-shuffle
placebo (§6.5) with pre-registered void triggers.

**What it is not.**

- Not a re-test of BTC–ETH or AAPL–MSFT as standalone pairs. Those two
  pairs are NOT traded here as standalone pairs; they may appear inside
  the book only if the formation screen selects them among 50,086
  candidate pairs, and no pair is ever judged on its own. The single-pair
  verdicts stand.
- Not the fitted-pairs design at a different lag, z-window, or threshold.
  The new structure is: (a) breadth — a book of up to 50 disjoint pairs
  selected from the full 317-name panel, not two hand-picked pairs;
  (b) a two-stage cointegration screen (Engle–Granger pre-screen, then
  Johansen at 99%); (c) a dual-estimator agreement screen that directly
  answers the hedge-ratio-instability finding; (d) hedge-ratio-weighted
  dollar sizing (not the fitted pairs' 50/50 leg split); (e) annual
  (per-block) re-formation with force-close at block ends.
- Not an ARGUS variant. No HMM governor, no Sharpe meta-allocator, no
  Kelly sizing, no vol targeting, no drawdown stand-down. Fixed
  equal-weight per-pair notional only.

## 1. Lessons carried from the fitted-pairs test (read before the run)

From `pairs_relative_value/fitted_pairs/fitted_pairs.md` (2026-11-29):

1. **The relationship does not exist most of the time.** Full-sample
   Johansen rank 0 for both pairs; BTC/ETH cointegrated in 3 of 9 blocks,
   AAPL/MSFT in 0 of 9. The stand-aside rule is retained here: a block
   whose formation yields no tradeable pairs stands aside at 0 trades,
   reported, never forced.
2. **The hedge ratio is not stable.** Johansen β ≈ 0.21–0.25 vs OLS
   β ≈ 0.80 on the same pair — two respectable estimators disagreeing
   by ~4×. There is no single "true" β to estimate better; the spread
   itself is estimator-dependent. This test answers that finding with
   §3.3 (dual-estimator agreement screen) and §3.4 (β-weighted dollars):
   a pair whose estimators disagree is not traded at all, and a traded
   pair's dollars follow its β instead of ignoring it.
3. **Even where cointegration exists, the edge did not survive the
   gate.** BTC/ETH pooled t = 2.06 passed but concentration (top-5
   68.48%) and block consistency (1/9) failed; median hold = max-hold
   cap (spreads rarely revert to z = 0 within 20 bars). The breadth
   book attacks exactly those two killers: concentration is spread
   across ≤ 50 pairs by construction, and block consistency is tested
   across 9 blocks of a book rather than one pair's 3 active blocks.

## 2. Universe and data — reused from #88, not re-discovered

- **Universe: #88's 317-name qualified set** — S&P 500 constituents as
  of 2010-01-01 (frozen roster, `factor_breadth/data/roster2010.json`),
  with valid Yahoo prices (≥ 252 bars, first bar ≤ 2010-12-31) AND entry
  market cap ≥ $1B at 2010-01-01 (shares outstanding × split-corrected
  price). The 317 list is reproduced for this test by re-running #88's
  `entry_market_cap_ok` on #88's saved data (roster, facts, splits,
  prices) — recorded in the data verification log, not re-derived by
  hand. The 18 names excluded by the market-cap filter are excluded
  here too (listed in the verification log).
- **Prices:** Yahoo daily closes from `factor_breadth/prices/` (335
  names + SPY), raw `Close` only, never adjusted close (round-11 rule).
  Yahoo `close` is split-adjusted and NOT dividend-adjusted — exactly
  the series this design wants (established in #88's verification log).
  No new price fetch: the cached series cover 2009-12-01 → 2026-11-27.
  **If a cached series is corrupt or unreadable at run time, the run is
  BLOCKED on that name's exclusion only if the panel stays ≥ 300 names;
  below 300 the run is BLOCKED entirely** (same minimum as #88 §2.1).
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
Fixed length, not expanding: each formation uses only recent data, so
a pair must be cointegrated recently, not once in 2010. A pair is
eligible only if both names have complete (non-NaN) closes over the
whole 504-bar window and non-zero return variance in it.

### 3.2 Stage 1 — Engle–Granger pre-screen (computational screen)

For every unordered eligible pair {a, b} (317 choose 2 = 50,086 pairs),
OLS of log P on log P with intercept in BOTH orientations; the pair's
screen statistic is the MORE NEGATIVE of the two ADF t-stats. Keep pairs
with **ADF t-stat < −3.34** (the MacKinnon 5% Engle–Granger critical
value for 2 variables).
If more than 500 pairs pass, keep the **500 most negative** t-stats.
This stage is a computational screen only — it admits nothing to the
book; it exists because 50,086 Johansen tests per formation × 9
formations is ~25 minutes of pure Johansen compute, and the screen
cuts it to minutes. The screen threshold is stated here so it cannot
be moved after seeing which pairs it keeps.

### 3.3 Stage 2 — Johansen cointegration test (the admission test)

On the shortlist, Johansen (`statsmodels` `coint_johansen`,
det_order=0, k_ar_diff=1 — identical to the fitted-pairs test).
**Orientation (fixed): leg 1 is the alphabetically-first ticker of
the pair, leg 2 the other** — so β is always defined the same way
for a given pair. Rank by the **standard sequential trace test at
99%**: rank 0 if the
r=0 trace stat does not exceed its 99% critical value; else rank 1
if the r≤1 stat does not exceed its 99% cv; else rank 2. **Admit
only rank 1.** (99%, not the fitted pairs' 95%: with 50,086 candidate
pairs the multiple-testing load is ~100× the two-pair test, and the
stricter level is the pre-registered answer to it.) β from the first
cointegrating vector, normalised so the coefficient on log(P1) is 1;
spread = log(P1) − β·log(P2). **Rank 0, rank 2, or β ≤ 0 → not
tradeable.** Johansen failures (singular matrices etc.) → rank 0.

### 3.4 Stage 3 — dual-estimator agreement screen (the stability treatment)

For each Johansen-admitted pair, compute the Stage-1 OLS β (the
slope of log P1 on log P2). Require

    |β_Johansen − β_OLS| / max(|β_Johansen|, |β_OLS|) ≤ 0.50

i.e. the two estimators agree within a factor of 2. **This is the
direct answer to the fitted-pairs finding:** the observed failure
was Johansen 0.21–0.25 vs OLS ~0.80 — a ratio of ~0.26, which this
screen rejects. A pair whose hedge ratio is estimator-dependent is
not traded at any size, instead of being traded on one estimator's
say-so. The 0.50 band is chosen before any β is computed: it excludes
the observed 4× disagreement while admitting pairs whose estimators
are within a factor of ~2. It is a screen, not a tuning knob — it is
not moved after seeing how many pairs it keeps.

### 3.5 Stage 4 — disjoint book, max 50 pairs

Sort survivors by Johansen trace r=0 statistic, descending. Greedy
take: a pair enters the book only if **neither name is already in the
book**. Cap **50 pairs**. Rationale: disjoint pairs keep the book's
P&L from being one name's move counted many times over, and the
trace-statistic ordering selects the strongest cointegration first.
If a formation yields fewer than 50 (including zero), the book is
whatever it yields — including an empty book, in which case the block
stands aside at 0 trades. **No minimum book size is imposed and no
threshold is loosened to fill the book.**

### 3.6 Sector matching

**None.** Pairs are selected purely by the statistical screen across
the whole 317-name universe, cross-sector included. Justification,
stated pre-signal: sector matching is a fundamental prior that would
shrink the candidate set and import a judgment the test is designed
not to need — the question is whether the statistical cointegration
screen at breadth works. Sector composition is policed instead by
the §5 largest-sector bar (≤ 50% of pooled net P&L, dollar-weighted
attribution, §5). The sector mix of each formed book is reported as
a diagnostic.

## 4. Trading — entry, exit, sizing (fixed before running)

- **Spread:** spread = log(P1) − β·log(P2), β frozen at formation
  for the block. Recomputed at each block start with the new β.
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
- **Sizing (hedge-ratio-weighted dollars — a deliberate change from
  the fitted pairs' 50/50 split):** per-pair notional at block start
  = $10,000 / N_formed (N_formed = pairs in that block's book,
  ≤ 50). Leg dollars: leg 1 = notional / (1 + β), leg 2 =
  notional · β / (1 + β). The 50/50 split in the fitted-pairs test
  ignored the estimated β in sizing; the dollar weights here make
  the position's P&L proportional to the spread return it is defined
  on (log-return P&L ≈ w1·r1 − w2·r2 with w1/w2 = 1/β). Gross
  exposure is ≤ $10,000 = 100% by construction (one position per
  pair at a time), inside the 150% gross cap — the cap is enforced
  by construction and verified in the run log.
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

Measured on the POOLED trade list (the cross-pair rule: trades open
on the same date across pairs are one episode, not fifty):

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
  pairs re-formed across blocks.

**What counts as failing it (binding).** A fail on ANY of: (b) > 25%,
(c) > 40%, months with trades < 24, or largest sector > 50% — fails
the test even if every other check passes. These bars are set here,
before any P&L exists, and are not adjusted after seeing which months
or sectors carry the result.

## 6. Test protocol — Protocol W + Ruler v2

### 6.1 Window, clock, capital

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
| 5 | Trade count | ≥ 30 pooled trades | Yes |
| 6 | Max drawdown | ≤ 15% (on the daily marked-to-market equity curve, §6.2a) | Yes |
| 7 | Concentration | HHI ≤ 0.08 AND largest month-close share ≤ 25% AND largest quarter-close share ≤ 40% (both excluding window-end forced closes; denominator guard §2.2; marginal-exceedance adjudication §2.3) | Yes — see §2 below. Literal C10 (largest episode share) is a reported diagnostic only. |
| 8 | Block consistency | Net return > 0 in ≥ 5/9 OOS blocks (trades attributed by exit date) | Yes |
| 9 | Significance | **t ≥ 2.0 on the mean per-trade NET OOS return** | **Yes — binding and primary** |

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

### 6.3 Power expectation — stated before the run

Detecting a 0.30% per-trade edge at ~2% per-trade vol needs ≈ 350
trades at 80% power (Ruler v2 §5). Expected OOS trade counts are
unknown before formation — they depend on how many pairs the screen
admits and how often |z| > 2 fires. The book caps at 50 pairs × 9
blocks; each pair enters at most ~once per 20-bar hold per block
segment, so the plausible range is tens to a few thousand trades.
If the pooled count lands below 150, the verdict is INCONCLUSIVE by
the ruler's flagging rule — the bar is not lowered and the test is
not re-run on a shorter window or a looser screen to manufacture
trades. (That outcome would indicate the screen admits almost
nothing, which is itself the finding: cointegration at breadth is
rare or the agreement screen is binding.)

### 6.4 Falsification criteria — what kills it (numbered, pre-committed)

- **F1 — Combined pooled gross ≤ 0:** the breadth hypothesis fails.
  NULL if powered (≥ 150 pooled trades).
- **F2 — Formation admits ~nothing:** pooled trades < 30 (or < 150
  for the INCONCLUSIVE label). The screen finds no tradeable book
  at breadth. Reported as the finding, not worked around.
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

Adopted from #88 §5.2 / positive_control §5.3, in this shape: if the
book fails a concentration dimension AND the drawdown/blocks
dimension together, the two dimensions are read independently — the
concentration dimension under the §5.3 rows (literal C10 diagnostic
vs (b)/(c), with (b)/(c) anchored to the §5.4 block-shuffle
placebo), and the drawdown/blocks dimension as a window statement
only. The book carries two separate readings; a compound failure
licenses neither a general "gate vindicated" nor a general "gate
miscalibrated" claim. Because literal C10 is diagnostic-only under
the revised C10, the compound rule here applies to (b)/(c) +
DD/blocks.

### 6.7 The §5.4 block-shuffle anchor — pre-registered construction

Only run to adjudicate a (b)/(c) exceedance (§6.2c). Construction:
take the pooled per-trade list; partition trades by entry date into
contiguous 12-month blocks; shuffle the blocks (reassigning each
trade's entry/exit dates by the block offset, preserving within-block
structure and each trade's net $); recompute (b)/(c) shares;
200 shuffles, seed 42; denominator guard applied (shuffles with
|pooled| < $500 excluded from the anchor distribution). Report
median and p95, with and without window-end exits. **Sensitivity
(reported, not binding):** the same distribution under 24-month
blocks. If the reading flips between 12- and 24-month blocks, the
reading is "sensitive to block length" and goes to review, not to
vindication.

### 6.8 Validation and the paper bar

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

- **Data verification log** (`pairs_test92/data_verification_log.md`):
  the reproduced 317-name list (and the 18 excluded names with
  reasons); price-file inventory (bar counts, first/last dates per
  name); anchors (SPY 2020-01-02 = 324.87, AAPL = 75.09); panel
  count vs the 300 minimum; code-validation of the vectorised ADF
  against `statsmodels` `adfuller` and of the Johansen sequential
  rank rule. Written BEFORE any signal is computed.
- **Per-trade list** (`pairs_test92/results/trades.csv`): every OOS
  trade with entry/exit dates, pair, leg tickers, β, direction,
  notional, leg dollars, gross $, net $, net %, exit reason, block.
- **Formation log** (`pairs_test92/results/formations.csv`): per
  block, per formation: pairs passing each stage (ADF count, Johansen
  rank-1 count, agreement-screen count, book size), the book itself
  (pairs, β_J, β_OLS, trace stats), and blocks that stood aside.
- **Gate scores** (`pairs_test92/results/numbers.json` + `report.md`):
  Ruler v2's nine checks; fragility V1–V6 (F count); bootstrap 95%
  CI on mean per-trade net (10,000 resamples, seed 42); HHI; literal
  C10 episode (diagnostic, with date and per-pair breakdown);
  (b)/(c) month/quarter shares with and without window-end exits;
  months with trades; largest-sector share; top-5 share (diagnostic);
  per-block net $ and trade counts; daily equity curve + max DD;
  placebo distribution (median, p95, real's percentile) and the
  void reading; random baselines (seed 42 + 5-seed median); A1.
- **ARSENAL.md entry** as Test #92, with the verdict and the
  decomposition stated plainly. No `tests_index.json` / `findings.json`
  edit (the parent adds the index row at landing). No dashboard update
  — the dashboard is abandoned (2026-11-29); the record is ARSENAL.md.
- **PROGRESS.md** in `pairs_test92/`: run log.

## 8. Decision log

| Date | Decision | Reason |
|---|---|---|
| 2026-11-30 | Universe = #88's 317-name qualified set, reproduced by re-running #88's entry filter on its saved data | Reuses the verified roster/prices; no re-discovery of the EDGAR/split/CIK corrections |
| 2026-11-30 | Formation window trailing 504 bars, re-formed per block | Recent cointegration only; fixed length, no expanding-window staleness |
| 2026-11-30 | Two-stage screen: EG-ADF pre-screen (t < −3.34, cap 500) then Johansen sequential trace at 99% | Multiple-testing load of 50,086 pairs; screen is computational only, Johansen is the admission test |
| 2026-11-30 | Dual-estimator agreement screen, relative gap ≤ 0.50 | Direct answer to the fitted-pairs hedge-ratio finding (Johansen 0.21–0.25 vs OLS ~0.80 = ratio ~0.26, rejected by this screen) |
| 2026-11-30 | Disjoint book, greedy by trace stat, cap 50 pairs | Keeps one name's move from being counted many times; strongest cointegration first |
| 2026-11-30 | No sector matching | The question is whether the statistical screen works at breadth; sector mix policed by the §5 sector bar instead |
| 2026-11-30 | Hedge-ratio-weighted dollars (w1 = N/(1+β), w2 = Nβ/(1+β)) | Fitted pairs' 50/50 split ignored β in sizing; P&L should track the spread it is defined on |
| 2026-11-30 | Entry \|z\| > 2.0, exit z-cross-0, max hold 20 bars | Identical to the fitted-pairs trade rule, so the breadth construction — not a new trade rule — is what is being tested |
| 2026-11-30 | Per-pair notional = $10,000 / N_formed | Full deployment of whatever book forms; gross ≤ 100% by construction, inside the 150% cap |
| 2026-11-30 | Force-close at block ends | Each block's book self-contained; no orphan positions under a superseded β |
| 2026-11-30 | Placebo = pair-assignment shuffle, void if real ≤ placebo median | Tests whether the specific pairing matters vs any pairing through the same machinery; #86/#90 void shape |
| 2026-11-30 | Window 2010–2026, OOS from 2012-04-19 (600-bar initial history), 9 blocks | Reuses #88's data window; Protocol W structure |
| 2026-11-30 | Orientation clarification (before any run): unordered pairs screened on the more negative of the two ADF orientations; leg 1 = alphabetically-first ticker | The frozen doc said "pair (i, j)" with a 50,086 (unordered) count without fixing orientation; the rule is now explicit, no threshold or selection logic changed |
| 2026-11-30 | Corrections before any run: pair count 50,053 → 50,086 (317×316/2); OOS start 2012-05 → 2012-04-19 (bar 600 on the actual calendar, per the verification log) | Arithmetic/calendar facts from the data verification log; no rule value changed |
| 2026-11-30 | Benchmark cash 0% (non-binding); B&H panel diagnostic only | Market-neutral book (Ruler v2 §3); a hedged book is not trying to beat a bull market |
| 2026-11-30 | Calendar = union of all series' dates (as #88's `load_prices` builds it), not SPY-only | Correction before any run: the frozen doc's first draft said SPY master calendar, but #88's loader — reused verbatim — builds the union calendar; the doc now states what the code does |
| 2026-11-30 | Literal C10 diagnostic only; binding concentration = HHI + (b) + (c) per revised C10 | Ruler v2 + ruler_c10_review.md; task brief confirms the revised C10 is in force |
