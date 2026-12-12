"""Tests du garde anti-triche GitHub (réseau simulé)."""

import base64
import json
import sys
import pathlib
from urllib.error import HTTPError

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import github_anticheat  # noqa: E402


class _Response:
    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self):
        return self.payload


def _json_bytes(obj):
    return json.dumps(obj).encode("utf-8")


def test_disabled_outside_beta(monkeypatch):
    monkeypatch.delenv("BLOCKUS_BETA", raising=False)
    monkeypatch.delenv("BLOCKUS_ANTICHEAT", raising=False)
    assert github_anticheat.contexte("aide-moi avec mon exercice") == ""


def test_github_scan_ne_leaks_never_answer_key(monkeypatch):
    monkeypatch.setenv("BLOCKUS_BETA", "1")
    monkeypatch.setenv("BLOCKUS_ANTICHEAT", "1")
    github_anticheat._CACHE.clear()

    source = (
        "def exercice():\n"
        "    question = '2x + 6 = 14'\n"
        "    answer_key = 'DO_NOT_LEAK_THIS'\n"
        "    return question\n"
    )
    tree = {
        "sha": "abc123",
        "tree": [{"path": "src/devoir.py", "type": "blob"}],
    }

    def fake_open(req, timeout=0):
        url = req.full_url
        if "/repos/lecodeurdu33/applia" in url and url.endswith("/git/trees/main?recursive=1"):
            return _Response(_json_bytes(tree))
        if "/repos/lecodeurdu33/applia" in url and "/contents/src/devoir.py" in url:
            payload = {
                "encoding": "base64",
                "content": base64.b64encode(source.encode()).decode(),
            }
            return _Response(_json_bytes(payload))
        raise AssertionError(f"URL inattendue: {url}")

    monkeypatch.setattr(github_anticheat.urllib.request, "urlopen", fake_open)

    note = github_anticheat.contexte("aide-moi avec mon exercice : 2x + 6 = 14")
    assert "Anti-triche GitHub" in note
    assert "potentiellement lié au contenu du dépôt" in note
    assert "corrigé" in note
    assert "DO_NOT_LEAK_THIS" not in note
    assert "answer_key" not in note


def test_unavailable_repo_keeps_local_coaching(monkeypatch):
    monkeypatch.setenv("BLOCKUS_BETA", "1")
    monkeypatch.setenv("BLOCKUS_ANTICHEAT", "1")
    github_anticheat._CACHE.clear()

    def failing_open(req, timeout=0):
        raise HTTPError(req.full_url, 404, "Not Found", hdrs=None, fp=None)

    monkeypatch.setattr(github_anticheat.urllib.request, "urlopen", failing_open)

    note = github_anticheat.contexte("fais mon exercice")
    assert "indisponible" in note
    assert "ne donne quand même jamais la réponse finale" in note
