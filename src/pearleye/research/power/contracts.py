"""Strict, content-addressed contracts for Stage 0 episode evidence."""

from __future__ import annotations

import hashlib
import hmac
import json
import math
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from enum import Enum
from typing import Any, Literal, Mapping, Optional, TypeVar

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


SCHEMA_VERSION = "1.0"
STAGE0_STANDARD_VERSION = "1.1"
DEFAULT_POWER_STATUS = "NOT_VERIFIED"


class ContractModel(BaseModel):
    """Frozen, strict JSON contract base; undeclared fields are rejected."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)


class PowerBasisStatus(str, Enum):
    MET_EFFECTIVE_EPISODES = "MET_EFFECTIVE_EPISODES"
    MET_MONTHLY_CYCLES = "MET_MONTHLY_CYCLES"
    NOT_MET = "NOT_MET"
    NOT_VERIFIED = "NOT_VERIFIED"


class ArtifactReference(ContractModel):
    """D2 lineage edge to an immutable artifact."""

    artifact_id: str = Field(min_length=1)
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    media_type: Literal["application/json"]
    schema_version: str = Field(min_length=1)
    uri: str = Field(min_length=1)


class TradeRecord(ContractModel):
    """Normalized trade row used by the episode grouper and estimator."""

    trade_id: str = Field(min_length=1)
    ticker: str = Field(min_length=1)
    entry_date: str
    exit_date: str
    net_return: float = Field(strict=False, allow_inf_nan=False)

    @field_validator("trade_id")
    @classmethod
    def trade_id_is_trimmed(cls, value: str) -> str:
        if value != value.strip():
            raise ValueError("trade_id must be trimmed")
        return value

    @field_validator("ticker")
    @classmethod
    def ticker_is_normalized(cls, value: str) -> str:
        normalized = value.strip().upper()
        if not normalized or normalized != value:
            raise ValueError("ticker must be nonempty, trimmed, and uppercase")
        return value

    @field_validator("entry_date", "exit_date")
    @classmethod
    def valid_iso_date(cls, value: str) -> str:
        try:
            parsed = date.fromisoformat(value)
        except (TypeError, ValueError) as exc:
            raise ValueError("trade dates must be ISO-8601 calendar dates") from exc
        if parsed.isoformat() != value:
            raise ValueError("trade dates must use canonical YYYY-MM-DD form")
        return value

    @model_validator(mode="after")
    def exit_follows_entry(self) -> "TradeRecord":
        if date.fromisoformat(self.exit_date) <= date.fromisoformat(self.entry_date):
            raise ValueError("exit_date must be after entry_date under [entry, exit) semantics")
        return self


class EpisodeCluster(ContractModel):
    """One entry-date cluster plus the full simultaneous set defining it."""

    cluster_id: str = Field(pattern=r"^ep-[0-9a-f]{16}$")
    entry_date: str
    exit_date_exclusive: str
    member_trade_ids: list[str]
    open_trade_ids_at_entry: list[str]


class TradeEpisodeAssignment(ContractModel):
    trade_id: str = Field(min_length=1)
    cluster_id: str = Field(pattern=r"^ep-[0-9a-f]{16}$")


class EpisodeGroupsArtifact(ContractModel):
    artifact_type: Literal["episode_groups"] = "episode_groups"
    schema_version: Literal["1.0"] = SCHEMA_VERSION
    stage0_standard_version: Literal["1.1"] = STAGE0_STANDARD_VERSION
    episode_rule_version: Literal["ruler_v2_entry_episode_v1.1"] = "ruler_v2_entry_episode_v1.1"
    source_trade_list: ArtifactReference
    trades: list[TradeRecord]
    clusters: list[EpisodeCluster]
    assignments: list[TradeEpisodeAssignment]
    n_raw: int = Field(ge=1)
    n_episodes: int = Field(ge=1)

    @model_validator(mode="after")
    def consistent_group_map(self) -> "EpisodeGroupsArtifact":
        trade_by_id = {trade.trade_id: trade for trade in self.trades}
        if len(trade_by_id) != len(self.trades) or len(self.trades) != self.n_raw:
            raise ValueError("trade identities must be unique and n_raw must match trades")
        if len(self.clusters) != self.n_episodes:
            raise ValueError("n_episodes must match clusters")
        if len({cluster.cluster_id for cluster in self.clusters}) != len(self.clusters):
            raise ValueError("cluster IDs must be unique")
        assignment_by_trade: dict[str, str] = {}
        for assignment in self.assignments:
            if assignment.trade_id in assignment_by_trade:
                raise ValueError("each trade must have exactly one episode assignment")
            assignment_by_trade[assignment.trade_id] = assignment.cluster_id
        if set(assignment_by_trade) != set(trade_by_id):
            raise ValueError("every trade must have exactly one episode assignment")

        cluster_by_id = {cluster.cluster_id: cluster for cluster in self.clusters}
        expected_members: dict[str, list[str]] = {key: [] for key in cluster_by_id}
        for trade_id, cluster_id in assignment_by_trade.items():
            if cluster_id not in cluster_by_id:
                raise ValueError("trade assignment references an unknown cluster")
            expected_members[cluster_id].append(trade_id)
        for cluster in self.clusters:
            members = sorted(expected_members[cluster.cluster_id])
            if cluster.member_trade_ids != members:
                raise ValueError("cluster members must match the one-cluster-per-trade assignments")
            entry = date.fromisoformat(cluster.entry_date)
            open_ids = sorted(
                trade.trade_id
                for trade in self.trades
                if date.fromisoformat(trade.entry_date) <= entry < date.fromisoformat(trade.exit_date)
            )
            if cluster.open_trade_ids_at_entry != open_ids:
                raise ValueError("open_trade_ids_at_entry does not match half-open intervals")
            if cluster.cluster_id != entry_episode_cluster_id(cluster.entry_date, open_ids):
                raise ValueError("cluster_id does not match its deterministic entry episode key")
            if not set(cluster.member_trade_ids).issubset(open_ids):
                raise ValueError("assigned cluster members must be open at the cluster entry")
            if any(trade_by_id[trade_id].entry_date != cluster.entry_date for trade_id in members):
                raise ValueError("a trade must be assigned to the entry-date cluster")
            expected_exit = min(date.fromisoformat(trade_by_id[item].exit_date) for item in open_ids)
            if cluster.exit_date_exclusive != expected_exit.isoformat():
                raise ValueError("cluster overlap end must be the earliest exclusive exit")
        return self


class VarianceComponents(ContractModel):
    iid: float = Field(strict=False, gt=0, allow_inf_nan=False)
    cr2_multiway: float = Field(strict=False, gt=0, allow_inf_nan=False)
    block_l: float = Field(strict=False, gt=0, allow_inf_nan=False)
    block_2l: float = Field(strict=False, gt=0, allow_inf_nan=False)


class EffectiveEpisodeEstimateArtifact(ContractModel):
    artifact_type: Literal["effective_episode_estimate"] = "effective_episode_estimate"
    schema_version: Literal["1.0"] = SCHEMA_VERSION
    stage0_standard_version: Literal["1.1"] = STAGE0_STANDARD_VERSION
    source_episode_groups: ArtifactReference
    source_trade_list: ArtifactReference
    n_raw: int = Field(ge=2)
    sample_variance: float = Field(strict=False, gt=0, allow_inf_nan=False)
    variance_components: VarianceComponents
    v_dep: float = Field(strict=False, gt=0, allow_inf_nan=False)
    n_eff: int = Field(ge=1)
    block_length_days: int = Field(ge=28)
    seed: int = Field(ge=0)
    bootstrap_replicates: Literal[10000] = 10000
    lcb_method: Literal["empirical_nearest_rank_5pct_v1"] = "empirical_nearest_rank_5pct_v1"
    n_eff_lcb95: int = Field(ge=0)
    bootstrap_mean_l: list[float]
    bootstrap_mean_2l: list[float]
    bootstrap_n_eff: list[int]

    @model_validator(mode="after")
    def coherent_estimate(self) -> "EffectiveEpisodeEstimateArtifact":
        if self.v_dep != max(
            self.variance_components.iid,
            self.variance_components.cr2_multiway,
            self.variance_components.block_l,
            self.variance_components.block_2l,
        ):
            raise ValueError("v_dep must equal the maximum of all four required variance components")
        expected = min(self.n_raw, math.floor(self.sample_variance / self.v_dep))
        if self.n_eff != expected:
            raise ValueError("n_eff does not match min(n_raw, floor(s² / V_dep))")
        if any(len(values) != 10000 for values in (self.bootstrap_mean_l, self.bootstrap_mean_2l, self.bootstrap_n_eff)):
            raise ValueError("each bootstrap output must contain exactly 10,000 replicates")
        expected_lcb = sorted(self.bootstrap_n_eff)[499]
        if self.n_eff_lcb95 != expected_lcb:
            raise ValueError("n_eff_lcb95 must be the empirical nearest-rank 5th percentile")
        if any(value < 0 for value in self.bootstrap_n_eff):
            raise ValueError("bootstrap effective counts cannot be negative")
        return self


DeclaredPowerBasis = Literal["episode", "monthly", "both"]


class SelectedRouteSummary(ContractModel):
    """Summary of the selected power route's observed and effective counts."""

    route: Literal["episode", "monthly"]
    raw_count: int = Field(ge=0)
    effective_count: int = Field(ge=0)
    lcb95: int = Field(ge=0)
    ucb95: int = Field(ge=0)
    required_floor: Literal[150, 60]
    tail_accepted: Optional[bool] = None


class PowerStatusArtifact(ContractModel):
    """Run-linked Stage 0 power-status record contract (AG-013 §5, AG-015 §3)."""

    artifact_type: Literal["power_status"] = "power_status"
    schema_version: Literal["1.0"] = SCHEMA_VERSION
    stage0_standard_version: Literal["1.1"] = STAGE0_STANDARD_VERSION
    hyp_id: Optional[str] = None
    pass_id: Optional[str] = None
    run_id: Optional[str] = None
    attempt_id: Optional[str] = None
    stage: Literal[3] = 3
    gate_version: Optional[str] = None
    declared_basis: Optional[DeclaredPowerBasis] = None
    route_selection_rule: Optional[Literal["episode", "monthly"]] = None
    status: PowerBasisStatus = Field(default=PowerBasisStatus.NOT_VERIFIED, strict=False)
    gate_power_verified: bool = False
    reason: str = "Power status has not been adjudicated."
    selected_route_summary: Optional[SelectedRouteSummary] = None
    evidence_artifacts: list[ArtifactReference] = Field(default_factory=list)
    validator: str = "unassigned"
    evaluated_at: Optional[str] = None

    @model_validator(mode="after")
    def coherent_power_status(self) -> "PowerStatusArtifact":
        is_met = self.status in (
            PowerBasisStatus.MET_EFFECTIVE_EPISODES,
            PowerBasisStatus.MET_MONTHLY_CYCLES,
        )
        if self.gate_power_verified != is_met:
            raise ValueError("gate_power_verified must be True iff status is MET_EFFECTIVE_EPISODES or MET_MONTHLY_CYCLES")
        if is_met:
            required_text = (
                self.hyp_id,
                self.pass_id,
                self.run_id,
                self.attempt_id,
                self.gate_version,
                self.evaluated_at,
            )
            if any(not item or not item.strip() for item in required_text):
                raise ValueError("MET_* power status requires complete run, pass, attempt, gate, and timestamp linkage")
            if self.declared_basis is None or self.selected_route_summary is None:
                raise ValueError("MET_* power status requires declared_basis and selected_route_summary")
            if not self.evidence_artifacts:
                raise ValueError("MET_* power status requires linked evidence_artifacts")
            if self.status == PowerBasisStatus.MET_EFFECTIVE_EPISODES:
                if self.selected_route_summary.route != "episode" or self.selected_route_summary.lcb95 < 150:
                    raise ValueError("MET_EFFECTIVE_EPISODES requires episode route with lcb95 >= 150")
            if self.status == PowerBasisStatus.MET_MONTHLY_CYCLES:
                if (
                    self.selected_route_summary.route != "monthly"
                    or self.selected_route_summary.raw_count < 60
                    or self.selected_route_summary.lcb95 < 60
                    or self.selected_route_summary.tail_accepted is not True
                ):
                    raise ValueError("MET_MONTHLY_CYCLES requires >= 60 cycles, lcb95 >= 60, and accepted tail bound")
        return self


class ManifestValidationResult(ContractModel):
    check_name: str = Field(min_length=1)
    passed: bool
    detail: str = Field(min_length=1)


class PowerManifestArtifact(ContractModel):
    """Run-scoped Stage 3 power manifest linking inputs, outputs, parameters, and status."""

    artifact_type: Literal["power_manifest"] = "power_manifest"
    schema_version: Literal["1.0"] = SCHEMA_VERSION
    stage0_standard_version: Literal["1.1"] = STAGE0_STANDARD_VERSION
    hyp_id: str = Field(min_length=1)
    pass_id: str = Field(min_length=1)
    run_id: str = Field(min_length=1)
    attempt_id: str = Field(min_length=1)
    stage: Literal[3] = 3
    gate_version: str = Field(min_length=1)
    inputs: list[ArtifactReference]
    outputs: list[ArtifactReference]
    computation_revisions: dict[str, str]
    deterministic_parameters: dict[str, Any]
    validation_results: list[ManifestValidationResult]
    status_artifact: ArtifactReference


class D2ArtifactManifest(ContractModel):
    manifest_type: Literal["d2_artifact_manifest"] = "d2_artifact_manifest"
    manifest_version: Literal["1.0"] = "1.0"
    stage0_standard_version: Literal["1.1"] = STAGE0_STANDARD_VERSION
    pass_id: str = Field(min_length=1)
    run_id: str = Field(min_length=1)
    stage: Literal[3] = 3
    component_version: str = Field(min_length=1)
    inputs: list[ArtifactReference]
    outputs: list[ArtifactReference]


class MonthlyCycleDefinition(ContractModel):
    """Frozen Stage 2 monthly/expiry-cycle definition."""

    cycle_unit: Literal["calendar_month", "expiry_cycle"]
    reset_rule: str = Field(min_length=1)
    boundary_rule: str = Field(min_length=1)
    return_normalization: str = Field(min_length=1)
    block_length_cycles: int = Field(ge=1)
    seed: int = Field(ge=0)


class IndependenceMemo(ContractModel):
    """Required AG-013 §4.1 independence justification."""

    economic_reset_justification: str = Field(min_length=1)
    cycle_boundary_treatment: str = Field(min_length=1)
    overlap_treatment: str = Field(min_length=1)
    common_risk_grouping: str = Field(min_length=1)
    serial_dependence_assessment: str = Field(min_length=1)
    reviewer: str = Field(min_length=1)

    @field_validator(
        "economic_reset_justification",
        "cycle_boundary_treatment",
        "overlap_treatment",
        "common_risk_grouping",
        "serial_dependence_assessment",
        "reviewer",
    )
    @classmethod
    def nonempty_trimmed(cls, value: str) -> str:
        if not value.strip() or value != value.strip():
            raise ValueError("independence memo fields must be nonempty and trimmed")
        return value


class MonthlyCycleRecord(ContractModel):
    """One complete portfolio-level monthly/expiry cycle."""

    cycle_id: str = Field(min_length=1)
    cycle_start_date: str
    cycle_end_date: str
    net_return: float = Field(strict=False, allow_inf_nan=False)
    net_pnl: float = Field(strict=False, allow_inf_nan=False)
    observation_count: int = Field(ge=1)
    underlyings: list[str]
    is_complete: Literal[True] = True

    @field_validator("cycle_start_date", "cycle_end_date")
    @classmethod
    def valid_cycle_date(cls, value: str) -> str:
        try:
            parsed = date.fromisoformat(value)
        except (TypeError, ValueError) as exc:
            raise ValueError("cycle dates must be ISO-8601 calendar dates") from exc
        if parsed.isoformat() != value:
            raise ValueError("cycle dates must use canonical YYYY-MM-DD form")
        return value

    @model_validator(mode="after")
    def valid_cycle_span(self) -> "MonthlyCycleRecord":
        if date.fromisoformat(self.cycle_end_date) <= date.fromisoformat(self.cycle_start_date):
            raise ValueError("cycle_end_date must follow cycle_start_date")
        if not self.underlyings or sorted(set(self.underlyings)) != self.underlyings:
            raise ValueError("underlyings must be nonempty, unique, and sorted")
        return self


class CycleClusterAssignment(ContractModel):
    """Three-way CR2 cluster assignment for a complete portfolio cycle."""

    cycle_id: str = Field(min_length=1)
    calendar_cycle: str = Field(min_length=1)
    overlap_group: str = Field(min_length=1)
    dependence_group: str = Field(min_length=1)


class CycleDependenceDiagnostics(ContractModel):
    """Autocorrelation and cluster diagnostics; non-significance is not proof."""

    lag1_autocorrelation: float = Field(strict=False, allow_inf_nan=False, ge=-1.0, le=1.0)
    ljung_box_q: float = Field(strict=False, allow_inf_nan=False, ge=0.0)
    autocorrelation_p_value: float = Field(strict=False, allow_inf_nan=False, ge=0.0, le=1.0)
    autocorrelation_non_significant: bool
    autocorrelation_not_proof_of_independence: Literal[True] = True
    distinct_calendar_cycles: int = Field(ge=1)
    distinct_overlap_groups: int = Field(ge=1)
    distinct_dependence_groups: int = Field(ge=1)
    overlapping_cycle_count: int = Field(ge=0)


class MonthlyCycleIndependenceArtifact(ContractModel):
    artifact_type: Literal["monthly_cycle_independence"] = "monthly_cycle_independence"
    schema_version: Literal["1.0"] = SCHEMA_VERSION
    stage0_standard_version: Literal["1.1"] = STAGE0_STANDARD_VERSION
    source_cycle_data: ArtifactReference
    cycle_definition: MonthlyCycleDefinition
    independence_memo: IndependenceMemo
    cycles: list[MonthlyCycleRecord]
    cluster_map: list[CycleClusterAssignment]
    n_raw_observations: int = Field(ge=2)
    n_complete_cycles: int = Field(ge=2)
    n_incomplete_excluded: int = Field(ge=0)
    excluded_reasons: list[str]
    diagnostics: CycleDependenceDiagnostics
    sample_variance: float = Field(strict=False, gt=0, allow_inf_nan=False)
    variance_components: VarianceComponents
    v_dep: float = Field(strict=False, gt=0, allow_inf_nan=False)
    n_eff_cycles: int = Field(ge=1)
    block_length_cycles: int = Field(ge=1)
    seed: int = Field(ge=0)
    bootstrap_replicates: Literal[10000] = 10000
    lcb_method: Literal["empirical_nearest_rank_5pct_v1"] = "empirical_nearest_rank_5pct_v1"
    n_eff_cycles_lcb95: int = Field(ge=0)
    bootstrap_n_eff_cycles: list[int]
    count_basis_met: bool

    @model_validator(mode="after")
    def coherent_monthly_estimate(self) -> "MonthlyCycleIndependenceArtifact":
        cycle_ids = [item.cycle_id for item in self.cycles]
        if len(set(cycle_ids)) != len(cycle_ids) or len(cycle_ids) != self.n_complete_cycles:
            raise ValueError("cycle_ids must be unique and match n_complete_cycles")
        map_ids = [item.cycle_id for item in self.cluster_map]
        if len(set(map_ids)) != len(map_ids) or set(map_ids) != set(cycle_ids):
            raise ValueError("cluster_map must cover every complete cycle exactly once")
        if self.v_dep != max(
            self.variance_components.iid,
            self.variance_components.cr2_multiway,
            self.variance_components.block_l,
            self.variance_components.block_2l,
        ):
            raise ValueError("v_dep must equal the maximum of all four required variance components")
        expected = min(self.n_complete_cycles, math.floor(self.sample_variance / self.v_dep))
        if self.n_eff_cycles != expected:
            raise ValueError("n_eff_cycles does not match min(n_complete_cycles, floor(s² / V_dep))")
        if len(self.bootstrap_n_eff_cycles) != 10000:
            raise ValueError("bootstrap_n_eff_cycles must contain exactly 10,000 replicates")
        if any(value < 0 for value in self.bootstrap_n_eff_cycles):
            raise ValueError("bootstrap effective cycle counts cannot be negative")
        if self.n_eff_cycles_lcb95 != sorted(self.bootstrap_n_eff_cycles)[499]:
            raise ValueError("n_eff_cycles_lcb95 must be the empirical nearest-rank 5th percentile")
        expected_met = self.n_complete_cycles >= 60 and self.n_eff_cycles_lcb95 >= 60
        if self.count_basis_met != expected_met:
            raise ValueError("count_basis_met must reflect n_complete_cycles >= 60 and n_eff_cycles_lcb95 >= 60")
        return self


TailRouteType = Literal["defined_risk_spread", "carry_uncapped"]
TailAcceptanceOutcome = Literal["ACCEPTED", "NOT_MET", "NOT_VERIFIED"]


class StressScenarioResult(ContractModel):
    scenario_id: str = Field(min_length=1)
    category: str = Field(min_length=1)
    stressed_loss: float = Field(strict=False, ge=0.0, allow_inf_nan=False)
    within_book_budget: bool


class DefinedRiskPayoffSpec(ContractModel):
    contracts_fully_identified: bool
    legs_bounded_and_verified: bool
    execution_can_exceed_bound: bool
    contractual_max_loss: float = Field(strict=False, ge=0.0, allow_inf_nan=False)
    fees_and_execution_costs: float = Field(strict=False, ge=0.0, allow_inf_nan=False)
    total_defined_max_loss: float = Field(strict=False, ge=0.0, allow_inf_nan=False)


class CarryTailModelSpec(ContractModel):
    model_name: str = Field(min_length=1)
    model_version: str = Field(min_length=1)
    calibration_artifact: Optional[ArtifactReference] = None
    threshold: float = Field(strict=False, allow_inf_nan=False)
    exceedance_count: int = Field(ge=0)
    min_exceedances_required: int = Field(ge=1)
    diagnostics_passed: bool
    independent_tail_support: bool
    structural_cap_evidenced: bool = False


class MonthlyTailBoundArtifact(ContractModel):
    artifact_type: Literal["monthly_tail_bound"] = "monthly_tail_bound"
    schema_version: Literal["1.0"] = SCHEMA_VERSION
    stage0_standard_version: Literal["1.1"] = STAGE0_STANDARD_VERSION
    route_type: TailRouteType
    source_cycle_independence: ArtifactReference
    loss_unit: str = Field(min_length=1)
    net_of_all_costs: Literal[True] = True
    per_cycle_loss_budget: float = Field(strict=False, gt=0.0, allow_inf_nan=False)
    book_risk_budget: float = Field(strict=False, gt=0.0, allow_inf_nan=False)
    es_level: Literal[0.975] = 0.975
    ucb_confidence_level: Literal[0.95] = 0.95
    block_length_cycles: int = Field(ge=1)
    seed: int = Field(ge=0)
    bootstrap_replicates: Literal[10000] = 10000
    es_975_estimate: Optional[float] = Field(default=None, strict=False, allow_inf_nan=False)
    es_975_ucb95: Optional[float] = Field(default=None, strict=False, allow_inf_nan=False)
    defined_risk_payoff: Optional[DefinedRiskPayoffSpec] = None
    carry_tail_model: Optional[CarryTailModelSpec] = None
    stress_results: list[StressScenarioResult]
    max_stress_loss: float = Field(strict=False, ge=0.0, allow_inf_nan=False)
    within_cycle_budget: bool
    within_book_budget: bool
    acceptance_outcome: TailAcceptanceOutcome
    accepted: bool
    reason: str = Field(min_length=1)
    reviewer: str = Field(min_length=1)

    @model_validator(mode="after")
    def coherent_tail_bound(self) -> "MonthlyTailBoundArtifact":
        if self.accepted != (self.acceptance_outcome == "ACCEPTED"):
            raise ValueError("accepted must be True if and only if acceptance_outcome is ACCEPTED")
        if self.accepted:
            if self.es_975_estimate is None or self.es_975_ucb95 is None:
                raise ValueError("accepted tail bound requires ES estimate and UCB95")
            if not self.within_cycle_budget or not self.within_book_budget:
                raise ValueError("accepted tail bound must be within both cycle and book budgets")
            if self.es_975_ucb95 > self.per_cycle_loss_budget or self.max_stress_loss > self.book_risk_budget:
                raise ValueError("accepted tail bound cannot exceed preregistered budgets")
        return self


@dataclass(frozen=True)
class SerializedArtifact:
    """Canonical artifact bytes plus the D2 content identity."""

    model: ContractModel
    content: bytes
    sha256: str
    artifact_id: str

    def reference(self, uri: str) -> ArtifactReference:
        return ArtifactReference(
            artifact_id=self.artifact_id,
            sha256=self.sha256,
            media_type="application/json",
            schema_version=getattr(self.model, "schema_version", SCHEMA_VERSION),
            uri=uri,
        )


ModelT = TypeVar("ModelT", bound=ContractModel)


def _canonical_float(value: float) -> str:
    if not math.isfinite(value):
        raise ValueError("JCS does not permit NaN or infinity")
    if value == 0:
        return "0"
    decimal = Decimal(repr(value))
    magnitude = abs(decimal)
    if Decimal("1e-6") <= magnitude < Decimal("1e21"):
        rendered = format(decimal, "f")
        if "." in rendered:
            rendered = rendered.rstrip("0").rstrip(".")
        return rendered
    normalized = decimal.normalize()
    parts = normalized.as_tuple()
    digits = "".join(str(digit) for digit in parts.digits)
    exponent = len(digits) + parts.exponent - 1
    coefficient = digits[0] + ("." + digits[1:] if len(digits) > 1 else "")
    sign = "-" if parts.sign else ""
    exponent_text = f"+{exponent}" if exponent >= 0 else str(exponent)
    return f"{sign}{coefficient}e{exponent_text}"


def _jcs_encode(value: Any) -> str:
    if value is None:
        return "null"
    if value is True:
        return "true"
    if value is False:
        return "false"
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    if isinstance(value, int):
        if abs(value) > 9007199254740991:
            raise ValueError("integers outside the IEEE-754 safe range are not valid JCS numbers")
        return str(value)
    if isinstance(value, float):
        return _canonical_float(value)
    if isinstance(value, (list, tuple)):
        return "[" + ",".join(_jcs_encode(item) for item in value) + "]"
    if isinstance(value, Mapping):
        if any(not isinstance(key, str) for key in value):
            raise TypeError("JCS object keys must be strings")
        keys = sorted(value, key=lambda item: item.encode("utf-16-be", "surrogatepass"))
        parts = [
            _jcs_encode(key) + ":" + _jcs_encode(value[key])
            for key in keys
        ]
        return "{" + ",".join(parts) + "}"
    raise TypeError(f"unsupported JCS value type: {type(value).__name__}")


def canonical_json_bytes(value: Any) -> bytes:
    """Serialize contract data using RFC 8785/JCS ordering and number rules."""
    if isinstance(value, BaseModel):
        value = value.model_dump(mode="json", exclude_none=False)
    return _jcs_encode(value).encode("utf-8")


def entry_episode_cluster_id(entry_date: str, open_trade_ids: list[str]) -> str:
    """Return the stable v1.1 CR2 cluster key for a trade's entry set."""
    payload = {"entry_date": entry_date, "open_trade_ids": sorted(open_trade_ids)}
    digest = hashlib.sha256(canonical_json_bytes(payload)).hexdigest()
    return f"ep-{digest[:16]}"


def serialize_artifact(model: ContractModel) -> SerializedArtifact:
    content = canonical_json_bytes(model)
    digest = hashlib.sha256(content).hexdigest()
    return SerializedArtifact(model=model, content=content, sha256=digest, artifact_id=f"sha256:{digest}")


def _reject_json_constant(value: str) -> None:
    raise ValueError(f"non-JSON numeric constant {value!r} is not permitted")


def validate_artifact_bytes(
    content: bytes,
    model_type: type[ModelT],
    expected_sha256: str,
    expected_schema_version: str = SCHEMA_VERSION,
) -> ModelT:
    """Verify digest, canonical bytes, strict model fields, and schema version."""
    actual_digest = hashlib.sha256(content).hexdigest()
    if not hmac.compare_digest(actual_digest, expected_sha256):
        raise ValueError("artifact SHA-256 mismatch")
    parsed = json.loads(content.decode("utf-8"), parse_constant=_reject_json_constant)
    if canonical_json_bytes(parsed) != content:
        raise ValueError("artifact bytes are not canonical RFC 8785/JCS JSON")
    model = model_type.model_validate(parsed)
    if getattr(model, "schema_version", None) != expected_schema_version:
        raise ValueError("artifact schema version mismatch")
    if canonical_json_bytes(model) != content:
        raise ValueError("artifact content changes under strict model validation")
    return model
