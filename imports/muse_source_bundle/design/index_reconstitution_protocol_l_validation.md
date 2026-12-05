# Protocol L second-window validation — test #100, index reconstitution drift

**Status: PRE-REGISTERED 2026-11-30, frozen before any signal is computed.**

No per-window return, no per-window t-stat, and no borrow outcome has
been computed or looked at under this document. The only numbers
derived while designing are EVENT COUNTS from the change records
(counts only, never returns) and the power arithmetic in §3. No signal
is computed under this document. A separate run agent executes under
this frozen design.

**Parent design:** `arsenal/design/index_reconstitution_test100_preregistration.md`
(frozen 2026-11-30, test #100).
**What is validated:** #100's verdict — PASS 9/9, FRAGILE (F = 1),
pooled +29.01% (+$2,900.70), t = 2.07, 366 trades (262 long additions,
104 short deletions). NOT admitted: a fragile pass earns Protocol L
validation, not admission.
**Validation directory:** `arsenal/index_reconstitution_test100/validation/`
(all run outputs go here; #100's `results/` are not overwritten).

## 0. Guardrail

**If this validation comes back VALIDATED, what does it rule out that
we don't already know?** It rules out that #100's pass was a
single-window artefact — a back-loaded result (B9 alone is 55.3% of
pooled P&L; 2010–2019 net −$58.37, 2019–2026 +$2,959.07) riding one
episode of the window. A validated result shows the drift present in
≥ 2 of 3 independent time slices, with the timing placebo clearing in
every slice. A WITHDRAWN result rules out the #100 pass as a paper
candidate and closes this construction as a lens (per finding F-06) —
it does not re-label #100's recorded verdict, which stands as a
fragile pass on its window.

## 1. Sub-windows — fixed, neutral rule

Three non-overlapping sub-windows of 2010–2026, aligned to #100's
already-fixed Protocol W block boundaries (B1–B3 / B4–B6 / B7–B9).
Those boundaries pre-exist in the frozen #100 design (§4), so they
cannot have been placed to flatter a result. No boundary was placed
using #100's published block P&L (B1–B9 nets) or any per-period
return.

| Window | Dates (effective-date span) | = Protocol W blocks |
|---|---|---|
| **W1** | 2010-01-01 → 2015-08-11 | B1–B3 |
| **W2** | 2015-08-12 → 2021-03-21 | B4–B6 |
| **W3** | 2021-03-22 → 2026-10-30 | B7–B9 |

- **Assignment: by ADJUSTED effective date E** (§5.1 of the #100
  design: E is the row's Effective Date if it is a trading day on
  the SPY-bar calendar, else the next trading day). A trade belongs
  to the sub-window containing its adjusted E. This differs from
  #100's blocks, which were entry-date assigned; the validation uses
  effective-date assignment because the window and the event are
  defined by E. A trade whose 5-day hold straddles a boundary
  (entry in one window, exit in the next) still belongs to the
  window of its E, and its full P&L counts in that window.
- **One continuous run, bucketed afterwards.** The run agent
  re-applies the #100 construction VERBATIM in a single continuous
  run over 2010–2026 (same engine, same prices, same calendar),
  then buckets the resulting trades by adjusted E. The slot cap
  (max 10 concurrent) and no-pyramiding operate on the continuous
  run, not per window — per-window runs would change behaviour at
  boundaries and would not be the #100 construction.
- **No warm-up, no in-sample fit, no walk-forward.** #100's rule
  has no parameter estimated from data (the 5-trading-day lag is a
  stated convention, the keyword list is a stated list, sizing is
  fixed). Every trade is OOS by construction. The sub-windows are
  therefore TIME SLICES of the same OOS rule, NOT walk-forwards
  with initial history. Protocol L's "each window its own
  walk-forward" language does not apply here: there is no initial
  history to fit on and nothing to re-fit per window.
- **Construction re-applied verbatim (§5 of the #100 design):**
  A = 5th trading day before E; entry open of A+1; exit close of
  E; 5-trading-day hold; long additions / short feasible deletions;
  $1,000 notional per position, max 10 concurrent, 0.05% round-trip
  costs, $10,000 capital; deletion feasibility rules (§5.4:
  non-empty non-acquisition Reason via the frozen keyword list,
  full-window price data, no pyramiding); SPY-bar trading calendar.

### Expected event/trade counts per window (counts only, from the change records)

Verified from the change records 2026-11-30 (see §6). Maximum
tradeable = additions + non-acquisition, non-empty-Reason
deletions, before the price-data rule.

| Window | Change rows | Additions | Feasible deletions | Max tradeable | Expected realised trades* |
|---|---|---|---|---|---|
| W1 | 100 | 100 | 49 | 149 | ≈ 107 (≈ 77 long + ≈ 30 short) |
| W2 | 143 | 137 | 53 | 190 | ≈ 137 (≈ 106 long + ≈ 32 short) |
| W3 | 118 | 103 | 71 | 174 | ≈ 122 (≈ 79 long + ≈ 43 short) |
| **Total** | **361** | **340** | **173** | **513** | **≈ 366** |

\* Expected realised trades apply #100's realised leg yields
(counts only: long 262/340 = 77.1%, short 104/173 = 60.1%,
overall 366/513 = 71.3%) to each window's maximum tradeable.
These are expectations, not targets: the realised counts are what
they are, and no count shortfall is patched. Per-window minimum
for judging is 30 trades (Gate C C5 analogue, §2.2); expected
n ≈ 107–137 per window, so this is a guard, not an expected
outcome. Distinct effective dates per window: W1 83, W2 109,
W3 78.

## 2. Per-window judging and the overall verdict rule

### 2.1 What is judged per window

Each sub-window is judged under Protocol W + Ruler v2 (revised C10
in force) with its own placebo, exactly as #100 §8–§9, with ONE
frozen exception stated in §2.2 (the t-stat is reported, not
binding, per window — the power reason is §3).

Per window, the run agent reports the FULL 9-check Ruler v2 score
(return > 0%; beats random seed 42 + 5-seed median; avg gross/trade
> 0.05%; ≥ 30 trades; max DD ≤ 15%; concentration HHI ≤ 0.08 AND
month/quarter close shares ≤ 25%/40% ex window-end, denominator
guard, marginal-exceedance adjudication; block consistency within
the window's own Protocol W blocks — ≥ 2 of the window's 3 blocks
positive, the 5/9 rule scaled to 3 blocks; t ≥ 2.0 on mean
per-trade net return + bootstrap 95% CI, 10,000 resamples, seed 42;
month breadth ≥ 12) and the per-leg scores, as diagnostics.

Per-window definitions (frozen, so the run agent does not choose):
- **C1 return:** sum of net $ of the window's trades (bucketed by
  adjusted E) > 0, on $10,000 capital.
- **C4 gross edge:** mean gross % per trade in the window >
  0.05% cost.
- **C6 drawdown:** max drawdown read off the CONTINUOUS
  full-window daily equity curve over the window's date span
  (peak and trough both inside the span; the window-start equity
  counts as a peak candidate). No capital restart per window.
- **Block consistency (diagnostic):** the window's 3 Protocol W
  blocks, net > 0 in ≥ 2 of 3.
- **Placebo (binding, §2.3):** event-date shuffle, 200
  permutations, seed 42, same construction as #100 §9, but the
  shuffled effective dates are drawn uniformly from the trading
  days INSIDE the window (not the full 2010–2026 window), keeping
  ticker, leg/direction, and the 5-trading-day hold. Same skip
  rules for missing bars. Void triggers V-1/V-2/V-3 exactly as
  #100 §9 (V-1: real pooled window return ≤ placebo median;
  V-2: median placebo ≥ 50% of the real window return; V-3:
  placebo t ≥ 2.0 in ≥ 5% of the 200 permutations).
- **Sign:** mean gross % per trade in the window, compared with
  the pooled mean gross % per trade.

### 2.2 The binding per-window pass rule (frozen)

The per-window PASS for the ≥2-of-3 count is **Gate C's
return/gross-edge/drawdown trio only — C1, C4, C6** — exactly as
the canonical Protocol L doc states. The per-window t ≥ 2.0 check
is REPORTED with its bootstrap CI and is NOT binding per window.
A per-window t < 2.0 is therefore NOT a pass, and NOT proof of no
edge: at n ≈ 120 and σ = 7.32% a real edge of the pooled size
(0.79%/trade) gives expected t ≈ 1.2 (§3), so t < 2.0 is the modal
outcome even when the edge is real. What a per-window t < 0 (a
negative mean) means is different: it fails C1 outright and, if
the window's gross edge flips sign against the pooled edge, it
trips the no-sign-flip rule (§2.4).

### 2.3 Reconciliation of the two sources (stated explicitly)

Two sources bear on the overall rule, and they do not say the same
thing on their face:

- (a) The canonical Protocol L doc (`design/new_protocols_gates.md`):
  a pass means ALL THREE of (1) pooled Gate C passes on pooled
  trades across all three windows, (2) Gate C's C1/C4/C6 pass in
  ≥ 2 of the 3 windows individually, (3) no sign flip in gross
  edge. A Protocol L pass REPLACES the second-window requirement.
- (b) The validation brief: "Protocol L pass requires all three
  windows to pass."

The frozen rule below adopts (a) as the canonical definition and
honours (b) in its substance: **all three windows are judged, all
three must clear their own placebo, and none may flip sign** — the
"all three" requirement is enforced on the placebo and the sign
flip, where it is discriminating at this scale. It is NOT enforced
as a full 9-check pass (including t ≥ 2.0) in every window, because
at realised σ = 7.32% a per-window t ≥ 2.0 bar has ≈ 19–23% power per
window even if the edge is real and uniform (≈ 1% for all three),
so that reading would make the validation a foregone fail and
therefore non-discriminating — which the brief itself forbids
("the per-window pass rule must therefore be defined so the
validation can discriminate rather than fail on power alone").
The ≥2-of-3 applies only to the C1/C4/C6 trio, exactly as the
canonical doc states. This is a deliberate, stated reconciliation,
frozen before any signal — not a post-hoc adjustment.

### 2.4 The overall verdict rule (frozen — one rule, no alternatives)

**VALIDATED — SUBJECT TO BORROW** if and only if ALL of the
following hold:

1. **Pooled Gate C passes** on the pooled validation trades
   (all ten checks as written in `new_protocols_gates.md`:
   C1 return > 0%; C2 beats random seed 42; C3 beats benchmark
   (cash 0%, non-binding per ruler §3 — reported); C4 avg gross/
   trade > 0.05%; C5 n ≥ 30; C6 max DD ≤ 15%; C7 top-5 ≤ 50% of
   gross P&L; C8 net > 0 in ≥ 5 of 9 Protocol W blocks; C9 HHI
   ≤ 0.08; C10 literal episode share ≤ 25% — plus the standalone
   significance overlay, **t ≥ 2.0 on mean per-trade net return,
   binding**). Note on C10: Gate C as written is applied here,
   literal episode binding, because #100 §8.4 pre-registered that
   literal C10 is NOT structurally inflated for this design class
   (5-day holds, ≤ 8 concurrent) — the always-invested
   miscalibration that motivated the revised ruler does not apply
   to this test. The revised-ruler concentration read (HHI +
   month/quarter close shares ≤ 25%/40% ex window-end) is also
   reported for continuity with #100. #100's realised literal
   episode is 15.75% and its HHI 0.0098; the one pooled Gate C
   check not already established by #100's report is C7 top-5.
2. **Per-window trio:** C1, C4, C6 pass in ≥ 2 of the 3 windows
   individually (§2.2).
3. **No sign flip:** no window's mean gross % per trade has the
   opposite sign to the pooled mean gross % per trade.
4. **No placebo void:** no window's own placebo voids (V-1/V-2/
   V-3, §2.1), AND the pooled placebo re-run does not void
   (§2.5).
5. **Reproduction:** the engine re-run reproduces #100's trade
   list exactly — 366 trades, pooled +$2,900.70, t = 2.07
   (§8.1). If it does not, the run is BLOCKED (§2.6), not judged.

**The borrow cap applies on top of the statistical verdict (§4):**
a statistical pass is reported as **"VALIDATED — SUBJECT TO
BORROW"**, never as unqualified VALIDATED. The cap does not change
the statistical verdict; it caps what the verdict may claim.

### 2.5 Pooled placebo

The pooled event-date-shuffle placebo is RE-RUN (200 permutations,
seed 42, full 2010–2026 window, #100 §9) from the re-run trade
list. It must reproduce #100's placebo (median +4.26%, share of
perms with t ≥ 2.0 = 4.5%) and must not void. A void on re-run can
only occur via non-reproduction (same data, same code, same seed
must give the same placebo), so a pooled void is a BLOCKED run
(§2.6), not a WITHDRAWN verdict.

### 2.6 Failure modes — what happens on each

| Failure | Verdict |
|---|---|
| Pooled Gate C fails (any of C1–C10, or pooled t < 2.0) | **WITHDRAWN.** The #100 pass does not survive re-judging under Gate C. |
| C1/C4/C6 pass in < 2 of 3 windows | **WITHDRAWN.** The edge is not present across time. |
| Sign flip in any window (gross edge opposite sign to pooled) | **WITHDRAWN.** |
| Any window's own placebo voids (V-1, V-2, or V-3) | **WITHDRAWN.** The timing claim fails in that window; a void is not a pass. |
| Engine re-run or pooled placebo does not reproduce #100 exactly | **BLOCKED.** Data or code drift, not a verdict. Do not read window judgments; investigate and report. |
| A window lands < 30 trades | That window cannot pass its trio and counts as failing it (it is not skipped, not excused). Pooled n < 150 would be a reproduction failure → BLOCKED. |
| Borrow check (§4) | Caps a statistical pass at **VALIDATED — SUBJECT TO BORROW**. It never withdraws on its own (the proxy cannot falsify borrowability) and never un-caps. |

### 2.7 Verdict language (pre-signal)

- **VALIDATED — SUBJECT TO BORROW:** all of §2.4 conditions
  (1)–(5) hold. Earns the paper bar ONLY together with the named
  second protocol (§5). Not an admission by itself. No paper claim
  follows until the Phase-2 borrow check is satisfied (§7).
- **WITHDRAWN:** any failure in the table above. Per finding
  F-06, a first-window pass that fails validation is WITHDRAWN,
  not admitted — and it is NOT relabelled a fail of #100's window:
  #100's recorded verdict (PASS 9/9, FRAGILE) stands as recorded;
  what is withdrawn is the CANDIDATE's status on the paper path.
  It earns no paper. The lens (index reconstitution drift, this
  construction) is closed.
- **BLOCKED:** reproduction failure only. No verdict is read.

## 3. Power, stated honestly

Realised per-trade σ = **7.32%** (design assumed 3%). Realised
pooled mean net edge = **+0.79%/trade**. All arithmetic below uses
the realised σ and the pooled edge, at the expected per-window
counts from §1 (W1 n ≈ 107, W2 n ≈ 137, W3 n ≈ 122). This is
pre-signal arithmetic, not a result.

| Window | Expected n | SE of mean (σ/√n) | Expected t at uniform 0.79% edge | Detectable edge, 80% power | P(t ≥ 2.0) if edge real & uniform |
|---|---|---|---|---|---|
| W1 | ≈ 107 | 0.71% | ≈ 1.12 | 1.98%/trade | ≈ 19% |
| W2 | ≈ 137 | 0.63% | ≈ 1.26 | 1.75%/trade | ≈ 23% |
| W3 | ≈ 122 | 0.66% | ≈ 1.19 | 1.86%/trade | ≈ 22% |
| **Pooled** | **366** | **0.38%** | **2.07 (realised)** | **1.07%/trade** | — |

Confronted directly:

- **A per-window t ≥ 2.0 bar would fail on power alone even if
  the edge is real.** Expected per-window t ≈ 1.1–1.3 against a
  2.0 bar; each window clears it with only ≈ 19–23% probability
  under a uniform real edge, and all three with ≈ 1%. That is why
  t is not binding per window (§2.2). A per-window t < 2.0 means:
  the window did not reach significance at this n and σ — it is
  the expected outcome for a real edge of the pooled size, and it
  is not proof of no edge. A per-window t < 0 means the window's
  mean is negative, which fails C1 and (if the gross edge flips)
  the no-sign-flip rule.
- **What each window CAN detect:** a sign/magnitude edge of the
  pooled order. P(C1 pass | uniform real edge) ≈ 87–90% per
  window (mean > 0 with SE 0.63–0.71% against a 0.79% edge), and
  P(≥ 2 of 3 windows pass C1/C4/C6 | uniform real edge) ≈ 85–90%.
  The per-window placebos add the timing discrimination: under a
  real timing edge the real window return should beat its own
  random-date placebo median by a wide margin (pooled: real
  +29.01% vs placebo median +4.26%).
- **What the combined rule can and cannot do (approximate,
  assumptions named):** under the null of no edge, the combined
  rule (≥2 of 3 on C1/C4/C6 + no void in any window + no sign
  flip) has a false-validation rate of **order 5%** — the three
  per-window placebos all clearing is the binding constraint
  (each clears with ≈ 35–40% probability under the null, since
  V-1/V-2 compare the real return against its own placebo
  median). Under a uniform real edge of the pooled size, the
  power to validate is roughly **one-in-three to one-in-two**,
  driven mostly by the three per-window placebos all clearing
  (≈ 65% per window under a real edge, ≈ 27% for all three) and
  only secondarily by the C1/C4/C6 trio (≈ 85–90%). These are
  rough, pre-registered calculations assuming approximate
  independence across windows; in truth the windows share the
  positive drift baseline in the universe (placebo median
  +4.26% pooled), so the true false-validation rate is somewhat
  higher than the independent-windows figure and the true power
  somewhat lower. The validation is therefore a real test with
  real error rates in both directions — not a foregone pass and
  not a foregone fail — and its verdict must be read with those
  rates attached, not as certainty.
- **Pooled power is unchanged from #100:** pooled n = 366,
  detectable edge at 80% power = 1.07%/trade at realised σ. The
  pooled t = 2.07 is re-derived by the validation re-run, not
  re-tested: the validation's new information lives entirely in
  the per-window checks and placebos, and the report must say so.

## 4. Short-leg borrow check (REQUIRED, not a footnote)

The pass is carried by the short side (short leg alone PASSES 9/9,
+16.11%, t = 2.32; long leg alone FAILS 7/9, t = 1.06) and borrow
was ASSUMED, not verified, in #100 (§2.2). This section is a
binding part of the design, not a post-run footnote.

### 4.1 Source probe — what is actually available (probed from this VM, 2026-11-30)

| Source | Reachable from this VM? | What it proves | History available |
|---|---|---|---|
| **FINRA Reg SHO Daily API** — `POST https://api.finra.org/data/group/otcMarket/name/regShoDaily` (fields: tradeReportDate, securitiesInformationProcessorSymbolIdentifier, shortParQuantity, totalParQuantity; filters use `fieldName`/`fieldValue`/`compareType` and `dateRangeFilters` with `fieldName`/`startDate`/`endDate`; sync cap 5,000 records; no key required for the queries used) | YES (verified 2026-11-30) | Daily TRF-reported short volume by symbol. Short volume > 0 on a day proves short sales occurred that day, hence a borrow existed. | **≈ last 12 months only.** Verified: 2025-12-01 returns rows; 2025-06-02 and earlier return HTTP 204 / no rows. Exact coverage start is between Jun–Dec 2025; the run agent establishes it by probing and records it. |
| **Nasdaq API short interest** — `https://api.nasdaq.com/api/quote/{symbol}/short-interest?assetclass=stocks` (browser headers required: full UA + Accept-Language + Referer; no key) | YES (verified 2026-11-30, on AAPL as a probe symbol) | Bi-monthly short interest. Interest > 0 at a settlement date proves a short position existed, hence a borrow existed. | **≈ last 12 months only.** 25 settlement rows returned; verified span 2025-11-14 → 2026-11-13. |
| FINRA CDN daily short-volume files (`cdn.finra.org/equity/regsho/daily/`) | NO — HTTP 403 from this VM on all URL shapes and UA variants tried | — | Unavailable; NOT part of the frozen check. Do not silently substitute if reachable at run time; record it as a deviation. |
| Reg SHO threshold-security lists (NasdaqTrader) | Page reachable (200) but current list only; no historical archive established from this VM | Would only flag hard-to-borrow names, not verify borrow | Not usable; NOT used. |
| Commercial borrow data (S3 Partners, Ortex, FIS Astec, Markit Securities Finance) | NO — paywalled, no free public history, not available from this VM | Direct borrow (locate availability, borrow rate, lendable shares) | Not available. Obtaining one is a future user decision (§7). |
| SEC EDGAR | — | No borrow data exists in EDGAR | — |

**Conclusion, stated plainly: NO source available from this VM
verifies historical borrowability for 2010–2025.** The two usable
sources are indirect proxies (they prove short sales/positions
occurred, not that a borrow was obtainable at a given rate) and
cover only roughly the last 12 months — i.e. only the tail of W3.
For W1, W2, and most of W3, borrow is UNVERIFIABLE from any
available source. This is recorded here as a constraint before
freezing, not discovered after the run.

### 4.2 The frozen borrow rule (run agent applies verbatim)

For each validation short trade (expected ≈ 104, same as #100's
short leg if reproduction holds), determine borrow status from
the two API sources, using the ticker's hold window [A+1, E]:

- **VERIFIED:** FINRA regShoDaily shows shortParQuantity > 0 for
  the ticker on at least one trading day in [A+1, E] (any reporting
  facility / market code), OR Nasdaq short interest shows
  interest > 0 at a settlement date within [A+1, E] (or at the
  nearest settlement date on or before entry, where the hold falls
  inside the API's coverage). Either proxy suffices; both are
  recorded.
- **ASSUMED:** no source covers the hold window (all holds before
  the sources' coverage start, ≈ Dec 2025). Recorded as assumed,
  not verified. This is the expected status for nearly all short
  trades.
- **UNCONFIRMED:** a source covers the hold window and shows zero
  short activity on every covered day / zero interest at every
  covered settlement. The proxy neither verifies nor contradicts
  borrowability here — FINRA regShoDaily covers TRF-reported
  volume only (exchange-executed shorts would not appear) and
  Nasdaq settlements are bi-monthly — so UNCONFIRMED is not
  evidence against the short. It counts as unverified for the cap.
- **NOT RUN:** a source is unreachable at run time. Recorded as
  such, never counted as verified, never counted as unconfirmed.

The run agent establishes each source's coverage start by probing
before classifying trades (FINRA: latest date with rows, working
backward by month; Nasdaq: earliest settlement date returned) and
records both starts in the borrow log. The borrow check runs AFTER
the validation trades are determined; it does not affect trade
selection. One FINRA query per short trade suffices (a 5-day hold
is ≤ 15 facility-rows, under the 5,000-record sync cap); page with
offset if a query ever exceeds the cap.

### 4.3 Coverage threshold and pre-registered consequence (frozen)

- **Material threshold:** the short leg's borrow is MATERIAL
  whenever the VERIFIED share is below **90% of short trades by
  count OR below 90% of short-leg pooled P&L**. Expected outcome,
  stated pre-signal: the VERIFIED share will be ≈ 5% (only holds
  with entry on/after ≈ 2025-12-01 fall inside source coverage),
  so the material threshold is expected to be met and the cap is
  expected to apply.
- **Consequence (one, frozen): the validation verdict is CAPPED
  at "VALIDATED — SUBJECT TO BORROW".** Reasons, in order:
  (1) BLOCKING the validation would discard a statistical
  validation over an execution question that was disclosed as
  assumed since #100 §2.2 — borrow was never part of the
  statistical claim; (2) EXCLUDING the short leg from the
  validated claim would leave nothing to validate — the long leg
  alone fails 7/9 with t = 1.06, so the validated claim would be
  empty and the validation pointless; (3) the cap preserves the
  statistical finding while preventing any paper claim from
  resting on unverified borrow (§7). The borrow check can only
  cap, never withdraw: the available proxies cannot falsify
  borrowability, so no borrow outcome withdraws the statistical
  verdict.
- **Borrow red flag (frozen):** if > 50% of COVERED short trades
  are UNCONFIRMED (proxy shows zero activity where it covers the
  window), the run report flags a borrow red flag for the
  parent/user. The verdict stays capped; the flag does not change
  it — it is a prompt for a human decision about obtaining a
  commercial borrow source, not a verdict input.

## 5. Second protocol for the paper bar (named pre-signal)

The paper bar requires passing under ≥ 2 protocols AND surviving
second-window validation. Protocol L IS the second-window
validation. The two protocols are therefore:

- **Protocol 1 — Protocol W + Ruler v2:** PASSED by #100 (9/9,
  fragile, F = 1).
- **Protocol 2 — Gate C, applied to the pooled validation trades:**
  pass = all ten Gate C checks as written in
  `design/new_protocols_gates.md` (C1–C10, literal C10 binding at
  ≤ 25%, C7 top-5 ≤ 50%), plus the standalone significance overlay
  t ≥ 2.0, binding. This is Protocol L condition (1) (§2.4.1) —
  it does double duty as the validation's pooled pass and as the
  second protocol. Its discriminating check beyond Ruler v2 is C7
  top-5, which #100 did not report as a binding check; the run
  agent computes it fresh from the re-run trade list.
- **Gate R is NOT the named second protocol, and the reason is
  frozen here:** Gate R requires fragility F = 0, and #100's F = 1
  is already known (V1 cost stress 0.30% flips it to 8/9, t =
  1.42). Naming Gate R would make the paper bar unmeetable by
  construction. The V1 cost sensitivity is instead carried as a
  Phase-2 execution constraint (§7): any paper run must report
  P&L at both 0.05% and 0.30% costs, with the sensitivity
  disclosed, not hidden.

The paper bar is therefore fully specified before the run:
Protocol W pass (#100, done) + Gate C pooled pass (this validation,
§2.4.1) + Protocol L validation (this document) + Phase-2 borrow
check (§7). No element is left to be named after seeing numbers.

## 6. Data inventory (verified from disk before freezing, as #100 §3 did)

Re-verified 2026-11-30 by parsing/reading the files on disk (not
copied from the brief):

- **Change records:** `arsenal/factor_breadth/data/wiki_sp500_historical.html`
  (1,136,783 bytes). First table: **414 parseable data rows**
  (412 with 7 cells, 2 with 6); dates 1976-07-01 → 2026-10-30.
  Per-year in-window counts match the #100 design exactly (2010:
  11, 2011: 19, 2012: 18, 2013: 19, 2014: 16, 2015: 29, 2016: 30,
  2017: 29, 2018: 23, 2019: 26, 2020: 20, 2021: 20, 2022: 22,
  2023: 17, 2024: 19, 2025: 21, 2026: 22). **In-window: 361
  rows, 340 additions, 337 deletions, 270 distinct effective
  dates.**
- **517 → 513 correction (verified):** 160 of the 337 deletions
  have an acquisition/merger Reason (frozen keyword list); 4
  deletions have an empty Reason and are excluded by §5.4 rule 1.
  Non-acquisition, non-empty-Reason deletions = **173**. Maximum
  tradeable before the price rule = **340 + 173 = 513**, not 517.
  The #100 design's "177" counted the 4 empty-Reason deletions
  inside "non-acquisition"; the rule was followed literally and
  the correction stands. Per-window maxima (§1): W1 149, W2 190,
  W3 174 — summing to 513. ✓
- **Prices:** `arsenal/index_reconstitution_test100/prices/` —
  **366 CSVs** (364 distinct event tickers + SPY + AAPL) plus a
  `_copied_manifest.json` (not a price file). `fetch_log.json`:
  n_ok 366, n_failed 187 (168 HTTP 404 — acquired/delisted names
  Yahoo dropped; 19 HTTP-200-with-empty-indicators, recorded as
  `KeyError: 'timestamp'`); 74 splits entries; anchors SPY
  2020-01-02 close = 324.87, AAPL = 75.09, status PASS. No
  zero-byte or header-only price file. Prices are REUSED from
  disk; see §8 for the only permitted fetch.
- **Trading calendar:** SPY bars 2009-12-01 → 2026-11-27
  (4,274 bars) in `prices/SPY.csv`. If SPY cannot be read, the
  validation is BLOCKED (no fallback calendar, #100 §3.3/§6.6).
- **#100 run outputs reused as the reproduction target:**
  `results/numbers.json` (pooled +$2,900.70, t = 2.07, n = 366),
  `results/trades_pooled.csv` (366 trades), `results/placebo.csv`
  (median +4.26%, share t ≥ 2.0 = 4.5%), `results/events.csv`
  (361 rows). The run agent reads these ONLY as reproduction
  targets, never as inputs to the re-run.
- **Assignment note:** `events.csv` keys rows by raw effective
  date. The three raw effective dates that were non-trading days
  (2011-12-31, 2014-09-20 ×2) adjust to the next trading day
  (2012-01-03, 2014-09-22) — all inside W1, so window assignment
  by adjusted E (§1) is unaffected.

## 7. Paper path

- Validation passing earns the paper bar ONLY together with the
  named second protocol (§5): Protocol W (#100) + Gate C pooled
  (this validation) + Protocol L validation (this document).
  **No paper claim on the validation alone.**
- **Borrow is a Phase-2 execution check before any paper claim**
  (§4). Paper is BLOCKED on borrow until a borrow-data source is
  obtained (commercial source or broker records — a user decision;
  no source is named here because none is available) and the
  short leg is verified for ≥ 90% of short trades by count AND
  ≥ 90% of short-leg pooled P&L. The validation verdict, even if
  VALIDATED — SUBJECT TO BORROW, does not by itself authorise
  paper.
- **Cost sensitivity is a Phase-2 execution constraint:** any
  paper run must report P&L at both 0.05% (design cost) and 0.30%
  (V1 stress) costs. #100's V1 flips the pass (t = 1.42 at 0.30%),
  and that sensitivity is disclosed with any paper claim, not
  hidden.

## 8. Run-agent instructions (frozen order — no step may be skipped or reordered)

1. **Data verification log FIRST** (`validation/data_verification_log.md`,
   written BEFORE any signal is computed): re-verify change-record
   counts, price files on disk, SPY calendar, and the 513
   correction from §6; record per-ticker price coverage and the
   split-day spot-check rule (#100 §6.4: any |return| > 50% on a
   5-day hold is flagged and inspected before the verdict is read).
   **No price is fetched for a signal until this log is written.**
2. **Price fetch (only if needed):** none is expected — all 364
   tickers with bars are on disk. If a price file is missing or
   corrupt at run time, re-fetch Yahoo daily OHLC for that ticker
   (and SPY if needed) under #100 §6 rules: same skip rules, no
   substitute data source, no neighbouring-price fills. The
   borrow-check fetches (§4) are the only other permitted fetches
   and are not price signals.
3. **Engine re-run:** re-apply the #100 construction verbatim
   (reuse the #100 engine's construction code; only the
   bucketing/judging layer is new) in one continuous run over
   2010–2026. Bucket trades by adjusted E into W1/W2/W3.
4. **Reproduction check (before any window judgment is read):**
   the re-run must match #100 exactly — 366 trades, pooled
   +$2,900.70, t = 2.07 — and the pooled placebo re-run must
   match #100's placebo (median +4.26%, share t ≥ 2.0 = 4.5%).
   On any mismatch: STOP, BLOCKED, investigate and report. Do
   not read window verdicts.
5. **Window judging:** per-window Ruler v2 scores, C1/C4/C6 trio,
   per-window placebos (200 perms, seed 42), sign check, pooled
   Gate C score (incl. C7 top-5), pooled placebo.
6. **Borrow check (§4):** per-short-trade statuses, coverage
   starts, summary shares; red-flag rule applied as written.
7. **Verdict:** apply §2.4/§2.6/§2.7 exactly. No threshold is
   lowered after seeing numbers — not the C1/C4/C6 trio, not the
   placebo triggers, not the 90% borrow threshold, not the 5pp
   marginal-exceedance rule.

## 9. Required outputs

Under `arsenal/index_reconstitution_test100/validation/`:

- `data_verification_log.md` — written BEFORE any signal (§8.1).
- `validation_report.md` + `validation_numbers.json` — pooled
  Gate C score, per-window scores (full Ruler v2 + C1/C4/C6 trio
  + t + bootstrap CI), per-window placebos, sign check, verdict
  with the §2.7 language, power read (§3), borrow summary.
- `trades_W1.csv`, `trades_W2.csv`, `trades_W3.csv` — per-window
  trade lists (same columns as #100's `trades_pooled.csv`).
- `placebo_W1.csv`, `placebo_W2.csv`, `placebo_W3.csv`,
  `placebo_pooled.csv` — 200 permutation summaries each.
- `borrow_check.csv` — one row per validation short trade:
  ticker, hold [A+1, E], FINRA status, Nasdaq status, overall
  status (VERIFIED / ASSUMED / UNCONFIRMED / NOT RUN).
- `borrow_check.md` — source coverage starts, verified shares
  (by count and by short-leg P&L), red-flag evaluation.
- `run_log.md` — verification steps, reproduction check, any
  skipped events/trades with reasons, any dropped items with
  reasons.

## 10. Decision log

- **2026-11-30 (design agent, before any signal):** design
  written and frozen. Sub-windows W1–W3 = B1–B3 / B4–B6 /
  B7–B9 boundaries from the frozen #100 design (neutral rule,
  not placed on returns), effective-date (adjusted E) assignment;
  one continuous re-run bucketed afterwards; no warm-up, no
  in-sample fit — sub-windows are time slices of the same OOS
  rule, not walk-forwards. Verdict rule reconciled (§2.3):
  canonical Protocol L rule (pooled Gate C + C1/C4/C6 in ≥ 2 of
  3 + no sign flip) plus no-void in every window's own placebo;
  per-window t reported, not binding (power, §3). Power stated
  honestly at realised σ = 7.32%: expected per-window t ≈
  1.1–1.3, detectable edge ≈ 1.75–1.98%/trade per window, false-
  validation rate of order 5%, power roughly one-in-three to
  one-in-two. Borrow probed from this VM (§4.1): FINRA Reg SHO
  Daily API and Nasdaq short-interest API both reachable but
  both ≈ last-12-months only; CDN 403; no commercial borrow
  data available — consequence frozen as a cap ("VALIDATED —
  SUBJECT TO BORROW"), not a block and not a short-leg
  exclusion, with reasons in §4.3. Second protocol named: Gate
  C pooled (§5); Gate R explicitly NOT named (known F = 1).
  Paper path (§7): validation + Gate C + Phase-2 borrow check
  (≥ 90% verified) + 0.30% cost reporting; no paper claim on
  validation alone.
- **2026-11-30 (design agent, before any signal):** data
  inventory re-verified from disk (§6): wiki snapshot
  1,136,783 bytes; 414 parseable rows (412×7-cell, 2×6-cell),
  1976-07-01 → 2026-10-30; in-window 361 rows, 340 additions,
  337 deletions, 270 distinct effective dates; 517 → 513
  correction verified (340 + 173); prices 366 CSVs on disk
  (364 event tickers + SPY + AAPL), fetch_log n_ok 366 /
  n_failed 187 (168 × 404, 19 × empty-indicators); SPY
  4,274 bars 2009-12-01 → 2026-11-27, anchors PASS. Event
  counts per window counted from the change records only
  (W1 100/100/49, W2 143/137/53, W3 118/103/71 rows/adds/
  feasible-deletions). No per-window return, no per-window
  t-stat, and no borrow outcome was computed or looked at
  while designing.

---

*Design only. No signal is computed under this document. Any change
to a threshold, rule, date, or window after the run starts is a new
test, not a revision.*
