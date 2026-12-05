# New protocols and new gates — DESIGN ONLY (2026-11-29)

**Status: design, not run.** No test has been run under these specs, no
threshold has been tuned on data, no algo has been scored against them.
The specs are frozen here so that when the re-scoring and the ARGUS test
run, they run against numbers fixed in advance — the same honesty rules
as every other test in this arsenal (pre-register, run once, never lower
a bar after seeing numbers, paper only, no live trading, no EC2).

## Why new protocols and gates exist at all

Two user directions, 2026-11-29: (1) *each gate and each protocol should
have variations* — but the permutation space (gate × threshold × split ×
cost × window) is too large to test every algo on every combination, so
intuition picks which permutation to test; (2) *pause broad basic-algo
testing and focus on tailored algos* after ~69 tests with zero admitted
weapons. These specs are the bounded answer to (1): a SMALL, FIXED
variation set, chosen because each dimension in it has already decided a
past verdict — not every knob, just the ones with a track record of
mattering. And the gates are the answer to what actually killed the
near-misses: concentration and tails, not gross edge.

What decided past verdicts (the evidence these specs are built from):

- **Cost regime:** GBPUSD fails at 0.30% and passes at 0.05% (+5.00%,
  39t, gross +0.185%); gap-fade gross (0.044–0.186%/trade) sits between
  the two regimes; overnight drift break-even 0.0482% vs the 0.05% cost.
- **Drawdown limit:** NATGAS passes the old gate 5/5 (+68.13% at 0.30%)
  but fails Gate W 6/8 on drawdown alone (−54.59% vs ≤15%); strangle v2
  fails on −124.73%, v3 on −100.82%, v4 (see below) on drawdown too.
- **Concentration:** top-5 = 105–181% of gross in every B hunt that made
  money (B11 180.71%, B7 124.5%, B12 105.22%); portfolio sleeves 54.67%
  (Gate B 7/8 — fails ONLY this); strangle v2 top-5 240.16%.
- **Random-seed noise:** GOLD random seed 42 is +145.58% while the
  multi-seed mean is +79.52% — a single-seed baseline is itself noisy.
- **Block granularity / episode clustering:** GOLD's round-13 edge was a
  trade-count artefact of one split (26 < 30 trades); Protocol W's pooled
  67 trades fixed it. AMZN's pooled win sat in one block (block 6,
  +33.78%). The Nov–Dec 2024 alt-season rides were five trades in one
  episode, not five independent wins.
- **Regime flips:** 5-for-5 single-window admissions withdrawn on a
  second window (HMM, 4h mean reversion, AMZN, GBPUSD, NATGAS — largest
  flip NATGAS gross +1.213% → −1.259%).
- **Exits that "fix" the tail fail differently:** strangle v3 (200% loss
  cap) REJECTED 2/7, t −0.04 — the cap saved $6,631 on Mar-2020 but cost
  $3,149 net across 11 firings, 5 of them in ordinary 2018 volatility.
  Strangle v4 (21-DTE exit) REJECTED 2/7, t −0.61, pooled −33.05% —
  worst of the three: the early exit saved $6,608 on Mar-2020 but turned
  Apr-2020 from v2's best trade (+$1,233) into v4's worst (−$2,128).
  Exiting mid-crash locks in the panic price. Strangle family 0-for-3.
  The tail is structural to the sleeve, not fixable by an exit rule.

---

## Protocol R — Robustness protocol

**One algo, one base run, a FIXED variation set, a fragility readout.**
The point is not to give an algo six extra chances to pass. It is to
measure whether a pass is robust or fragile — and to say so in the
verdict, instead of stamping a single-config pass as an admission.

### Base configuration

Identical to Protocol W: expanding-window walk-forward, initial history
= first 600 bars, then 9 successive ~6-month OOS blocks (8 × 126 + a
final block), realistic per-asset-class costs (0.05% US equities / FX /
futures, 0.10% crypto spot), sizing as the algo specifies, $10k capital
restarted per block (or $100k for ARGUS — see the algo design doc, where
the vol sleeve's minimum trade forces the scale; all gates are
ratio-based, so the scale does not flatter anything).

### The variation set — FIXED, six one-at-a-time perturbations

These six are part of the protocol spec. They are never chosen per algo,
never added to, never dropped after seeing numbers. The trade list is
generated ONCE under the base config; every variation is a re-scoring of
that same trade list (re-priced, re-bucketed, or re-baselined) — no
re-fitting, no new signals, no new trades. Marginal cost over a Protocol
W run is small by construction.

| ID | Variation | What it re-scores | Maps to which past verdict-decider |
|----|-----------|-------------------|-------------------------------------|
| V1 | Cost stress: flat **0.30%** round-trip for everything | R1 (return), R4 (gross) | GBPUSD, gap fade, overnight drift — cost decided those verdicts |
| V2 | Cost optimistic: **half** the realistic cost per class (0.025% equities/FX/futures, 0.05% crypto) | R1, R4 | The other direction of the same question: is the pass a cost artefact? |
| V3 | Drawdown limit **25%** instead of 15% | R6 | NATGAS W2, strangles — would a looser DD limit have admitted them? |
| V4 | Top-5 bar **40%** instead of 50% | R7 | Sleeves 54.67% — how close to the bar is the pass, really? |
| V5 | Block granularity: **6 blocks of ~12 months** instead of 9 × ~6 months (same trades, re-bucketed by entry bar); blocks check becomes ≥4/6 positive | R8 | GOLD trade-count artefact; AMZN block-6 concentration |
| V6 | Random baseline: **median of seeds {42, 7, 123}** instead of seed 42 alone | R2 | GOLD seed-42 +145.58% vs multi-seed mean +79.52% |

### Fragility readout

Let F = the number of variations V1–V6 under which the Gate R verdict
(pass/fail on all ten checks, with the variation's substituted
parameter) differs from the base verdict. F ∈ {0, …, 6}. The report
includes the full per-variation table: for each variation, which checks
flip.

### Verdict rule

- **Robust pass:** base pass under Gate R AND F = 0.
- **Fragile pass:** base pass under Gate R AND F ≥ 1. A fragile pass is
  NOT an admission and NOT paper-eligible. It earns a second-window
  validation under the base config AND under each failing variation —
  the failing variation becomes an alternative claim about the algo
  (the GBPUSD precedent: "passes at realistic FX costs" was a claim
  tested on two further windows under that same cost, and it died).
- **Rejection:** base fail under Gate R. Variations are still reported
  for diagnosis (e.g. "fails base but passes under V3" tells you the
  verdict is a drawdown verdict, not a signal verdict).

---

## Protocol L — Long-horizon protocol

**Three non-overlapping windows, each its own walk-forward.** Protocol W
tests within-window regime variation; Protocol L tests across-decade
regime variation. It is the second-window rule, made structural instead
of ad hoc: the algo does not get to pick which second window flatters
it — the windows are fixed here.

### Windows (daily-bar universes: stocks, FX, commodities, options)

- **W1:** 2008-01-02 → 2013-12-31 (2008 crisis, crash, recovery)
- **W2:** 2014-01-02 → 2019-12-31 (long low-vol bull, 2015–16 wobble)
- **W3:** 2020-01-02 → 2026-11-27 (COVID crash, inflation, 2024–26)

Each window must be ≥ 3 years for daily data. Windows are pre-registered
per asset class before running; the three above are the default for any
daily-bar universe with data back to 2008 (US stocks, SPY options —
chains exist from 2008 in the mirror). For the crypto 4h panel the
available history (2024–2026) does not support three windows, so
Protocol L does not apply to crypto sleeves — the LONG configuration of
ARGUS uses the stock panel + options only (see the algo design doc).

### Within each window

Expanding walk-forward exactly as Protocol W: initial history = first
35% of the window's bars, then ~6-month OOS blocks to the end of the
window. Realistic per-asset-class costs (same as W). Sizing as the algo
specifies. Capital restarted per window ($10k standard; $100k for
ARGUS). Baselines per window: random (seed 42 + 5-seed median) and the
benchmark (B&H or cash, pre-registered by weapon type — same rule as
Gate W's check 3).

### Verdict rule

A pass under Protocol L means ALL THREE of:

1. **Pooled pass:** Gate C passes on the pooled trades across all three
   windows (all ten Gate C checks).
2. **Per-window pass:** Gate C's return, gross-edge, and drawdown checks
   (C1, C4, C6) pass in ≥ 2 of the 3 windows individually.
3. **No sign flip:** no window has a gross edge (avg gross/trade) of the
   opposite sign to the pooled gross edge. (This is the guard that would
   have caught NATGAS: gross +1.213% → −1.259% across windows.)

A Protocol L pass REPLACES the second-window requirement for that algo
(it is three windows, not two). A Protocol L fail with a pooled pass but
a per-window fail is reported as "pooled pass, not long-horizon
validated" — informative, not an admission.

### Cost and placement

Protocol L costs ~3× a Protocol W run (three independent walk-forwards).
It is reserved for candidates that already pass Protocol R or Protocol W
— it is a validation protocol, not a first screen. Running it on a fresh
algo that has failed everywhere else is a waste of tokens; the spec
says so plainly so nobody does it.

---

## Gate R — Robustness gate (10 checks, pooled OOS unless stated)

Gate W's eight checks, plus the significance check made binding, plus
the fragility condition. Applied under Protocol R's base configuration.

| # | Check | Threshold | Why this number |
|---|-------|-----------|-----------------|
| R1 | Pooled OOS return > 0% | > 0% | The algo must make money, not just beat a bad baseline. |
| R2 | Beats random (seed 42, matched count/hold) | algo return > random | Same as Gate W, for comparability. Seed sensitivity is measured separately by V6. |
| R3 | Beats benchmark | algo return > benchmark | Benchmark pre-registered by weapon type: B&H for directional, cash (0%) for hedged / market-neutral / short-vol. (The A10 lesson: beats-B&H rules out hedged weapons by construction.) |
| R4 | Avg gross/trade > cost | > realistic cost for the asset class | Same as Gate W. The cost is the pre-registered realistic cost, not 0.30% — V1 tests the 0.30% stress separately. |
| R5 | Trade count | ≥ 30 pooled OOS trades | Same as every gate since round 1: below 30, one or two trades decide the verdict (the 1h mean-reversion lesson: 15/17 trades, +3.0%/+1.8%, collapsed to −11%/−20% on 64 trades). |
| R6 | Max drawdown | ≤ 15% | Same as Gate W. V3 tests 25% separately. |
| R7 | Top-5 ≤ 50% of gross P&L | ≤ 50% | Same as Gate W. V4 tests 40% separately. |
| R8 | Block consistency | net return > 0 in ≥ 5 of 9 blocks | Same as Gate W. V5 tests 6-block granularity separately. |
| R9 | Significance | t ≥ 2.0 on the mean per-trade gross (net) OOS return | The gap the gates verification found: no gate ever asked whether an edge was distinguishable from zero. Several past leads were probably noise at admission, not just on the second window. t = mean / (sd / √n) on per-trade OOS returns. |
| R10 | Fragility | F = 0 under Protocol R's variation set | The point of the gate. A pass that flips under a cost stress, a tighter concentration bar, or a different random seed is not robust. |

**Pass = all ten checks.** There is no partial credit and no
"provisional" on a fragile pass — see Protocol R's verdict rule.

---

## Gate C — Concentration-aware gate (10 checks, pooled OOS unless stated)

Gate W's eight checks, plus two concentration checks that see what
top-5 cannot: single-trade dominance (Herfindahl) and time-clustering
(per-episode share). The t ≥ 2.0 significance check remains the
standalone overlay for Gate C, exactly as it is today for every gate —
it is reported with every Gate C score, and a Gate C pass with t < 2.0
is reported as "passes Gate C, fails significance" and is not an
admission.

| # | Check | Threshold | Why this number |
|---|-------|-----------|-----------------|
| C1 | Pooled OOS return > 0% | > 0% | As Gate W. |
| C2 | Beats random (seed 42, matched; 5-seed median also reported) | algo return > random | As Gate W. |
| C3 | Beats benchmark | algo return > benchmark | Pre-registered by weapon type, as R3. |
| C4 | Avg gross/trade > cost | > realistic cost | As Gate W. |
| C5 | Trade count | ≥ 30 pooled OOS trades | As Gate W. |
| C6 | Max drawdown | ≤ 15% | As Gate W. |
| C7 | Top-5 ≤ 50% of gross P&L | ≤ 50% | As Gate W. Kept for continuity — C9/C10 are stricter companions, not replacements. |
| C8 | Block consistency | net return > 0 in ≥ 5 of 9 blocks | As Gate W. |
| C9 | Herfindahl concentration of winning-trade gross shares | HHI ≤ 0.08 | See definition and calibration below. |
| C10 | Max episode share of pooled net P&L | ≤ 25% | See definition and calibration below. |

### C9 — Herfindahl (HHI) definition

Let p_i be the net P&L of trade i. Let g_i = max(p_i, 0) be the gross
profit of winning trades only, G = Σ g_i, and s_i = g_i / G the share
of each winning trade in total gross profit. Then:

    HHI = Σ_i s_i²

Calibration: with 30+ trades sharing gross profit equally, HHI ≈ 1/30
≈ 0.033. One trade at 28% of gross gives HHI ≥ 0.078 on its own; two
trades at 20% each give 0.08. So HHI ≤ 0.08 means: no single trade
above ~28% of gross, and no pair above ~20% each. It catches what
top-5 misses: top-5 = 45% passes C7 while one trade inside it is 35%
of gross — HHI would be ≥ 0.1225 and fail C9.

Worked calibration on past killers (computed at re-scoring; stated here
so the check is not tuned to them): strangle v2's top-5 = 240.16% of
pooled net implies HHI far above 0.08 — the check is designed to fail
it, and if it somehow passed, the check would be wrong and the spec
would say so.

### C10 — per-episode share definition

An **episode** is a connected component of the trade-overlap graph:
two trades belong to the same episode if their holding periods
[entry, exit] intersect (transitively — if A overlaps B and B overlaps
C, all three are one episode, even if A and C do not overlap). For
each episode E, its net P&L is P_E = Σ_{i∈E} p_i. The episode share is:

    share(E) = |P_E| / |P_pooled|,   where P_pooled = Σ_all p_i

and the check is max_E share(E) ≤ 0.25. The absolute values matter:
a losing episode must not dominate either (a −85% episode inside a
+28% pooled result is a 300%+ share — the strangle's Mar-2020 episode
is exactly this: the Feb-4 trade (−$8,486) overlaps the Mar-3 trade
(+$1,233), so the episode net is −$7,253 against pooled +$2,759, a
263% share).

Calibration: 25% means at least four independent episodes must make
the money. The Nov–Dec 2024 alt-season component (five trades, B11 —
DOGE +247.77%, XRP +156.33%, ADA +154.41% among them, overlapping
holds) is one episode by this definition and would fail C10; the
NATGAS late-window spike blocks (blocks 8–9, +52.94%/+17.43%) are
episodes that would fail it too. That is the intended behaviour: the
check exists to kill exactly those.

### Why HHI + episode on top of top-5

Top-5 is a count-based summary with two blind spots: (a) it cannot see
one giant trade when the other four of the top five are small; (b) it
cannot see time-clustering at all — five medium trades in one week are
one bet, not five independent wins, and top-5 treats them as five. HHI
fixes (a); the episode share fixes (b). All three checks must pass:
an algo can fail C9 or C10 while passing C7, and that is a rejection.

---

## Re-scoring queue — QUEUED, not run

Existing algos to be re-scored under the new protocols/gates, in order.
Re-scoring is re-judging the SAME trades under new specs — no new
signals, no re-fitting, no re-running the algo. Nothing here re-admits
a closed lead: NATGAS stays CLOSED, GBPUSD stays CLOSED, the strangle
family stays 0-for-3. A re-score can only do two things: (1) show a
rejected algo was rejected for a different reason than we thought, or
(2) promote a rejected algo to a NEW claim that then needs its own
second-window validation (Protocol L) under the new spec.

| # | Algo (source) | New specs | What the re-score asks |
|---|---------------|-----------|------------------------|
| 1 | Portfolio sleeves B22 (Gate B 7/8 — closest ever) | Gate C + Protocol R | Does it pass HHI ≤ 0.08 and episode ≤ 25%? How fragile is it (V4 top-5 40% is the obvious threat at 54.67%)? |
| 2 | Strangle v2, v3, v4 | Gate C + Protocol R | Episode cap on the Mar-2020 episode; V3 (DD 25%) — does any strangle survive even a looser drawdown? (Expected: no. The check documents it.) |
| 3 | Market-neutral momentum (proposal 1) | Gate C + Protocol R | Hedged gross +0.20% under realistic costs; does the hedge survive HHI/episode? |
| 4 | B7, B12, B16 individually | Gate C | The three sleeves, before they were combined — where exactly did each fail concentration? |
| 5 | NATGAS, Protocol W run (W test 2) | Gate C + Protocol R | The DD/concentration case: V3 and the episode cap on the late-spike blocks. (Closed lead — diagnosis only.) |
| 6 | No-signal risk control (proposal 2) | Gate R + Gate C | **NEGATIVE CONTROL.** It must FAIL both new gates. A gate that admits a zero-signal portfolio is vacuous and the spec must be rewritten. |
| 7 | ARGUS (once built — see `tailored_algo.md`) | Protocols R + L, Gates R + C (primary); Protocols 1/2/W, Gates 1/B/W (comparison) | The tailored algo's actual test. |

## Honesty rules for the new specs (frozen here)

- Thresholds in this file are fixed and are never lowered after seeing
  numbers — including after seeing the re-scoring results.
- The variation set (V1–V6) is fixed and is never chosen per algo.
- A fragile pass is not an admission and not paper-eligible.
- Protocol L replaces the second-window requirement only when it passes
  all three of its conditions.
- The paper bar is unchanged and sits above all of this: pass under at
  least two protocols AND survive second-window (or Protocol L)
  validation. Nothing has cleared it.
