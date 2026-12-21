"""Beta auto-learning for programming languages taught by the user.

This is persistent knowledge/RAG, not weight training. Blockus never rewrites its
model weights automatically. It stores user-provided language facts and examples,
then retrieves them in later conversations.
"""
from __future__ import annotations
import json, os, tempfile
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PATH = ROOT / "data" / "learned_languages.json"
MAX_LANGUAGES = 100
MAX_FACTS = 200
MAX_TEXT = 4000

def _path():
    return Path(os.getenv("BLOCKUS_LEARNED_LANGUAGES", str(DEFAULT_PATH)))

def _load():
    try:
        data = json.loads(_path().read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {"version": 1, "languages": {}}
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return {"version": 1, "languages": {}}

def _save(data):
    path = _path()
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".learned-", suffix=".json", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(data, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
        os.replace(tmp, path)
    finally:
        try: os.unlink(tmp)
        except FileNotFoundError: pass

def _norm(name):
    return " ".join((name or "").strip().lower().split())[:80]

def teach(language, fact, example=""):
    name, fact, example = _norm(language), (fact or "").strip(), (example or "").strip()
    if not name: raise ValueError("nom de langage manquant")
    if not fact: raise ValueError("règle ou connaissance manquante")
    if len(fact) > MAX_TEXT or len(example) > MAX_TEXT: raise ValueError("leçon trop longue")
    data = _load()
    languages = data.setdefault("languages", {})
    if name not in languages and len(languages) >= MAX_LANGUAGES:
        raise ValueError("limite de langages appris atteinte")
    entry = languages.setdefault(name, {"facts": [], "examples": [], "verified_facts": 0,
                                        "created_at": datetime.now(timezone.utc).isoformat()})
    if fact not in entry["facts"]:
        entry["facts"] = (entry["facts"] + [fact])[-MAX_FACTS:]
    if example and example not in entry["examples"]:
        entry["examples"] = (entry["examples"] + [example])[-MAX_FACTS:]
    entry["updated_at"] = datetime.now(timezone.utc).isoformat()
    _save(data)
    return {"ok": True, "language": name, "facts": len(entry["facts"]),
            "examples": len(entry["examples"]), "message": "Connaissance enregistrée pour les prochaines conversations."}

def get(language=""):
    data = _load()
    if language:
        name = _norm(language)
        entry = data.get("languages", {}).get(name)
        if not entry: return {"ok": False, "language": name, "message": "Aucune connaissance personnalisée."}
        return {"ok": True, "language": name, **entry}
    names = sorted(data.get("languages", {}).keys())
    return {"ok": True, "languages": names, "count": len(names)}

def lesson(language):
    result = get(language)
    if not result.get("ok"): return result
    return {"ok": True, "language": result["language"], "facts": result.get("facts", [])[-20:],
            "examples": result.get("examples", [])[-10:], "verified_facts": result.get("verified_facts", 0),
            "message": "Ces connaissances viennent de l'utilisateur et sont réutilisables."}
