from __future__ import annotations

import unittest

from pearleye.research.episodes import EpisodeInputError, extract_episodes
from pearleye.research.power.contracts import ArtifactReference


TRADE_LIST_REF = ArtifactReference(
    artifact_id="source-trades-episodes",
    sha256="b" * 64,
    media_type="application/json",
    schema_version="2.0",
    uri="d2://run/trades.json",
)


def trade(trade_id, ticker, entry, exit, net_return=0.01):
    return {
        "trade_id": trade_id,
        "ticker": ticker,
        "entry_date": entry,
        "exit_date": exit,
        "net_return": net_return,
    }


class TestEpisodeExtraction(unittest.TestCase):
    def test_same_entry_date_cross_ticker_trades_share_episode(self) -> None:
        artifact = extract_episodes(
            [trade("b", "msft", "2024-01-01", "2024-01-10"), trade("a", "aapl", "2024-01-01", "2024-01-04")],
            TRADE_LIST_REF,
        )
        self.assertEqual(artifact.n_episodes, 1)
        cluster = artifact.clusters[0]
        self.assertEqual(cluster.open_trade_ids_at_entry, ["a", "b"])
        self.assertEqual(cluster.member_trade_ids, ["a", "b"])
        self.assertEqual([item.cluster_id for item in artifact.assignments], [cluster.cluster_id, cluster.cluster_id])

    def test_half_open_exit_date_excludes_old_trade(self) -> None:
        artifact = extract_episodes(
            [trade("old", "aapl", "2024-01-01", "2024-01-02"), trade("new", "msft", "2024-01-02", "2024-01-05")],
            TRADE_LIST_REF,
        )
        self.assertEqual(artifact.n_episodes, 2)
        new_cluster = next(cluster for cluster in artifact.clusters if cluster.entry_date == "2024-01-02")
        self.assertEqual(new_cluster.open_trade_ids_at_entry, ["new"])

    def test_overlapping_cliques_are_not_transitive_components(self) -> None:
        artifact = extract_episodes(
            [
                trade("a", "aapl", "2024-01-01", "2024-01-04"),
                trade("b", "msft", "2024-01-02", "2024-01-03"),
                trade("c", "nvda", "2024-01-03", "2024-01-05"),
            ],
            TRADE_LIST_REF,
        )
        by_date = {cluster.entry_date: cluster for cluster in artifact.clusters}
        self.assertEqual(by_date["2024-01-01"].open_trade_ids_at_entry, ["a"])
        self.assertEqual(by_date["2024-01-02"].open_trade_ids_at_entry, ["a", "b"])
        self.assertEqual(by_date["2024-01-03"].open_trade_ids_at_entry, ["a", "c"])
        self.assertNotIn(["a", "b", "c"], [cluster.open_trade_ids_at_entry for cluster in artifact.clusters])

    def test_each_trade_gets_only_its_entry_episode_assignment(self) -> None:
        artifact = extract_episodes(
            [
                trade("a", "aapl", "2024-01-01", "2024-01-05"),
                trade("b", "msft", "2024-01-02", "2024-01-03"),
                trade("c", "nvda", "2024-01-03", "2024-01-04"),
            ],
            TRADE_LIST_REF,
        )
        self.assertEqual(len(artifact.assignments), 3)
        self.assertEqual({item.trade_id for item in artifact.assignments}, {"a", "b", "c"})
        self.assertEqual(len({item.trade_id for item in artifact.assignments}), 3)
        cluster_by_id = {item.cluster_id: item for item in artifact.clusters}
        assignment_by_trade = {item.trade_id: item.cluster_id for item in artifact.assignments}
        self.assertEqual(cluster_by_id[assignment_by_trade["a"]].open_trade_ids_at_entry, ["a"])
        self.assertEqual(cluster_by_id[assignment_by_trade["b"]].open_trade_ids_at_entry, ["a", "b"])
        self.assertEqual(cluster_by_id[assignment_by_trade["c"]].open_trade_ids_at_entry, ["a", "c"])

    def test_missing_ticker_entry_or_exit_is_rejected(self) -> None:
        valid = trade("a", "aapl", "2024-01-01", "2024-01-03")
        for missing in ("ticker", "entry_date", "exit_date"):
            with self.subTest(missing=missing):
                row = dict(valid)
                del row[missing]
                with self.assertRaises(EpisodeInputError):
                    extract_episodes([row], TRADE_LIST_REF)

    def test_invalid_date_and_nonpositive_interval_are_rejected(self) -> None:
        for row in (
            trade("a", "aapl", "not-a-date", "2024-01-03"),
            trade("a", "aapl", "2024-01-03", "2024-01-03"),
        ):
            with self.subTest(row=row):
                with self.assertRaises(EpisodeInputError):
                    extract_episodes([row], TRADE_LIST_REF)

    def test_duplicate_trade_identity_is_rejected(self) -> None:
        row = trade("same", "aapl", "2024-01-01", "2024-01-03")
        with self.assertRaisesRegex(EpisodeInputError, "duplicate trade identity"):
            extract_episodes([row, dict(row)], TRADE_LIST_REF)

    def test_row_order_does_not_change_artifact(self) -> None:
        rows = [
            trade("a", "aapl", "2024-01-01", "2024-01-05"),
            trade("b", "msft", "2024-01-02", "2024-01-04"),
            trade("c", "nvda", "2024-01-03", "2024-01-06"),
        ]
        forward = extract_episodes(rows, TRADE_LIST_REF)
        reverse = extract_episodes(list(reversed(rows)), TRADE_LIST_REF)
        self.assertEqual(forward, reverse)


if __name__ == "__main__":
    unittest.main()
