# Per-Stage Verdict and Evidence Records (G21)

**Status:** Design complete under AG-012. Design only; this document authorizes no schema change, migration, API implementation, backfill, or historical-data modification.

## 1. Purpose and boundary

G21 addresses a storage mismatch: `RDHypothesis.verdict` is one mutable field, while the eight-stage curriculum produces distinct outcomes under distinct runs, rule versions, and evidence. Reusing that field can make an earlier pass look like a later-stage result or allow a later outcome to overwrite its provenance.

This design covers immutable per-stage records for Stage 3 gate evaluations and Stages 4–7 dispositions and evidence references. It specifies a storage shape, API projection, and migration choices for the owner. It does not change gate policy, stage exit criteria, verdict vocabulary, or approval boundaries.

## 2. D2 contracts remain authoritative

Implementations must reuse [`RESEARCH_EVIDENCE_PIPELINE.md`](RESEARCH_EVIDENCE_PIPELINE.md) (D2) for:

- identity: `hypothesis_id`, `family_id`/`family_version`, `pass_id`, `preregistration_id`, `run_id`, `attempt_id`, `artifact_id`, `gate_version`, and `amendment_id`;
- lineage and immutable manifests, including exact input and output artifact references;
- the separate artifact-validation, stage-disposition, research-verdict, approval, and operational-event status dimensions;
- append-only amendments and conflict handling; and
- canonical-index authority. The generated test index remains canonical; SQLite and API responses remain projections.

G21 adds no competing identity, status vocabulary, amendment mechanism, or canonical record. The key below is a uniqueness constraint over existing D2 identifiers, not a replacement for the D2 pass/run/attempt model.

## 3. Proposed record and key

The logical relation is `hypothesis_stage_records`, keyed by:

```text
(hyp_id, stage, run_id)
```

It contains one immutable, adjudicated stage result for a declared run. `stage` is one of the existing curriculum identifiers for Stage 3 (`first_window`), Stage 4 (`placebo_fragility`), Stage 5 (`second_window`), Stage 6 (`paper`), or Stage 7 (`admission`). Do not create one record for a draft, an unaccepted attempt, or an unregistered run.

Each row references the D2 `hyp_id`, `stage`, `run_id`, `pass_id`, `preregistration_id`, and applicable `attempt_id` values. It records the D2 `stage_disposition`; a `research_verdict` only when the stage has a research conclusion; the applicable `gate_version`; and the IDs of the stage's evidence artifacts. It also stores the D2 provenance and review references needed to identify who or what produced and accepted the disposition. Artifact bytes, manifests, hashes, and validation details remain in D2 artifacts and are referenced by ID rather than copied into the row.

Stage-specific links are required:

| Stage | Record carries | Evidence references (examples from D2) |
|---|---|---|
| **3 — First Window** | Gate disposition/verdict and exact gate version for this run. | Run manifest; nine-row evaluation and separate binding tally; raw trades, equity/cash series, metrics and diagnostics; source and panel artifacts. The gate evaluation artifact is the result for this `run_id`; no row is recomputed by the projection. |
| **4 — Placebo and Fragility** | Stage disposition and applicable research verdict, with the rule version used for this stage's decision. | Stage 3 result reference; registered placebo/fragility plan; seed/twin and permutation artifacts; fragility results and `F` count; reviewer/validator artifacts. |
| **5 — Second Window** | Stage disposition/verdict and its applicable rule version. | Untouched-window run manifest, panel/source hashes, complete result artifacts, and explicit links to the frozen Stage 2 inputs and prior stage results. |
| **6 — Paper** | Paper-stage disposition and readiness outcome under the applicable versioned protocol/rule. | Per-protocol forward evidence, timestamped inputs and decisions, positions/orders/fills, cost reconciliation, skip/kill/release events, and the separate approval records required by D2/D3. A simulated `PAPER` label does not establish broker-paper use. |
| **7 — Admission** | Admission disposition/verdict, chosen standalone or contributor track, and applicable rule version. | Linked Stage 3–6 results; registered book criteria; rationale/reviewer evidence; and the canonical-index entry reference only when the existing canonical-index workflow has produced one. |

Every record references its own applicable D2 `gate_version` and artifacts. A Stage 4–7 record must identify the exact versioned decision rule used for its disposition; it must not silently inherit Stage 3's version. If a stage decision has no registered version or required evidence artifact, the record is incomplete and cannot be projected as a completed disposition. This requirement does not define new stage criteria or change D2's versioning contract.

Attempt records and failed execution artifacts remain attached under D2. Retrying a run uses a new `attempt_id`; only one accepted adjudication may occupy the `(hyp_id, stage, run_id)` key. An identical resubmission is idempotent. Different content under an occupied key is a conflict: keep both source artifacts and stop adjudication until resolved under D2 amendment rules or a new D2 run identity. Never update the row in place to make the conflict disappear.

## 4. API projection contract

The projection must expose stage outcomes without flattening them into a single current verdict:

- A hypothesis detail response exposes ordered `stage_records`, grouped by D2 pass and stage, with `run_id`, `gate_version`, disposition, optional research verdict, evidence artifact IDs, validation state, and amendment references.
- A stage query returns all records for the requested stage, ordered by their D2 run/pass lineage. A “latest” convenience view, if later approved, is explicitly a projection and never replaces the underlying records or determines historical truth by timestamp alone.
- The legacy `RDHypothesis.verdict` is returned as `legacy_verdict` with its legacy provenance during any transition period. It is not relabeled as a Stage 3–7 record and does not overwrite one.
- A create operation is append-only and accepts an existing D2 run and its references. Repeating the same key and identical content is idempotent; the same key with different content returns a conflict. Updates and deletes are not supported. Corrections use a D2 amendment reference.
- API and SQLite are monitoring/read projections. They do not write or regenerate the canonical test index; Stage 7 changes the canonical index only through its already-defined generation and review workflow.

No endpoint, response field, or dashboard summary may infer a later stage's verdict from an earlier one, collapse five stages into one `PASS`, or treat missing evidence as zero/valid. Approval and operational state remain their separate D2 dimensions.

## 5. Migration constraints

Across all options, any new stage-record relation must preserve the old `RDHypothesis.verdict` as identifiable legacy data until an owner-approved cutover. The migration must not update or delete an existing verdict, infer missing `run_id` or `gate_version`, manufacture artifacts, rescore a historical run, or rewrite the generated test index. This is a preservation constraint, not a choice of rollout option.

A historical value can be associated with a stage record only when the existing source evidence supplies the exact D2 identity and links required for that row. Otherwise it remains visible as `legacy_verdict` with its original provenance and an explicit unmapped/unknown reason; it is not promoted into a synthetic Stage 3–7 result. Any historical annotation follows D2's append-only amendment contract and leaves the source record unchanged.

Before implementation, a migration plan would need to specify backup/restore, schema versioning, read/write compatibility, API rollout, integrity checks, conflict reporting, and rollback that preserves both representations. No migration or backfill is authorized by AG-012.

## 6. Sequencing and migration options for the owner

These are alternatives, not a recommendation. The owner chooses the sequencing and treatment of legacy records before implementation.

| Option | Sequence | Advantages | Costs and risks |
|---|---|---|---|
| **A — Forward-only additive** | Add the table and projection; write records only for new accepted runs; expose old verdicts as `legacy_verdict`; leave all past records unmapped. | Smallest historical-data surface; no backfill ambiguity; clear cutover for new evidence. | Historical stage history stays incomplete; clients must support legacy and per-stage forms for an indefinite period. |
| **B — Curated, non-mutating historical mapping, then cutover** | First inventory legacy source artifacts and D2 identities; add a separate append-only mapping/provenance record only where exact links exist; keep uncertain cases legacy; then begin new per-stage writes. | Can make some existing evidence navigable alongside new records; migration is auditable and never edits source rows. | Requires human review and artifact inventory; incomplete or ambiguous history remains unmapped; high risk of accidental reinterpretation if identity checks are weak. |
| **C — Parallel projection, parity review, then owner-approved cutover** | Add per-stage records for new runs while retaining the legacy field; expose both forms; compare only new prospective writes for parity; after an explicit review, freeze legacy writes and designate the per-stage projection for new records. | Allows gradual API/dashboard adoption and a reversible observation period before cutover. | Longest dual-state period; parity is not a license to copy old verdicts; extra handling is needed for clients that still write the legacy field. |

No option authorizes re-scoring or mutating past data. The sequencing choice, whether any exact historical links should be recorded through amendments, the compatibility window, and the cutover date remain owner decisions.

## 7. Acceptance criteria for a later implementation assignment

The implementation brief should require evidence that:

1. the composite key is unique and immutable, and retries/conflicts follow D2;
2. Stage 3 includes its exact gate-version and existing evaluation/tally artifact references;
3. Stages 4–7 each expose their own disposition, rule-version, and artifact links without inheriting another stage's verdict;
4. API projections show per-pass, per-stage records and label legacy data without flattening it;
5. approvals and operational statuses remain separate from stage disposition and research verdict;
6. canonical-index authority and D2 amendments are unchanged; and
7. migration/rollback preserves original rows, artifacts, verdicts, and canonical-index content byte-for-byte.

This document is a design artifact only. No code, tests, schema migration, backfill, historical rewrite, data fetch, replay, backtest, broker interaction, or trade was performed for AG-012.
