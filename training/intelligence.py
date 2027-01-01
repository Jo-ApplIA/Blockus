""""Runtime intelligence layer for Blockus.

Inspired by public ideas from modern open-weight model families: specialized
routing, verification, tool use, coding focus and multilingual instruction
following. It does not copy model weights, private prompts or hidden reasoning.
"""
from __future__ import annotations

import json
import pathlib
import re
import unicodedata
from functools import lru_cache

ROOT = pathlib.Path(__file__).resolve().parents[1]
CONFIG = json.loads((ROOT / "config" / "intelligence.json").read_text(encoding="utf-8"))

# Compile immutable router patterns once. Requests are frequent, so compiling
# regexes per request only adds avoidable CPU work. Each signal has a weight so
# mixed prompts are classified by evidence rather than by the first keyword.
_TASK_PATTERNS = {
    "code": (
        (re.compile(r"\b(python|html|css|javascript|typescript|json|sql|rust|java|c\+\+|c#)\b"), 2),
        (re.compile(r"\b(code|bug|fonction|classe|api|programme|programmation|script)\b"), 1),
        (re.compile(r"\b(corrige|débogue|debug|compile|compiler|erreur de syntaxe)\b"), 2),
    ),
    "math": (
        (re.compile(r"\b(calcul(?:e|er|s|ant)?|équation|equation|math|fraction|pourcentage|dérivée|derivee|intégrale|integrale)\b"), 2),
        (re.compile(r"\b(résous|resous|résoudre|resoudre|combien|résultat|resultat|arithmétique|arithmetique)\b"), 1),
    ),
    "factual": (
        (re.compile(r"\b(aujourd'hui|actualité|actualité|actu|prix|sorti|date|source|récent|recente|dernière|derniere)\b"), 2),
        # Keep the accented French location question distinct from the very
        # common conjunction "ou", which should not make a prompt factual.
        (re.compile(r"\b(__where__)\b"), 1),
        (re.compile(r"\b(qui est|quand)\b"), 1),
    ),
    "creative": (
        (re.compile(r"\b(chanson|histoire|poème|poeme|slogan|scénario|scenario|créatif|creatif)\b"), 2),
        (re.compile(r"\b(écris|ecris|écrire|ecrire|invente|inventer|idée|idee|imagine|imaginer)\b"), 1),
    ),
}
_TASK_PRIORITY = ("code", "math", "factual", "creative")
_TASK_PRIORITY_INDEX = {task: index for index, task in enumerate(_TASK_PRIORITY)}
_MAX_ROUTER_TEXT = 4000


def _normalize_router_text(text: str) -> str:
    """Normalize bounded text, with an ASCII fast path and safe "où" preservation."""
    value = str(text or "").lower()[:_MAX_ROUTER_TEXT]
    if value.isascii():
        return value
    # Preserve the semantic distinction between French "où" and "ou" before
    # accent folding. The marker contains only ASCII characters afterwards.
    value = value.replace("où", "__where__")
    return "".join(
        char for char in unicodedata.normalize("NFKD", value)
        if not unicodedata.combining(char)
    )


def enabled(beta_mode: bool) -> bool:
    return bool(beta_mode and CONFIG.get("enabled_in_beta_only", True))


@lru_cache(maxsize=32)
def detect_model_profile(model_file: str) -> str:
    name = (model_file or "").lower()
    if any(x in name for x in ("mistral", "ministral", "magistral")):
        return "mistral"
    if "qwen" in name:
        return "qwen"
    if "deepseek" in name:
        return "deepseek"
    if "llama" in name:
        return "llama"
    return "generic"


@lru_cache(maxsize=512)
def _classify_task_cached(value: str) -> str:
    if not value:
        return "general"

    scores = {task: 0 for task in _TASK_PRIORITY}
    for task in _TASK_PRIORITY:
        for pattern, weight in _TASK_PATTERNS[task]:
            if pattern.search(value):
                scores[task] += weight

    best_task = max(_TASK_PRIORITY, key=lambda task: (scores[task], -_TASK_PRIORITY_INDEX[task]))
    return best_task if scores[best_task] else "general"


def classify_task(text: str) -> str:
    """Classify bounded, normalized text so routing stays fast and cache-safe."""
    return _classify_task_cached(_normalize_router_text(text))


# Preserve the diagnostics/test API used by earlier Intelligence Core revisions.
classify_task.cache_info = _classify_task_cached.cache_info
classify_task.cache_clear = _classify_task_cached.cache_clear


@lru_cache(maxsize=512)
def _build_rule_cached(model_file: str, task: str) -> str:
    profile = detect_model_profile(model_file)
    spec = CONFIG["model_profiles"].get(profile, CONFIG["model_profiles"]["generic"])
    modes = CONFIG["task_modes"].get(task, CONFIG["task_modes"]["general"])
    skills = ", ".join(spec["strengths"])
    mode = ", ".join(modes)
    return (
        "\n\n─── Intelligence Core (bêta) ───\n"
        f"Profil moteur : {profile}. Compétences à privilégier : {skills}.\n"
        f"Mode de tâche : {task} → {mode}.\n"
        "Avant de répondre, comprends l'objectif, vérifie les contraintes et fais "
        "un contrôle mental de cohérence. Ne révèle jamais de chaîne de pensée "
        "interne ni de raisonnement caché : donne seulement une explication utile "
        "et vérifiable.\n"
        "Si une information est incertaine ou récente, utilise un outil adapté "
        "plutôt que d'inventer. Si tu produis du code, vérifie-le avec Code Coach "
        "avant de le présenter comme valide. Si tu corriges quelque chose, "
        "recontrôle la version corrigée.\n"
        "Si plusieurs approches sont possibles, choisis la plus simple, robuste "
        "et testable. N'affirme jamais avoir exécuté un code si aucun outil ne l'a exécuté.\n"
    )


def build_rule(model_file: str, user_text: str) -> str:
    """Build the same deterministic rule while caching only bounded keys."""
    return _build_rule_cached(model_file, classify_task(user_text))


# Keep the public cache introspection used by existing tests and diagnostics.
build_rule.cache_info = _build_rule_cached.cache_info
build_rule.cache_clear = _build_rule_cached.cache_clear


def benchmark_cases() -> list[dict]:
    return [
        {"id": "math-check", "task": "math", "must_include": ["recheck"]},
        {"id": "code-check", "task": "code", "must_include": ["check", "test"]},
        {"id": "freshness", "task": "factual", "must_include": ["check uncertainty"]},
        {"id": "creative", "task": "creative", "must_include": ["follow constraints"]},
    ]
