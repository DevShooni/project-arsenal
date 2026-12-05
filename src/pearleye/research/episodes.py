"""Deterministic Ruler v2 entry-episode extraction for Stage 0 evidence."""

from __future__ import annotations

from datetime import date
from typing import Mapping, Sequence

from pydantic import ValidationError

from pearleye.research.power.contracts import (
    ArtifactReference,
    EpisodeCluster,
    EpisodeGroupsArtifact,
    TradeEpisodeAssignment,
    TradeRecord,
    entry_episode_cluster_id,
)


class EpisodeInputError(ValueError):
    """The supplied trade list cannot be assigned reproducibly to episodes."""


def _trade_record(row: TradeRecord | Mapping[str, object]) -> TradeRecord:
    if isinstance(row, TradeRecord):
        return row
    if not isinstance(row, Mapping):
        raise EpisodeInputError("each trade row must be a mapping or TradeRecord")
    missing = {"trade_id", "ticker", "entry_date", "exit_date", "net_return"} - set(row)
    if missing:
        raise EpisodeInputError(f"trade row is missing required fields: {', '.join(sorted(missing))}")
    normalized = dict(row)
    ticker = normalized.get("ticker")
    if isinstance(ticker, str):
        normalized["ticker"] = ticker.strip().upper()
    try:
        return TradeRecord.model_validate(normalized)
    except ValidationError as exc:
        raise EpisodeInputError(f"invalid trade row: {exc}") from exc


def extract_episodes(
    trades: Sequence[TradeRecord | Mapping[str, object]],
    source_trade_list: ArtifactReference,
) -> EpisodeGroupsArtifact:
    """Build the v1.1 one-entry-cluster-per-trade episode map.

    Each distinct trade entry date defines its maximal simultaneous open set
    using half-open [entry_date, exit_date) intervals. A trade's CR2 cluster
    is the set at its own entry; other overlapping sets during its life remain
    represented in the source rows and are handled by the moving-block method.
    """
    if not trades:
        raise EpisodeInputError("trade list must contain at least one eligible observation")

    normalized = [_trade_record(row) for row in trades]
    trade_ids = [trade.trade_id for trade in normalized]
    if len(set(trade_ids)) != len(trade_ids):
        duplicates = sorted({item for item in trade_ids if trade_ids.count(item) > 1})
        raise EpisodeInputError(f"duplicate trade identity: {', '.join(duplicates)}")
    normalized.sort(key=lambda trade: trade.trade_id)

    clusters: list[EpisodeCluster] = []
    assignment_by_trade: dict[str, str] = {}
    dates = sorted({trade.entry_date for trade in normalized})
    for entry_date in dates:
        day = date.fromisoformat(entry_date)
        open_trades = [
            trade
            for trade in normalized
            if date.fromisoformat(trade.entry_date) <= day < date.fromisoformat(trade.exit_date)
        ]
        open_ids = sorted(trade.trade_id for trade in open_trades)
        entry_members = sorted(trade.trade_id for trade in normalized if trade.entry_date == entry_date)
        cluster_id = entry_episode_cluster_id(entry_date, open_ids)
        cluster = EpisodeCluster(
            cluster_id=cluster_id,
            entry_date=entry_date,
            exit_date_exclusive=min(trade.exit_date for trade in open_trades),
            member_trade_ids=entry_members,
            open_trade_ids_at_entry=open_ids,
        )
        clusters.append(cluster)
        for trade_id in entry_members:
            assignment_by_trade[trade_id] = cluster_id

    assignments = [
        TradeEpisodeAssignment(trade_id=trade_id, cluster_id=assignment_by_trade[trade_id])
        for trade_id in sorted(assignment_by_trade)
    ]
    return EpisodeGroupsArtifact(
        source_trade_list=source_trade_list,
        trades=normalized,
        clusters=clusters,
        assignments=assignments,
        n_raw=len(normalized),
        n_episodes=len(clusters),
    )
