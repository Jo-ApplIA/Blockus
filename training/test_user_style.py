from pathlib import Path
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import user_style


def test_reuses_only_allowlisted_expressions():
    rule = user_style.build_rule(
        "student-1", "Wesh, hein ? En vrai c'est grave !",
        beta_mode=True, is_enabled=True,
    )
    assert "wesh" in rule.lower()
    assert "hein" in rule.lower()
    assert "en vrai" in rule.lower()
    assert "grave" in rule.lower()
    assert "au maximum une" in rule


def test_style_is_isolated_per_user(tmp_path, monkeypatch):
    monkeypatch.setenv("BLOCKUS_STYLE_PATH", str(tmp_path / "styles.json"))
    user_style.build_rule("alice", "wesh, hein ?", beta_mode=True)
    user_style.build_rule("bob", "bonjour, merci", beta_mode=True)
    alice = user_style.profile_summary("alice")
    bob = user_style.profile_summary("bob")
    assert set(alice["expressions"]) == {"wesh", "hein"}
    assert bob["expressions"] == {}


def test_file_contains_no_raw_messages_or_user_ids(tmp_path, monkeypatch):
    path = tmp_path / "styles.json"
    monkeypatch.setenv("BLOCKUS_STYLE_PATH", str(path))
    user_style.build_rule("private-account-id", "wesh, j'aime bien le code", beta_mode=True)
    stored = path.read_text(encoding="utf-8")
    assert "private-account-id" not in stored
    assert "j'aime bien le code" not in stored
    assert "wesh" in stored
    data = json.loads(stored)
    assert len(data["profiles"]) == 1


def test_beta_gate_and_opt_out():
    assert user_style.build_rule("x", "wesh", beta_mode=False) == ""
    assert user_style.build_rule("x", "wesh", beta_mode=True, is_enabled=False) == ""
    assert user_style.enabled(False) is False


def test_no_profile_when_no_expression_is_seen(tmp_path, monkeypatch):
    monkeypatch.setenv("BLOCKUS_STYLE_PATH", str(tmp_path / "styles.json"))
    assert user_style.build_rule("student", "Bonjour, peux-tu m'aider ?", beta_mode=True) == ""
    assert user_style.profile_summary("student")["turns"] == 0


def test_repeated_observations_increase_aggregate_count(tmp_path, monkeypatch):
    monkeypatch.setenv("BLOCKUS_STYLE_PATH", str(tmp_path / "styles.json"))
    user_style.build_rule("student", "wesh", beta_mode=True)
    user_style.build_rule("student", "wesh, grave", beta_mode=True)
    summary = user_style.profile_summary("student")
    assert summary["expressions"]["wesh"] == 2
    assert summary["expressions"]["grave"] == 1


def test_disabled_by_environment(tmp_path, monkeypatch):
    monkeypatch.setenv("BLOCKUS_USER_STYLE", "0")
    assert user_style.enabled(True) is False
