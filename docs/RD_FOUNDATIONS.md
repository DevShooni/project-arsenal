# Pearleye R&D Foundations and Quantitative Rigor Standard

**Purpose:** Define the research method Pearleye uses to develop, evaluate, and admit algorithms. This standard applies to internal work and assignments to another Quant AI.

**Status:** Design-only alignment to the eight-stage curriculum. The pipeline tracks stage order and records manual exit attestations; it does not yet ingest or independently verify each required artifact. No strategy run, backtest, paper run, or live-trading decision is part of this alignment.

**Portfolio objective:** Build a repertoire of strategies for risk-adjusted passive income, coordinated as a book by the portfolio orchestrator. A sleeve-level pass does not establish a portfolio-level pass.

## 1. Core principles

1. **Begin with a structural payer.** Name who pays, why the flow persists, why it may compensate risk or constraints, and what evidence would falsify the mechanism.
2. **Use the spawn guardrail.** Before work begins, state what a positive result would rule out that is not already known. If there is no clear answer, do not start a pass.
3. **Pre-register before computing signals.** Freeze the hypothesis, identifier profile, universe, signal, protocol, benchmark, execution assumptions, costs, windows, seeds, gates, and family grid. A changed chart, profile, or config is a new pass.
4. **Do not tune after observing results.** A new threshold, parameter, or variant after results are seen is a new hypothesis and pass.
5. **Judge evidence under its protocol and gate.** A verdict belongs to the algorithm, protocol, and gate combination. A changed gate does not silently rewrite prior verdicts.
6. **Measure concentration and dependence.** Ticker count is not independent evidence when positions share an episode or open together. Compute concentration, pooled episodes, and temporal clustering from the trade list.
7. **Keep an append-only research record.** Corrections are recorded as amendments; prior results and verdicts are not overwritten or re-scored under a later curriculum without a separately declared gate-validation pass.
8. **Keep live trading separate.** Paper evidence is not authorization. Live capital requires a separate decision and remains locked by the execution configuration.

### Closed-family guardrail

The Arsenal record closes these families to re-skins unless a materially new, non-price structural dataset changes the hypothesis:

- Price-only technical analysis, including moving-average crossovers, RSI, Bollinger bands, chart patterns, gap fades, and overnight drift.
- Fitted price-series models, including HMM, OU, Kalman, spectral, Hurst, GARCH filters, and price-only Johansen pairs.
- Retail one-minute microstructure and REST latency arbitrage.
- Aggregate social, news, or filing sentiment.
- Supervised ML rankers on raw EDGAR fundamentals or EPS; XBRL median-tie-break constructions; buyback actuals.
- Contrarian funding extremes and calendar effects.
- Naked short options or unhedged short-volatility structures without defined risk.

Pearleye's keyword guardrail is a screening aid, not proof that an unflagged hypothesis is novel.

## 2. Eight-stage curriculum

The stage identifiers below are the R&D hypothesis states exposed by the API and dashboard. The R&D stages are distinct from the sleeve deployment lifecycle in the orchestrator.

| Stage | State | Entry question and required work | Exit artifact / criterion |
|---|---|---|---|
| 0. The question | question | State the mechanism, falsification conditions, and spawn guardrail. Confirm a feasible data route and adequate prospective power: at least 150 effectively independent episodes, or at least 60 independent monthly carry/options cycles with defined tail bounds. | Hypothesis and falsification note. Underpowered or unbuildable proposals stop as blocked. |
| 1. Data | data | Record source, fetch time, extractor version, point-in-time rules, census reconciliation, coverage, missingness, freshness, and independent anchor checks. Resolve corporate actions, expiry, borrowability, and missing bars where relevant. | Data verification log and versioned panel manifest; zero unresolved PIT violations. No signal or return calculation before this stage passes. |
| 2. Construction | construction | Specify a pure signal from panel and universe, identifier profile, frozen universe, protocol, benchmark, sizing, costs, slippage, fills, rebalance cadence, max hold, limits, windows, seeds, and family grid. | Frozen preregistration/config with hash, declared before signal computation. A changed spec is a new pass. |
| 3. First window | first_window | Execute one counted run on the declared first window. Compute the pre-registered gate, net returns, drawdown, concentration, pooled episodes, and temporal spread from source artifacts. | Trades, equity curve, machine-readable metrics, computed gate tally, and diagnostics. This is a candidate result, not an admission verdict. |
| 4. Placebo and fragility | placebo_fragility | Run the registered random books and per-leg twins, rebuilt placebo permutations, and fragility variants. Use excess-return placebos for long-only equity selection; preserve dependence and pairing for baskets and spreads. | Placebo and fragility artifacts. A passing candidate requires clean placebo results and F = 0; otherwise the pass stops with its failure recorded. |
| 5. Second window | second_window | Run an untouched, separately declared window using the same frozen config. Do not tune between windows. Include a different regime when the hypothesis claims regime robustness. | Linked second-window run and verdict. A first-window result alone cannot proceed to paper. |
| 6. Paper | paper | Forward paper under at least two declared protocols. Reconcile live data, netting, fills, costs, slippage, and governor transitions; validate fills against a real broker paper account where available. | Sustained paper record under both protocols, fill reconciliation, and kill-switch/re-entry log. No live money. |
| 7. Admission and deployment | admission | Record one of two tracks: standalone profitability, or portfolio-only contributor. For contributors, measure correlation before combined-return analysis and use the registered sign-flip bootstrap. Judge the book against its own pre-registered criteria. | Append-only admission entry and finding, or recorded failure. Admission does not unlock live execution; live capital is a separate decision. |

### Gate and placebo rules

Stage 3 uses the frozen Ruler v2 gate and protocol. Its tally is computed from result artifacts, never typed by hand. The exact binding rows and thresholds come from the registered gate version.

Stage 4 is distinct in the curriculum even where a registered gate reports related placebo measures. It preserves the full random, placebo, and fragility artifacts so diagnostics cannot be substituted for a pass. A placebo void supersedes a full binding gate pass only; a failing gate remains a failure with the placebo recorded as evidence.

- Random books use seed 42 as binding and report the five-seed median.
- Placebo tests use at least 200 rebuilt permutations and report the permutation file.
- Long-only equity placebos measure excess return over a survivorship-free point-in-time universe to separate selection from market beta.
- Fragility is registered before the run; a clean pass requires F = 0.
- Concentration, pooled episode dependence, and temporal spread are calculated from the trade list.

### Market identifier profile

The identifier profile is frozen with the Stage 2 config. Asset class is the primary axis; instrument and claimed regime are also declared. It specifies the relevant data, calendar/session, universe, costs, corporate-action or expiry handling, episode definition, placebo construction, and regime-specific validation. An undeclared variation is not part of the pass. A profile change creates a new version and does not re-grade past results.

Examples of required differences:

- **Equities:** point-in-time membership, delistings and terminal settlement, corporate actions, and a point-in-time universe or published benchmark.
- **Crypto:** 24/7 calendar, named exchange, exchange-specific prices, and verified history for on-chain or liquidation data.
- **FX:** carry as the null for carry claims, declared sessions, and sufficient pair breadth.
- **Commodities:** declared contract, roll, expiry, and curve construction.
- **Options:** volatility/cash hurdle, intrinsic-value expiry settlement, defined risk, and reserved margin; naked short options are rejected.
- **Baskets and pairs:** pooled episodes and concentration; pairing shuffles for pair/spread placebos.
- **Regime claims:** regime-preserving placebo structure and a second window that includes turnover into another regime.

## 3. Verdicts, families, and portfolio admission

A family is one signal template and its frozen parameter grid. The primary variant and its family-level verdict are declared before any variant runs; diagnostics cannot rescue a failed primary.

A candidate must satisfy the registered gate, placebo, fragility, and second-window rules before paper. Paper requires two protocols and fill reconciliation. At Stage 7:

- **Standalone:** the strategy clears its own profitability and risk criteria.
- **Contributor:** it fails the standalone bar but clears the pre-registered portfolio contribution bar. It can run only inside that portfolio.

The orchestrator allocates and controls admitted sleeves; it does not decide whether research evidence passed. Book-level results use the book's registered criteria.

## 4. Assignment deliverables

Every assignment produces immutable, linked artifacts:

1. Stage 0 hypothesis, payer, falsification conditions, and spawn-guardrail note.
2. Stage 1 data verification log and panel manifest.
3. Stage 2 preregistration, identifier profile, frozen config, and hash.
4. Stage 3 numbers, trades, equity curve, gate tally, and diagnostics.
5. Stage 4 random books/twins, permutation file, fragility results, and verdict.
6. Stage 5 linked second-window preregistration, results, and verdict.
7. Stage 6 paper logs for both protocols, fills, cost/slippage reconciliation, and governor log.
8. Stage 7 admission/failure record with track, finding, and grade.

The current dashboard stores the hypothesis, current stage, latest exit verdict, and notes. The verdict is not a final admission decision. The dashboard does not yet store or validate the complete evidence set. Advancing a stage is a manual attestation, not an automated audit.

## 5. Relationship to the software pipeline

The recovered foundation blueprint is in [`imports/arsenal/design/foundation_design_2026-12-03.md`](../imports/arsenal/design/foundation_design_2026-12-03.md); its comparison to the current implementation is in [`FOUNDATION_RECONCILIATION.md`](FOUNDATION_RECONCILIATION.md). The blueprint's six layers remain a useful architecture guide, but its nine internal judgement steps map under the curriculum's eight researcher-facing stages. The curriculum controls stage names and ordering.

The current dashboard stage tracker makes that order visible and blocks stage skipping. It stores a hypothesis and manual exit attestations; it does not run backtests, verify evidence artifacts, calculate second-window results, or certify paper evidence. No code change in this reconciliation upgrades those attestations into automated verification.

ResearchStage values are question, data, construction, first_window, placebo_fragility, second_window, paper, and admission. Older labels appear in a non-promotable legacy-review lane. To use historical evidence in new work, create a new hypothesis/config and link the old record as context; do not advance or re-score the historical record under this curriculum.

The orchestrator's LifecycleStage is a separate sleeve lifecycle. Reaching research admission does not itself promote a sleeve or unlock execution. The current config defaults to simulated execution and `allow_live_trading=False`; the blueprint's stronger “impossible by construction” live-trading invariant is not fully established by the current enum/config design and remains a safety gap to resolve before any deployment design advances.
