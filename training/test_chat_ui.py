from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
CHAT = ROOT / "web" / "chat.html"
CSS = ROOT / "web" / "ui.css"
FEATURES = ROOT / "config" / "features.json"


def test_generated_code_has_copy_and_download_actions():
    html = CHAT.read_text(encoding="utf-8")
    assert "function copyCode" in html
    assert "function downloadCode" in html
    assert "📋 Copier" in html
    assert "⬇️ Télécharger" in html
    assert "code-block" in html


def test_execution_panel_is_collapsed_by_default():
    html = CHAT.read_text(encoding="utf-8")
    assert '<details class="execution-details" id="execution-card">' in html
    assert "<summary>" in html
    assert 'id="execution-status"' in html
    section = html.split('<details class="execution-details"', 1)[1].split("</details>", 1)[0]
    assert " open" not in section


def test_execution_ui_disclaims_private_reasoning():
    html = CHAT.read_text(encoding="utf-8")
    assert "Aucune pensée privée du modèle" in html


def test_feature_is_public_for_all():
    data = json.loads(FEATURES.read_text(encoding="utf-8"))
    feature = data["features"]["executionCodeInspector"]
    assert feature["betaOnly"] is False
    assert feature["publishedToAll"] is True
    assert CSS.exists()
