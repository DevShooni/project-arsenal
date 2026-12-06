"""Stage 0 power status resolver and evidence-chain verifier (AG-013 §5, AG-015 §6 step 6)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal, Mapping, Optional, Sequence

from pearleye.research.power.contracts import (
    ArtifactReference,
    DeclaredPowerBasis,
    EffectiveEpisodeEstimateArtifact,
    EpisodeGroupsArtifact,
    ManifestValidationResult,
    MonthlyCycleIndependenceArtifact,
    MonthlyTailBoundArtifact,
    PowerBasisStatus,
    PowerManifestArtifact,
    PowerStatusArtifact,
    STAGE0_STANDARD_VERSION,
    SelectedRouteSummary,
    serialize_artifact,
    validate_artifact_bytes,
)
from pearleye.research.power.estimator import estimate_effective_episodes


EPISODE_FLOOR = 150
MONTHLY_CYCLE_FLOOR = 60
UCB95_INDEX = 9499
SUPPORTED_GATE_VERSIONS = frozenset({"v3", "gate_v3"})


@dataclass(frozen=True)
class PowerVerificationResult:
    """Result of verifying a Stage 3 power_status + power_manifest evidence chain."""

    verified: bool
    gate_can_use_verified: bool
    resolved_status: PowerStatusArtifact
    reason: str
    manifest: Optional[PowerManifestArtifact] = None


def _not_verified(
    reason: str,
    *,
    hyp_id: Optional[str] = None,
    pass_id: Optional[str] = None,
    run_id: Optional[str] = None,
    attempt_id: Optional[str] = None,
    gate_version: Optional[str] = None,
    declared_basis: Optional[DeclaredPowerBasis] = None,
    route_selection_rule: Optional[Literal["episode", "monthly"]] = None,
    evidence_artifacts: Optional[list[ArtifactReference]] = None,
    validator: str = "stage0-power-resolver",
    evaluated_at: Optional[str] = None,
    selected_route_summary: Optional[SelectedRouteSummary] = None,
) -> PowerStatusArtifact:
    return PowerStatusArtifact(
        hyp_id=hyp_id,
        pass_id=pass_id,
        run_id=run_id,
        attempt_id=attempt_id,
        gate_version=gate_version,
        declared_basis=declared_basis,
        route_selection_rule=route_selection_rule,
        status=PowerBasisStatus.NOT_VERIFIED,
        gate_power_verified=False,
        reason=reason,
        selected_route_summary=selected_route_summary,
        evidence_artifacts=list(evidence_artifacts or []),
        validator=validator,
        evaluated_at=evaluated_at,
    )


def _reference_matches_model(ref: ArtifactReference, model: Any) -> bool:
    serialized = serialize_artifact(model)
    return (
        ref.sha256 == serialized.sha256
        and ref.artifact_id == serialized.artifact_id
        and ref.schema_version == getattr(model, "schema_version", None)
    )


def resolve_power_status(
    *,
    hyp_id: Optional[str],
    pass_id: Optional[str],
    run_id: Optional[str],
    attempt_id: Optional[str],
    gate_version: Optional[str],
    declared_basis: Optional[DeclaredPowerBasis],
    evaluated_at: Optional[str],
    validator: str = "stage0-power-resolver",
    route_selection_rule: Optional[Literal["episode", "monthly"]] = None,
    episode_groups: Optional[EpisodeGroupsArtifact] = None,
    episode_groups_ref: Optional[ArtifactReference] = None,
    episode_estimate: Optional[EffectiveEpisodeEstimateArtifact] = None,
    episode_estimate_ref: Optional[ArtifactReference] = None,
    monthly_cycles: Optional[MonthlyCycleIndependenceArtifact] = None,
    monthly_cycles_ref: Optional[ArtifactReference] = None,
    monthly_tail_bound: Optional[MonthlyTailBoundArtifact] = None,
    monthly_tail_bound_ref: Optional[ArtifactReference] = None,
) -> PowerStatusArtifact:
    """Resolve Stage 0 power_basis_status from validated route artifacts; defaults to NOT_VERIFIED."""
    if any(not item or not item.strip() for item in (hyp_id, pass_id, run_id, attempt_id, gate_version, evaluated_at, validator)):
        return _not_verified(
            "missing required run, pass, attempt, gate_version, validator, or timestamp linkage",
            hyp_id=hyp_id,
            pass_id=pass_id,
            run_id=run_id,
            attempt_id=attempt_id,
            gate_version=gate_version,
            declared_basis=declared_basis,
            route_selection_rule=route_selection_rule,
            evaluated_at=evaluated_at,
        )
    if gate_version not in SUPPORTED_GATE_VERSIONS:
        return _not_verified(
            f"unsupported gate_version {gate_version!r} for Stage 0 power status",
            hyp_id=hyp_id,
            pass_id=pass_id,
            run_id=run_id,
            attempt_id=attempt_id,
            gate_version=gate_version,
            declared_basis=declared_basis,
            route_selection_rule=route_selection_rule,
            validator=validator,
            evaluated_at=evaluated_at,
        )
    if declared_basis not in ("episode", "monthly", "both"):
        return _not_verified(
            "declared_basis is missing or invalid; declarations are not substitutes for evidence",
            hyp_id=hyp_id,
            pass_id=pass_id,
            run_id=run_id,
            attempt_id=attempt_id,
            gate_version=gate_version,
            validator=validator,
            evaluated_at=evaluated_at,
        )
    if declared_basis == "both":
        if route_selection_rule not in ("episode", "monthly"):
            return _not_verified(
                "declared_basis='both' requires an explicit pre-registered route_selection_rule",
                hyp_id=hyp_id,
                pass_id=pass_id,
                run_id=run_id,
                attempt_id=attempt_id,
                gate_version=gate_version,
                declared_basis=declared_basis,
                route_selection_rule=route_selection_rule,
                validator=validator,
                evaluated_at=evaluated_at,
            )
        active_route = route_selection_rule
    else:
        active_route = declared_basis

    if active_route == "episode":
        if not all([episode_groups, episode_groups_ref, episode_estimate, episode_estimate_ref]):
            return _not_verified(
                "missing required episode_groups or effective_episode_estimate artifact",
                hyp_id=hyp_id,
                pass_id=pass_id,
                run_id=run_id,
                attempt_id=attempt_id,
                gate_version=gate_version,
                declared_basis=declared_basis,
                route_selection_rule=route_selection_rule,
                validator=validator,
                evaluated_at=evaluated_at,
            )
        assert episode_groups is not None and episode_groups_ref is not None
        assert episode_estimate is not None and episode_estimate_ref is not None
        evidence_refs = [episode_groups_ref, episode_estimate_ref]

        if not _reference_matches_model(episode_groups_ref, episode_groups):
            return _not_verified(
                "episode_groups reference hash or ID does not match canonical artifact",
                hyp_id=hyp_id,
                pass_id=pass_id,
                run_id=run_id,
                attempt_id=attempt_id,
                gate_version=gate_version,
                declared_basis=declared_basis,
                route_selection_rule=route_selection_rule,
                evidence_artifacts=evidence_refs,
                validator=validator,
                evaluated_at=evaluated_at,
            )
        if not _reference_matches_model(episode_estimate_ref, episode_estimate):
            return _not_verified(
                "effective_episode_estimate reference hash or ID does not match canonical artifact",
                hyp_id=hyp_id,
                pass_id=pass_id,
                run_id=run_id,
                attempt_id=attempt_id,
                gate_version=gate_version,
                declared_basis=declared_basis,
                route_selection_rule=route_selection_rule,
                evidence_artifacts=evidence_refs,
                validator=validator,
                evaluated_at=evaluated_at,
            )
        if episode_estimate.source_episode_groups != episode_groups_ref:
            return _not_verified(
                "effective_episode_estimate does not link to the provided episode_groups artifact",
                hyp_id=hyp_id,
                pass_id=pass_id,
                run_id=run_id,
                attempt_id=attempt_id,
                gate_version=gate_version,
                declared_basis=declared_basis,
                route_selection_rule=route_selection_rule,
                evidence_artifacts=evidence_refs,
                validator=validator,
                evaluated_at=evaluated_at,
            )
        if episode_estimate.stage0_standard_version != STAGE0_STANDARD_VERSION:
            return _not_verified(
                "effective_episode_estimate uses an unapproved standard version",
                hyp_id=hyp_id,
                pass_id=pass_id,
                run_id=run_id,
                attempt_id=attempt_id,
                gate_version=gate_version,
                declared_basis=declared_basis,
                route_selection_rule=route_selection_rule,
                evidence_artifacts=evidence_refs,
                validator=validator,
                evaluated_at=evaluated_at,
            )

        ucb95 = sorted(episode_estimate.bootstrap_n_eff)[UCB95_INDEX]
        summary = SelectedRouteSummary(
            route="episode",
            raw_count=episode_estimate.n_raw,
            effective_count=episode_estimate.n_eff,
            lcb95=episode_estimate.n_eff_lcb95,
            ucb95=ucb95,
            required_floor=EPISODE_FLOOR,
            tail_accepted=None,
        )
        if episode_estimate.n_eff_lcb95 >= EPISODE_FLOOR:
            status = PowerBasisStatus.MET_EFFECTIVE_EPISODES
            reason = f"verified effective episodes LCB95={episode_estimate.n_eff_lcb95} >= {EPISODE_FLOOR}"
        elif ucb95 >= EPISODE_FLOOR:
            status = PowerBasisStatus.NOT_VERIFIED
            reason = (
                f"effective episodes 95% confidence interval [{episode_estimate.n_eff_lcb95}, {ucb95}] "
                f"crosses the {EPISODE_FLOOR} floor"
            )
        else:
            status = PowerBasisStatus.NOT_MET
            reason = f"effective episodes 95% upper bound {ucb95} is below {EPISODE_FLOOR}"

        return PowerStatusArtifact(
            hyp_id=hyp_id,
            pass_id=pass_id,
            run_id=run_id,
            attempt_id=attempt_id,
            gate_version=gate_version,
            declared_basis=declared_basis,
            route_selection_rule=route_selection_rule,
            status=status,
            gate_power_verified=(status == PowerBasisStatus.MET_EFFECTIVE_EPISODES),
            reason=reason,
            selected_route_summary=summary,
            evidence_artifacts=evidence_refs,
            validator=validator,
            evaluated_at=evaluated_at,
        )

    # Monthly-cycle route
    if not all([monthly_cycles, monthly_cycles_ref, monthly_tail_bound, monthly_tail_bound_ref]):
        return _not_verified(
            "missing required monthly_cycle_independence or monthly_tail_bound artifact",
            hyp_id=hyp_id,
            pass_id=pass_id,
            run_id=run_id,
            attempt_id=attempt_id,
            gate_version=gate_version,
            declared_basis=declared_basis,
            route_selection_rule=route_selection_rule,
            validator=validator,
            evaluated_at=evaluated_at,
        )
    assert monthly_cycles is not None and monthly_cycles_ref is not None
    assert monthly_tail_bound is not None and monthly_tail_bound_ref is not None
    evidence_refs = [monthly_cycles_ref, monthly_tail_bound_ref]

    if not _reference_matches_model(monthly_cycles_ref, monthly_cycles):
        return _not_verified(
            "monthly_cycle_independence reference hash or ID does not match canonical artifact",
            hyp_id=hyp_id,
            pass_id=pass_id,
            run_id=run_id,
            attempt_id=attempt_id,
            gate_version=gate_version,
            declared_basis=declared_basis,
            route_selection_rule=route_selection_rule,
            evidence_artifacts=evidence_refs,
            validator=validator,
            evaluated_at=evaluated_at,
        )
    if not _reference_matches_model(monthly_tail_bound_ref, monthly_tail_bound):
        return _not_verified(
            "monthly_tail_bound reference hash or ID does not match canonical artifact",
            hyp_id=hyp_id,
            pass_id=pass_id,
            run_id=run_id,
            attempt_id=attempt_id,
            gate_version=gate_version,
            declared_basis=declared_basis,
            route_selection_rule=route_selection_rule,
            evidence_artifacts=evidence_refs,
            validator=validator,
            evaluated_at=evaluated_at,
        )
    if monthly_tail_bound.source_cycle_independence != monthly_cycles_ref:
        return _not_verified(
            "monthly_tail_bound does not link to the provided monthly_cycle_independence artifact",
            hyp_id=hyp_id,
            pass_id=pass_id,
            run_id=run_id,
            attempt_id=attempt_id,
            gate_version=gate_version,
            declared_basis=declared_basis,
            route_selection_rule=route_selection_rule,
            evidence_artifacts=evidence_refs,
            validator=validator,
            evaluated_at=evaluated_at,
        )

    ucb95_cycles = sorted(monthly_cycles.bootstrap_n_eff_cycles)[UCB95_INDEX]
    summary = SelectedRouteSummary(
        route="monthly",
        raw_count=monthly_cycles.n_complete_cycles,
        effective_count=monthly_cycles.n_eff_cycles,
        lcb95=monthly_cycles.n_eff_cycles_lcb95,
        ucb95=ucb95_cycles,
        required_floor=MONTHLY_CYCLE_FLOOR,
        tail_accepted=monthly_tail_bound.accepted,
    )
    if monthly_tail_bound.acceptance_outcome == "NOT_VERIFIED":
        status = PowerBasisStatus.NOT_VERIFIED
        reason = f"monthly tail bound is NOT_VERIFIED: {monthly_tail_bound.reason}"
    elif monthly_cycles.n_complete_cycles < MONTHLY_CYCLE_FLOOR:
        status = PowerBasisStatus.NOT_MET
        reason = f"complete cycles {monthly_cycles.n_complete_cycles} is below {MONTHLY_CYCLE_FLOOR}"
    elif monthly_cycles.n_eff_cycles_lcb95 < MONTHLY_CYCLE_FLOOR:
        if ucb95_cycles >= MONTHLY_CYCLE_FLOOR:
            status = PowerBasisStatus.NOT_VERIFIED
            reason = (
                f"effective cycles 95% confidence interval [{monthly_cycles.n_eff_cycles_lcb95}, {ucb95_cycles}] "
                f"crosses the {MONTHLY_CYCLE_FLOOR} floor"
            )
        else:
            status = PowerBasisStatus.NOT_MET
            reason = f"effective cycles 95% upper bound {ucb95_cycles} is below {MONTHLY_CYCLE_FLOOR}"
    elif monthly_tail_bound.acceptance_outcome == "NOT_MET" or not monthly_tail_bound.accepted:
        status = PowerBasisStatus.NOT_MET
        reason = f"monthly tail bound is NOT_MET: {monthly_tail_bound.reason}"
    else:
        status = PowerBasisStatus.MET_MONTHLY_CYCLES
        reason = (
            f"verified monthly cycles={monthly_cycles.n_complete_cycles}, "
            f"LCB95={monthly_cycles.n_eff_cycles_lcb95} >= {MONTHLY_CYCLE_FLOOR}, tail accepted"
        )

    return PowerStatusArtifact(
        hyp_id=hyp_id,
        pass_id=pass_id,
        run_id=run_id,
        attempt_id=attempt_id,
        gate_version=gate_version,
        declared_basis=declared_basis,
        route_selection_rule=route_selection_rule,
        status=status,
        gate_power_verified=(status == PowerBasisStatus.MET_MONTHLY_CYCLES),
        reason=reason,
        selected_route_summary=summary,
        evidence_artifacts=evidence_refs,
        validator=validator,
        evaluated_at=evaluated_at,
    )


def build_power_manifest(
    *,
    status_artifact: PowerStatusArtifact,
    status_ref: ArtifactReference,
    inputs: Sequence[ArtifactReference],
    outputs: Sequence[ArtifactReference],
    computation_revisions: Mapping[str, str],
    deterministic_parameters: Mapping[str, Any],
    validation_results: Sequence[ManifestValidationResult],
) -> PowerManifestArtifact:
    """Construct a D2-aligned power_manifest linking inputs, outputs, parameters, and status."""
    if not _reference_matches_model(status_ref, status_artifact):
        raise ValueError("status_ref does not match canonical power_status artifact")
    if any(not item for item in (status_artifact.hyp_id, status_artifact.pass_id, status_artifact.run_id, status_artifact.attempt_id, status_artifact.gate_version)):
        raise ValueError("power_manifest requires complete run/pass/attempt/gate linkage on status_artifact")
    return PowerManifestArtifact(
        hyp_id=status_artifact.hyp_id or "",
        pass_id=status_artifact.pass_id or "",
        run_id=status_artifact.run_id or "",
        attempt_id=status_artifact.attempt_id or "",
        gate_version=status_artifact.gate_version or "",
        inputs=list(inputs),
        outputs=list(outputs),
        computation_revisions=dict(computation_revisions),
        deterministic_parameters=dict(deterministic_parameters),
        validation_results=list(validation_results),
        status_artifact=status_ref,
    )


def verify_power_evidence_chain(
    *,
    claimed_status_bytes: bytes,
    claimed_status_sha256: str,
    manifest_bytes: bytes,
    manifest_sha256: str,
    expected_hyp_id: str,
    expected_pass_id: str,
    expected_run_id: str,
    expected_attempt_id: str,
    expected_gate_version: str,
    episode_groups: Optional[EpisodeGroupsArtifact] = None,
    episode_estimate: Optional[EffectiveEpisodeEstimateArtifact] = None,
    episode_trades: Optional[Sequence[Mapping[str, Any]]] = None,
    episode_trade_list_ref: Optional[ArtifactReference] = None,
    episode_block_length_days: Optional[int] = None,
    episode_seed: Optional[int] = None,
    monthly_cycles: Optional[MonthlyCycleIndependenceArtifact] = None,
    monthly_tail_bound: Optional[MonthlyTailBoundArtifact] = None,
) -> PowerVerificationResult:
    """Verify hashes, canonical bytes, run linkage, manifest, and recomputed status."""
    try:
        manifest = validate_artifact_bytes(manifest_bytes, PowerManifestArtifact, manifest_sha256)
    except Exception as exc:
        return PowerVerificationResult(
            verified=False,
            gate_can_use_verified=False,
            resolved_status=_not_verified(f"invalid power_manifest: {exc}"),
            reason=f"invalid power_manifest: {exc}",
        )

    try:
        claimed = validate_artifact_bytes(claimed_status_bytes, PowerStatusArtifact, claimed_status_sha256)
    except Exception as exc:
        return PowerVerificationResult(
            verified=False,
            gate_can_use_verified=False,
            resolved_status=_not_verified(
                f"invalid power_status: {exc}",
                hyp_id=manifest.hyp_id,
                pass_id=manifest.pass_id,
                run_id=manifest.run_id,
                attempt_id=manifest.attempt_id,
                gate_version=manifest.gate_version,
            ),
            reason=f"invalid power_status: {exc}",
            manifest=manifest,
        )

    if manifest.status_artifact.sha256 != claimed_status_sha256 or manifest.status_artifact.artifact_id != f"sha256:{claimed_status_sha256}":
        reason = "power_manifest status_artifact reference does not match claimed power_status hash"
        return PowerVerificationResult(
            verified=False,
            gate_can_use_verified=False,
            resolved_status=_not_verified(
                reason,
                hyp_id=expected_hyp_id,
                pass_id=expected_pass_id,
                run_id=expected_run_id,
                attempt_id=expected_attempt_id,
                gate_version=expected_gate_version,
            ),
            reason=reason,
            manifest=manifest,
        )

    expected_tuple = (expected_hyp_id, expected_pass_id, expected_run_id, expected_attempt_id, expected_gate_version)
    manifest_tuple = (manifest.hyp_id, manifest.pass_id, manifest.run_id, manifest.attempt_id, manifest.gate_version)
    claimed_tuple = (claimed.hyp_id, claimed.pass_id, claimed.run_id, claimed.attempt_id, claimed.gate_version)
    if manifest_tuple != expected_tuple or claimed_tuple != expected_tuple:
        reason = "same-run/gate linkage mismatch between expected run context, manifest, and power_status"
        return PowerVerificationResult(
            verified=False,
            gate_can_use_verified=False,
            resolved_status=_not_verified(
                reason,
                hyp_id=expected_hyp_id,
                pass_id=expected_pass_id,
                run_id=expected_run_id,
                attempt_id=expected_attempt_id,
                gate_version=expected_gate_version,
            ),
            reason=reason,
            manifest=manifest,
        )

    manifest_ref_by_id = {ref.artifact_id: ref for ref in [*manifest.inputs, *manifest.outputs]}
    for ref in claimed.evidence_artifacts:
        if ref.artifact_id not in manifest_ref_by_id or manifest_ref_by_id[ref.artifact_id] != ref:
            reason = f"claimed evidence artifact {ref.artifact_id} is not linked in power_manifest"
            return PowerVerificationResult(
                verified=False,
                gate_can_use_verified=False,
                resolved_status=_not_verified(
                    reason,
                    hyp_id=expected_hyp_id,
                    pass_id=expected_pass_id,
                    run_id=expected_run_id,
                    attempt_id=expected_attempt_id,
                    gate_version=expected_gate_version,
                ),
                reason=reason,
                manifest=manifest,
            )

    # Recompute from raw trades if supplied, or from supplied route artifacts.
    recomputed_groups = episode_groups
    recomputed_estimate = episode_estimate
    if episode_trades is not None:
        from pearleye.research.episodes import extract_episodes

        if episode_trade_list_ref is None or episode_block_length_days is None or episode_seed is None:
            reason = "episode recomputation requires trade_list_ref, block_length_days, and seed"
            return PowerVerificationResult(
                verified=False,
                gate_can_use_verified=False,
                resolved_status=_not_verified(reason),
                reason=reason,
                manifest=manifest,
            )
        recomputed_groups = extract_episodes(episode_trades, episode_trade_list_ref)
        groups_ref = serialize_artifact(recomputed_groups).reference("d2://run/stage3/power/episode_groups.json")
        recomputed_estimate = estimate_effective_episodes(
            recomputed_groups,
            groups_ref,
            block_length_days=episode_block_length_days,
            seed=episode_seed,
        )

    groups_ref_for_resolve = (
        serialize_artifact(recomputed_groups).reference("d2://run/stage3/power/episode_groups.json")
        if recomputed_groups is not None
        else None
    )
    estimate_ref_for_resolve = (
        serialize_artifact(recomputed_estimate).reference("d2://run/stage3/power/effective_episode_estimate.json")
        if recomputed_estimate is not None
        else None
    )
    cycles_ref_for_resolve = (
        serialize_artifact(monthly_cycles).reference("d2://run/stage3/power/monthly_cycle_independence.json")
        if monthly_cycles is not None
        else None
    )
    tail_ref_for_resolve = (
        serialize_artifact(monthly_tail_bound).reference("d2://run/stage3/power/monthly_tail_bound.json")
        if monthly_tail_bound is not None
        else None
    )

    if recomputed_estimate is not None and recomputed_groups is not None:
        # Match URIs from claimed evidence if present so reference equality holds cleanly.
        if len(claimed.evidence_artifacts) >= 2:
            groups_ref_for_resolve = serialize_artifact(recomputed_groups).reference(claimed.evidence_artifacts[0].uri)
            estimate_ref_for_resolve = serialize_artifact(recomputed_estimate).reference(claimed.evidence_artifacts[1].uri)

    if monthly_cycles is not None and monthly_tail_bound is not None:
        if len(claimed.evidence_artifacts) >= 2:
            cycles_ref_for_resolve = serialize_artifact(monthly_cycles).reference(claimed.evidence_artifacts[0].uri)
            tail_ref_for_resolve = serialize_artifact(monthly_tail_bound).reference(claimed.evidence_artifacts[1].uri)

    recomputed_status = resolve_power_status(
        hyp_id=expected_hyp_id,
        pass_id=expected_pass_id,
        run_id=expected_run_id,
        attempt_id=expected_attempt_id,
        gate_version=expected_gate_version,
        declared_basis=claimed.declared_basis,
        evaluated_at=claimed.evaluated_at,
        validator=claimed.validator,
        route_selection_rule=claimed.route_selection_rule,
        episode_groups=recomputed_groups,
        episode_groups_ref=groups_ref_for_resolve,
        episode_estimate=recomputed_estimate,
        episode_estimate_ref=estimate_ref_for_resolve,
        monthly_cycles=monthly_cycles,
        monthly_cycles_ref=cycles_ref_for_resolve,
        monthly_tail_bound=monthly_tail_bound,
        monthly_tail_bound_ref=tail_ref_for_resolve,
    )

    if recomputed_status.status != claimed.status or recomputed_status.selected_route_summary != claimed.selected_route_summary:
        reason = (
            f"recomputed power status ({recomputed_status.status.value}, summary={recomputed_status.selected_route_summary}) "
            f"does not match claimed status ({claimed.status.value}, summary={claimed.selected_route_summary})"
        )
        return PowerVerificationResult(
            verified=False,
            gate_can_use_verified=False,
            resolved_status=_not_verified(
                reason,
                hyp_id=expected_hyp_id,
                pass_id=expected_pass_id,
                run_id=expected_run_id,
                attempt_id=expected_attempt_id,
                gate_version=expected_gate_version,
                declared_basis=claimed.declared_basis,
                route_selection_rule=claimed.route_selection_rule,
                evidence_artifacts=claimed.evidence_artifacts,
                validator=claimed.validator,
                evaluated_at=claimed.evaluated_at,
                selected_route_summary=recomputed_status.selected_route_summary,
            ),
            reason=reason,
            manifest=manifest,
        )

    return PowerVerificationResult(
        verified=True,
        gate_can_use_verified=recomputed_status.gate_power_verified,
        resolved_status=recomputed_status,
        reason="power evidence chain verified",
        manifest=manifest,
    )


def validate_gate_report_invariants(
    rows: Sequence[Mapping[str, Any]],
    binding_passed: int,
    binding_total: int,
    *,
    expected_binding_total: int = 9,
) -> None:
    """Reject any fabricated tenth 'power' row or mutated binding tally (AG-015 §5)."""
    if len(rows) != expected_binding_total:
        raise ValueError(f"gate report must contain exactly {expected_binding_total} rows, got {len(rows)}")
    for row in rows:
        name = str(row.get("name", "")).strip().lower()
        if "power" in name:
            raise ValueError(f"power cannot appear as a gate row ({name!r})")
    if binding_total != expected_binding_total:
        raise ValueError(f"binding_total must remain {expected_binding_total}, got {binding_total}")
    actual_passed = sum(1 for row in rows if bool(row.get("passed")))
    if binding_passed != actual_passed:
        raise ValueError(f"binding_passed ({binding_passed}) does not match nine-row pass count ({actual_passed})")
