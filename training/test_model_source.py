from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]


def test_runtime_model_loading_is_local_only():
    source = (ROOT / "training" / "serve_local.py").read_text(encoding="utf-8")
    assert "from_pretrained" not in source
    assert "huggingface.co" not in source


def test_windows_launcher_has_no_huggingface_model_url():
    source = (ROOT / "local" / "blockus_windows.py").read_text(encoding="utf-8")
    assert "huggingface.co" not in source


def test_vendored_model_feature_is_public_for_all():
    features = json.loads((ROOT / "config" / "features.json").read_text(encoding="utf-8"))
    item = features["features"]["githubVendoredModel"]
    assert item["betaOnly"] is False
    assert item["publishedToAll"] is True
    assert "modeles/" in item["files"]


def test_lfs_rules_track_gguf():
    attrs = (ROOT / ".gitattributes").read_text(encoding="utf-8")
    assert "*.gguf filter=lfs diff=lfs merge=lfs -text" in attrs


def test_runtime_requirements_have_no_huggingface_client():
    requirements = (ROOT / "requirements.txt").read_text(encoding="utf-8")
    assert "huggingface_hub" not in requirements
