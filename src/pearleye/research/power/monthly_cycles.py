"""Monthly-cycle construction, independence diagnostics, and effective-cycle estimator (AG-013 §4.1)."""

from __future__ import annotations

import itertools
import math
import random
import statistics
from collections import defaultdict
from datetime import date
from typing import Any, Mapping, Sequence

from pearleye.research.power.contracts import (
    ArtifactReference,
    CycleClusterAssignment,
    CycleDependenceDiagnostics,
    IndependenceMemo,
    MonthlyCycleDefinition,
    MonthlyCycleIndependenceArtifact,
    MonthlyCycleRecord,
    VarianceComponents,
    serialize_artifact,
)
from pearleye.research.power.estimator import (
    BOOTSTRAP_REPLICATES,
    LCB_INDEX,
    PowerEstimationError,
    effective_count_from_variance_components,
    sample_variance,
)


REQUIRED_CYCLE_CLUSTER_DIMENSIONS = ("calendar_cycle", "overlap_group", "dependence_group")
MIN_COMPLETE_CYCLES = 60


def _validate_iso_date(raw: Any, field_name: str) -> str:
    if not isinstance(raw, str):
        raise PowerEstimationError(f"{field_name} must be an ISO-8601 date string")
    try:
        parsed = date.fromisoformat(raw)
    except ValueError as exc:
        raise PowerEstimationError(f"{field_name} must be a valid ISO-8601 date") from exc
    if parsed.isoformat() != raw:
        raise PowerEstimationError(f"{field_name} must use canonical YYYY-MM-DD form")
    return raw


def _cr2_partition_variance(values: Sequence[float], labels: Sequence[object]) -> float:
    n = len(values)
    groups: dict[object, list[int]] = defaultdict(list)
    for index, label in enumerate(labels):
        groups[label].append(index)
    if len(groups) < 2:
        raise PowerEstimationError("CR2 covariance is underidentified: fewer than two cycle clusters")
    mean = statistics.mean(values)
    total = 0.0
    for indexes in groups.values():
        leverage = len(indexes) / n
        if leverage >= 1.0:
            raise PowerEstimationError("CR2 cycle cluster has unit leverage")
        adjusted_score = sum(values[index] - mean for index in indexes) / math.sqrt(1.0 - leverage)
        total += adjusted_score * adjusted_score
    variance = total / (n * n)
    if not math.isfinite(variance) or variance <= 0:
        raise PowerEstimationError("CR2 cycle cluster covariance is non-finite or non-positive")
    return variance


def monthly_multiway_cr2_variance(
    values: Sequence[float],
    dimensions: Mapping[str, Sequence[str]],
) -> float:
    """Three-way CR2 covariance over calendar_cycle, overlap_group, and dependence_group."""
    if set(dimensions) != set(REQUIRED_CYCLE_CLUSTER_DIMENSIONS):
        raise PowerEstimationError(
            "monthly CR2 requires calendar_cycle, overlap_group, and dependence_group dimensions"
        )
    n = len(values)
    if n < 2 or any(len(labels) != n for labels in dimensions.values()):
        raise PowerEstimationError("every monthly CR2 dimension must cover every complete cycle")
    if any(not label for labels in dimensions.values() for label in labels):
        raise PowerEstimationError("monthly CR2 cluster labels cannot be empty")

    variance = 0.0
    names = REQUIRED_CYCLE_CLUSTER_DIMENSIONS
    for subset_size in range(1, len(names) + 1):
        sign = 1.0 if subset_size % 2 else -1.0
        for subset in itertools.combinations(names, subset_size):
            labels = [tuple(dimensions[name][i] for name in subset) for i in range(n)]
            variance += sign * _cr2_partition_variance(values, labels)
    if not math.isfinite(variance) or variance <= 0:
        raise PowerEstimationError("monthly multiway CR2 variance is non-finite or non-positive")
    return variance


def _cycle_moving_block_bootstrap(
    values: Sequence[float],
    block_cycles: int,
    rng: random.Random,
) -> tuple[list[float], list[float]]:
    n = len(values)
    if block_cycles < 1:
        raise PowerEstimationError("block_length_cycles must be at least 1")
    if n < 2 * block_cycles:
        raise PowerEstimationError(
            f"cycle block bootstrap is underidentified at {block_cycles} cycles: fewer than two non-overlapping blocks"
        )
    windows = [list(range(start, start + block_cycles)) for start in range(n - block_cycles + 1)]
    means: list[float] = []
    sample_variances: list[float] = []
    for _ in range(BOOTSTRAP_REPLICATES):
        sample_indexes: list[int] = []
        while len(sample_indexes) < n:
            sample_indexes.extend(rng.choice(windows))
        sample = [values[index] for index in sample_indexes[:n]]
        means.append(statistics.mean(sample))
        sample_variances.append(statistics.variance(sample))
    return means, sample_variances


def _lag1_diagnostics(
    values: Sequence[float],
    cluster_assignments: Sequence[CycleClusterAssignment],
) -> CycleDependenceDiagnostics:
    n = len(values)
    mean = statistics.mean(values)
    denom = sum((x - mean) ** 2 for x in values)
    if denom <= 0 or not math.isfinite(denom):
        raise PowerEstimationError("cycle returns must have positive finite variance")
    numer = sum((values[i] - mean) * (values[i - 1] - mean) for i in range(1, n))
    lag1 = max(-1.0, min(1.0, numer / denom))
    ljung_box_q = max(0.0, n * (n + 2) * (lag1 * lag1) / (n - 1))
    # For df=1, chi-square survival function P(X >= Q) = erfc(sqrt(Q / 2)).
    p_value = math.erfc(math.sqrt(ljung_box_q / 2.0))

    overlap_counts: dict[str, int] = defaultdict(int)
    for item in cluster_assignments:
        overlap_counts[item.overlap_group] += 1

    return CycleDependenceDiagnostics(
        lag1_autocorrelation=lag1,
        ljung_box_q=ljung_box_q,
        autocorrelation_p_value=p_value,
        autocorrelation_non_significant=(p_value >= 0.05),
        autocorrelation_not_proof_of_independence=True,
        distinct_calendar_cycles=len({item.calendar_cycle for item in cluster_assignments}),
        distinct_overlap_groups=len(overlap_counts),
        distinct_dependence_groups=len({item.dependence_group for item in cluster_assignments}),
        overlapping_cycle_count=sum(count for count in overlap_counts.values() if count > 1),
    )


def _merge_overlap_groups(
    cycle_ids: Sequence[str],
    explicit_groups: Mapping[str, str],
    overlap_edges: Mapping[str, set[str]],
) -> dict[str, str]:
    parent = {cid: cid for cid in cycle_ids}

    def find(node: str) -> str:
        while parent[node] != node:
            parent[node] = parent[parent[node]]
            node = parent[node]
        return node

    def union(a: str, b: str) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            if ra < rb:
                parent[rb] = ra
            else:
                parent[ra] = rb

    by_explicit: dict[str, list[str]] = defaultdict(list)
    for cid in cycle_ids:
        by_explicit[explicit_groups[cid]].append(cid)
    for members in by_explicit.values():
        first = members[0]
        for other in members[1:]:
            union(first, other)

    for cid, neighbors in overlap_edges.items():
        for neighbor in neighbors:
            if neighbor in parent:
                union(cid, neighbor)

    roots: dict[str, list[str]] = defaultdict(list)
    for cid in cycle_ids:
        roots[find(cid)].append(cid)

    result: dict[str, str] = {}
    for root, members in roots.items():
        if len(members) == 1 and explicit_groups[members[0]] != members[0]:
            label = explicit_groups[members[0]]
        elif len(members) == 1:
            label = members[0]
        else:
            label = f"ovl-{sorted(members)[0]}"
        for member in members:
            result[member] = label
    return result


def estimate_monthly_cycles(
    observations: Sequence[Mapping[str, Any]],
    source_cycle_data: ArtifactReference,
    cycle_definition: MonthlyCycleDefinition,
    independence_memo: IndependenceMemo,
) -> MonthlyCycleIndependenceArtifact:
    """Aggregate monthly/expiry observations into portfolio cycles and estimate LCB95(n_eff_cycles)."""
    if not observations:
        raise PowerEstimationError("at least two complete portfolio cycles are required")

    grouped_rows: dict[str, list[dict[str, Any]]] = defaultdict(list)
    incomplete_cycles: set[str] = set()
    excluded_reasons: list[str] = []

    for index, raw in enumerate(observations):
        start = _validate_iso_date(raw.get("cycle_start_date"), "cycle_start_date")
        end = _validate_iso_date(raw.get("cycle_end_date"), "cycle_end_date")
        if date.fromisoformat(end) <= date.fromisoformat(start):
            raise PowerEstimationError(f"observation {index} has cycle_end_date <= cycle_start_date")

        underlying_raw = raw.get("underlying")
        if not isinstance(underlying_raw, str) or not underlying_raw.strip():
            raise PowerEstimationError(f"observation {index} is missing underlying")
        underlying = underlying_raw.strip().upper()

        dep_raw = raw.get("dependence_group")
        if not isinstance(dep_raw, str) or not dep_raw.strip():
            raise PowerEstimationError(f"observation {index} is missing dependence_group")
        dependence_group = dep_raw.strip()

        net_return = raw.get("net_return")
        if not isinstance(net_return, (int, float)) or isinstance(net_return, bool) or not math.isfinite(net_return):
            raise PowerEstimationError(f"observation {index} has invalid net_return")
        net_pnl = raw.get("net_pnl", net_return)
        if not isinstance(net_pnl, (int, float)) or isinstance(net_pnl, bool) or not math.isfinite(net_pnl):
            raise PowerEstimationError(f"observation {index} has invalid net_pnl")

        if cycle_definition.cycle_unit == "calendar_month":
            cycle_id = str(raw.get("calendar_month") or start[:7]).strip()
        else:
            cid_raw = raw.get("cycle_id")
            if not isinstance(cid_raw, str) or not cid_raw.strip():
                raise PowerEstimationError(f"observation {index} is missing cycle_id")
            cycle_id = cid_raw.strip()

        is_complete = raw.get("is_complete", True)
        if not isinstance(is_complete, bool):
            raise PowerEstimationError(f"observation {index} has non-boolean is_complete")
        if not is_complete:
            incomplete_cycles.add(cycle_id)

        overlaps_with = raw.get("overlaps_with", ())
        if isinstance(overlaps_with, str) or not isinstance(overlaps_with, Sequence):
            raise PowerEstimationError(f"observation {index} overlaps_with must be a sequence of cycle IDs")

        grouped_rows[cycle_id].append(
            {
                "cycle_id": cycle_id,
                "cycle_start_date": start,
                "cycle_end_date": end,
                "underlying": underlying,
                "dependence_group": dependence_group,
                "calendar_cycle": str(raw.get("calendar_cycle") or start[:7]).strip(),
                "overlap_group": str(raw.get("overlap_group") or cycle_id).strip(),
                "overlaps_with": {str(item).strip() for item in overlaps_with if str(item).strip()},
                "net_return": float(net_return),
                "net_pnl": float(net_pnl),
            }
        )

    complete_cycles: list[MonthlyCycleRecord] = []
    calendar_by_cycle: dict[str, str] = {}
    dep_by_cycle: dict[str, str] = {}
    explicit_overlap: dict[str, str] = {}
    overlap_edges: dict[str, set[str]] = defaultdict(set)

    for cycle_id in sorted(grouped_rows):
        if cycle_id in incomplete_cycles:
            excluded_reasons.append(f"{cycle_id}:incomplete_cycle")
            continue
        rows = grouped_rows[cycle_id]
        start_date = min(row["cycle_start_date"] for row in rows)
        end_date = max(row["cycle_end_date"] for row in rows)
        dep_groups = sorted({row["dependence_group"] for row in rows})
        calendar_cycles = sorted({row["calendar_cycle"] for row in rows})
        complete_cycles.append(
            MonthlyCycleRecord(
                cycle_id=cycle_id,
                cycle_start_date=start_date,
                cycle_end_date=end_date,
                net_return=sum(row["net_return"] for row in rows),
                net_pnl=sum(row["net_pnl"] for row in rows),
                observation_count=len(rows),
                underlyings=sorted({row["underlying"] for row in rows}),
                is_complete=True,
            )
        )
        calendar_by_cycle[cycle_id] = calendar_cycles[0] if len(calendar_cycles) == 1 else "+".join(calendar_cycles)
        dep_by_cycle[cycle_id] = dep_groups[0] if len(dep_groups) == 1 else "+".join(dep_groups)
        explicit_overlap[cycle_id] = rows[0]["overlap_group"]
        for row in rows:
            if row["overlap_group"] != explicit_overlap[cycle_id]:
                overlap_edges[cycle_id].add(row["overlap_group"])
            overlap_edges[cycle_id].update(row["overlaps_with"])

    complete_cycles.sort(key=lambda item: (item.cycle_end_date, item.cycle_id))
    n_complete = len(complete_cycles)
    if n_complete < 2:
        raise PowerEstimationError("at least two complete portfolio cycles are required")

    ordered_ids = [item.cycle_id for item in complete_cycles]
    merged_overlaps = _merge_overlap_groups(ordered_ids, explicit_overlap, overlap_edges)
    cluster_map = [
        CycleClusterAssignment(
            cycle_id=cid,
            calendar_cycle=calendar_by_cycle[cid],
            overlap_group=merged_overlaps[cid],
            dependence_group=dep_by_cycle[cid],
        )
        for cid in ordered_ids
    ]

    values = [item.net_return for item in complete_cycles]
    s_squared = sample_variance(values)
    iid = s_squared / n_complete
    cr2 = monthly_multiway_cr2_variance(
        values,
        {
            "calendar_cycle": [item.calendar_cycle for item in cluster_map],
            "overlap_group": [item.overlap_group for item in cluster_map],
            "dependence_group": [item.dependence_group for item in cluster_map],
        },
    )

    l_cycles = cycle_definition.block_length_cycles
    rng = random.Random(cycle_definition.seed)
    means_l, _ = _cycle_moving_block_bootstrap(values, l_cycles, rng)
    means_2l, bootstrap_sample_variances = _cycle_moving_block_bootstrap(values, 2 * l_cycles, rng)
    block_l = statistics.variance(means_l)
    block_2l = statistics.variance(means_2l)

    components = VarianceComponents(
        iid=iid,
        cr2_multiway=cr2,
        block_l=block_l,
        block_2l=block_2l,
    )
    v_dep, n_eff_cycles = effective_count_from_variance_components(n_complete, s_squared, components)
    bootstrap_n_eff_cycles = [
        min(
            n_complete,
            math.floor(sample_s2 / max(sample_s2 / n_complete, cr2, block_l, block_2l)),
        )
        for sample_s2 in bootstrap_sample_variances
    ]
    n_eff_lcb95 = sorted(bootstrap_n_eff_cycles)[LCB_INDEX]
    diagnostics = _lag1_diagnostics(values, cluster_map)
    count_basis_met = n_complete >= MIN_COMPLETE_CYCLES and n_eff_lcb95 >= MIN_COMPLETE_CYCLES

    return MonthlyCycleIndependenceArtifact(
        source_cycle_data=source_cycle_data,
        cycle_definition=cycle_definition,
        independence_memo=independence_memo,
        cycles=complete_cycles,
        cluster_map=cluster_map,
        n_raw_observations=len(observations),
        n_complete_cycles=n_complete,
        n_incomplete_excluded=len(incomplete_cycles),
        excluded_reasons=sorted(excluded_reasons),
        diagnostics=diagnostics,
        sample_variance=s_squared,
        variance_components=components,
        v_dep=v_dep,
        n_eff_cycles=n_eff_cycles,
        block_length_cycles=l_cycles,
        seed=cycle_definition.seed,
        n_eff_cycles_lcb95=n_eff_lcb95,
        bootstrap_n_eff_cycles=bootstrap_n_eff_cycles,
        count_basis_met=count_basis_met,
    )


def serialize_monthly_cycles(artifact: MonthlyCycleIndependenceArtifact):
    """Return canonical JCS bytes and SHA-256 identity for monthly cycle evidence."""
    return serialize_artifact(artifact)
