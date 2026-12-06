from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path

from pydantic import ValidationError

from pearleye.research.episodes import extract_episodes
from pearleye.research.power.contracts import (
    ArtifactReference,
    D2ArtifactManifest,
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


ROOT = Path(__file__).resolve().parents[1]
SCHEMAS = Path("src/pearleye/research/power/schemas")
TRADE_LIST_REF = ArtifactReference(
    artifact_id="source-trades-001",
    sha256="a" * 64,
    media_type="application/json",
    schema_version="2.0",
    uri="d2://run/source-trades-001.json",
)


def _episode_artifact() -> EpisodeGroupsArtifact:
    return extract_episodes(
        [
            {"trade_id": "t1", "ticker": "aapl", "entry_date": "2024-01-01", "exit_date": "2024-02-01", "net_return": 0.125},
            {"trade_id": "t2", "ticker": "msft", "entry_date": "2024-01-01", "exit_date": "2024-01-20", "net_return": -0.025},
        ],
        TRADE_LIST_REF,
    )


class TestPowerContracts(unittest.TestCase):
    def test_jcs_bytes_and_fixed_sha256(self) -> None:
        value = {"z": "π", "a": 1}
        encoded = canonical_json_bytes(value)
        self.assertEqual(encoded, b'{"a":1,"z":"\xcf\x80"}')
        self.assertEqual(
            hashlib.sha256(encoded).hexdigest(),
            "255bfca5314e73d032527708607317b91629013a1b2a158a0b9a0883d92ea983",
        )

    def test_jcs_normalizes_numeric_forms_and_fixed_sha256(self) -> None:
        encoded = canonical_json_bytes({"zero": -0.0, "n": 1.0, "small": 1e-7, "high": 1e21})
        self.assertEqual(encoded, b'{"high":1e+21,"n":1,"small":1e-7,"zero":0}')
        self.assertEqual(
            hashlib.sha256(encoded).hexdigest(),
            "42fc3635fbd94c1f258655f886c03b9f8f341b06fd0bf1e7df3d6d72727b29bc",
        )

    def test_episode_artifact_round_trip_and_schema(self) -> None:
        artifact = _episode_artifact()
        serialized = serialize_artifact(artifact)
        restored = validate_artifact_bytes(
            serialized.content,
            EpisodeGroupsArtifact,
            serialized.sha256,
            expected_schema_version="1.0",
        )
        self.assertEqual(restored, artifact)
        schema = json.loads((ROOT / SCHEMAS / "episode_groups.v1.0.schema.json").read_text())
        self.assertEqual(schema, EpisodeGroupsArtifact.model_json_schema())

    def test_all_versioned_schemas_match_contract_models(self) -> None:
        cases = {
            "episode_groups.v1.0.schema.json": EpisodeGroupsArtifact,
            "effective_episode_estimate.v1.0.schema.json": EffectiveEpisodeEstimateArtifact,
            "monthly_cycle_independence.v1.0.schema.json": MonthlyCycleIndependenceArtifact,
            "monthly_tail_bound.v1.0.schema.json": MonthlyTailBoundArtifact,
            "power_manifest.v1.0.schema.json": PowerManifestArtifact,
            "power_status.v1.0.schema.json": PowerStatusArtifact,
            "d2_artifact_manifest.v1.0.schema.json": D2ArtifactManifest,
        }
        for filename, model_type in cases.items():
            with self.subTest(filename=filename):
                schema = json.loads((ROOT / SCHEMAS / filename).read_text())
                self.assertEqual(schema, model_type.model_json_schema())

    def test_noncanonical_float_form_is_rejected(self) -> None:
        serialized = serialize_artifact(_episode_artifact())
        noncanonical = serialized.content.replace(b'"net_return":0.125', b'"net_return":0.1250')
        self.assertNotEqual(noncanonical, serialized.content)
        with self.assertRaisesRegex(ValueError, "not canonical"):
            validate_artifact_bytes(noncanonical, EpisodeGroupsArtifact, hashlib.sha256(noncanonical).hexdigest())

    def test_extra_field_is_rejected(self) -> None:
        payload = json.loads(serialize_artifact(_episode_artifact()).content)
        payload["unregistered_field"] = "no"
        content = canonical_json_bytes(payload)
        with self.assertRaises(ValidationError):
            validate_artifact_bytes(content, EpisodeGroupsArtifact, hashlib.sha256(content).hexdigest())

    def test_schema_version_mismatch_is_rejected(self) -> None:
        payload = json.loads(serialize_artifact(_episode_artifact()).content)
        payload["schema_version"] = "9.9"
        content = canonical_json_bytes(payload)
        with self.assertRaises(ValidationError):
            validate_artifact_bytes(content, EpisodeGroupsArtifact, hashlib.sha256(content).hexdigest())

    def test_modified_content_under_original_hash_is_rejected(self) -> None:
        serialized = serialize_artifact(_episode_artifact())
        modified = serialized.content.replace(b'"n_raw":2', b'"n_raw":3')
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            validate_artifact_bytes(modified, EpisodeGroupsArtifact, serialized.sha256)

    def test_power_status_defaults_to_not_verified(self) -> None:
        status = PowerStatusArtifact()
        self.assertEqual(status.status, PowerBasisStatus.NOT_VERIFIED)


if __name__ == "__main__":
    unittest.main()
