"""Variance-ratio effective episode estimator from AG-013 §3 / v1.1."""

from __future__ import annotations

import itertools
import math
import random
import statistics
from collections import defaultdict
from datetime import date, timedelta
from typing import Mapping, Sequence

from pearleye.research.power.contracts import (
    ArtifactReference,
    EffectiveEpisodeEstimateArtifact,
    EpisodeGroupsArtifact,
    VarianceComponents,
    serialize_artifact,
)


BOOTSTRAP_REPLICATES = 10_000
LCB_INDEX = 499  # nearest-rank empirical 5th percentile of 10,000 samples
REQUIRED_CLUSTER_DIMENSIONS = ("episode", "ticker", "entry_week")


class PowerEstimationError(ValueError):
    """The requested estimate is underidentified or not reproducible."""


def sample_variance(values: Sequence[float]) -> float:
    if len(values) < 2:
        raise PowerEstimationError("at least two observations are required")
    variance = statistics.variance(values)
    if not math.isfinite(variance) or variance <= 0:
        raise PowerEstimationError("sample variance must be finite and positive")
    return variance


def effective_count_from_variance_components(
    n_raw: int,
    s_squared: float,
    components: VarianceComponents | Mapping[str, float],
) -> tuple[float, int]:
    """Apply the complete four-component maximum and exact n_eff formula."""
    if isinstance(components, VarianceComponents):
        values = {
            "iid": components.iid,
            "cr2_multiway": components.cr2_multiway,
            "block_l": components.block_l,
            "block_2l": components.block_2l,
        }
    else:
        required = {"iid", "cr2_multiway", "block_l", "block_2l"}
        if set(components) != required:
            missing = sorted(required - set(components))
            extra = sorted(set(components) - required)
            raise PowerEstimationError(f"variance components incomplete; missing={missing}, extra={extra}")
        values = dict(components)
    if n_raw < 2 or not math.isfinite(s_squared) or s_squared <= 0:
        raise PowerEstimationError("n_raw must be >= 2 and s² must be finite and positive")
    for name, value in values.items():
        if not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0:
            raise PowerEstimationError(f"required variance component {name} must be finite and positive")
    v_dep = max(values.values())
    n_eff = min(n_raw, math.floor(s_squared / v_dep))
    return v_dep, n_eff


def _cr2_partition_variance(values: Sequence[float], labels: Sequence[object]) -> float:
    n = len(values)
    groups: dict[object, list[int]] = defaultdict(list)
    for index, label in enumerate(labels):
        groups[label].append(index)
    if len(groups) < 2:
        raise PowerEstimationError("CR2 covariance is underidentified: fewer than two clusters")
    mean = statistics.mean(values)
    total = 0.0
    for indexes in groups.values():
        cluster_size = len(indexes)
        leverage = cluster_size / n
        if leverage >= 1.0:
            raise PowerEstimationError("CR2 cluster has unit leverage")
        adjusted_score = sum(values[index] - mean for index in indexes) / math.sqrt(1.0 - leverage)
        total += adjusted_score * adjusted_score
    variance = total / (n * n)
    if not math.isfinite(variance) or variance <= 0:
        raise PowerEstimationError("CR2 cluster covariance is non-finite or non-positive")
    return variance


def multiway_cr2_variance(values: Sequence[float], dimensions: Mapping[str, Sequence[str]]) -> float:
    """Three-way CR2 covariance with inclusion-exclusion intersections.

    Each observation has exactly one label per dimension. The v1.1 episode
    label is the maximal simultaneous set at that trade's entry; overlapping
    sets later in the trade's life enter through the moving-block bootstrap.
    """
    if set(dimensions) != set(REQUIRED_CLUSTER_DIMENSIONS):
        raise PowerEstimationError(
            "CR2 requires exactly episode, ticker, and entry_week cluster dimensions"
        )
    n = len(values)
    if n < 2 or any(len(labels) != n for labels in dimensions.values()):
        raise PowerEstimationError("every CR2 cluster dimension must cover every observation")
    if any(not label for labels in dimensions.values() for label in labels):
        raise PowerEstimationError("CR2 cluster labels cannot be empty")

    variance = 0.0
    names = REQUIRED_CLUSTER_DIMENSIONS
    for subset_size in range(1, len(names) + 1):
        sign = 1.0 if subset_size % 2 else -1.0
        for subset in itertools.combinations(names, subset_size):
            labels = [tuple(dimensions[name][i] for name in subset) for i in range(n)]
            variance += sign * _cr2_partition_variance(values, labels)
    if not math.isfinite(variance) or variance <= 0:
        raise PowerEstimationError("multiway CR2 inclusion-exclusion variance is non-finite or non-positive")
    return variance


def _block_index_sets(entry_dates: Sequence[date], block_days: int) -> list[list[int]]:
    first = min(entry_dates)
    last = max(entry_dates)
    span_days = (last - first).days + 1
    if span_days < 2 * block_days:
        raise PowerEstimationError(
            f"block bootstrap is underidentified at {block_days} days: fewer than two full blocks"
        )
    indexes_by_date: dict[date, list[int]] = defaultdict(list)
    for index, entry_date in enumerate(entry_dates):
        indexes_by_date[entry_date].append(index)
    starts = range((last - timedelta(days=block_days - 1) - first).days + 1)
    windows: list[list[int]] = []
    for offset in starts:
        start = first + timedelta(days=offset)
        end_exclusive = start + timedelta(days=block_days)
        window = [
            index
            for observed_date, indexes in indexes_by_date.items()
            if start <= observed_date < end_exclusive
            for index in indexes
        ]
        if window:
            windows.append(window)
    if len(windows) < 2:
        raise PowerEstimationError(f"block bootstrap has fewer than two nonempty windows at {block_days} days")
    return windows


def _moving_block_bootstrap(
    values: Sequence[float],
    entry_dates: Sequence[date],
    block_days: int,
    rng: random.Random,
) -> tuple[list[float], list[float]]:
    windows = _block_index_sets(entry_dates, block_days)
    means: list[float] = []
    sample_variances: list[float] = []
    for _ in range(BOOTSTRAP_REPLICATES):
        sample_indexes: list[int] = []
        attempts = 0
        while len(sample_indexes) < len(values):
            sample_indexes.extend(rng.choice(windows))
            attempts += 1
            if attempts > len(values) * 20:
                raise PowerEstimationError("moving-block bootstrap could not draw enough observations")
        sample = [values[index] for index in sample_indexes[:len(values)]]
        means.append(statistics.mean(sample))
        sample_variances.append(statistics.variance(sample))
    return means, sample_variances


def estimate_effective_episodes(
    episode_groups: EpisodeGroupsArtifact,
    episode_artifact_reference: ArtifactReference,
    *,
    block_length_days: int,
    seed: int,
) -> EffectiveEpisodeEstimateArtifact:
    """Compute AG-013 §3 variance components and 10,000 seeded block draws."""
    if block_length_days < 28:
        raise PowerEstimationError("L must be at least one calendar month (28 days)")
    if seed < 0:
        raise PowerEstimationError("bootstrap seed must be nonnegative")
    serialized_groups = serialize_artifact(episode_groups)
    if episode_artifact_reference.sha256 != serialized_groups.sha256:
        raise PowerEstimationError("episode artifact reference hash does not match its canonical content")
    if episode_artifact_reference.artifact_id != serialized_groups.artifact_id:
        raise PowerEstimationError("episode artifact reference ID does not match its canonical content")
    if episode_artifact_reference.schema_version != episode_groups.schema_version:
        raise PowerEstimationError("episode artifact reference schema version mismatch")

    trades = episode_groups.trades
    if len(trades) < 2:
        raise PowerEstimationError("at least two eligible trades are required")
    assignment_by_trade = {item.trade_id: item.cluster_id for item in episode_groups.assignments}
    ordered_trades = sorted(trades, key=lambda item: (item.entry_date, item.trade_id))
    values = [trade.net_return for trade in ordered_trades]
    entry_dates = [date.fromisoformat(trade.entry_date) for trade in ordered_trades]
    dimensions = {
        "episode": [assignment_by_trade[trade.trade_id] for trade in ordered_trades],
        "ticker": [trade.ticker for trade in ordered_trades],
        "entry_week": [
            f"{day.isocalendar()[0]:04d}-W{day.isocalendar()[1]:02d}"
            for day in entry_dates
        ],
    }
    s_squared = sample_variance(values)
    iid = s_squared / len(values)
    cr2 = multiway_cr2_variance(values, dimensions)

    rng = random.Random(seed)
    means_l, _ = _moving_block_bootstrap(values, entry_dates, block_length_days, rng)
    means_2l, bootstrap_sample_variances = _moving_block_bootstrap(
        values, entry_dates, 2 * block_length_days, rng
    )
    block_l = statistics.variance(means_l)
    block_2l = statistics.variance(means_2l)
    components = VarianceComponents(
        iid=iid,
        cr2_multiway=cr2,
        block_l=block_l,
        block_2l=block_2l,
    )
    v_dep, n_eff = effective_count_from_variance_components(len(values), s_squared, components)
    bootstrap_n_eff = [
        min(
            len(values),
            math.floor(
                sample_s2 / max(
                    sample_s2 / len(values),
                    cr2,
                    block_l,
                    block_2l,
                )
            ),
        )
        for sample_s2 in bootstrap_sample_variances
    ]
    n_eff_lcb95 = sorted(bootstrap_n_eff)[LCB_INDEX]
    return EffectiveEpisodeEstimateArtifact(
        source_episode_groups=episode_artifact_reference,
        source_trade_list=episode_groups.source_trade_list,
        n_raw=len(values),
        sample_variance=s_squared,
        variance_components=components,
        v_dep=v_dep,
        n_eff=n_eff,
        block_length_days=block_length_days,
        seed=seed,
        bootstrap_replicates=BOOTSTRAP_REPLICATES,
        n_eff_lcb95=n_eff_lcb95,
        bootstrap_mean_l=means_l,
        bootstrap_mean_2l=means_2l,
        bootstrap_n_eff=bootstrap_n_eff,
    )
