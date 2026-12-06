"""G21 Option C Stage 3 parity checker (AG-015 §7, AG-012 §4)."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Dict, List, Mapping, Optional, Sequence

from pearleye.research.power.contracts import (
    ArtifactReference,
    EffectiveEpisodeEstimateArtifact,
    EpisodeGroupsArtifact,
    MonthlyCycleIndependenceArtifact,
    MonthlyTailBoundArtifact,
    PowerStatusArtifact,
)
from pearleye.research.power.status import (
    validate_gate_report_invariants,
    verify_power_evidence_chain,
)
from pearleye.storage.repository import HypothesisStageRecord

if TYPE_CHECKING:
    from pearleye.research.gates import GateInput


@dataclass(frozen=True)
class Stage3ParityResult:
    """Result of checking a projected Stage 3 record against its D2 evidence chain."""

    parity_ok: bool
    mismatches: List[str] = field(default_factory=list)
    recomputed_power_status: Optional[str] = None
    recomputed_gate_verdict: Optional[str] = None


def check_stage3_record_parity(
    record: HypothesisStageRecord,
    *,
    gate_input: GateInput,
    claimed_status_bytes: bytes,
    claimed_status_sha256: str,
    manifest_bytes: bytes,
    manifest_sha256: str,
    episode_groups: Optional[EpisodeGroupsArtifact] = None,
    episode_estimate: Optional[EffectiveEpisodeEstimateArtifact] = None,
    episode_trades: Optional[Sequence[Mapping[str, Any]]] = None,
    episode_trade_list_ref: Optional[ArtifactReference] = None,
    episode_block_length_days: Optional[int] = None,
    episode_seed: Optional[int] = None,
    monthly_cycles: Optional[MonthlyCycleIndependenceArtifact] = None,
    monthly_tail_bound: Optional[MonthlyTailBoundArtifact] = None,
) -> Stage3ParityResult:
    """Verify projection consistency without comparing against legacy_verdict."""
    mismatches: List[str] = []

    if record.stage != "first_window":
        mismatches.append(f"expected Stage 3 ('first_window'), got {record.stage!r}")
    if not record.first_window.strip():
        mismatches.append("projected Stage 3 record is missing the first_window field")
    if record.power_status_sha256 != claimed_status_sha256:
        mismatches.append("projected power_status_sha256 does not match claimed status artifact SHA-256")
    if record.power_manifest_sha256 != manifest_sha256:
        mismatches.append("projected power_manifest_sha256 does not match manifest SHA-256")

    claimed_payload: Optional[Dict[str, Any]]
    try:
        claimed_payload = json.loads(claimed_status_bytes.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        claimed_payload = None
    if claimed_payload is None:
        mismatches.append("claimed power_status artifact bytes are not valid JSON")
    elif record.power_status != claimed_payload:
        mismatches.append("projected power_status does not match the claimed power_status artifact bytes")

    verification = verify_power_evidence_chain(
        claimed_status_bytes=claimed_status_bytes,
        claimed_status_sha256=claimed_status_sha256,
        manifest_bytes=manifest_bytes,
        manifest_sha256=manifest_sha256,
        expected_hyp_id=record.hyp_id,
        expected_pass_id=record.pass_id,
        expected_run_id=record.run_id,
        expected_attempt_id=record.attempt_id,
        expected_gate_version=record.gate_version,
        episode_groups=episode_groups,
        episode_estimate=episode_estimate,
        episode_trades=episode_trades,
        episode_trade_list_ref=episode_trade_list_ref,
        episode_block_length_days=episode_block_length_days,
        episode_seed=episode_seed,
        monthly_cycles=monthly_cycles,
        monthly_tail_bound=monthly_tail_bound,
    )
    if not verification.verified:
        mismatches.append(f"evidence chain verification failed: {verification.reason}")

    # Cross-check the projected evidence set against the verified status and manifest.
    projected_refs = [
        (str(ref.get("artifact_id", "")), str(ref.get("sha256", "")))
        for ref in record.evidence_artifacts
    ]
    if len(projected_refs) != len(set(projected_refs)):
        mismatches.append("projected evidence_artifacts contains duplicate artifact references")
    if claimed_payload is not None:
        try:
            claimed_status = PowerStatusArtifact.model_validate(claimed_payload)
        except ValueError as exc:
            claimed_status = None
            mismatches.append(f"claimed power_status is not a valid PowerStatusArtifact: {exc}")
        if claimed_status is not None:
            claimed_refs = {(ref.artifact_id, ref.sha256) for ref in claimed_status.evidence_artifacts}
            if set(projected_refs) != claimed_refs:
                missing = sorted(claimed_refs - set(projected_refs))
                extra = sorted(set(projected_refs) - claimed_refs)
                mismatches.append(
                    "projected evidence_artifacts do not match the claimed power_status evidence set "
                    f"(missing={missing}, extra={extra})"
                )
    if verification.manifest is not None:
        manifest_refs = {
            ref.artifact_id: ref.sha256
            for ref in [*verification.manifest.inputs, *verification.manifest.outputs]
        }
        for aid, sha in projected_refs:
            if aid not in manifest_refs or manifest_refs[aid] != sha:
                mismatches.append(f"projected evidence artifact {aid!r} hash mismatch against manifest")

    # Independently apply Gate v3 precedence without requiring equality to legacy_verdict.
    from pearleye.research.gates import evaluate_gate_v3

    gate_eval = evaluate_gate_v3(
        gate_input,
        run_id=record.run_id,
        gate_version=record.gate_version,
        power_status=verification.resolved_status,
        verification=verification,
    )

    # Validate the nine-row report itself, not only the tally: a swapped row with an
    # unchanged pass count is still a projection mismatch.
    if len(record.gate_rows) != 9:
        mismatches.append(f"projected gate_rows must have 9 rows, got {len(record.gate_rows)}")
    if gate_eval.checks:
        expected_rows = {name: bool(passed) for name, passed in gate_eval.checks.items()}
        projected_rows: Dict[str, bool] = {}
        for row in record.gate_rows:
            name = str(row.get("name", ""))
            if name in projected_rows:
                mismatches.append(f"projected gate_rows contains duplicate row {name!r}")
            projected_rows[name] = bool(row.get("passed"))
        if set(projected_rows) != set(expected_rows):
            mismatches.append(
                "projected gate row names do not match the recomputed nine-row evaluation: "
                f"projected={sorted(projected_rows)}, expected={sorted(expected_rows)}"
            )
        else:
            for name, passed in expected_rows.items():
                if projected_rows[name] != passed:
                    mismatches.append(
                        f"projected gate row {name!r} ({projected_rows[name]}) does not match recomputed evaluation ({passed})"
                    )

        binding_names = [name for name in expected_rows if not name.endswith("_nonbinding")]
        if gate_eval.denominator_guard_active:
            binding_names = [name for name in binding_names if name != "7_concentration"]
        binding_rows = [{"name": name, "passed": expected_rows[name]} for name in binding_names]
        try:
            validate_gate_report_invariants(
                binding_rows,
                binding_passed=record.binding_passed,
                binding_total=record.binding_total,
                expected_binding_total=len(binding_rows),
            )
        except ValueError as exc:
            mismatches.append(f"nine-row tally invariant failed: {exc}")
    else:
        mismatches.append("recomputed Gate v3 did not produce a nine-row evaluation")

    if record.stage_disposition != gate_eval.verdict.value:
        mismatches.append(
            f"projected stage_disposition {record.stage_disposition!r} != recomputed Gate v3 verdict {gate_eval.verdict.value!r}"
        )
    if record.binding_passed != gate_eval.binding_passed or record.binding_total != gate_eval.binding_total:
        mismatches.append(
            f"projected tally {record.binding_passed}/{record.binding_total} != recomputed {gate_eval.binding_passed}/{gate_eval.binding_total}"
        )

    return Stage3ParityResult(
        parity_ok=(len(mismatches) == 0),
        mismatches=mismatches,
        recomputed_power_status=verification.resolved_status.status.value,
        recomputed_gate_verdict=gate_eval.verdict.value,
    )
