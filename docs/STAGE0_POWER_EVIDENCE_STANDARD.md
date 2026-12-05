# Stage 0 Power Evidence Standard — Gate v3

**Status:** Version **v1.1**, amended with owner approval on 2026-12-04; effective 2026-12-04. The v1.0 approval remains in force. Gate v3 is ratified and effective 2026-12-04. This standard applies prospectively. No historical re-score or canonical-index change is authorized by this approval.

## 1. Purpose and settled floor

This standard defines how a counted Stage 3 run can establish the Stage 0 power floor. It does not change the settled alternatives from [`RD_FOUNDATIONS.md` §2](RD_FOUNDATIONS.md#2-eight-stage-curriculum):

- at least **150 effectively independent episodes**, or
- at least **60 independent monthly carry/options cycles with defined tail bounds**.

An `expected_trades` value, a keyword screen, ticker count, or Stage 0 power memo is a prospective declaration, not observed power evidence. Gate v3's existing raw `underpowered = (n < 150)` diagnostic and nine-row report remain unchanged. Power status is reported separately from the binding tally and never becomes a tenth gate row.

## 2. Source rules: episode grouping and temporal spread

The grouping basis is the project's frozen Ruler v2 episode rule: a maximal set of trades open simultaneously, represented as a clique in the interval graph with half-open intervals `[entry, exit)`. Trades open on the same date across tickers belong to one shared episode; three correlated symbols do not count as three independent observations. See [`ruler_v2.md`](../imports/muse_source_bundle/design/ruler_v2.md), §2.1.

The Stage 3 curriculum also requires episode clustering on the pooled cross-ticker trade list and temporal spread: the largest hits must not cluster in the same week. Ticker count is not diversification when trades open together, and trades whose risk overlaps are not independent merely because they have different symbols. See [`ALGO_DEVELOPMENT_CURRICULUM.md`](ALGO_DEVELOPMENT_CURRICULUM.md), principles §7 and Stage 3. The estimator below carries both episode/ticker dependence and calendar-time dependence; it does not replace the existing concentration or block-consistency gate rows.

## 3. Effective-episode estimator

### 3.1 Frozen inputs and units

Before Stage 3, Stage 2 freezes the episode mapping rule, eligible observation unit, return normalization, ticker/underlying identity, and temporal block horizon. The Stage 3 computation uses the complete point-in-time-validated trade list and its linked source, panel, run, and cost artifacts. Use net trade returns normalized by the pre-registered capital or risk unit, so a position-size change cannot silently change the sample unit.

For each observation, retain `entry_time`, `exit_time`, ticker/underlying, instrument, net return, notional/risk weight, and the D2 episode/date/week IDs. Record both the raw trade count `n_raw` and the number of distinct Ruler v2 simultaneous-exposure episodes. Do not split a shared same-date cross-ticker episode. **v1.1 CR2 episode-cluster assignment:** a trade's CR2 episode cluster is the maximal simultaneous set at its entry (all trades simultaneously open on its entry date); each trade is assigned to exactly one such cluster, keyed by that entry set. Overlapping episode sets across the remainder of a trade's life are captured by the moving-block bootstrap, not by the CR2 episode dimension. This is a definitional clarification; it does not change the estimator, thresholds, or the 150/60 floor.

### 3.2 Variance-based effective count

Let `x_i` be the normalized net return for each of `n_raw` eligible observations and `s²` their sample variance. Compute an intercept-only mean-return variance using finite-sample-corrected CR2 multiway cluster-robust covariance, clustering on:

1. Ruler v2 simultaneous-exposure episode;
2. ticker/underlying; and
3. calendar entry week (all tickers in the week share a time cluster).

Use the standard inclusion-exclusion intersections for multiway clusters. In addition, run a moving-block bootstrap over contiguous calendar blocks, resampling all tickers and episodes together within each block. The block length `L` is frozen before Stage 3 as the longest of one calendar month, the registered signal/decision refresh horizon, and the maximum position holding/dependence horizon. Compute a sensitivity at `2L`; do not shorten `L` after seeing results.

Set `V_dep` to the largest valid estimate among the iid variance `s²/n_raw`, the multiway CR2 variance, and the bootstrap mean variances at `L` and `2L`. Then compute:

```text
n_eff = min(n_raw, floor(s² / V_dep))
```

If any required variance is non-finite, non-positive, underidentified by too few independent clusters, or not reproducible from the attached trade list, the estimate is `NOT_VERIFIED`; do not substitute a manually entered number. The `min` guard prevents the dependence adjustment from increasing the raw count.

Use 10,000 seeded block-bootstrap replicates from the frozen Stage 2 seed policy to form a one-sided 95% lower confidence bound `LCB95(n_eff)`. The run meets the episode basis only if `LCB95(n_eff) >= 150`. A point estimate above 150 with a lower bound below 150 does not meet the floor. This confidence rule is a proposed conservative acceptance bar; it does not move the floor itself.

### 3.3 Temporal-spread reporting

Attach a computed temporal-spread report with episode P&L shares, largest entry-week contribution, and the existing monthly/quarterly close-share and block-consistency diagnostics. Report the number of distinct active weeks, months, and non-overlapping `L` blocks. The weekly cluster and block bootstrap are part of `V_dep`, so one unusually profitable week increases the uncertainty and discounts `n_eff`.

Do not invent a new gate row or replace existing registered thresholds with a new Stage 0 percentage cap. Any temporal-spread binding failure remains a failure under the existing gate. If the run cannot estimate dependence because nearly all evidence sits in one or too few time blocks, report `NOT_VERIFIED` or `NOT_MET` as supported by the evidence, never as 150 independent episodes.

## 4. Monthly-cycle independence and tail bound

### 4.1 Cycle unit and independence criterion

The Stage 2 preregistration defines one cycle using the mechanism's natural reset: normally one complete calendar month/expiry cycle, with entry, all legs, settlement/exit, and net costs included. All correlated underlyings and option legs operating in the same month are one portfolio-cycle cluster by default. Ticker or contract breadth within a month does not multiply the cycle count. Positions or contracts that overlap a cycle boundary remain linked to the overlapping cycle/exposure set; they cannot be counted as fresh independent cycles.

The run must show at least 60 observed, complete cycles before adjustment. Compute cycle-level net portfolio returns, then apply the same variance-ratio and moving-block method from §3 at the cycle unit, clustering by calendar cycle, overlapping exposure, and shared underlying/dependence group. Use `L` and `2L` in whole cycles. The monthly route meets its count basis only when the one-sided 95% lower bound on effective cycles is at least 60. Thus 60 calendar months or 60 ticker-month observations alone are insufficient; dependence may require a longer history to establish 60 effective cycles.

The independence memo must justify the economic reset, cycle boundaries, overlap treatment, common-risk grouping, and observed serial dependence. It must include the cycle series, autocorrelation/dependence diagnostics, cluster map, bootstrap seed/horizon, effective count, and lower bound. Failure to reject an autocorrelation test is not proof of independence; the conservative variance/block adjustment is the acceptance measure.

### 4.2 Tail-bound acceptance

Before Stage 3, define the loss unit, tail model, stress set, and maximum acceptable loss budget per cycle and at book level. The tail artifact must use net cycle P&L after fees, slippage, assignment/settlement costs, funding, and any pre-registered financing costs.

The proposed common acceptance measure is a **one-sided 95% upper confidence bound on 97.5% expected shortfall (ES)** of net cycle loss. It must be no greater than the pre-registered per-cycle tail-loss budget, and the matching portfolio stress must remain within the pre-registered book risk budget. The confidence bound and stress scope are fixed before observing the counted Stage 3 outcome.

Use the route-specific evidence below:

- **Defined-risk option spreads:** attach contract payoff/max-loss calculations for the complete spread including fees and executable-cost assumptions; test gap, volatility, early-assignment, settlement, and correlated-underlying stresses. The contractual maximum loss can provide a hard bound only when all legs, quantity, collateral, and costs are bounded and verified. If actual execution can exceed that model bound or contracts are not fully identified, the hard bound is not accepted.
- **Carry without a contractual loss cap:** attach a frozen tail model for cycle-level losses, calibration data/provenance, threshold and exceedance count, fit/diagnostic report, one-sided ES upper bound, block-bootstrap uncertainty, and pre-registered stress scenarios (including venue, funding reversal, liquidity, and basis/gap risks where applicable). A model that lacks independent tail support, fails its diagnostics, or produces an upper bound above the budget is not accepted. A structural cap may substitute only if it is enforceable and evidenced, not asserted.

If the 95% ES upper bound, model support, required stresses, or risk budget is absent or invalid, the tail criterion fails verification. A tail method may not be selected after inspecting the run's largest loss. The confidence level, ES level, and risk-budget comparison are proposed standards for owner approval and versioning; until then the monthly-cycle route remains `NOT_VERIFIED`.

## 5. Evidence attached to the run and status assignment

Each Stage 3 run manifest references immutable D2 artifacts containing:

1. the Stage 0 power memo and Stage 2-frozen method/version, sample unit, episode algorithm, return normalization, ticker/dependence groups, `L`, `2L`, and seed policy;
2. full trade/cycle input data and hash, all raw and grouped counts, episode membership map, cluster intersections, and temporal-spread diagnostics;
3. reproducible variance components, bootstrap configuration and output, `n_eff`, its one-sided 95% lower bound, and reviewer/validator identity;
4. for the monthly basis, cycle series and independence memo plus tail model/payoff artifacts, supporting data, diagnostics/stress, 95% ES upper bound, and comparison with the pre-registered cycle/book loss budgets; and
5. a signed/reviewed calculation manifest linking the artifact IDs to the exact pass, preregistration, run, attempt, and gate version.

The run-linked `power_basis_status` is assigned separately from the nine-row report and binding tally:

| Status | Acceptance condition |
|---|---|
| `MET_EFFECTIVE_EPISODES` (verified) | Evidence is complete and valid, the reviewed estimator is the frozen version, and `LCB95(n_eff) >= 150`. |
| `MET_MONTHLY_CYCLES` (verified) | At least 60 complete cycles are observed; the reviewed cycle estimator has `LCB95(n_eff_cycles) >= 60`; the tail evidence and stress pass the §4.2 acceptance bar. |
| `NOT_MET` | Complete, valid evidence establishes that the upper 95% bound for effective episodes is below 150 and no declared monthly route meets 60; or the monthly route's upper 95% bound is below 60; or a valid tail-bound estimate exceeds its pre-registered loss budget. It is a power-basis result, not by itself a strategy rejection; apply gate-v3 verdict precedence. |
| `NOT_VERIFIED` | Required artifacts, frozen/approved method version, independent-cluster support, review, or reproducibility is missing, invalid, or ambiguous; a confidence interval crosses the required floor; or the tail model cannot support an accepted bound. Missing evidence is never zero and never a pass. |

Only `MET_EFFECTIVE_EPISODES` or `MET_MONTHLY_CYCLES` map to the gate-v3 `VERIFIED` power basis. `NOT_MET` and `NOT_VERIFIED` remain distinct. Preserve raw `n`, `underpowered`, the nine rows, and the separate binding tally exactly as already specified in [`GATE_V3_PROPOSAL.md`](GATE_V3_PROPOSAL.md); power status does not add or alter a row.

## 6. Approval, effective version, and historical boundary

Gate v3 was ratified effective 2026-12-04. The owner approved this Stage 0 measurement standard as **version v1.0** on 2026-12-04, effective 2026-12-04, and approved the entry-episode clarification as **version v1.1** on 2026-12-04, effective the same day. New counted evaluations may use v1.1 prospectively when their required evidence and preregistered loss budgets are complete and valid; missing or invalid evidence remains `NOT_VERIFIED` under §5.

After approval, apply the version prospectively to new counted evaluations. Existing Ruler v2 records, verdicts, grades, gate tallies, and canonical-index entries remain exactly as recorded. Do not re-score or migrate historical outcomes under this standard.

## 7. Owner decisions still required

Version v1.1 is approved as of 2026-12-04; the v1.0 approval stands. Each hypothesis must still preregister its loss-budget source and values before Stage 3; those run-specific budgets are evaluated under §4.2. Any change to the settled 150/60 floor requires a separate policy decision; this standard makes none.

No code, tests, backtests, replays, data fetches, broker interactions, trades, historical changes, re-scoring, or canonical-index edits were performed for AG-013.
