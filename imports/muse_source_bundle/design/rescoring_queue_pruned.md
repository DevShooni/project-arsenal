# Re-scoring queue — pruned

Pruned 2026-11-30, per the user's token discipline (bring a pruned list before anything in the queue runs) and the spawn guardrail: *if this comes back positive, what does it rule out that we don't already know?* If there is no clean answer, it is dropped.

The queue as written in `design/new_protocols_gates.md` §"Re-scoring queue" (7 items). Re-scoring is re-judging the SAME trades under new specs — no new signals, no re-fitting, no re-running. Nothing here re-admits a closed lead.

## Verdict: 1 of 7 survives

| # | Item | Verdict | Reason |
|---|---|---|---|
| 1 | Portfolio sleeves B22 (Gate C + Protocol R) | **DROP** | Concentration question already answered by the C10 review: B-22 fails the revised ruler's month/quarter close shares (56.6% / 68.3% vs 25% / 40% bars) and its literal C10 is 0.2981. The V4 fragility threat is already known (top-5 54.67% > 40%). A re-score only re-confirms a known fail; changes no decision. |
| 2 | Strangles v2–v4 (Gate C + Protocol R) | **DROP** | Vol family is now 0-for-6 standalone (#84); the design doc itself expected "no — the check documents it". The live vol question is the small-scaled-sleeve design, not re-scoring old strangles. |
| 3 | Market-neutral momentum, GZ-01 (Gate C + Protocol R) | **DROP** | Binding failures are in the recorded numbers and untouched by re-scoring: gross +0.20% per trade is below the 0.30% cost bar, and concentration is top-5 134.97%. Gate C fails it on the same numbers. The hedge-survival question is answered by the top-5 figure alone. |
| 4 | B7, B12, B16 individually (Gate C) | **DROP** | B16 is already decomposed inside ARGUS (sleeve F reproduces it exactly). Where B7/B12 failed concentration changes no decision — there is no book and no contributor case. |
| 5 | NATGAS, Protocol W run (Gate C + Protocol R) | **DROP** | Closed lead, diagnosis only — and the concentration-measurement question it would answer was settled by the C10 review (A2 vs B-22, finding F-16). Diagnosis would only re-confirm a known fail. |
| 6 | No-signal risk control, GZ-02 (Gate R + Gate C) | **KEEP** | The negative control. It must FAIL both new gates. A pass on either means the ruler is vacuous and gets rewritten — the only item in the queue whose positive outcome changes a decision. |
| 7 | ARGUS (Protocols R + L, Gates R + C) | **DROP** | Already decomposed in `tailored/argus/argus_full.md` ("Decomposition — why ARGUS loses"); the pre-registered ablations A0–A4 were the diagnosis. A Protocol R re-score adds nothing. |

## The surviving item

**No-signal risk control (GZ-02) — re-score under Gate R + Gate C.**

- Source: saved trades in `framework_b/results/nosignal_control_b.json` (per-fold trade lists; no new data needed). Rule: weekly rebalance, hold all 7 assets, no ranking/filter/signal; inverse-vol weights; 0.30% costs; $10k/fold.
- Original verdict: INCONCLUSIVE under Ruler v2, Gate B 2/8, binding 7-check FAIL (pooled −0.27% fold 1; top-5 162.98% of gross).
- Run brief: re-judge the same trades under Gate R and Gate C as specified, and also report the revised ruler's month/quarter close shares alongside literal C10 (the C10 revision made literal C10 a diagnostic — the control should be checked against the ruler as it now stands, not only as written in the queue).
- If it passes either gate, the ruler is vacuous and `design/ruler_v2.md` gets rewritten. If it fails both (expected), the gates are confirmed non-vacuous and the queue is closed.

## Closed 2026-11-30

Re-score run at the user's go-ahead: GZ-02 fails Gate R 5/10 and Gate C 4/10 (both INCONCLUSIVE, n = 21 < 150), fragility F = 0. Neither gate is vacuous. The queue is closed. Report: `rescoring/gz02/rescore_gz02.md`.

## What this saves

Six of seven items were answerable from what is already known — the C10 review, the ARGUS decomposition, the recorded numbers, or the 0-for-6 vol record. Re-scoring is cheap compute (saved trades, no new signals), so the saving is agent time and attention, not tokens — but the guardrail holds either way: no re-score without a question it can actually answer.
