"""agent_pool.py — population virtuelle d'agents pour Blockus.

Blockus peut exposer des millions d'agents logiques sans créer des millions
de threads/processus/objets en RAM. Chaque agent est un identifiant déterministe
qui pointe vers une petite « famille » spécialisée. Seuls les agents réellement
utilisés sont matérialisés pendant une requête.

Objectif :
- rendre l'architecture réellement multi-agent ;
- conserver la vitesse et la mémoire ;
- permettre des agents utiles, décoratifs ou franchement inutiles ;
- composer une équipe de quelques agents pour une mission donnée.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import re
import unicodedata
from typing import Iterable

VIRTUAL_AGENT_COUNT = 1_000_000
MAX_TEAM_SIZE = 8


@dataclass(frozen=True)
class AgentSpec:
    key: str
    label: str
    description: str
    category: str


# Les familles sont volontairement petites : le million est virtuel, pas matérialisé.
FAMILIES = (
    AgentSpec("general", "Généraliste", "raisonnement général et coordination", "utile"),
    AgentSpec("horloge", "Horloge", "donne date et heure", "utile"),
    AgentSpec("chrono", "Chrono", "petit minuteur/compte à rebours", "outil"),
    AgentSpec("calcul", "Calcul", "calcul numérique sûr", "utile"),
    AgentSpec("web", "Web", "recherche d'informations récentes", "utile"),
    AgentSpec("code", "Code", "aide à comprendre et vérifier du code", "utile"),
    AgentSpec("devoirs", "Coach devoirs", "accompagnement socratique", "éducation"),
    AgentSpec("cours", "Cours", "explique une notion ou un concept", "éducation"),
    AgentSpec("notes", "Notes", "lecture de résultats scolaires", "éducation"),
    AgentSpec("emploi_du_temps", "Planning", "lecture de l'emploi du temps", "éducation"),
    AgentSpec("navigateur", "Navigateur", "navigation web autorisée", "outil"),
    AgentSpec("anti_triche", "Anti-triche", "vérification de signaux anti-triche", "sécurité"),
    AgentSpec("memoire", "Mémoire", "rappel de contexte utilisateur non sensible", "utile"),
    AgentSpec("traducteur", "Traducteur", "traduction et reformulation", "utile"),
    AgentSpec("resumeur", "Résumeur", "résumé d'un contenu fourni", "utile"),
    AgentSpec("verificateur", "Vérificateur", "relecture et vérification de cohérence", "utile"),
    AgentSpec("emoji", "Emoji", "ajoute un emoji pertinent", "inutile"),
    AgentSpec("pile_ou_face", "Pile ou face", "tirage aléatoire sans importance", "inutile"),
    AgentSpec("de", "Dé", "lance un dé virtuel", "inutile"),
    AgentSpec("compliment", "Compliment", "fabrique un compliment sympa", "inutile"),
    AgentSpec("echo", "Echo", "répète un petit bout de texte", "inutile"),
    AgentSpec("hasard", "Hasard", "choisit au hasard parmi des options", "inutile"),
    AgentSpec("bonjour", "Bonjour", "dit bonjour, c'est tout", "inutile"),
)


_KEYWORDS = {
    "horloge": ("heure", "date", "quelle heure", "quel jour"),
    "chrono": ("chrono", "minuteur", "timer", "compte a rebours"),
    "calcul": ("calcul", "combien", "math", "equation", "résous", "résultat"),
    "web": ("actualité", "récent", "internet", "web", "source", "chercher"),
    "code": ("code", "python", "html", "javascript", "bug", "programm"),
    "devoirs": ("devoir", "exo", "exercice", "dm", "contrôle", "interro"),
    "cours": ("cours", "explique", "notion", "définition", "comprendre"),
    "notes": ("note", "moyenne", "résultat scolaire"),
    "emploi_du_temps": ("emploi du temps", "planning", "cours de demain"),
    "navigateur": ("ouvre le site", "clique", "navigateur", "page web"),
    "anti_triche": ("triche", "corrigé", "copie", "anti-triche"),
    "memoire": ("souviens", "mémoire", "rappelle-toi"),
    "traducteur": ("traduis", "traduction", "en anglais", "en français"),
    "resumeur": ("résume", "résumé", "synthèse"),
    "verificateur": ("vérifie", "corrige", "relis", "cohérence"),
    "emoji": ("emoji",),
    "pile_ou_face": ("pile ou face",),
    "de": ("lance un dé", "dé à six faces"),
    "compliment": ("compliment",),
    "echo": ("répète", "echo"),
    "hasard": ("au hasard", "choisis"),
    "bonjour": ("bonjour", "salut"),
}


def virtual_agent_id(index: int) -> str:
    """Retourne un ID stable parmi le million d'agents virtuels."""
    if not isinstance(index, int) or not 0 <= index < VIRTUAL_AGENT_COUNT:
        raise ValueError("index d'agent hors limites")
    return f"agent-{index:06d}"


def _index_for_key(key: str) -> int:
    digest = hashlib.blake2s(key.encode("utf-8"), digest_size=4).digest()
    return int.from_bytes(digest, "big") % VIRTUAL_AGENT_COUNT


def spec_for(agent_id_or_key: str) -> AgentSpec:
    value = (agent_id_or_key or "").strip().lower()
    if not value:
        return FAMILIES[0]
    for spec in FAMILIES:
        if value == spec.key:
            return spec
    m = re.fullmatch(r"agent-(\d{6})", value)
    if m:
        idx = int(m.group(1))
        # La famille est dérivée de façon stable : aucun état n'est stocké.
        return FAMILIES[idx % len(FAMILIES)]
    return FAMILIES[_index_for_key(value) % len(FAMILIES)]


def materialize(agent_id_or_key: str) -> dict:
    """Matérialise uniquement la fiche légère de l'agent demandé."""
    value = (agent_id_or_key or "").strip().lower() or "general"
    if re.fullmatch(r"agent-\d{6}", value):
        agent_id = value
        spec = spec_for(value)
    else:
        spec = spec_for(value)
        agent_id = virtual_agent_id(_index_for_key(spec.key))
    return {
        "id": agent_id,
        "key": spec.key,
        "label": spec.label,
        "description": spec.description,
        "category": spec.category,
    }


def _normaliser_tache(task: str) -> str:
    """Normalise les accents et espaces pour une sélection robuste en français."""
    texte = unicodedata.normalize("NFD", str(task or "").lower())
    texte = "".join(c for c in texte if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", texte).strip()


def select_agents(task: str, max_agents: int = 6) -> list[dict]:
    """Sélectionne une petite équipe pertinente sans créer le million d'agents.

    Le score privilégie les familles qui correspondent à plusieurs mots-clés
    ou à une expression longue. Cela évite qu'un tri alphabétique fasse perdre
    un spécialiste pertinent lorsque la mission demande plusieurs capacités.
    """
    max_agents = max(1, min(MAX_TEAM_SIZE, int(max_agents)))
    normalized = _normaliser_tache(task)
    ranked: list[tuple[int, int, AgentSpec]] = []

    for order, spec in enumerate(FAMILIES):
        score = 0
        for keyword in _KEYWORDS.get(spec.key, ()):
            normalized_keyword = _normaliser_tache(keyword)
            if normalized_keyword and normalized_keyword in normalized:
                score += 1 + normalized_keyword.count(" ")
        if score:
            if spec.category != "inutile":
                score += 1
            ranked.append((score, order, spec))

    if not ranked:
        ranked = [(1, 0, FAMILIES[0]), (1, 13, FAMILIES[13]), (1, 14, FAMILIES[14])]

    ranked.sort(key=lambda item: (-item[0], item[1]))
    return [materialize(spec.key) for _score, _order, spec in ranked[:max_agents]]


def population_info() -> dict:
    return {
        "virtual_agents": VIRTUAL_AGENT_COUNT,
        "families": len(FAMILIES),
        "materialized_per_request_max": MAX_TEAM_SIZE,
        "processes_created_for_population": 0,
    }


def format_team(task: str) -> str:
    team = select_agents(task)
    lines = [
        f"Population virtuelle : {VIRTUAL_AGENT_COUNT:,} agents logiques.",
        "Équipe mobilisée :",
    ]
    lines.extend(f"- {agent['label']} ({agent['id']}) — {agent['description']}" for agent in team)
    return "\n".join(lines)
