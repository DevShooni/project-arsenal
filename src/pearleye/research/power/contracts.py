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
from typing import Any, Literal, Mapping, TypeVar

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


class PowerStatusArtifact(ContractModel):
    """Power-status record contract; this slice deliberately adds no resolver."""

    artifact_type: Literal["power_status"] = "power_status"
    schema_version: Literal["1.0"] = SCHEMA_VERSION
    stage0_standard_version: Literal["1.1"] = STAGE0_STANDARD_VERSION
    status: PowerBasisStatus = PowerBasisStatus.NOT_VERIFIED
    reason: str = "Power status has not been adjudicated."
    evidence_artifacts: list[ArtifactReference] = Field(default_factory=list)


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
