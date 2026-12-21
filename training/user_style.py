"""Lightweight, opt-in style adaptation for Blockus.

Only a small allow-list of harmless conversational markers is counted. No user
messages, names, IDs, typos or free-form expressions are stored. Profiles are
isolated by a one-way hash of metadata.user_id and can be disabled per request.
"""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
import threading
import unicodedata

MAX_PROFILES = 5000
MAX_TEXT_CHARS = 4000
MAX_EXPRESSION_COUNT = 100
MAX_EXPRESSIONS_IN_PROMPT = 4

# Deliberately allow-list harmless, common phrases only. Never learn insults,
# slurs, intimate nicknames, personal details or arbitrary quoted text.
EXPRESSIONS = (
    "wesh", "hein", "bah", "ouais", "grave", "en vrai", "du coup",
    "genre", "vas-y", "franchement", "carrément", "mdr", "jsp", "stp",
    "ça marche", "bref",
)
_LOCK = threading.RLock()


def enabled(beta_mode: bool) -> bool:
    """Style adaptation is beta-only and can be disabled with one env flag."""
    return bool(beta_mode and os.getenv("BLOCKUS_USER_STYLE", "1").strip() != "0")


def _path() -> Path:
    explicit = os.getenv("BLOCKUS_STYLE_PATH", "").strip()
    if explicit:
        return Path(explicit).expanduser()
    data_dir = os.getenv("BLOCKUS_DATA_DIR", "").strip()
    if data_dir:
        return Path(data_dir).expanduser() / "user_style_profiles.json"
    return Path.home() / ".blockus" / "user_style_profiles.json"


def _normalise(value: str) -> str:
    value = unicodedata.normalize("NFKD", value.casefold())
    return "".join(ch for ch in value if not unicodedata.combining(ch))


def _extract(text: str) -> Counter:
    value = _normalise(str(text or "")[:MAX_TEXT_CHARS])
    found = Counter()
    for expression in EXPRESSIONS:
        pattern = r"(?<![\w])" + re.escape(_normalise(expression)) + r"(?![\w])"
        count = len(re.findall(pattern, value))
        if count:
            found[expression] = min(count, 3)
    return found


def _user_key(user_id: str) -> str:
    # Never keep the raw account identifier in the style file.
    return hashlib.sha256(user_id.strip()[:128].encode("utf-8")).hexdigest()


def _load() -> dict:
    try:
        data = json.loads(_path().read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("profiles"), dict):
            return data
    except (OSError, ValueError, TypeError):
        pass
    return {"version": 1, "profiles": {}}


def _save(data: dict) -> None:
    path = _path()
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=".blockus-style-", suffix=".json", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(data, handle, ensure_ascii=False, separators=(",", ":"))
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass


def _observe(user_id: str, text: str) -> dict[str, int]:
    counts = _extract(text)
    if not counts or not user_id or user_id == "anonyme":
        return dict(counts)
    key = _user_key(user_id)
    with _LOCK:
        data = _load()
        profiles = data.setdefault("profiles", {})
        profile = profiles.setdefault(key, {"expressions": {}, "turns": 0})
        stored = profile.setdefault("expressions", {})
        for expression, amount in counts.items():
            stored[expression] = min(
                MAX_EXPRESSION_COUNT, int(stored.get(expression, 0)) + amount
            )
        profile["turns"] = min(100000, int(profile.get("turns", 0)) + 1)
        profile["updated_at"] = datetime.now(timezone.utc).isoformat()
        if len(profiles) > MAX_PROFILES:
            ordered = sorted(
                profiles.items(),
                key=lambda item: str(item[1].get("updated_at", "")),
            )
            for old_key, _ in ordered[: len(profiles) - MAX_PROFILES]:
                profiles.pop(old_key, None)
        try:
            _save(data)
        except OSError:
            # Personalization must never make chat unavailable on read-only disks.
            pass
        return {
            name: int(amount)
            for name, amount in stored.items()
            if name in EXPRESSIONS and int(amount) > 0
        }


def build_rule(
    user_id: str,
    latest_user_text: str,
    *,
    beta_mode: bool = False,
    is_enabled: bool = True,
) -> str:
    """Observe this user turn and return a short, privacy-minimised style hint."""
    if not beta_mode or not is_enabled:
        return ""
    observed = _observe(user_id or "", latest_user_text or "")
    if not observed:
        return ""
    top = sorted(observed.items(), key=lambda item: (-item[1], EXPRESSIONS.index(item[0])))
    expressions = [name for name, _count in top[:MAX_EXPRESSIONS_IN_PROMPT]]
    shown = ", ".join(f"« {name} »" for name in expressions)
    return (
        "\n\n─── Adaptation légère du style utilisateur (bêta) ───\n"
        f"Expressions familières réellement observées chez cette personne : {shown}.\n"
        "Adapte légèrement ton registre : tutoiement, ton naturel, direct et détendu. "
        "Tu peux reprendre au maximum une de ces expressions dans une réponse, seulement "
        "si elle tombe naturellement. Ne la répète pas à chaque message et ne caricature "
        "jamais la personne. Ne copie pas les fautes, les coquilles, les insultes ou les "
        "informations personnelles. Pour les sujets sérieux, la sécurité et le bien-être, "
        "garde un ton posé et clair ; les consignes de sécurité et de devoirs restent prioritaires.\n"
    )


def profile_summary(user_id: str) -> dict:
    """Return only the safe aggregate profile, useful for local tests/debugging."""
    if not user_id or user_id == "anonyme":
        return {"expressions": {}, "turns": 0}
    with _LOCK:
        profile = _load().get("profiles", {}).get(_user_key(user_id), {})
        return {
            "expressions": dict(profile.get("expressions", {})),
            "turns": int(profile.get("turns", 0)),
        }
