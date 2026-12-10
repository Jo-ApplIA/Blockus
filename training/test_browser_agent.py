"""Browser policy tests: no real browser required."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import browser_agent

def test_policy_requires_allowlist():
    p=browser_agent.BrowserPolicy(("example.com",))
    assert p.url_allowed("https://example.com/game")
    assert p.url_allowed("https://sub.example.com/page")
    assert not p.url_allowed("https://evil-example.com")
    assert not p.url_allowed("file:///tmp/x")

def test_sensitive_field_is_rejected():
    class First:
        def get_attribute(self,k): return {"type":"password","name":"password"}.get(k)
    class Locator:
        first=First()
    class P:
        def locator(self,s): return Locator()
    try:
        browser_agent.assert_field_safe(P(),"#password")
        assert False
    except browser_agent.BrowserPolicyError:
        pass

def test_disabled_without_env(monkeypatch):
    monkeypatch.delenv("BLOCKUS_BROWSER",raising=False)
    monkeypatch.delenv("BLOCKUS_BROWSER_ALLOWED_DOMAINS",raising=False)
    assert "navigateur désactivé" in browser_agent.executer_navigateur("snapshot")

def test_unknown_command_is_rejected():
    assert "commande navigateur inconnue" in browser_agent.executer_navigateur("hack robots")
