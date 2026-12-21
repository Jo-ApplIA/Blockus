from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import auto_learning

def test_teach_and_reload(tmp_path, monkeypatch):
    path = tmp_path / "learned.json"
    monkeypatch.setenv("BLOCKUS_LEARNED_LANGUAGES", str(path))
    result = auto_learning.teach("ZedLang", "Les blocs utilisent =>", "x => y")
    assert result["ok"] and result["facts"] == 1
    saved = auto_learning.get("ZedLang")
    assert saved["ok"] and saved["examples"] == ["x => y"]

def test_multiple_facts(tmp_path, monkeypatch):
    monkeypatch.setenv("BLOCKUS_LEARNED_LANGUAGES", str(tmp_path / "learned.json"))
    auto_learning.teach("ZedLang", "Les fonctions commencent par fn")
    auto_learning.teach("ZedLang", "Les commentaires commencent par ##")
    saved = auto_learning.lesson("ZedLang")
    assert len(saved["facts"]) == 2

def test_unknown_language(tmp_path, monkeypatch):
    monkeypatch.setenv("BLOCKUS_LEARNED_LANGUAGES", str(tmp_path / "learned.json"))
    assert not auto_learning.get("unknown")["ok"]
