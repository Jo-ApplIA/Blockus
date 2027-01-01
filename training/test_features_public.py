"""Guard that every Blockus feature is published for all users."""

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_all_features_are_public_for_all():
    data = json.loads((ROOT / "config" / "features.json").read_text(encoding="utf-8"))
    features = data["features"]
    assert features
    for name, feature in features.items():
        assert feature.get("enabled") is True, name
        assert feature.get("betaOnly") is False, name
        assert feature.get("publishedToAll") is True, name
