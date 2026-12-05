# Ruler v2 — the working ruler going forward (2026-11-29)

**Status: the working spec.** This replaces the frozen Protocol 1 / Gate B /
Gate W ruler for all new tests starting with test #84. It is built on
`design/new_protocols_gates.md` (Protocol R, Protocol L, Gate R, Gate C) —
it does not reinvent them, it selects and amends them. The amendments are
stated here, with reasons, BEFORE any test runs under them. Nothing in this
file was tuned to make a past result pass: the diagnostic re-scores in
§6 show all four near-misses still fail under this ruler.

**Revision 2026-11-29 (C10 review — adopted on Moose's judgment under
the user's delegation).** Literal C10 is no longer the binding
concentration check. Per design/ruler_c10_review.md, licensed by
Control A2's §5.3 miscalibration-review row: the binding check is now
HHI ≤ 0.08 AND month/quarter close shares ≤ 25%/40% ex window-end
forced closes (§2.2 denominator guard, §2.3 marginal-exceedance
adjudication); literal C10 stays a reported diagnostic only. Applies
to future tests only — no past verdict changes, no re-score of any
test, including #87 and Control A2. The decisive evidence: no
threshold on literal C10 separates A2 (episode 0.3080, closes spread)
from B-22 (episode 0.2981, genuinely clustered at month 56.6% /
quarter 68.3%); a bar raise would have flipped B-22 (whose only
failing check was C10) to 9/9. First test under the revised ruler
reports its guarded anchor distribution (median, p95) alongside the
verdict, so the adjudication's calibration is visible rather than
assumed. A2 still fails overall on the asset-class bar (62.85% vs
50%), so the revision manufactures no pass.

## Why the ruler changed

An external review (Claude Sonnet 5.5, from our own notes) found three
ruler flaws, and the review was substantially right:

1. **Per-cell verdicts on 26–100 trades cannot detect a 0.3% edge.**
   The 5-for-5 second-window "sign flips" are better explained as
   small-sample noise than as regime changes, and the t-stat check came
   late (round 16).
2. **The top-5 ≤ 50% hard fail punishes exactly the positively-skewed
   payoffs trend/momentum strategies are supposed to have.** It killed
   the two closest portfolios ever (B22 and test #72, both 7/8 on that
   check alone).
3. **Beats-buy-and-hold penalises hedged/defensive strategies** — it was
   already made non-binding case-by-case, but never formalised.

## 1. The working gate — Gate W's eight checks, modified

The working gate is Gate W (expanding walk-forward, 9 blocks, realistic
costs) with the modifications below. Gate B's fold structure is retained
for B-track tests (3 folds instead of 9 blocks); the check list is the
same, with the fold/ block consistency rule in §1.7 and the drawdown limit
in §1.6 applied as run (≤ 20% for B, ≤ 15% for W).

| # | Check | Threshold | Binding? |
|---|-------|-----------|----------|
| 1 | Pooled OOS return > 0% | > 0% | Yes |
| 2 | Beats random | algo pooled return > random, seed 42 matched; 5-seed median also reported | Yes (seed 42 is the binding comparison; the median is reported so a seed artefact is visible) |
| 3 | Beats benchmark | Reported, never a fail on its own | **No — see §3** |
| 4 | Avg gross/trade > cost | > the pre-registered realistic cost for the asset class (0.05% equities/FX/futures, 0.10% crypto spot; 0.30% only where the test pre-registers it) | Yes |
| 5 | Trade count | ≥ 30 pooled OOS trades | Yes — and see the power rule in §5. The 30-trade minimum is NOT lowered. |
| 6 | Max drawdown | ≤ 15% (W) / ≤ 20% (B) | Yes |
| 7 | Concentration | HHI ≤ 0.08 AND largest month-close share ≤ 25% AND largest quarter-close share ≤ 40% (both excluding window-end forced closes; denominator guard §2.2; marginal-exceedance adjudication §2.3) | Yes — see §2. Literal C10 (largest episode share) is a reported diagnostic only. |
| 8 | Block/fold consistency | Net return > 0 in ≥ 5 of 9 blocks (W), or positive in every fold (B) | Yes |
| 9 | Significance | **t ≥ 2.0 on the mean per-trade NET OOS return** | **Yes — binding and primary. See §1.9.** |

Pass = all binding checks. Sharpe is NOT a binding check under this
ruler (Gate W has none); it stays reported as a diagnostic.

### 1.9 Significance — the primary test

t = mean / (sd / √n) on the per-trade NET OOS return series, sample sd
(ddof=1), n = pooled OOS trades. Net means after all costs the test
charges (spread, commissions, turnover). **Future tests must record
per-trade net P&L in dollars and per-trade net return** so this is
computed on net, not gross. Where a saved trade list carries gross
only (all B-track lists to date), the t is computed on gross and labelled
as such, with the cost drag bounded separately (see §6).

Alongside the t-stat, report a **bootstrap 95% CI on the mean per-trade
net return**, defined concretely: resample the per-trade net return
series with replacement, 10,000 resamples, seed 42; take the mean of
each resample; report the 2.5th and 97.5th percentiles. The CI is
reported, not binding — the t-stat remains the binding test. The
bootstrap measures trade-level sampling noise; it does not measure
path dependence (overlapping holds, clustered entries). A CI that
includes zero alongside a t < 2.0 is the same fact stated twice; a CI
that excludes zero while t < 2.0 (possible with skew) does not rescue
the t — the binding test is the t.

## 2. Concentration — HHI + episode replace top-5

**Top-5 ≤ 50% of gross P&L is REMOVED as a hard fail.** It stays computed
and reported as a diagnostic, never a fail on its own. In its place,
Gate C's concentration checks, binding as stated below:

- **C9 — Herfindahl, HHI ≤ 0.08.** Let p_i be the net P&L of trade i,
  g_i = max(p_i, 0) the gross profit of winning trades only, G = Σ g_i,
  s_i = g_i / G. HHI = Σ s_i². Calibration (from the design doc): with
  30+ trades sharing gross equally, HHI ≈ 0.033; one trade at 28% of
  gross gives HHI ≥ 0.078; two trades at 20% each give 0.08. So
  HHI ≤ 0.08 means no single trade above ~28% of gross and no pair
  above ~20% each.
- **C10 — Max episode share (DIAGNOSTIC ONLY, no longer binding).**
  share(E) = |P_E| / |P_pooled|, P_E the net P&L of episode E (maximal
  simultaneously-open set, §2.1), P_pooled the pooled net P&L.
  Computed and reported for every test, never a fail on its own.
  Retained because it carries information about open-position overlap
  that the close shares do not, and because a future review may
  revisit it.
- **C10a — Month-close share (binding).** (b) = |net P&L of trades
  closing in a single calendar month| / |pooled net P&L|, **excluding
  window-end forced closes** (the final-day force-close of positions
  open at the window end; F-13). Bar ≤ 25%. The with-window-end
  figure is reported alongside as a diagnostic.
- **C10b — Quarter-close share (binding).** (c) = |net P&L of trades
  closing in a single calendar quarter| / |pooled net P&L|, excluding
  window-end forced closes. Bar ≤ 40%. The with-window-end figure is
  reported alongside as a diagnostic.

### 2.2 Denominator guard (F-12, now a rule, not a note)

When |pooled net P&L| < 5% of capital ($500 on a $10,000 book), the
(b)/(c) shares — and the literal C10 — are **not adjudicable**: they
are reported as diagnostics and flagged "not adjudicable
(denominator)", and the concentration check is not read. The verdict
then rests on the other checks (on a near-zero pooled total,
return/t will fail anyway, as in Control B). For B-track lists
denominated in gross pct-points, the equivalent floor is |pooled| <
5 pct-points; their pooled totals run in the hundreds, so the guard
does not bind there in practice.

### 2.3 Marginal-exceedance adjudication

If (b) or (c) exceeds its fixed bar, the test runs the block-shuffle
anchor (§5.4 of the control design: 12-month blocks, 200 shuffles,
same engine; 24-month sensitivity), with the denominator guard
applied to the anchor shares (shuffles with |pooled| < 5% of capital
are excluded from the anchor distribution). An exceedance **≤ 5pp
over its fixed bar** that sits **within the guarded anchor
distribution (≤ p95)** does NOT fail the check: it is reported as
"within archetype distribution" and the concentration finding goes to
review, per the control's §5.4 logic. An exceedance **> 5pp over its
fixed bar** fails regardless of the anchor. Rationale, stated with
the rule: the anchor's median month share for this design class is
~39% (Control A2), above the 25% bar — so small exceedances of the
bar are typical lumpiness, not clustering; but the anchor's p95 is
denominator-driven and wide, so the anchor alone cannot adjudicate,
and the 5pp marginality condition does the discriminating work.
Calibration note: the observed marginal exceedances are 0.70pp (#83),
1.38pp (#87c) and 3.27pp (#87a); the observed real exceedances are
28pp and above (B-22 (c) 28.3pp, (b) 31.6pp; #72 56pp+; #87b 62pp+).
Any threshold from 5pp to 20pp gives identical outcomes on all
observed cases; 5pp is the pre-registered value because it sits
closest to the observed marginal cluster. The anchor is run ONLY to
adjudicate an exceedance, not for every test.

### 2.1 Episode definition — AMENDED from the design doc

The design doc defined an episode as a connected component of the
trade-overlap graph (transitive closure: A overlaps B, B overlaps C,
all one episode). Applied to the saved trade lists, that definition
chains indefinitely: the put-write's max "episode" spans five years
(2019-10-01 to 2024-12-20, 62 trades) — sixty-two monthly trades
chained by 45-day holds are not one bet, they are five years of
sequential bets. A definition that makes a monthly strategy
unpassable by construction is a broken definition, not a strict one.

**Amended definition (frozen here, before any test runs under it):**
an episode is a **maximal set of trades open simultaneously** — a
clique in the interval graph. Concretely: for each trade entry date,
take the set of trades open on that date (half-open intervals
[entry, exit): a trade is open on dates entry ≤ d < exit, so the exit
day belongs to the next position, not the old one); the episode share
is the largest |sum of net P&L of trades open on any one date| divided
by |pooled net P&L|. This measures what the check intends: how much
of the pooled P&L was riding on positions open at the same time,
exposed to the same market move.

This amendment changes numbers, not verdicts, on the four diagnostics
(§6): all four near-misses fail C10 under BOTH definitions. It is
adopted on principle, before test #84, not to rescue any result.

## 3. Beats-buy-and-hold — non-binding, benchmark per strategy type

Check 3 is **non-binding in all cases**. The benchmark is chosen per
strategy type and stated in each test's pre-registration:

- Long-only directional → buy-and-hold of the traded universe
  (equal-weight where the test trades a panel).
- Hedged / market-neutral → cash, 0%.
- Vol premium (short options) → cash, 0%.
- Rotation / cross-asset → buy-and-hold of the risk asset it rotates
  out of (e.g. SPY for SPY/TLT).

The comparison is always reported. It never fails an algo on its own.
(The original sin it corrects: beats-B&H rules out hedged weapons by
construction, because a hedged portfolio is not trying to beat a bull
market.)

## 4. Kept as-is

- Return > 0% pooled; beats random (seed 42 + 5-seed median);
  avg gross/trade > cost; ≥ 30 pooled trades; max DD ≤ 15% (W) /
  20% (B); block/fold consistency (≥ 5/9 blocks, or every fold
  positive).
- **Protocol R fragility:** a pass with F > 0 is fragile and earns
  second-window validation (Protocol L), not admission. A robust pass
  needs base pass AND F = 0. The variation set is V1–V6 from the design
  doc, with ONE amendment: **V4 is now tighter concentration
  (HHI ≤ 0.06, largest month-close share ≤ 20%, largest quarter-close
  share ≤ 32%) instead of top-5 40%**, since top-5 is no longer a
  check. (Revised 2026-11-29 per the C10 review,
  design/ruler_c10_review.md: the 20%/32% are 80% of the 25%/40%
  bars, mirroring the old 20%-vs-25% episode tightening.) V1 cost stress 0.30%, V2 half costs, V3 DD 25%,
  V5 6 blocks (≥ 4/6 positive), V6 random median of seeds {42, 7, 123}
  are unchanged.
- The paper bar sits above this ruler unchanged: pass under at least
  two protocols AND survive second-window (or Protocol L) validation.
  Nothing has cleared it.

## 5. Power rule — the sample-size maths, stated once

Detecting a per-trade edge δ with per-trade volatility σ, two-sided
α = 0.05, 80% power, needs n ≈ ((1.96 + 0.84) · σ / δ)² trades.
For the numbers this project actually sees (δ = 0.30%, σ ≈ 2%):
**n ≈ 350 trades.** The t ≥ 2.0 requirement implies the same order:
a true 0.30% edge at 2% vol reaches expected t = 2.0 only at
n ≈ 178 trades.

**Flagging rule:** any verdict resting on **< 150 pooled trades is
flagged UNDERPOWERED in the verdict line**. 150 trades can detect a
~0.46% edge at 80% power — adequate for large edges, not for the
0.30% bar. The flag does not excuse the result and does not lower
any bar; it states what the sample can and cannot show. The
30-trade minimum is unchanged.

## 6. Verdict labelling — NULL vs INCONCLUSIVE

A future read of ARSENAL.md must not flatten "no edge" and "no power"
into the same word. From test #84 onward:

- **NULL** — a fail on a pooled, adequately powered result (≥ 150
  pooled trades). No edge found at this power. This is a finding
  about the algo.
- **INCONCLUSIVE** — a fail on a thin result (< 150 pooled trades).
  Underpowered. Never written as a flat "rejected" as if it proved
  no edge. This is a finding about the sample.
- A pass is a pass (subject to fragility and validation as in §4);
  the labels apply to failures only. Diagnostics and re-scores are
  not verdicts and carry neither label as an admission claim — but
  the diagnostic table below shows what label each near-miss would
  carry, because that is the point of the rule.

## 7. Diagnostic re-scores under this ruler (gate-validation, not admissions)

Recomputed from the SAVED trade lists — no strategy was re-run. No
past verdict changes: all four were rejected before and are rejected
under this ruler. What changes is the REASON, and for two of them the
label. Full method and data notes in §7.4.

### 7.1 The table

| Near-miss | n | Old verdict | New failing checks | New verdict | Label |
|---|---|---|---|---|---|
| B22 three-sleeve portfolio | 467 | Gate B 7/8 — fail only top-5 (54.67%) | C10 episode only: 68.7% (components) / 29.8% (simultaneous) | FAIL | **NULL** |
| #72 two-sleeve portfolio | 207 | Gate B 7/8 — fail only top-5 (73.94%) | C10 episode only: 84.4% (comp.) / 42.1% (simult.) | FAIL | **NULL** |
| #73 put-write | 94 | Gate W 6/7 — fail only DD (−80.94%), t = 1.53 | DD −80.94%; t = 1.53; C10 episode 64.9% (comp.) / 48.8% (simult., Mar-2020 crash) | FAIL | **INCONCLUSIVE** |
| #83 sector momentum portfolio | 59 | Gate B 4/8 — fail fold-1 return, random fold 2, B&H, concentration | Fold 1 −1.57%; t = 1.94; C10 episode 53.5% (comp.) / 38.3% (simult.) | FAIL | **INCONCLUSIVE** |

### 7.2 What flips, per near-miss

- **B22:** top-5 fail → diagnostic only. t = 2.51 (gross; net-t
  estimate ~2.4, §7.4) now binding and PASSES; bootstrap 95% CI on
  mean gross [0.27%, 1.92%] excludes zero. HHI 0.0141 PASSES (top
  winning trade 5.4% of gross). Folds 3/3 positive, DD 4.15%,
  gross 1.06% > 0.30%, beats random pooled (−20.79% seed 42,
  −18.60% median). The single failing check is C10 — and the
  component that fails it is exactly the Nov–Dec 2024 alt-season
  cluster the design doc predicted: one episode, 2024-09-25 to
  2024-12-28, 62 trades, +340.5 pct-points (68.7%). A second
  episode, the Apr-2025 losing cluster (−147.7 pts, 29.8%), also
  exceeds 25% in absolute terms. Fragility F = 0 over computable
  variations (V1 = base at 0.30%; V2 half costs → pooled 11.78%, no
  flip; V3 DD 25% no flip; V4 tighter HHI 0.06 passes, episode 20%
  fails — base already fails, no verdict flip; V5 6-bucket 5/6
  positive; V6 median random passes). A robust NULL.
- **#72:** same shape, worse episode. t = 2.13 (gross; net-t
  estimate ~2.0, marginal); bootstrap CI [0.19%, 3.27%]. HHI
  0.0338 PASSES (top winning trade 9.8%). Folds 3/3 positive, DD
  5.77%, gross 1.66%. C10 fails on the same Sep–Dec 2024 window:
  +290.7 pts (84.4%), 42 trades. A second episode (Aug–Oct 2026,
  +104.5 pts, 30.3%) also exceeds 25%. V5 check flips within the
  failing verdict (6-bucket consistency 3/6 < 4, while fold
  consistency passes 3/3) — a fragility signal, not a verdict
  flip; F = 0. A robust NULL.
- **#73 put-write:** the new ruler adds a failure and keeps two.
  HHI 0.0146 PASSES easily (top winning trade 2.6% of net) — the
  old top-5 check (25.57%) passed anyway, so concentration was
  never the story here. C10 FAILS under both definitions, and
  under the simultaneous definition it fails for the RIGHT reason:
  the two puts open through the Mar-2020 crash sum to −$8,420.30
  (48.8% of pooled net $17,262.90) — one event, not one trade.
  t = 1.53 FAILS (exact, on net; bootstrap CI [−0.80%, 3.78%]
  includes zero — consistent). DD −80.94% FAILS. Blocks 7/9
  positive pass; return +172.63% passes; beats random passes
  (+172.63% vs seed-42 +112.43%, median +150.24%). Fragility F = 0
  over computable variations (V1 0.30% of $10k notional per trade
  ≈ $30 × 94 = $2,820 → pooled +144.4%, no flip, t ≈ 1.28; V3 DD
  25% no flip; V4 tighter HHI passes, episode fails — base already
  fails; V5 6-bucket 5/6 positive; V6 median passes). The DD
  failure is the sizing problem test #84 exists to fix; the
  episode failure is the crash concentration, which defined-risk
  sizing may or may not fix — #84 must report it.
- **#83 sector momentum:** the most flips. Beats-random (pooled)
  fail → PASS (+16.26% vs seed-42 +0.52%, median +15.52%). Beats-B&H
  fail → NON-BINDING (was +16.26% vs B&H +26.20%). Top-5 fail →
  diagnostic only. HHI 0.0712 PASSES, barely (0.009 from the bar;
  top winning trade 13.8%). New failures: t = 1.94 FAILS (gross;
  net-t estimate ~1.6–1.7; bootstrap CI [0.06%, 3.47%] excludes
  zero, but the t is the binding test and it misses by 0.06);
  fold 1 −1.57% FAILS fold consistency; C10 episode FAILS, 53.5%
  (components — which here are just the three folds, since monthly
  holds chain within a fold) / 38.3% (simultaneous, Feb-2026
  month's three trades). DD 14.08% passes; gross 1.68% passes.
  Fragility: V4 tighter HHI 0.06 would fail (0.0712) — base already
  fails, no verdict flip; V5 5/6 positive; F = 0. INCONCLUSIVE:
  59 trades cannot settle a 1.68% gross edge (t = 1.94 is what a
  real edge looks like at n = 59).

### 7.3 The lesson the diagnostics teach

The concentration story was wrong in the detail and right in the
substance. Top-5 said "a few big trades"; HHI says no — no single
trade dominates any of the four (worst top-1 share is 13.8%, #83).
The real failure is TIME-clustering: in B22 and #72, one
three-month window (Sep–Dec 2024) is 69–84% of the pooled P&L; in
#73, one crash is 49%; in #83, one month is 38%. The check that
catches it is C10, not top-5. And the power story is now explicit:
the two portfolios are NULL (467 and 207 trades — the sample was
big enough to say no edge), while the put-write and the sector
portfolio are INCONCLUSIVE (94 and 59 trades — the sample was not
big enough to say anything either way, and #83's t = 1.94 is the
shape a real edge takes at n = 59).

### 7.4 Data notes — what the saved lists could and could not support

- **B-track lists (B22, #72, #83) carry gross_pct only** — per-trade
  gross return on position notional. No per-trade net $, no position
  size/weight. Therefore: t-stat and bootstrap are computed on
  GROSS (pre-cost) and labelled as such; turnover costs are charged
  at portfolio level and are not in the per-trade series. The cost
  drag on the mean is bounded, not recomputed: total turnover cost
  ÷ estimated total position notional (equal-weight sleeve
  allocations, positions ~$1.5k–$3.3k) gives ~0.02–0.12pp per
  trade for B22/#72 and ~0.22pp for #83. Net-t estimates: B22
  ~2.4 (still passes), #72 ~2.0 (marginal), #83 ~1.6–1.7 (still
  fails). Episode/HHI shares for B are computed on gross
  pct-points (position-normalised), consistent with how the engine
  itself computed top-5 share; dollar-weighted shares would differ
  somewhat because concurrent position counts vary.
- **#73 put-write carries exact net $ per trade** (spread +
  commissions inside net), so its HHI, episode, t and bootstrap
  are exact — no approximation.
- **V5 (6 blocks)** for the B tests was computed by re-bucketing
  trades by entry date into 6 equal time spans and summing gross
  pct-points per bucket — an approximation of the Protocol R
  definition (6 ~12-month blocks from the equity curve), stated
  here, not hidden. For #73 it was computed the same way on net $.
- **V1 for #73** (flat 0.30%) was approximated as 0.30% of $10k
  notional per trade, since options costs are not a % of notional
  in the original run.
- Bootstrap: 10,000 resamples, seed 42, on the per-trade series
  (gross % for B, net % for #73), percentiles 2.5/97.5 of the
  resampled mean. Recomputed t for #73 matches the saved t exactly
  (1.53); recomputed top-5 gross sums match the saved values
  exactly for all three B tests (270.96 / 254.72 / 93.80).

## 8. What runs under this ruler

- **Test #84 — put-write retest with defined-risk sizing** (put
  spreads on SPY+QQQ+IWM pooled). Judged under this ruler. Its
  pre-registration must state the sizing rule (spread width,
  notional-based sizing, contracts per $ capital) BEFORE the new
  drawdown number is seen — the sizing rule is the thing being
  tested, and it cannot be chosen after seeing the drawdown.
- ARGUS, when it lands, is judged primary under W/B with R/C scores
  as diagnostics, per its original brief — this ruler does not
  retroactively change a running test's brief.
- The re-scoring queue in the design doc (strangles v2–v4,
  market-neutral, B7/B12/B16, NATGAS, no-signal control) remains
  gate-validation work under this ruler, not admissions. The
  no-signal control must still FAIL both new gates — if it passes,
  the ruler is vacuous and this file gets rewritten.

## Honesty rules for this ruler (frozen here)

- Thresholds in this file are fixed and are never lowered after
  seeing numbers — including after seeing the diagnostic re-scores.
- The episode definition (§2.1) is frozen as amended. It is not
  re-amended to rescue a future result.
- A fragile pass is not an admission. An underpowered fail is
  INCONCLUSIVE, not a rejection of the algo. A powered fail is
  NULL — and NULL means no edge at this power, not no edge in the
  universe.
- The paper bar is unchanged and sits above all of this.
