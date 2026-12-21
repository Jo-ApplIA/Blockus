"""Runtime intelligence layer for Blockus.

Inspired by public ideas from modern open-weight model families: specialized
routing, verification, tool use, coding focus and multilingual instruction
following. It does not copy model weights, private prompts or hidden reasoning.
"""
from __future__ import annotations
import json
import pathlib
import re
from functools import lru_cache

ROOT = pathlib.Path(__file__).resolve().parents[1]
CONFIG = json.loads((ROOT / "config" / "intelligence.json").read_text(encoding="utf-8"))

# Compile the router patterns once. Requests are frequent and the patterns are
# immutable, so compiling them per message only adds avoidable CPU work.
_TASK_PATTERNS = {
    "code": re.compile(r"\\b(python|html|css|javascript|typescript|json|sql|rust|java|c\\+\\+|c#|code|bug|fonction|classe|api)\\b"),
    "math": re.compile(r"\\b(calcul|équation|equation|math|fraction|pourcentage|dérivée|derivee|intégrale|integrale)\\b"),
    "factual": re.compile(r"\\b(aujourd'hui|actualité|actu|prix|sorti|date|qui est|quand|où|source)\\b"),
    "creative": re.compile(r"\\b(chanson|histoire|poème|poeme|idée|idee|scénario|scenario|créatif|creatif)\\b"),
}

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
def classify_task(text: str) -> str:
    value = (text or "").lower()
    if re.search(r"\b(python|html|css|javascript|typescript|json|sql|rust|java|c\+\+|c#|code|bug|fonction|classe|api)\b", value):
        return "code"
    if re.search(r"\b(calcul|équation|equation|math|fraction|pourcentage|dérivée|derivee|intégrale|integrale)\b", value):
        return "math"
    if re.search(r"\b(aujourd'hui|actualité|actu|prix|sorti|date|qui est|quand|où|source)\b", value):
        return "factual"
    if re.search(r"\b(chanson|histoire|poème|poeme|idée|idee|scénario|scenario|créatif|creatif)\b", value):
        return "creative"
    return "general"

@lru_cache(maxsize=512)
def build_rule(model_file: str, user_text: str) -> str:
    profile = detect_model_profile(model_file)
    task = classify_task(user_text)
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

def benchmark_cases() -> list[dict]:
    return [
        {"id": "math-check", "task": "math", "must_include": ["recheck"]},
        {"id": "code-check", "task": "code", "must_include": ["check", "test"]},
        {"id": "freshness", "task": "factual", "must_include": ["check uncertainty"]},
        {"id": "creative", "task": "creative", "must_include": ["follow constraints"]},
    ]
