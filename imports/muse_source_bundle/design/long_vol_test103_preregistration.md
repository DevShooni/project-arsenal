# Test #103 — Long volatility as a standalone — PRE-REGISTRATION (BLOCKED AT DESIGN)

**Status: BLOCKED at design, 2026-12-01. No signal computed, no engine built, no run.**
This document is the frozen record of the design-stage analysis and the block decision.
It exists so a future reader can see exactly why this test was not run, and what would
have to change for it to be worth running.

## §0 — The question

Long volatility is the last vol direction never tested standalone. Short vol is the only
verified premium in the record (#84 t = 2.20) and is unbankable in every expression tried
(#94 lockout, #95 placebo void, #98 negative-EV call leg, #99 flat term structure with a
negative-EV back leg). The vol thread is closed (F-31, F-32). The complexity report
(`research/complexity_question.md` §3 candidate 4) ranked long vol last: "barely survives;
a negative-carry position timed by a failed trigger family is not a serious candidate."

The design brief for this test carried an explicit instruction: if the guardrail is too
weak to justify a full test, BLOCK the test rather than running a test the coordinator
does not believe in. This document is the execution of that instruction.

**Spawn guardrail (AGENTS.md):** "if this comes back positive, what does it rule out that
we don't already know?" If there is no clean answer, don't spawn it.

## §1 — Vehicle: VXX, and the measured bleed

**Primary vehicle (had the test run): VXX** — the only liquid, Yahoo-fetchable long-vol
proxy. VIX futures themselves are not available from Yahoo; VXX holds front- and
second-month VIX futures and its roll IS the economics of the trade. UVXY was considered
and rejected pre-signal: 2x leveraged with daily reset, its decay compounds the bleed
further, and it adds a leverage mechanism the test does not need.

**Data verification (done before any signal — a data check, not a signal):**
- `^VIX`: 4,235 rows, 2010-01-04 → 2026-10-30. Full window. VIX itself is not tradeable.
- `VXX`: 2,204 rows, 2018-01-25 → 2026-10-30. **The VXX series on Yahoo starts in
  2018** (post reverse-split history). A 2010–2026 VXX test is not buildable from Yahoo;
  the vehicle forces a 2018+ window — 8.75 years, not 16.
- Measured bleed: VXX close $1,770.24 (2018-01-25, split-adjusted) → $19.21 (2026-10-30).
  Ratio 0.0109, **−98.9% over 8.77 years ≈ −40%/yr compounded**. Buy-and-hold long VXX
  loses roughly two-fifths of its value every year. Any trigger invested X% of the time
  must earn back ~40%/yr on invested capital, concentrated in vol spikes that are by
  nature unpredictable — that unpredictability is exactly why the short-vol premium exists.

This measurement is the first leg of the block: the hurdle is not a small cost to overcome,
it is a −40%/yr headwind, and the trigger must time unpredictable events to beat it.

## §2 — Trigger candidates, each with its guardrail

The trigger is the hard part, and the design brief states it honestly. Every candidate
was evaluated against the guardrail before any signal was computed.

### A. GARCH(1,1) vol-regime forecast — enter when forecast vol is high/rising

- **Status: the #74 family.** Test #74 fitted GARCH(1,1) on daily log returns and took
  momentum trades only in forecast low-vol regimes: pooled OOS −25.74%, t = −0.28, Gate W
  1/8, 26 trades. The filter barely changed the result (unfiltered −38.38%). The lesson
  recorded: "Vol regimes are real (α+β 0.70–0.99, forecasts well) — and there is no
  directional edge for them to gate."
- **Guardrail:** a positive on this trigger would CONTRADICT #74 — the same trigger family,
  the same finding (no directional edge to gate) — rather than rule out a clean unknown.
  It would be two tests of one trigger family disagreeing, with no way to tell which is
  the artefact. **Fails.**

### B. Vol-of-vol gating

- **Status: already failed as a gate** (recorded in the lessons doc; VoV gating failed).
  Same defect as A: a re-test of a failed trigger family on a position with known
  negative carry. **Fails.**

### C. VIX level — buy when VIX is low ("cheap vol"), hold for mean reversion up

- **Mechanism claimed:** vol mean-reverts, so low VIX must rise.
- **Mechanism as documented:** vol mean-reverts DOWN from spikes, not UP from calm. Low
  VIX persists for years (2017: VIX below 10 for months; 2013–2019 mostly 12–15). Buying
  low VIX is buying into the calm regime that persists, while paying the −40%/yr bleed
  to wait.
- **Guardrail:** a positive would rule out that calm regimes persist — a claim about
  regime persistence that the HMM work already answered (fitted drift ≈ 0, states with
  no content). **Fails.**

### D. VIX term structure — buy when the curve is in backwardation

- **Mechanism claimed:** backwardation means the market expects vol to stay high; the
  roll is positive (front > back, rolling down gains).
- **Mechanism as documented:** backwardation follows spikes, and VIX mean-reverts down
  after spikes — buying in backwardation is buying at the top of the spike. The level
  fall dominates the roll gain. And #99 measured the term structure as FLAT (slope
  −0.0012): there is no persistent slope signal to trigger on.
- **Power:** backwardation days are ~5–10% of days, clustered in a handful of episodes.
  **Fails** (weak mechanism + thin).

### E. Implied < realised gap — buy when VIX is cheap relative to realised vol

- **Mechanism claimed:** the vol risk premium (implied minus realised) is positive on
  average because sellers demand compensation. When implied < realised, vol is
  underpriced — a genuine relative-value timing claim, different from triggers A–D.
- **This is the strongest candidate, and it still fails — three reasons:**
  1. **Vehicle mismatch.** VXX does not track VIX spot; it holds 1–2 month futures.
     Measuring "implied" for VXX's holdings needs futures data this VM does not have.
     VIX spot vs SPY realised vol is an approximation, so a positive on VXX would not
     cleanly attribute to the premium-timing mechanism versus roll luck.
  2. **Timing.** Implied < realised happens mostly AFTER spikes (realised jumps first,
     implied lags or mean-reverts). The entry is after the move, into mean reversion —
     trigger D in disguise.
  3. **Power.** Inversions are rare and clustered in ~6–10 episodes over 2010–2026.
     With a 5-day hold that is roughly 30–60 trades — under the ruler's 150-trade
     powered threshold, so the test would land INCONCLUSIVE and settle nothing even
     if run cleanly.
- **Guardrail:** the stated answer ("rules out that the VIX risk premium contains no
  timing information") is a real unknown, but the test as buildable cannot answer it
  cleanly (vehicle mismatch) or decisively (underpowered). **Fails as a buildable test.**

### F. SPY drawdown / crash trigger — buy vol when SPY falls X%

- **Status:** a crash hedge, not a standalone profit engine. As a standalone it loses
  the bleed in calm and gains in 2–3 episodes (Mar 2020, Aug 2024, 2022 bear). Power:
  a handful of episodes — INCONCLUSIVE by construction. As a hedge it belongs in the
  contributor / Track C framing, which is premature with zero admitted algos and one
  contributor. **Fails as a standalone test.**

## §3 — Power arithmetic (why the test cannot settle anything)

- Ruler §5: detecting a 0.30% per-trade edge at 2% vol needs n ≈ 350 trades; < 150
  pooled trades is flagged UNDERPOWERED (INCONCLUSIVE on a fail).
- Any spike-timing trigger (D, E, F) yields a handful of episodes: generous estimate
  30–60 trades over 2018–2026. Even a t ≥ 2.0 on such a sample would be flagged
  underpowered and could not earn admission without a second window — and there is no
  second window for rare vol-spike episodes.
- Any frequent trigger (C, or a low VIX threshold firing ~50% of days) yields hundreds
  of trades but they are mostly bleed periods: the position pays −40%/yr while waiting
  for spikes that do not arrive on schedule.
- **Either way the test is structurally incapable of a decisive answer:** thin triggers
  land INCONCLUSIVE, frequent triggers land NULL on the bleed. A full test that can
  only return "settles nothing" or "confirms the bleed" is not a good test.

## §4 — Judging (what would have been used, had the test run)

Recorded for completeness, so a future re-design does not have to re-derive it:

- Protocol W + Ruler v2 (revised C10 in force: HHI ≤ 0.08 AND month/quarter close
  shares ≤ 25%/40% ex window-end forced closes, §2.2 denominator guard, §2.3
  marginal-exceedance adjudication). Capital $10k. Costs 0.05% round-trip per trade
  PLUS the vehicle's own roll decay, which is inside the VXX price series and therefore
  measured, not assumed away. Benchmark: cash (0%) — a vol position is not trying to
  beat a bull market. Random ablation A1 (Lesson 7) pre-registered alongside.
- Placebo: entry-date shuffle, 200 perms, seed 42, void triggers V-1/V-2/V-3 on return
  and t, rebuilt (never permuted nets) per the #99 template — the placebo must be
  operative on return as well as on t.
- Fragility Protocol R (V1–V6, V4 tightened per the C10 review). A pass earns Protocol L
  second-window validation. Paper only after that, per the unchanged paper bar.

## §5 — The block decision

**Verdict: BLOCKED at design, 2026-12-01.**

Three independent reasons, any one of which is enough:

1. **No clean guardrail answer.** The brief's stated answer ("rules out that vol is only
   a short premium") does not survive scrutiny: on triggers A/B a positive would
   contradict #74 rather than rule out a clean unknown; on C/D it would be a timing
   claim on mean reversion the fitted-model record already rejects; on E the only
   real mechanism cannot be measured cleanly with VXX or powered adequately. Per
   AGENTS.md, no clean answer → don't spawn.
2. **No new mechanism or data.** Same price/vol data, trigger from a failed family
   (A/B) or against documented dynamics (C/D). The complexity report's conclusion
   stands: "not a serious candidate."
3. **Structurally underpowered.** The test as buildable can only return INCONCLUSIVE
   (thin triggers) or a NULL on the bleed (frequent triggers). Spending a full test —
   design + engine + run + 200-perm placebo + fragility — to learn nothing is the
   definition of wasting tokens. The user: "spend the tokens but dont waste them."

**What this closes:** long vol as a standalone, as briefed, on VXX over 2018–2026.
Combined with F-31/F-32 (short vol), the vol thread is now closed in BOTH directions
as a standalone-profit search — the premium is one-directional and unbankable in every
expression tried, and the opposite direction pays −40%/yr to hold.

**What would unblock it (recorded, not run):**
- VIX futures data (not VXX) + a clean implied-vs-realised trigger (candidate E)
  built on the futures term structure, with a pre-registered power case showing ≥ 150
  trades. That needs a futures data source this VM does not have.
- Or a genuinely new mechanism for timing vol spikes that is not a re-skin of A–F.
- The hedge framing (candidate F as a portfolio contributor) is a Track C question,
  premature until a sleeve exists to hedge.

## Decision log

- 2026-12-01: brief received; background read (complexity report §3.4/§4, lessons,
  ruler_v2, #74 GARCH report, #99 placebo template).
- 2026-12-01: data probe — ^VIX 4,235 rows 2010–2026; VXX 2,204 rows 2018–2026,
  −98.9% (−40%/yr). VXX window forced to 2018+. No signal computed.
- 2026-12-01: trigger candidates A–F evaluated against the guardrail; none survives
  as a buildable, powered test. **BLOCKED.** Design frozen as BLOCKED; no engine built.
