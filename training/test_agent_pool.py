"""Tests de la population virtuelle d'agents Blockus."""

import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import agent_pool  # noqa: E402


def test_population_annonce_un_million_dagents_virtuels():
    info = agent_pool.population_info()
    assert info["virtual_agents"] == 1_000_000
    assert info["processes_created_for_population"] == 0
    assert info["materialized_per_request_max"] <= 8


def test_agents_virtuels_stables_sans_materialiser_un_million_objets():
    assert agent_pool.virtual_agent_id(0) == "agent-000000"
    assert agent_pool.virtual_agent_id(999_999) == "agent-999999"
    a = agent_pool.materialize("agent-000123")
    b = agent_pool.materialize("agent-000123")
    assert a == b
    assert "id" in a and "label" in a


def test_selection_compose_une_petite_equipe():
    team = agent_pool.select_agents("Je veux vérifier une équation et chercher une information récente")
    keys = {agent["key"] for agent in team}
    assert "calcul" in keys
    assert "web" in keys
    assert len(team) <= 8


def test_des_agents_inutiles_existent_volontairement():
    keys = {spec.key for spec in agent_pool.FAMILIES if spec.category == "inutile"}
    assert {"emoji", "pile_ou_face", "de", "bonjour"} <= keys


def test_format_team_ne_crée_pas_un_million_de_processus():
    texte = agent_pool.format_team("donne-moi l'heure")
    assert "1,000,000 agents" in texte
    assert "Horloge" in texte


def test_selection_normalise_les_accents_et_priorise_les_specialistes():
    team = agent_pool.select_agents("vérifie une équation et cherche une information récente")
    keys = [agent["key"] for agent in team]
    assert "calcul" in keys
    assert "web" in keys
    assert keys.index("calcul") < keys.index("verificateur")


def test_keyword_table_is_pre_normalized():
    assert agent_pool._NORMALIZED_KEYWORDS["calcul"][0] == "calcul"
    assert agent_pool._NORMALIZED_KEYWORDS["web"][0] == "actualite"


def test_selection_cache_reuses_identical_tasks():
    agent_pool.clear_selection_cache()
    before = agent_pool.selection_cache_info()
    first = agent_pool.select_agents("donne-moi la date")
    middle = agent_pool.selection_cache_info()
    second = agent_pool.select_agents("donne-moi la date")
    after = agent_pool.selection_cache_info()

    assert first == second
    assert middle.misses == before.misses + 1
    assert after.hits == middle.hits + 1


def test_selection_cache_is_bounded():
    assert agent_pool.selection_cache_info().maxsize == agent_pool.SELECTION_CACHE_SIZE

def test_spec_lookup_preserves_existing_mapping():
    assert agent_pool.spec_for("calcul").label == "Calcul"
    assert agent_pool.spec_for("agent-000123") == agent_pool.FAMILIES[123 % len(agent_pool.FAMILIES)]


def test_agent_id_and_whitespace_parsers_are_precompiled():
    assert agent_pool._AGENT_ID_RE.fullmatch("agent-000123")
    assert agent_pool._NORMALIZE_WS_RE.sub(" ", "a   b") == "a b"



def test_direct_family_lookup_and_precompiled_agent_id_parser():
    assert agent_pool.spec_for("calcul") is agent_pool._FAMILY_BY_KEY["calcul"]
    assert agent_pool.spec_for("agent-000123") is agent_pool.FAMILIES[123 % len(agent_pool.FAMILIES)]
    assert agent_pool.materialize("agent-000123")["id"] == "agent-000123"
