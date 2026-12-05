# AG-009 — Gate v3: power as a binding condition

**Status:** Draft prepared by the director; ready for human review and dispatch.
**Owner:** Human project owner reviews the work and decides whether to authorize later steps. This assignment is design-only: it proposes the gate-v3 decision, it does not implement it.
**Role:** Quant-AI engineer; work from the Pearleye repository root. Decide the top open design question: what happens when a run passes the binding gate while underpowered.
**Depends on:** The verified facts below (director-verified against the repo at commit `10e8f96`; verification note `design/opencode_review_verification.md` in the director's workspace), `src/pearleye/research/gates.py`, `src/pearleye/research/rd_pipeline.py`, `src/pearleye/orchestrator/engine.py`, `src/pearleye/risk/governor.py`, `docs/RD_FOUNDATIONS.md` §2, the eight-stage curriculum, and the settled G10/G11 decisions.

## Goal

Propose the gate-v3 decision and record it as a settled decision. The proposal must pick one of the three options below (or a defined combination), with reasoning, and specify exactly what changes in the gate, the reporting, and the promotion path.

## Verified facts (use these, not the review's original wording)

1. **Power is not binding.** `evaluate_ruler_v2` (`gates.py:71-148`): binding check 5 is `n >= 30`. `underpowered = n < 150` is computed, noted, and returned — but it is not a binding check. If all binding checks pass, the verdict is PASS (unless placebo void → VOID_PLACEBO, or fragility → PASS_FRAGILE). **A 30–149 trade run with all binding checks passing returns `Verdict.PASS` with `underpowered=True`.** `compute_t_stat` is a plain iid t-stat on per-trade returns (mean / (sd / sqrt(n))) with no episode clustering. Placebo uses 200 permutations (coarse at the 5% tail: 10 perms of granularity). A placebo void DOES supersede a PASS, so the gate is not blind to placebo — power alone is the non-binding row.
2. **One verdict carries across stages.** `RDHypothesis` has a single `verdict` field (default PENDING); `validate_stage_transition` requires `hyp.verdict == Verdict.PASS` to advance to placebo/fragility, second window, paper, or admission. `expected_trades` defaults to 150, and `_has_stage0_power` passes on `expected_trades >= 150` — so **a blank hypothesis auto-passes the Stage 0 power gate by default**. The code's own docstring admits the record "does not yet store each stage's immutable evidence."
3. **Promotion, corrected.** Promotion to LIVE_ACTIVE **does** check the verdict — it requires `verdict in {PASS, PASS_FRAGILE}` and `allow_live_trading`; PENDING / FAIL_NULL / FAIL_INCONCLUSIVE **cannot** go live. What IS true: promotion to PAPER_SHADOW checks **only** `placebo_void` — a PENDING / FAIL_NULL / FAIL_INCONCLUSIVE sleeve can enter paper shadow. And PASS_FRAGILE **can** go live (it is in the allowed set); the only backstop is `allow_live_trading`, default False. No approval record is required anywhere in the promotion path. **Use this corrected statement, not the review's original wording** (which claimed PENDING/FAIL_NULL could go live — wrong on the LIVE_ACTIVE half). Related fail-closed holes: missing risk metrics default to healthy (`run_tick` gives an unmonitored sleeve `drawdown_pct=0.0`); `set_state` creates a fresh tracker, losing cooldown and recovery streak; `_peak_equity` is in-memory only and resets on restart; `record_fill` uses INSERT OR REPLACE keyed on `order_id` with no `fill_id`.

## The decision (pick one, or a defined combination)

- **(a) Make power a binding row.** `underpowered=True` fails the gate (or fails a specified subset: paper, admission, or all stages).
- **(b) Add a PASS_PROVISIONAL verdict.** An underpowered pass is labeled provisional, with a defined meaning: what it may and may not do (paper? admission? sleeve promotion? contributor track?).
- **(c) Block paper/admission until the power basis is met.** The gate verdict stands, but paper readiness, research admission, sleeve promotion, and broker-paper use are each gated on the power basis separately.

For the chosen option, specify: the exact rule change (which rows bind, which verdicts exist, what each verdict permits); the effect on gate reporting (nine rows plus the separately labeled binding tally — say exactly how the new state displays); the effect on the historical record (**historical tallies are never re-scored** — say explicitly how past PASSes, including underpowered ones, are treated: they stand as recorded under gate v2, and the decision applies forward); the reconciliation with G11 (the Stage 0 monthly-cycle floor vs the Stage 3 raw-return `underpowered` diagnostic — the proposal must say how the two power statements relate and which one binds where); and the interaction with the promotion path (the corrected statement above — PAPER_SHADOW admission without a verdict, fragile passes live-eligible).

Also specify (do not leave open): the `expected_trades` default fix (0/None instead of 150, so a blank hypothesis cannot pass the Stage 0 power gate). Record the per-stage verdict/evidence records (finding #3's structural fix) as a follow-on design item with its scope stated — do not redesign the D2 contracts inside this assignment.

## Rules (binding)

1. **Design-only.** No code, no tests, no backtests, no replays, no data fetches, no #107 resume, no broker signup, credentials, connection, or orders, no messaging other agents. Write the proposal document and update the gap/decision registers.
2. **The nine settled decisions are binding policy** — record them, do not re-open them. In particular: historical tallies are never re-scored; paper readiness, research admission, sleeve promotion, broker-paper use, and live authorization are five separate approvals; kills release only by a declared, logged rule.
3. **No research verdicts.** Nothing in this proposal changes any test verdict, grade, finding, or the canonical index. The proposal applies forward.
4. **Do not dispatch work to another agent or make commitments on the human's behalf.** The human approves all dispatches. Leaving notes, return bundles, and commits in the shared repo for the next agent is expected and encouraged.

## Work

1. Read the gate, pipeline, promotion, and governor code listed above, `docs/RD_FOUNDATIONS.md` §2, the curriculum's Stage 0 and Stage 3 sections, and the current reconciliation (G10, G11, and the D1–D5 rows).
2. Write `docs/GATE_V3_PROPOSAL.md` covering the decision, the exact rule change, reporting, historical-record treatment, the G11 reconciliation, and the promotion-path interaction.
3. Update the gap register and roadmap in `docs/FOUNDATION_RECONCILIATION.md` (new gap/decision entries for the gate-v3 decision; record the per-stage verdict-records item as a follow-on).
4. Record open decisions for the human owner (anything the proposal cannot settle).
5. Commit and push to GitHub.

## Return (through the human owner)

- The new `docs/GATE_V3_PROPOSAL.md`, gap/decision register updates, and open decisions for the human owner.
- State explicitly that no code, tests, backtests, replays, data fetches, broker interactions, or trades were performed, and that no research verdict, grade, finding, or canonical-index entry was changed.

## Acceptance (director checks on return)

- One option (or defined combination) is picked, with reasoning — not a list of options with no choice.
- Historical-record treatment is explicit and respects the no-re-scoring rule.
- G11 is reconciled, not left open.
- The corrected promotion statement is used throughout; the review's original (wrong) wording appears nowhere as fact.
- The `expected_trades` default fix is specified; the per-stage verdict-records item is recorded as a follow-on with scope stated.
