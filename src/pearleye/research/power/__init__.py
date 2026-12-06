"""Stage 0 power evidence contracts and estimators."""

from pearleye.research.power.contracts import (
    DEFAULT_POWER_STATUS,
    EffectiveEpisodeEstimateArtifact,
    EpisodeGroupsArtifact,
    MonthlyCycleIndependenceArtifact,
    MonthlyTailBoundArtifact,
    PowerBasisStatus,
    PowerManifestArtifact,
    PowerStatusArtifact,
    canonical_json_bytes,
    serialize_artifact,
    validate_artifact_bytes,
)
from pearleye.research.power.estimator import (
    PowerEstimationError,
    effective_count_from_variance_components,
    estimate_effective_episodes,
    multiway_cr2_variance,
)
from pearleye.research.power.monthly_cycles import (
    estimate_monthly_cycles,
    monthly_multiway_cr2_variance,
)
from pearleye.research.power.parity import (
    Stage3ParityResult,
    check_stage3_record_parity,
)
from pearleye.research.power.status import (
    PowerVerificationResult,
    build_power_manifest,
    resolve_power_status,
    validate_gate_report_invariants,
    verify_power_evidence_chain,
)
from pearleye.research.power.tail_bounds import (
    bootstrap_es_ucb95,
    evaluate_monthly_tail_bound,
    expected_shortfall_975,
)

__all__ = [
    "DEFAULT_POWER_STATUS",
    "EffectiveEpisodeEstimateArtifact",
    "EpisodeGroupsArtifact",
    "MonthlyCycleIndependenceArtifact",
    "MonthlyTailBoundArtifact",
    "PowerBasisStatus",
    "PowerEstimationError",
    "PowerManifestArtifact",
    "PowerStatusArtifact",
    "PowerVerificationResult",
    "Stage3ParityResult",
    "bootstrap_es_ucb95",
    "build_power_manifest",
    "canonical_json_bytes",
    "check_stage3_record_parity",
    "effective_count_from_variance_components",
    "estimate_effective_episodes",
    "estimate_monthly_cycles",
    "evaluate_monthly_tail_bound",
    "expected_shortfall_975",
    "monthly_multiway_cr2_variance",
    "multiway_cr2_variance",
    "resolve_power_status",
    "serialize_artifact",
    "validate_artifact_bytes",
    "validate_gate_report_invariants",
    "verify_power_evidence_chain",
]
