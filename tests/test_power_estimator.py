from __future__ import annotations

import unittest
from datetime import date, timedelta

from pearleye.research.episodes import extract_episodes
from pearleye.research.power.contracts import ArtifactReference, VarianceComponents, serialize_artifact
from pearleye.research.power.estimator import (
    BOOTSTRAP_REPLICATES,
    PowerEstimationError,
    effective_count_from_variance_components,
    estimate_effective_episodes,
    multiway_cr2_variance,
)


TRADE_LIST_REF = ArtifactReference(
    artifact_id="source-trades-estimator",
    sha256="c" * 64,
    media_type="application/json",
    schema_version="2.0",
    uri="d2://run/estimator-trades.json",
)


class TestEffectiveEpisodeEstimator(unittest.TestCase):
    def test_ag015_known_answer_variance_maximum_and_effective_count(self) -> None:
        components = VarianceComponents(
            iid=0.005,
            cr2_multiway=0.0125,
            block_l=0.010,
            block_2l=0.020,
        )
        v_dep, n_eff = effective_count_from_variance_components(200, 1.0, components)
        self.assertEqual(v_dep, 0.020)
        self.assertEqual(n_eff, 50)

    def test_no_required_variance_component_can_be_omitted(self) -> None:
        with self.assertRaisesRegex(PowerEstimationError, "incomplete"):
            effective_count_from_variance_components(
                200,
                1.0,
                {"iid": 0.005, "cr2_multiway": 0.0125, "block_l": 0.01},
            )

    def test_multiway_cr2_requires_episode_ticker_and_week(self) -> None:
        with self.assertRaisesRegex(PowerEstimationError, "exactly episode"):
            multiway_cr2_variance([0.1, 0.2], {"episode": ["a", "b"], "ticker": ["x", "y"]})

    def test_seeded_estimator_outputs_all_replicates_reproducibly(self) -> None:
        rows = []
        first = date(2020, 1, 1)
        for index in range(120):
            entry = first + timedelta(days=index * 3)
            exit_date = entry + timedelta(days=2)
            rows.append(
                {
                    "trade_id": f"t{index:03d}",
                    "ticker": f"T{index % 7:02d}",
                    "entry_date": entry.isoformat(),
                    "exit_date": exit_date.isoformat(),
                    "net_return": 0.002 * ((index % 11) - 5) + 0.0001 * index,
                }
            )
        groups = extract_episodes(rows, TRADE_LIST_REF)
        groups_serialized = serialize_artifact(groups)
        groups_ref = groups_serialized.reference("d2://run/episode-groups.json")
        estimate_a = estimate_effective_episodes(groups, groups_ref, block_length_days=28, seed=37)
        estimate_b = estimate_effective_episodes(groups, groups_ref, block_length_days=28, seed=37)
        self.assertEqual(BOOTSTRAP_REPLICATES, 10_000)
        self.assertEqual(len(estimate_a.bootstrap_mean_l), 10_000)
        self.assertEqual(len(estimate_a.bootstrap_mean_2l), 10_000)
        self.assertEqual(len(estimate_a.bootstrap_n_eff), 10_000)
        self.assertEqual(estimate_a, estimate_b)
        self.assertEqual(estimate_a.v_dep, max(
            estimate_a.variance_components.iid,
            estimate_a.variance_components.cr2_multiway,
            estimate_a.variance_components.block_l,
            estimate_a.variance_components.block_2l,
        ))

    def test_unidentified_cr2_fails_closed(self) -> None:
        with self.assertRaisesRegex(PowerEstimationError, "fewer than two clusters"):
            multiway_cr2_variance(
                [0.1, 0.2, 0.4],
                {
                    "episode": ["one", "one", "one"],
                    "ticker": ["one", "one", "one"],
                    "entry_week": ["one", "one", "one"],
                },
            )


if __name__ == "__main__":
    unittest.main()
