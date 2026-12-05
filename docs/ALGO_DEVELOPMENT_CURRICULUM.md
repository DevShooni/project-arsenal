# Algo Development Curriculum — the Method for Building an Algo on Any Chart

**Status: DESIGN ONLY (2026-12-04; stage taxonomy aligned in Pearleye).** The eight-stage sequence is represented in the R&D tracker so the software labels match the method. This does not implement a strategy, backtest runner, evidence verifier, paper run, or live deployment rule. No strategy run or test has been executed under this curriculum; prior results and verdicts have not been changed.

**Lineage.** This curriculum is distilled from the record, not
invented from first principles. Every stage below exists because a
test in the record failed in exactly the way that stage prevents:

- [`imports/arsenal/design/foundation_design_2026-12-03.md`](../imports/arsenal/design/foundation_design_2026-12-03.md)
  — the recovered historical platform blueprint. The curriculum
  is the method; Pearleye is the current implementation under
  review. Section 5 maps the method to both.
- `arsenal/ground_zero_redesign.md` — the five principles and the
  pivot rule.
- The index itself: 118 completed tests, 0 admitted, 12 positive
  backtests that fooled us (6 placebo voids, 6 validation
  withdrawals). The method worked as a filter. It has not yet
  found a pass. That is the method doing its job, not the method
  failing.

## 0. What the curriculum is

A repeatable sequence for developing an algo on any chart, on any
asset. A researcher (or an agent) takes a chart, a hypothesis, and
a market identifier, and walks the stages in order. Each stage has
an entry question, work to do, an exit criterion, and a named
failure mode from the record. No stage is skipped. A stage that
cannot be passed stops the algo — it does not get worked around.

The curriculum is **not**:

- a strategy, or a list of strategies;
- a backtest library or a dashboard;
- a guarantee of finding an edge. It is a guarantee about what
  counts as evidence. An algo that passes the curriculum has
  survived placebo, fragility, a second window, and paper. An
  algo that fails it fails for a stated reason, in the record.

The unit of the curriculum is one algo on one chart under one
identifier profile (§3). The unit of deployment is the book, not
the algo — see Stage 7.

## 1. The principles (the load-bearing rules)

These are not advice. They are the rules the record earned, and
the curriculum enforces them at the stage where each one bites.

1. **The method is the product.** A strategy is one pass through
   the curriculum. When a pass fails, the method is what you
   keep; the strategy is what you discard.
2. **Pre-register before running.** The config, the gate, the
   windows, the seeds, and the pass criteria are frozen before
   any signal is computed. There is no "edit the config and
   re-run" — only "declare a new config."
3. **No tuning after seeing numbers.** Never lower a bar after
   seeing numbers. A variation added after a run is a new
   hypothesis, not a variation.
4. **The verdict belongs to the (algo, protocol, gate)
   combination.** Proof is NATGAS: admitted under the old gate,
   rejected under Gate W, on the same trades. A rule is not
   "good" — a rule under a protocol under a gate is.
5. **Placebo and second window before paper.** The paper bar is
   passing under at least two protocols AND surviving
   second-window validation. Paper is evidence, not permission;
   live is a separate decision, and live money is never in
   scope of the curriculum.
6. **The framework decides outcomes as much as the signal.**
   Rebalance frequency, costs, max-hold, universe size, and
   gate design decided outcomes more than the signal itself
   (daily breakout fixed the signal but costs killed it;
   max-hold reshaped concentration rather than fixing it; a
   3-asset universe made concentration structural). The
   framework is declared up front, in the config — it is never
   an afterthought.
7. **Concentration and temporal spread are checked, not
   assumed.** Spread across sleeves is not diversification if
   the biggest hits land in the same week. Spread across
   tickers is not diversification if the trades open on the
   same date. Both are measured at Stage 3.
8. **One source of truth.** The index is append-only. A
   correction is a new entry (an amendment), never an
   overwrite. No result lives in a second copy.
9. **The spawn guardrail.** Before any pass begins, one
   sentence: "if this comes back positive, what does it rule
   out that we don't already know?" No clean answer, no pass.

## 2. The stages (the syllabus)

### Stage 0 — The question

- **Entry question:** what edge, why should it exist, and what
  would falsify it?
- **Work:** write the hypothesis in one paragraph. Name the
  mechanism, not just the pattern ("insiders know something
  the market does not" is a mechanism; "this pattern went up"
  is not). State the falsification conditions: what result
  would kill the idea. Apply the spawn guardrail (§1.9).
- **Exit criterion:** a hypothesis with a mechanism and a
  falsification condition, written before any data is touched.
- **Failure mode from the record:** the old hunt was aimless
  in exactly this sense — rigor without a destination. A test
  without a stated mechanism cannot be falsified; it can only
  be passed or failed by a gate, and a gate pass on a
  mechanism-free pattern is what the placebo exists to kill.
- **Produces:** the hypothesis paragraph + falsification
  conditions, filed in the pre-registration.

### Stage 1 — Data

- **Entry question:** is the data point-in-time, complete,
  and honest about what it covers?
- **Work:** build the dataset with provenance on every input
  (source, fetch time, extractor version). Reconcile row
  counts against a census. Count what is missing and say why.
  Refuse stale data. Version the extractor; a panel records
  its extractor version and any result traces to it.
- **Exit criterion:** a verification log showing census
  reconciliation, coverage accounting, and all inputs fresh.
  A failure here fails the pass before any signal is computed.
- **Failure modes from the record:**
  - #107 covers: 375,007 of 375,057 converged; 50 persistent
    EDGAR 404s were genuine EDGAR-side absences, adjudicated
    as PROCEED on 375,007 — missingness counted and judged,
    not ignored.
  - #109: an XBRL context-blending defect (AMZN TTM) sat
    latent in a shared extractor and would have poisoned any
    future test reusing it. Extractors are versioned and
    regression-tested, or they are not used.
  - Yahoo (equities and options) is unofficial and fragile;
    a chain more than 5 trading days old is refused, not
    used.
- **Produces:** the dataset + verification log + panel manifest.

### Stage 2 — Construction

- **Entry question:** what exactly executes, under what
  conditions, at what cost?
- **Work:** write the signal as a pure function of panel +
  universe (same inputs, same outputs, no state, no market
  access, no future). Declare the protocol (the conditions
  under which the algo executes), the universe (frozen, named),
  the execution model (costs, slippage, fill rules), and the
  framework choices (rebalance frequency, max-hold, universe
  size, position limits). All of it goes in the frozen config.
- **Exit criterion:** a frozen config with a hash, declared
  before any signal is computed. An alternate iteration is a
  config change, not a copied codebase.
- **Failure mode from the record:** the framework decided
  outcomes more than the signal (§1.6). A test that leaves
  rebalance frequency or costs undeclared has not designed a
  test — it has hidden the variables that will decide it.
- **Produces:** the frozen config + the signal function.

### Stage 3 — First window

- **Entry question:** does it work once, on one window, under
  the gate?
- **Work:** one single counted run on the declared window.
  Score the gate (Ruler v2: all nine rows counted, including
  the non-binding benchmark row when it passes). Measure
  concentration: HHI, month/quarter close shares (C10:
  HHI ≤ 0.08, month ≤ 25%, quarter ≤ 40%). Measure episode
  clustering on the pooled cross-ticker trade list — trades
  open on the same date across tickers are one episode, not
  three. Measure temporal spread: the biggest hits must not
  cluster in the same week.
- **Exit criterion:** the gate tally, the concentration
  diagnostics, the episode count, and the temporal-spread
  reading, all computed from the trade list — never typed.
- **Failure modes from the record:**
  - #84: the episode rule — pooled multi-ticker trades on
    the same date are one episode wearing three costumes;
    the pooled t-stat assumes independent trades, so a
    clustered episode means reading the t-stat with a
    discount.
  - T115: a gate tally counted binding-only, caught months
    later by a proof-check. Tallies are computed, not typed.
  - 12 positive backtests fooled us. A first-window pass is
    a candidate, never a verdict.
- **Produces:** trades, equity curve, `numbers.json`, gate
  tally, concentration and episode diagnostics.

### Stage 4 — Placebo and fragility

- **Entry question:** would chance, or a small change, have
  produced the same result?
- **Work:** P4 — random books (seed 42 decides, 5-seed median
  reported) and per-leg random twins. P5 — 200-perm placebo,
  rebuilt from the trade list; V-2 (median placebo too close
  to real) and V-3 (too many perms clearing the t bar) are
  computed from the perms file. P7 — six fragility variations
  (cost stress, half costs, tighter drawdown bar, tighter
  concentration, block split, random-median), declared in the
  config before the run. A1/A2 alternates where the design
  names them.
- **Exit criterion:** P4 pass, P5 clean, P7 F = 0 — or the
  pass stops here with the reason recorded.
- **Failure modes from the record:**
  - #105: gate 7/9, t 3.62 — and the placebo voided it
    (median 98% of real; t ≥ 2.0 in 95% of perms). A gate
    pass with a firing placebo is not a pass.
  - #108: 8/9, VOID — the sixth placebo void. A placebo void
    supersedes only a gate pass; at 7/9 or below with the
    placebo firing, the verdict is FAIL NULL and the void is
    recorded as evidence.
  - Phase 2A re-run: P5 voided (median placebo 105.28%, 70%
    of real; t ≥ 2.0 in 45.5% of perms) while P4 passed and
    P7 was F = 0. The legs split on their twins — EY beat
    its twin, ROE lost to its twin — which is the diagnosis
    the stage exists to produce.
- **Produces:** placebo file + void flags, fragility count,
  twin comparisons.

### Stage 5 — Second window

- **Entry question:** does it work on data it has never seen?
- **Work:** a separate run on a fresh window, same frozen
  config, linked to the first run. Declared before it
  executes.
- **Exit criterion:** the second-window run passes its gate.
  The pipeline refuses a paper recommendation until the
  linked second-window run exists and passes.
- **Failure modes from the record:** 0-for-6 on second
  windows (F-06). Grade B near-misses (#87, #97) wait for a
  fresh post-2026 window that cannot be rushed. A first-window
  pass that cannot survive a second window was never an edge.
- **Produces:** the linked second-window run + verdict.

### Stage 6 — Paper

- **Entry question:** does it survive execution as it will
  actually happen?
- **Work:** forward paper on the engine under at least two
  protocols, then real-broker paper for fills (Phase 2C).
  Kill switches are latched states with a recorded release
  rule — never auto-resume without one. The benchmark is
  defined before the run (point-in-time universe or a
  published index, not a retrospective equal-weight mean).
- **Exit criterion:** sustained paper profit under two
  protocols, with fills validated against a real broker.
- **Failure modes from the record:**
  - Phase 2A replay: the frozen benchmark was
    survivorship-tilted (+271.61% vs a real equal-weight
    +156–159%) — the return bar was nearly unwinnable as
    frozen. The benchmark definition is part of the
    pre-registration, not a detail.
  - Phase 2A leg diagnosis: the governor, not the factor,
    killed ROE — a permanent stand-down with no release path
    sat the leg in cash 94 of 120 months. A kill switch
    that measures its release on something that stops moving
    the moment it fires is a defect, not a safeguard. The
    adopted fix is time-based release (K4: 12 months in
    cash; K3: 3 months paused), recorded with its sharp edge
    (a re-entered leg can re-trip immediately).
  - Phase 2A re-run: the re-entry rule worked (ROE +11.29%
    → +130.95%) and the book still failed its return bar by
    9.7pp. A fix that works is not a pass.
- **Produces:** paper run + fill validation + kill-switch log.

### Stage 7 — Admission and deployment

- **Entry question:** what runs, with what, and what kills it?
- **Work:** two admission tracks. Standalone profitability is
  the primary bar. A second, distinctly-labelled track
  ("contributor") exists for sleeves that fail standalone but
  pass the contribution bar (correlation recorded before the
  combined return + sign-flip bootstrap) — contributors deploy
  only inside a portfolio, never alone. The conductor is the
  deployment layer: it allocates, sizes, and kills; the gate
  decides what enters the arsenal, the conductor decides what
  runs together. The book is the unit: judged as a book, with
  its own pass criteria (P1–P7).
- **Exit criterion:** an admission entry in the index, with
  its track labelled, or a recorded fail.
- **Failure modes from the record:** #89's vol sleeve is the
  first labelled contributor — portfolio-only. Grade B is a
  queue, not a pass. #100 passed 9/9 and was withdrawn on
  Protocol L validation. No strategy is admitted to the book until it clears this stage. Stage 6 produces paper evidence; live capital remains a separate decision outside the curriculum.
- **Produces:** the index entry + finding + grade.

## 3. The identifiers — variations by market

The curriculum is one sequence, but a chart is not just a chart:
what changes is declared in an **identifier profile**, frozen
with the config at Stage 2. The profile names the market the
algo trades, and it changes specific stage rules — never the
stage order, never the exit criteria.

### 3.1 The axes

| Axis | What it names | What it changes |
|---|---|---|
| Asset class (primary) | Equities, crypto, FX, commodities, rates | Data sources, universe construction, cost model, calendar/session, corporate-action and expiry handling (Stage 1, Stage 2) |
| Instrument | Single name, index, pair/basket, option | Episode definition, concentration math, placebo construction (Stage 3, Stage 4) |
| Regime | Trending, ranging, high-vol, stressed | Which P7 variations matter, placebo block structure, kill-switch calibration (Stage 4, Stage 6) |

### 3.2 Per-identifier variations (declared, not improvised)

- **Equities.** Survivorship-free universe is the load-bearing
  rule (delistings included, terminal cash settlement).
  Corporate actions and XBRL context are Stage 1 work
  (#109). Fundamentals panels are versioned extractors.
  Benchmark is a point-in-time universe or a published index.
- **Crypto.** 24/7 calendar — no market close, no weekend gap
  assumption. Exchange fragmentation: the price is
  exchange-specific until declared otherwise. On-chain data
  needs a keyed source and a power gate (episodes ≥ 150, or
  the lens is blocked — #116, 54 episodes). Stablecoin and
  liquidation data have no verified keyless source (#114).
- **FX.** Carry is the null the signal must beat, not a
  benchmark afterthought. Sessions matter (London/New York
  overlap is not the whole day). Breadth is the fix for carry
  tests — a 2-pair test is near-worst by construction.
- **Commodities.** The curve is the instrument: roll and
  expiry are Stage 2 declarations, not execution details.
  Backwardation data is blocked without a keyed source
  (Nasdaq Data Link/Quandl or CME — human signup).
- **Options.** Vol is the null (cash/breakeven), not the
  underlying's return. Expiry settlement is intrinsic value.
  Naked short options are rejected outright. Defined-risk
  only; margin is reserved, not assumed.
- **Single name vs basket.** A basket's episode is pooled
  across names (Stage 3); a single name's episode is its own
  trades. Concentration math differs; the bar does not.
- **Pair / spread.** The placebo must shuffle the pairing,
  not just the dates (#97: the pairing shuffle matched the
  book, which is the diagnosis).
- **Regime.** A trending-regime algo is placebo-tested with
  block structure that preserves the trend; a ranging-regime
  algo is tested for regime turnover in the second window
  (Stage 5 must include a different regime, or it has not
  validated). Kill switches are calibrated per regime, not
  copied across them.

A variation that is not in the profile does not exist. If a
stage rule needs to change for an identifier, the profile
declares it at Stage 2 and the change is recorded in the
pre-registration. An identifier profile is versioned like a
gate: a change is a new version, and past verdicts keep the
version they were judged under.

## 4. How the curriculum is used

1. A new algo starts at Stage 0 with a one-paragraph
   hypothesis and a frozen identifier profile.
2. Each stage produces its artifact and its exit is recorded.
   A stage that fails ends the pass; the reason is the finding.
3. The pass is one run through the stages, in order, on one
   chart under one profile. A new chart, a new profile, or a
   new config is a new pass — not a continuation.
4. A family is one signal template plus a frozen parameter
   grid; the primary variant's verdict is the family verdict,
   declared before any variant runs. A passing diagnostic does
   not rescue a failing primary.
5. The curriculum itself is versioned (v1 from this document).
   It changes only by amendment: a design-doc change with a
   recorded reason, applied to future passes only. Past
   verdicts are never re-scored under a new curriculum version
   without a separate, declared gate-validation pass.

## 5. Relationship to the foundation design and Pearleye

The recovered foundation blueprint is preserved at [`imports/arsenal/design/foundation_design_2026-12-03.md`](../imports/arsenal/design/foundation_design_2026-12-03.md). It describes six software layers and a nine-step judgement pipeline. This curriculum defines eight researcher-facing stages. The nine internal pipeline functions are subordinate operations mapped into those eight stages; they are not a competing stage taxonomy. The architecture-to-code review and unresolved design gaps are tracked in [`FOUNDATION_RECONCILIATION.md`](FOUNDATION_RECONCILIATION.md).

| Curriculum stage | Foundation pipeline work | Current Pearleye representation |
|---|---|---|
| Stage 0 (question) | Hypothesis and pre-registration intent | RD hypothesis record and spawn/family/power guardrail in `research/rd_pipeline.py`; config freezing is not implemented. |
| Stage 1 (data) | Data verification | Stage state and assignment requirements only; adapters, provenance manifests, panel builds, and PIT verification are absent. |
| Stage 2 (construction) | Frozen declaration/config | Stage state and assignment requirements only; immutable config schema/hash and universe registry are absent. |
| Stage 3 (first window) | One counted run, then gate evaluation | Stage state; `research/gates.py` has Ruler v2 metrics, but there is no strategy backtest runner or run registry. |
| Stage 4 (placebo/fragility) | Placebo then fragility | Stage state and assignment requirements; permutation and fragility artifacts are not ingested or verified automatically. |
| Stage 5 (second window) | Linked untouched run | Required by the method, but second-window execution and linkage are not enforced by the tracker. |
| Stage 6 (paper) | Forward paper and operational reconciliation | Simulated orchestrator/broker components exist; there is no forward data adapter, two-protocol paper record, or broker-fill certification. |
| Stage 7 (admission) | Contributor/standalone decision then append-only recording | Admission criteria are documented; there is no structured admission record or append-only research ledger. |

The R&D `ResearchStage` sequence remains separate from the orchestrator's `LifecycleStage`. Older labels stay in a non-promotable legacy-review lane. Historical records are not re-scored under this curriculum; new work creates a new hypothesis/config and links prior work as context. Reaching research admission does not promote a sleeve or enable live execution. The software tracker records manual exit attestations; it does not certify the artifacts. Disagreements between method and software must be recorded as design gaps, not silently resolved by changing a verdict.

## 6. Worked example (miniature): the EY leg through the curriculum

- **Stage 0:** cheap earnings outperform — the mechanism is
  that the market underprices current earnings power.
- **Stage 1:** QV panel, versioned extractor; the AMZN TTM
  defect found and fixed before any leg was scored on it.
- **Stage 2:** top-decile earnings-yield, frozen universe,
  declared costs.
- **Stage 3:** #104 FAIL NULL (7/9) — the pooled sort did not
  pass, but the long leg itself was strong (+225.39%, t 7.27).
- **Stage 4:** the leg beat its random twin in both Phase 2A
  diagnostics (+133.6% vs +65.5% in the original; +267.15%
  vs +149.18% in the re-run) — the only leg with a
  twin-beating claim in either run.
- **Stage 4, book-level:** the separate variation run under the
  same re-run preregistration passed P4, voided P5 (placebo median
  +105.28%; 45.5% of permutations reached t >= 2.0), and had P7
  F = 0. The clean fragility result does not rescue the placebo
  void. Disabling R1 raised return to +154.86% in a diagnostic
  ablation, but that was non-binding and R1 remains in the design.
- **Stage 5:** not yet run for the leg as a standalone algo.
- **Stage 6–7:** the leg runs inside the book, not alone;
  its admission track is contributor-or-standalone, undecided
  until Stage 5 exists.

The example shows the curriculum working as intended: it does
not call EY a success. It says exactly where EY stands — a
twin-beating leg, one stage short of a verdict.

## 7. Open questions

1. **Identifier axes — ANSWERED (user, 2026-12-04 15:24 PST):**
   asset class is primary; instrument and regime are also axes.
   Section 3 stands as written.
2. **Who amends the curriculum.** Proposed: amendments by
   design-doc change, recorded with a reason, future passes
   only. The user holds the pen; Moose drafts.
3. **When a pass becomes a family.** Proposed: when the same
   signal template is declared with a frozen grid (§4.4).
   Until then, every pass is a single.
