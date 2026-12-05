# Ruler review of literal C10 — licensed by Control A2

**Status: REVIEW DOCUMENT, not an amendment.** This review was
triggered by the pre-registered §5.3 row in
`design/positive_control.md` (Control A2 landing on "literal C10
fails alone, (b)/(c) within the block-shuffle distribution") and
opened by the user's explicit decision ("Open the C10 ruler
review", 2026-11-29). It proposes a recommendation. It does NOT
amend `ruler_v2.md`, does NOT change any verdict, does NOT
re-score any test, and does NOT touch the index. The user decides
whether the recommendation is adopted; if adopted, the revision
is pre-registered (this document) before any test runs under it,
and applies to future tests only.

**Date:** 2026-11-29. **Trigger:** Control A2-Hurst, FAIL 8/9,
NULL — the only failing binding check is literal C10 (episode
0.3080), every other check passes (t 6.27, DD −8.46%, blocks 9/9,
fragility F = 0).

## 1. The question

Is literal C10 — largest episode share ≤ 25%, episode = the
maximal set of trades open simultaneously on one date, each
trade counted at its FULL net P&L, divided by |pooled net P&L|
(Ruler v2 §2.1) — miscalibrated for always-invested multi-hold
systems? "Always-invested multi-hold" means the design class
#87 and Control A2 share: a system that is invested most of the
time, holding ~40 overlapping multi-month positions, so that on
any date a large fraction of the book's eventual P&L is sitting
in open positions.

## 2. The evidence

### 2.1 A2's case (verified from the raw trade list, not copied)

Recomputed from `control_a/results/control_a_trades_A2-Hurst.csv`
(1,170 trades) by this review, reproducing the run's numbers
exactly:

- Pooled net **+$17,229.43**. Largest episode **0.3080** on
  2001-01-01: **44 trades** open simultaneously, net **+$5,305.90**
  — a broad cross-market set (energy, agriculture, equities, FX,
  bonds), not a single-market bet. HHI **0.0059** passes easily.
- Largest month-close share (b) **0.1059** (2009-12); largest
  quarter-close share (c) **0.1291** (2009-Q4). Excluding
  window-end forced closes: 0.0697 / 0.1026. Both pass the fixed
  25%/40% bars by a wide margin, under either convention.
- The episode share is not one freak date. The top five
  simultaneous-episode shares are 0.3080, 0.3051, 0.3002, 0.2988,
  0.2986 (2001-01-01, 2001-03-01, 2003-10-01, 2001-05-01,
  2003-09-01). The book **persistently** reads ~30% on many
  dates. A bar of 0.35 would pass A2 with 4.2pp of margin; a bar
  of 0.31 would barely pass.
- Timing is real, not long bias: real +172.29% vs single-month
  shuffle median −49.33% (timing adds ~221pp). Fragility V1–V6
  all 8/9, F = 0 — the C10 fail is robust to every variation,
  including V4's tighter episode bar (20%).

### 2.2 The mechanism: the check is structural for this class

The literal check sums each open trade's **full lifetime** net
P&L on the episode date. A trade that ran for eight months and
made $400 contributes all $400 to the "episode" on any date it
happens to be open alongside 43 others. For an always-invested
book, the "episode" on a typical date is therefore close to the
whole book — not because the P&L is concentrated in one market
move, but because the book is always invested and its positions
are long-lived. The check as defined cannot be passed by this
design class even when the P&L is spread across months and
quarters: that is exactly the condition §5.3 row 2 pre-registered.
#87 showed the same structure at 85–99% (mean hold 157 days,
~43 open trades); A2 shows it at ~30% on a book whose closes
are demonstrably spread (0.1059 / 0.1291).

### 2.3 The discriminator: (b)/(c) separate A2 from the real clusters

The month/quarter **close** shares measure the same underlying
concern — P&L landing in one period — on realised closes rather
than on open positions. Recomputed by this review from the saved
trade lists (method validated by reproducing the published
simultaneous-episode shares exactly: B-22 0.2981, #72 0.4209,
#83 0.3830):

| Case | Literal C10 | (b) month-close | (c) quarter-close | Clustering real? |
|---|---|---|---|---|
| **A2** | 0.3080 FAIL | 0.1059 PASS | 0.1291 PASS | No — closes spread |
| B-22 (3-sleeve) | 0.2981 FAIL | 0.5658 FAIL | 0.6830 FAIL | Yes — Nov 2024 / Q4 2024 |
| #72 (2-sleeve) | 0.4209 FAIL | 0.8139 FAIL | 0.8383 FAIL | Yes — Nov 2024 / Q4 2024 |
| #87a | 0.9871 FAIL | 0.2827 FAIL* | 0.3012 PASS | Mixed — see §2.5 |
| #87b | 0.8517 FAIL | 0.8723 FAIL* | 1.2857 FAIL* | Yes |
| #87c | 0.9135 FAIL | 0.2638 FAIL* | 0.2868 PASS | Marginal — see §2.5 |
| #83 | 0.3830 FAIL | 0.2570 FAIL | 0.3221 PASS | Marginal — see §2.5 |
| Control B | 23.972 (artifact) | 20.7559 / 2.8805 (artifact) | 20.5237 / 2.8483 (artifact) | Not adjudicable — §2.6 |

\* #87 (b)/(c) are ex window-end forced closes (the §5.1
numbers). With the artifact included they are 0.4834 / 0.7503 /
0.4946 for (b) and 0.4805 / 0.7450 / 0.4893 for (c) — see §4.4
for why the ex-artifact convention is the binding one.

The decisive fact in this table: **B-22's literal episode
(0.2981) is SMALLER than A2's (0.3080), while B-22's closes are
genuinely clustered (month 56.6%, quarter 68.3%) and A2's are
spread (10.6% / 12.9%).** The literal check's ordering is
inverted relative to the truth it exists to measure. No
threshold on the literal check can separate these two cases —
that is proven in §3.2, and it is the strongest evidence in
this review. The (b)/(c) close shares separate them cleanly.

### 2.4 The block-shuffle anchor: the archetype's own lumpiness

A2's 12-month block-shuffle anchor (200 shuffles, same engine):
largest-month median **0.3921**, p5 0.1273, p95 2.821; largest-
quarter median 0.4367, p95 3.2714. The 24-month sensitivity
agrees (month median 0.436, p95 3.4547). Two readings follow:

- **The fixed 25% month bar is below the archetype's median
  month share (39%).** For this design class, a 25% bar fails a
  typical book more than half the time. The bar is not a
  concentration bar for this class; it is a "did you get lucky"
  bar. Any (b)-based check needs a tolerance or an adjudicator
  for marginal exceedances — §4.2 supplies one.
- **The anchor's p95 is denominator-driven and weak as a
  threshold.** Shuffled runs' pooled totals are small (median
  return −49%, ~3.5× smaller in magnitude than the real's
  +$17,229), and shuffles landing near zero explode their
  shares — hence p95 282%. The p95 cannot adjudicate on its own:
  it would let almost anything through. The anchor's informative
  part is its **median**, not its tail. This review therefore does
  NOT recommend the anchor's p95 as a standalone threshold (§4.2
  pairs it with a marginality condition, and requires the
  denominator guard on the anchor itself).

One correction to the raw comparison, stated honestly: the
control's write-up notes that deflating the shuffled shares by
the ~3.5× denominator ratio puts the real (0.1059) **around the
deflated median (~0.112)**, not well below it. The conclusion —
A2's lumpiness is typical for the archetype, not excess — holds
under both readings, but the margin is thinner than the raw
0.1059-vs-0.3921 comparison suggests. The real sits far below
p95 under either reading.

### 2.5 Outside evidence: the live index is as lumpy or lumpier

SG Trend Index 1999–2009 (fetched from the package, directional
only — monthly index returns, funded vs the control's excess
returns): largest month share **0.1197** (Dec 2000), largest
quarter **0.2741** (Q4 2000), vs A2's 0.1059 / 0.1291. The live
trend index is as lumpy or lumpier than the control on both
measures. Trend-following is lumpy by nature; the control is
less lumpy than the live index. Caveats: 1999–2009 only, index
returns not trade closes, funded returns modestly favour the
index.

### 2.6 The counterweights (weighed, not dismissed)

- **A2's P&L is commodity-carried.** Largest asset-class share:
  Commodities **62.85%** (+$10,827.87) vs the 50% §5 bar
  (62.52% excluding window-end exits). All four classes are
  positive (Equities +$3,282.50, Bonds +$1,675.03, FX
  +$1,444.03), and the top-5 markets are all energy/agriculture
  (CL1 +$1,193.62, HO1 +$1,123.71, LH1 +$1,065.39, CO1
  +$1,041.38, QS1 +$1,004.29; worst market −$28.69) — so
  concentration is not wholly absent. **This review's
  recommendation does not make A2 pass:** A2 still fails the
  §5 asset-class bar under the revised ruler, and its overall
  outcome stays FAIL. The revision corrects the C10 measurement;
  it does not manufacture a pass for A2. The asset-class bar is
  a separate dimension and is NOT part of this recommendation;
  whether it wants its own review is a question for the user,
  not this document.
- **A1 is VOID and its anchor is not robust.** A1 (b)/(c) pass
  (0.1444 / 0.2150), but A1 fails on return/t, and its anchor
  comparison is not robust (shuffled |pooled| 2.7× the real's,
  deflating their shares). This review leans nothing on A1.
- **Control B is VOID and its shares are uninterpretable.**
  Pooled +$104.37; episode 23.972 (2,397%), month 20.7559
  (2,076%) with window-end exits, 2.8805 (288%) without. B fails
  on t (0.0068), DD (−30.11%), blocks (3/9) and beats-random
  regardless of concentration. Its (b)/(c) are denominator
  artifacts (F-12), and no C10 option changes its verdict. What
  B does license is the **denominator guard** (§4.3): shares
  against |pooled net| are uninterpretable when |pooled net| is
  small, and must be flagged not-adjudicable rather than read.
- **#73's (b)/(c) could not be recomputed.** The saved
  `put_write.json` carries aggregates only — no per-trade list
  at exit-date granularity. #73 fails on DD (−80.94%) and t
  (1.53) regardless, so its verdict does not hinge on
  concentration; the gap is recorded, not papered over.

## 3. Options considered

### 3.1 Option 1 — Leave literal C10 as-is (REJECTED)

The check stays binding at 25%. A2's fail stands. The cost:
the gate cannot say yes to this design class on concentration,
ever — the check is structurally unpassable for it (five
episode dates at ~30% for A2; 85–99% for #87; the archetype's
own median month share is 39%, above the 25% bar). The
positive control's purpose — prove the gate can say yes to a
real premium — stays unfulfilled for this class. The benefit:
no loosening, no risk to the five real-clustering verdicts.
But the evidence in §2 is not "one observation": it is a
mechanism (full-lifetime P&L summed over open positions) plus
a demonstrated inversion (B-22 reads smaller than A2 while
being genuinely clustered). A check that cannot distinguish
the two cases it exists to separate is miscalibrated by
construction, and leaving it as-is would knowingly keep a
check that fails typical books of this class. Rejected.

### 3.2 Option 2 — Raise the bar (e.g. 25% → 35%) (REJECTED)

A bar of 35% would pass A2 (0.3080). It would also pass B-22
(0.2981) — and C10 was B-22's **only** failing check, so B-22
would be 9/9 in the what-if. B-22's clustering was real
(Nov 2024 month 56.6%, Q4 2024 quarter 68.3%). Worse, the
rejection is structural, not marginal: **no threshold on the
literal check separates A2 from B-22**, because B-22's episode
(0.2981) is smaller than A2's (0.3080). Any bar that passes
A2 (≥ 0.3080) also passes B-22; any bar that fails B-22
(< 0.2981) also fails A2. The scalar does not order the cases
by the truth. A bar raise is not just arbitrary — it is
provably incapable of doing the job. Rejected.

### 3.3 Option 3a — Replace literal C10 with (b)/(c), fixed bars only (NOT RECOMMENDED)

Binding check 7 becomes HHI ≤ 0.08 AND month-close ≤ 25% AND
quarter-close ≤ 40%. On the observed cases: A2 passes;
B-22/#72/87b fail decisively; 87a fails (b) by 3.27pp,
87c by 1.38pp, #83 by 0.70pp — all marginal. The problem:
those three marginal (b) fails are all **below the archetype's
own median month share (39%)** — they are typical lumpiness
for the class, not excess clustering. Fixed bars alone would
repeat the C10 error one level down: a bar the archetype
typically exceeds. Not recommended as the final form — but its
outcomes are recorded in §5, because the fixed-bar reading is
the fallback if the user does not want the adjudication in
§3.4.

### 3.4 Option 3b — Replace literal C10 with (b)/(c) + adjudication (RECOMMENDED)

Binding check 7 becomes HHI ≤ 0.08 AND month-close share
≤ 25% AND quarter-close share ≤ 40%, computed **excluding
window-end forced closes**, with the **denominator guard**
(§4.3) and a **marginal-exceedance adjudication** (§4.2).
Literal C10 stays computed and reported as a diagnostic, never
binding. Exact proposed wording is in §4. This is the
recommendation: it measures realised time-clustering (what
Ruler v2 §7.3 says the real failure is), it separates A2 from
B-22/#72 cleanly, and it keeps every decisive real-clustering
verdict intact (§5).

### 3.5 Option 4 — Downgrade rule: C10 stays binding, lone fail + (b)/(c) pass → diagnostic (CONSIDERED, NOT RECOMMENDED)

A lone literal-C10 fail with (b)/(c) passing against the anchor
would downgrade C10 to a diagnostic and judge the variant on
the other eight checks. Its outcomes on the observed cases
match Option 3b. It is the more conservative diff to the ruler.
Not recommended because it keeps a known-bad check in the gate
with an exception that fires every time the check meets this
design class — a check that needs an exception whenever it
fires on a whole class is the wrong check, not a check with an
exception. Option 3b states the measurement directly instead
of routing it through an exception.

### 3.6 Option 5 — Redefine the episode (daily mark-to-market, or close-date clustering) (CONSIDERED, SET ASIDE)

The quantity the literal check gestures at — how much P&L was
exposed to the same market move at the same time — is most
directly the **daily** mark-to-market P&L of the open book.
But daily MTM is not in any saved trade list (only entry/exit
dates and total net $), so it cannot be computed consistently
across past tests, and it would need engine changes for future
ones. Close-date clustering at daily granularity is (b) at a
finer grain and adds nothing over (b) monthly for this class
(A2's closes are monthly rebalances by construction). Set
aside: (b)/(c) already capture the realised version of the
same concern, from data every test already records.

## 4. The recommendation — exact proposed wording

**RECOMMENDATION: adopt Option 3b.** Replace literal C10 as
the binding concentration check with the month/quarter close
shares, with the denominator guard and the marginal-exceedance
adjudication. Literal C10 stays as a reported diagnostic.

### 4.1 Ruler v2 §1, check 7 — replace the row

| # | Check | Threshold | Binding? |
|---|-------|-----------|----------|
| 7 | Concentration | HHI ≤ 0.08 AND largest month-close share ≤ 25% AND largest quarter-close share ≤ 40% (both excluding window-end forced closes; denominator guard §2.2; marginal-exceedance adjudication §2.3) | Yes — see §2. Literal C10 (largest episode share) is a reported diagnostic only. |

### 4.2 Ruler v2 §2 — replace the C10 bullet; add §2.2 and §2.3

**C10 — Max episode share (DIAGNOSTIC ONLY, no longer
binding).** share(E) = |P_E| / |P_pooled|, P_E the net P&L of
episode E (maximal simultaneously-open set, Ruler v2 §2.1),
P_pooled the pooled net P&L. Computed and reported for every
test, never a fail on its own. Retained because it carries
information about open-position overlap that the close shares
do not, and because a future review may revisit it.

**C10a — Month-close share (binding).** (b) = |net P&L of
trades closing in a single calendar month| / |pooled net P&L|,
**excluding window-end forced closes** (the final-day
force-close of positions open at the window end; F-13). Bar
≤ 25%. The with-window-end figure is reported alongside as a
diagnostic.

**C10b — Quarter-close share (binding).** (c) = |net P&L of
trades closing in a single calendar quarter| / |pooled net P&L|,
excluding window-end forced closes. Bar ≤ 40%. The
with-window-end figure is reported alongside as a diagnostic.

**§2.2 Denominator guard (F-12, now a rule, not a note).**
When |pooled net P&L| < 5% of capital ($500 on a $10,000
book), the (b)/(c) shares — and the literal C10 — are **not
adjudicable**: they are reported as diagnostics and flagged
"not adjudicable (denominator)", and the concentration check
is not read. The verdict then rests on the other checks (on a
near-zero pooled total, return/t will fail anyway, as in
Control B). For B-track lists denominated in gross
pct-points, the equivalent floor is |pooled| < 5 pct-points;
their pooled totals run in the hundreds, so the guard does not
bind there in practice.

**§2.3 Marginal-exceedance adjudication.** If (b) or (c)
exceeds its fixed bar, the test runs the block-shuffle anchor
(§5.4 of the control design: 12-month blocks, 200 shuffles,
same engine; 24-month sensitivity), with the denominator
guard applied to the anchor shares (shuffles with |pooled| <
5% of capital are excluded from the anchor distribution). An
exceedance **≤ 5pp over its fixed bar** that sits **within
the guarded anchor distribution (≤ p95)** does NOT fail the
check: it is reported as "within archetype distribution" and
the concentration finding goes to review, per the control's
§5.4 logic. An exceedance **> 5pp over its fixed bar** fails
regardless of the anchor. Rationale, stated with the rule:
the anchor's median month share for this design class is
~39% (Control A2), above the 25% bar — so small exceedances
of the bar are typical lumpiness, not clustering; but the
anchor's p95 is denominator-driven and wide, so the anchor
alone cannot adjudicate, and the 5pp marginality condition
does the discriminating work. Calibration note: the observed
marginal exceedances are 0.70pp (#83), 1.38pp (#87c) and
3.27pp (#87a); the observed real exceedances are 28pp and
above (B-22 (c) 28.3pp, (b) 31.6pp; #72 56pp+; #87b 62pp+).
Any threshold from 5pp to 20pp gives identical outcomes on
all observed cases; 5pp is the pre-registered value because
it sits closest to the observed marginal cluster. The anchor
is run ONLY to adjudicate an exceedance, not for every test.

### 4.3 Ruler v2 §4, fragility V4 — replace the concentration variation

V4 is now **tighter concentration (HHI ≤ 0.06, largest
month-close share ≤ 20%, largest quarter-close share ≤ 32%)**
instead of (HHI ≤ 0.06, episode ≤ 20%). The 20%/32% are 80%
of the 25%/40% bars, mirroring the old 20%-vs-25% episode
tightening. A2's (b) 0.1059 / (c) 0.1291 pass V4.

### 4.4 Conventions fixed with the revision

- **Window-end:** binding (b)/(c) exclude window-end forced
  closes; with-artifact figures are reported as diagnostics.
  (F-13: the force-close is a measurement artifact, not the
  strategy's clustering.)
- **Pre-registration:** this review document IS the
  pre-registration. If the user adopts it, the revision
  applies to future tests only. No past verdict changes, no
  re-score of any test, including #87 and Control A2.
- **First test under the revised ruler** reports its guarded
  anchor distribution (median, p95) alongside the verdict, so
  the adjudication's calibration is visible rather than assumed.

## 5. Retrospective what-if — what each option would have done (analysis only, never a re-score)

All verdicts below stand as recorded. The "what-if" column
says what the concentration check would have read under each
option, had the option been the ruler at the time. The verdict
column says whether the test's overall verdict would have
changed in the what-if (other failing checks are listed so
the reader can see what actually decides each verdict).

| Test | Literal C10 (as judged) | (b) / (c) ex-artifact | Option 2: bar 35% | Option 3a: (b)/(c) fixed bars | Option 3b (recommended): (b)/(c) + adjudication | Verdict in the what-if |
|---|---|---|---|---|---|---|
| **A2** | 0.3080 FAIL | 0.1059 / 0.1291 PASS | PASS | PASS | PASS | Still FAIL overall — §5 asset-class bar 62.85% vs 50% still fails. The revision corrects the measurement; it does not manufacture a pass for A2. |
| A1 | 0.1444 PASS | 0.1444 / 0.2150 PASS | PASS | PASS | PASS | None — VOID on return/t regardless. |
| **#87a** | 0.9871 FAIL | 0.2827 FAIL / 0.3012 PASS | FAIL | (b) FAIL | (b) exceedance 3.27pp ≤ 5pp, within anchor → PASS on concentration | None — fails DD −15.61% regardless. |
| **#87b** | 0.8517 FAIL | 0.8723 FAIL / 1.2857 FAIL | FAIL | FAIL | Exceedances 62pp+ > 5pp → FAIL | None — fails t (1.15) and DD (−16.33%) regardless. |
| **#87c** | 0.9135 FAIL | 0.2638 FAIL / 0.2868 PASS | FAIL | (b) FAIL by 1.38pp | (b) exceedance 1.38pp ≤ 5pp, within anchor → PASS on concentration | **CONSEQUENTIAL: under 3b, 87c would be 9/9 in the what-if — it fails no other check (DD −14.85% passes, t 2.07 passes, blocks 5/9 pass). Under 3a it still fails, on (b) by 1.38pp. Its recorded verdict (FAIL 8/9 NULL) stands either way — no re-score.** |
| B-22 | 0.2981 FAIL | 0.5658 FAIL / 0.6830 FAIL | **PASS — and C10 was its only failing check, so B-22 would be 9/9 in the what-if** | FAIL | Exceedances 28pp+ > 5pp → FAIL | Bar-raise flips B-22 to a pass (rejected in §3.2). Under 3a/3b it stays failed. |
| #72 | 0.4209 FAIL | 0.8139 FAIL / 0.8383 FAIL | FAIL | FAIL | FAIL | None under any option. |
| #73 | 0.488 FAIL (Mar-2020) | not computable from saved aggregates | FAIL | unknown | unknown | None — fails DD (−80.94%) and t (1.53) regardless. |
| #83 | 0.3830 FAIL | 0.2570 FAIL / 0.3221 PASS | FAIL | (b) FAIL by 0.70pp | (b) exceedance 0.70pp ≤ 5pp, within anchor → PASS on concentration | None — fails fold 1 and t (1.94) regardless. |
| Control B | 23.972 (artifact) | 20.7559 / 20.5237 with; 2.8805 / 2.8483 without (artifact) | FAIL | Not adjudicable (guard) | Not adjudicable (guard) | None — VOID on t (0.0068); fails DD/blocks/beats-random regardless. |

Reading the table as a whole:

- **Option 2 (bar raise) is the only option that flips a
  real-clustering verdict in the what-if** — B-22 to 9/9. That
  alone disqualifies it, and §3.2 shows the disqualification
  is structural (no threshold separates A2 from B-22).
- **Option 3a (fixed bars only) flips nothing.** It changes
  A2's C10 reading only. Every other concentration verdict
  stands, including 87c's (marginal (b) fail).
- **Option 3b (recommended) flips one what-if: 87c to 9/9.**
  That is the consequential finding of this review and the
  user must decide with it in view. It follows from two
  premises, both stated so they can be challenged: (i) the
  binding (b)/(c) convention is ex window-end forced closes
  (under the with-artifact convention, 87c's (b) is 49.46% —
  a 24pp exceedance — and it fails under 3b too); (ii) a
  1.38pp exceedance of a bar the archetype typically exceeds
  (median 39%) is typical lumpiness, not clustering. If the
  user rejects either premise, the recommendation falls back
  to 3a, under which 87c still fails. **87c's recorded verdict
  (FAIL 8/9 NULL) stands under every option — this table is
  analysis, not a re-score, and no revision applies
  retroactively.**
- **A2 still fails overall under every option**, on the
  asset-class bar. No option in this review rescues A2, and
  none rescues any other test's recorded verdict.

## 6. What this review does not decide

- **The asset-class bar (62.85% vs 50% for A2).** It is a
  genuine concentration finding and the reason A2's overall
  outcome does not change under the recommendation. Whether
  the 50% asset-class bar is itself calibrated for a
  trend-following book (whose P&L is naturally
  commodity-tilted in some windows) is a separate question,
  for a separate review if the user wants one. This review
  takes no position on it.
- **The 87c what-if, exactly.** The anchor adjudication for
  87c uses A2's anchor (the only anchor in existence), not a
  #87-specific one. The 87c what-if pass is therefore
  indicative, not established. If the user wants it settled
  exactly, a #87 block-shuffle anchor can be run as a
  diagnostic (new computation, not a re-score — 87c's recorded
  verdict stands either way). This review does not require it.
- **The 5pp marginality threshold.** It is a judgment call,
  calibrated by the observed gap (marginal ≤ 3.27pp, real
  ≥ 28pp). Any value from 5pp to 20pp gives identical outcomes
  on all observed cases. The user may confirm 5pp or pick
  another value in that range without changing any outcome in
  §5.
- **The ex-artifact convention.** Binding (b)/(c) exclude
  window-end forced closes, per F-13. The user may confirm it
  or keep the with-artifact convention — but note the
  dependency in §5: under the with-artifact convention, 87c
  fails (b) by 24pp and the 3b what-if pass for 87c disappears.

## 7. Method note — what was recomputed, and how it was checked

- **A2:** recomputed from
  `control_a/results/control_a_trades_A2-Hurst.csv` (1,170
  trades): pooled, (b), (c), simultaneous-episode shares.
  Reproduces the run's numbers exactly (pooled $17,229.43,
  episode 0.3080 on 2001-01-01, (b) 0.1059, (c) 0.1291).
- **B-22, #72, #83:** recomputed from the saved fold trade
  lists (`framework_b/results/portfolio_sleeves_b.json`,
  `portfolio_sleeves_2way_b.json`,
  `sector_momentum_portfolio_b.json`), on gross pct-points —
  the same units the Ruler v2 §7 diagnostics used. Method
  validated by reproducing the published simultaneous-episode
  shares exactly (B-22 0.2981, #72 0.4209, #83 0.3830).
- **#87:** (b)/(c) and checks read from
  `step3_test87/results/test87.json` (with- and ex-window-end
  figures in `window_end_diagnostic`); gate scores verified
  per variant (87a 7/9, 87b 6/9, 87c 8/9, episode the only
  failing binding check for 87c).
- **Control B:** read from `control_b/results/control_b.json`
  (pooled +$104.37, episode 23.972, month 20.7559 / 2.8805,
  t 0.0068, DD −30.11%, blocks 3/9, VOID).
- **#73:** (b)/(c) not recomputable — `put_write.json`
  carries aggregates only, no per-trade list at exit-date
  granularity. Its verdict does not hinge on concentration
  (DD −80.94%, t 1.53).
- **Anchor numbers:** A2's 12m/24m block-shuffle anchor from
  `control_a.json` (`block_shuffle_anchor_12m`,
  `block_shuffle_anchor_24m_sensitivity`); SG Trend from
  `control_a.md` §6.5. No new engine runs were performed for
  this review and no numbers were re-scored.

## 8. Decision requested

The user decides:

1. **Adopt Option 3b as written in §4?** (Recommended.)
   If yes, the revision is pre-registered by this document and
   applies to future tests only; `ruler_v2.md` is amended by a
   separate, explicit step — not by this review.
2. **If not 3b:** fall back to 3a (fixed bars only, no
   adjudication), adopt Option 4 (downgrade rule), or leave
   C10 as-is (Option 1)? Each is stated with its §5 outcomes
   above, so the choice is made with the consequences visible.
3. **Confirm the two judgment calls:** the 5pp marginality
   threshold (any 5–20pp gives identical outcomes on observed
   cases) and the ex-artifact (b)/(c) convention (decides the
   87c what-if).
4. **Optional:** run a #87-specific block-shuffle anchor as a
   diagnostic to settle the 87c what-if exactly, and/or open a
   separate review of the asset-class bar.

No agent amends the ruler unilaterally (positive_control.md
§8 item 3). No revision applies retroactively to any past
verdict.
