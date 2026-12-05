# Gate v3 Proposal: Binding Pass With Unverified Power

**Status:** Design proposal for owner ratification (AG-009), 2026-12-04. This document selects a forward policy; it does not implement a gate, alter a verdict, or change any historical record.

## Decision

Adopt a defined combination of **(b) `PASS_PROVISIONAL`** and **(c) block paper/admission and all deployment promotions until the registered power basis is verified**.

Keep Ruler's existing eight binding rows and one nonbinding benchmark row. Keep the v2 count check (`n >= 30`) as binding row 5. Treat the current raw-return diagnostic (`n < 150`) as a diagnostic, not as a substitute for the Stage 0 power evidence. Add a separate power-qualification state outside the nine-row gate and its binding tally. When all binding rows pass, placebo is clean, and `F = 0`, but the run-linked power basis is missing or unverified, the run's research verdict is `PASS_PROVISIONAL`.

`PASS_PROVISIONAL` means “the recorded binding checks passed, but the sample/power requirement has not been established.” It is not a full research pass and cannot authorize paper readiness, research admission, sleeve promotion, broker-paper use, or live authorization. It may be used to retain a candidate result and plan a new, prospectively declared evidence run. It does not permit an operator to advance the same result by treating a declaration as measured power.

This choice preserves the meaning of the registered Ruler rows while preventing an iid t-stat from being treated as sufficient evidence when the sample basis is not verified. It also keeps the Stage 0 monthly-cycle route available without pretending that 60 independent cycles equal 150 raw trades.

## Settled policy carried forward

The following existing decisions constrain this proposal and are not reopened:

1. The research curriculum has eight ordered stages; the blueprint's nine internal operations map beneath those stages.
2. The generated machine-readable test index is the canonical research record; SQLite is a monitoring projection. Historical tallies are never re-scored.
3. Each gate report has nine rows. The benchmark is nonbinding. A separately labeled binding tally is required. Guarded concentration is `GUARDED / N/A` with a reason and is omitted from the binding tally denominator.
4. Stage 0's sourced power floor is 150 effectively independent episodes OR 60 independent monthly carry/options cycles with defined tail bounds, per `RD_FOUNDATIONS.md` §2. A declaration such as `expected_trades` or a keyword screen does not verify the floor.
5. A placebo void supersedes a complete binding-gate pass only; it does not replace a binding failure. A passing candidate requires clean registered placebo evidence and `F = 0`.
6. Paper readiness, research admission, sleeve promotion, broker-paper use, and live authorization are five separate approvals.
7. Kill releases occur only under a declared, logged rule; the settled K3/K4 time rules remain unchanged.
8. D2's immutable identity, lineage, artifact-status and amendment contracts remain the evidence model. This proposal does not redesign them.
9. A `PAPER` label is not broker-paper proof. Broker-paper classification requires linked broker evidence.

## Exact forward gate-v3 rule

### Power qualification

Every Stage 3 gate-v3 evaluation must report a run-linked `power_basis_status` with one of:

- `MET_EFFECTIVE_EPISODES` — observed evidence meets the registered minimum of 150 effectively independent episodes under a predeclared, reviewed dependence method;
- `MET_MONTHLY_CYCLES` — observed evidence establishes at least 60 independent monthly carry/options cycles and includes the registered tail-bound evidence;
- `NOT_MET` — the run's observed evidence does not meet either permitted basis;
- `NOT_VERIFIED` — required evidence, estimator, or review is missing or incomplete.

The registered method must be fixed before Stage 3. A Stage 0 plan or expected count is prospective evidence only; the Stage 3 result must link the observed run artifacts and reviewer disposition. The dependence estimator and tail-bound acceptance standard remain subject to a separate human-approved R&D standard. Until such a standard can adjudicate a basis, report `NOT_VERIFIED`, not `MET`.

### Verdict precedence and permissions

Apply this order to future gate-v3 evaluations:

1. Missing/invalid required evidence is `BLOCKED` or `NOT_EVALUABLE`; it is not a gate pass.
2. If one or more binding rows fail, retain the failure behavior. Where the registered sample diagnostic makes the result inconclusive, report `FAIL_INCONCLUSIVE`; otherwise report `FAIL_NULL`. Record placebo and power diagnostics without replacing the failure.
3. If every binding row passes and the registered placebo triggers a void, report `VOID_PLACEBO`.
4. If every binding row passes, placebo is clean, but the power basis is `NOT_MET` or `NOT_VERIFIED`, report `PASS_PROVISIONAL`. Preserve the raw `underpowered` diagnostic and any fragility observations.
5. If every binding row passes, placebo is clean, the power basis is verified, and fragility count is greater than zero, report `PASS_FRAGILE` as a diagnostic research disposition. It is not paper-, admission-, sleeve-, broker-paper-, or live-eligible under this proposal because the curriculum requires `F = 0` for a passing candidate.
6. Report `PASS` only when all binding rows pass, placebo is clean, `F = 0`, and the run-linked power basis is verified.

| Verdict / power state | Stage 4–5 evidence collection | Stage 6 paper readiness | Stage 7 admission | Sleeve promotion / broker / live |
|---|---|---|---|---|
| `PASS_PROVISIONAL` | May be retained as a candidate result; additional evidence requires a new prospectively declared counted run. It is not a Stage 4/5 pass. | Blocked | Blocked | Blocked |
| `PASS_FRAGILE` | Retain as fragile evidence; no successful clean-candidate exit. | Blocked (`F` must equal zero) | Blocked | Blocked, including live |
| `PASS` with verified power | May proceed only through the ordered evidence stages and their exits. | Still requires its separate approval and full Stage 0–5 evidence | Still requires a separate admission decision | Each relevant approval remains separate; `PASS` alone grants none |
| `FAIL_*`, `VOID_PLACEBO`, `BLOCKED`, `NOT_EVALUABLE` | No successful advancement | Blocked | Blocked | Blocked |

`PASS_PROVISIONAL` does not itself satisfy the transition precondition for a successful stage exit. A later run that supplies the missing power is separately preregistered and evaluated under gate v3; it does not mutate the provisional run. The existing single `RDHypothesis.verdict` field is not a safe source for deciding multiple stage dispositions; the scoped follow-on in the reconciliation register addresses that structural limitation without changing D2 here.

### Interaction with the nine-row report and binding tally

Do not add a tenth gate row or add power to the binding numerator/denominator. The report remains the same nine rows and the same binding tally. Row 5 remains the registered `trade_count_ge_30` check. The benchmark remains nonbinding; guarded concentration remains `GUARDED / N/A` with its reason and is excluded from the tally.

Add a separate, clearly labeled **Power qualification** block adjacent to the tally. It reports:

- registered basis and its evidence reference;
- observed raw trade count and the existing `underpowered = (n < 150)` diagnostic;
- observed effective-episode or independent-monthly-cycle evidence and its method/review status;
- tail-bound status for the monthly-cycle route;
- `power_basis_status` and the resulting research disposition.

Example: `Binding tally 8/8 PASS · raw-trade diagnostic UNDERPOWERED (84 < 150) · power basis NOT VERIFIED · disposition PASS_PROVISIONAL · paper/admission/deployment blocked`. If concentration is guarded, report the established denominator (normally 7) and its `N/A` reason. A `PASS_PROVISIONAL` label must never be rendered as a green `PASS` or counted as a pass in summaries.

## Reconcile G11: Stage 0 power vs raw-return diagnostic

These are related but not interchangeable facts:

- **Stage 0 floor** is the prospective research power basis: 150 effectively independent episodes, or 60 independent monthly carry/options cycles with tail bounds. It is an eligibility threshold only when supported by linked evidence and the registered estimator.
- **Stage 3 raw-return diagnostic** is the existing `n < 150` flag on the number of per-trade return observations. It remains visible as a diagnostic and is not an independent-episode estimator.
- **Which binds:** verified Stage 0 power evidence binds paper/admission/deployment eligibility under v3. Raw `n < 150` alone does not make the nine-row tally fail. Conversely, a planned Stage 0 count does not satisfy v3 if Stage 3 evidence does not verify the applicable basis.

Therefore, a run can truthfully show `underpowered=True` for raw trade count and still have `power_basis_status=MET_MONTHLY_CYCLES` if its run-linked evidence establishes the 60-cycle route. It may then receive `PASS` if the other requirements pass. A binding-gate pass with neither power route verified is `PASS_PROVISIONAL`. This resolves G11 without equating cycle count to trade count or altering Ruler v2 history.

## Promotion-path changes required before implementation

Verified source behavior is:

- `LIVE_ACTIVE` promotion already checks `allow_live_trading`, requires verdict `PASS` or `PASS_FRAGILE`, and blocks placebo-void sleeves. This is a real verdict check; do not describe it otherwise.
- `PAPER_SHADOW` promotion currently checks only `placebo_void`. Thus a sleeve with `PENDING`, `FAIL_NULL`, or `FAIL_INCONCLUSIVE` can enter paper shadow.
- `PASS_FRAGILE` is currently in the LIVE allowlist. The default `allow_live_trading=False` is an additional lock, not a verdict qualification.
- The promotion route records no evidence-linked approval records.

Gate-v3 control requirements:

1. `PAPER_SHADOW` must require exact `PASS`, a linked verified power basis, clean placebo, `F = 0`, completed required research stages, and the distinct sleeve-promotion approval. It must reject `PENDING`, all failures, `VOID_PLACEBO`, `PASS_PROVISIONAL`, and `PASS_FRAGILE`.
2. `LIVE_ACTIVE` must reject `PASS_FRAGILE` and `PASS_PROVISIONAL`; require exact `PASS`, linked verified power, clean placebo, `F = 0`, all applicable evidence and approvals, and separate live authorization. `allow_live_trading` remains necessary but is not sufficient.
3. Stage 6 paper readiness and broker-paper use remain their own approvals and are not inferred from sleeve promotion. This gate proposal adds no broker path.
4. These checks are fail-closed when verdict, evidence, power status, or approval is missing. No missing risk metric or state should default to a healthy promotion condition; the other verified governor/restart defects remain separate control work and are not redesigned here.

## Historical records and effective date

Gate v3 applies prospectively to new passes and new counted evaluations after the owner approves a dated effective version. Existing Ruler v2 runs—including a historical `PASS` with `underpowered=True`—stand exactly as recorded under their registered gate version. Do not add a new failure or provisional verdict to those records, re-score their row tallies, reclassify imported grades, or edit the canonical index. The gate-version reference remains part of each result. If a historical hypothesis is researched again, create a new prospective pass and link the prior result as context; do not replace it.

## `expected_trades` default correction

For a future implementation, change the declaration default from `150` to **`0` or `None`** at every entry point: `RDHypothesis`, API request fallback, and form initialization/serialization. An empty field must normalize to zero/unknown, never to 150. The expected-cycle default remains zero and the monthly tail-bounds declaration remains false unless explicitly completed. This only prevents a blank proposal from auto-passing the declaration-level Stage 0 screen; it does not turn a declared estimate into verified power. Do not make this code change under AG-009.

## Follow-on: per-stage verdict/evidence records

Record a separate follow-on design/implementation item to map immutable Stage 3 gate evaluations and Stages 4–7 dispositions/evidence references into per-stage records, with each result linked to its own gate version and artifacts. Scope is storage/API projection and migration from the current single `RDHypothesis.verdict` field. Reuse D2's existing identity, lineage, status, amendment, and canonical-index contracts; this is not permission to redesign those contracts or rewrite past data.

## Owner decisions and evidence limits

The policy choice in this proposal is explicit. Before implementation, the human owner still needs to ratify its effective date/version and approve the Stage 0 evidence standard for estimating effective episodes and monthly-cycle independence/tail bounds. If that standard is not yet approved, v3 reports `NOT_VERIFIED` and cannot issue a full `PASS` for an underpowered raw count. The owner also decides the follow-on sequencing for per-stage record storage and its migration; it is not part of this proposal's implementation scope.

No code, tests, backtests, replays, data fetches, broker interactions, #107 continuation, credentials, signup, connection, orders, or trades were performed. No research verdict, grade, finding, or canonical-index entry was changed.
