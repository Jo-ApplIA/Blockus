"""test_agent.py — tests du mode agentique de Blockus (sans modèle, sans réseau).

Lancer : python -m pytest training/test_agent.py -v
"""
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import agent  # noqa: E402
import garde_securite  # noqa: E402


# ── nettoyer ────────────────────────────────────────────────────────────────

def test_nettoyer_retire_les_balises_outil():
    brut = "Je regarde ça !\n<outil:ed_devoirs>\n\n\nVoilà ce que je trouve."
    propre = agent.nettoyer(brut)
    assert "outil:" not in propre
    assert "\n\n\n" not in propre
    assert propre.startswith("Je regarde ça !")
    assert propre.endswith("Voilà ce que je trouve.")


def test_nettoyer_retire_une_balise_inachevee_en_fin():
    assert agent.nettoyer("Réponse <outil:ed_de") == "Réponse"


def test_nettoyer_garde_le_texte_normal_et_les_balises_memory():
    texte = "Salut ! <memory:Il aime les maths>"
    assert agent.nettoyer(texte) == texte


# ── analyser ────────────────────────────────────────────────────────────────

def test_analyser_trouve_nom_et_argument():
    appels = agent.analyser("ok\n<outil:calcul:(2+3)*4>\n<outil:horloge>")
    assert appels == [("calcul", "(2+3)*4"), ("horloge", "")]


def test_analyser_deduplique_et_garde_l_ordre():
    appels = agent.analyser("<outil:horloge><outil:calcul:1+1><outil:horloge>")
    assert appels == [("horloge", ""), ("calcul", "1+1")]


def test_analyser_ignore_les_balises_trop_longues():
    assert agent.analyser("<outil:" + "a" * 300 + ">") == []


# ── FiltreBalises ───────────────────────────────────────────────────────────

def _filtrer(morceaux):
    sortis = []
    filtre = agent.FiltreBalises(sortis.append)
    for m in morceaux:
        filtre.ajouter(m)
    filtre.finir()
    return "".join(sortis)


def test_filtre_supprime_une_balise_en_un_morceau():
    assert _filtrer(["Salut <outil:horloge> toi !"]) == "Salut  toi !"


def test_filtre_supprime_une_balise_a_cheval_sur_plusieurs_morceaux():
    assert _filtrer(["Sa", "lut <ou", "til:ed_d", "evoirs> ok"]) == "Salut  ok"


def test_filtre_laisse_passer_un_faux_positif():
    assert _filtrer(["a < b et <outil x>"]) == "a < b et <outil x>"


def test_filtre_termine_par_un_faux_positif_inacheve():
    assert _filtrer(["fin <outil:"]) == "fin <outil:"


def test_filtre_texte_sans_balise():
    assert _filtrer(["Bonjour", " ! "]) == "Bonjour ! "


# ── outils ──────────────────────────────────────────────────────────────────

def test_calcul_simple_et_priorites():
    assert agent.executer_outil("calcul", "2+3*4") == "2+3*4 = 14"
    assert agent.executer_outil("calcul", "(2+3)*4") == "(2+3)*4 = 20"
    assert agent.executer_outil("calcul", "10/4") == "10/4 = 2.5"
    assert agent.executer_outil("calcul", "50%") == "50% = 0.5"


def test_calcul_refuse_le_code():
    assert agent.executer_outil("calcul", "__import__('os')").startswith("erreur")
    assert agent.executer_outil("calcul", "os.system('ls')").startswith("erreur")


def test_calcul_refuse_les_operateurs_python_non_whitelistes():
    assert agent.executer_outil("calcul", "2**10").startswith("erreur")
    assert agent.executer_outil("calcul", "2<<3").startswith("erreur")


def test_calcul_refuse_un_resultat_demesure():
    assert agent.executer_outil("calcul", "9" * 100).startswith("erreur")


def test_calcul_refuse_un_nombre_trop_long():
    assert agent.executer_outil("calcul", "9" * 65).startswith("erreur")


def test_regle_agent_cite_codecoach():
    regle = agent.regle_agent()
    assert "<outil:codecoach:languages>" in regle
    assert "bêta-testeurs" in regle


def test_outil_inconnu():
    assert agent.executer_outil("pseudo_outil").startswith("erreur")


def test_ecoledirecte_sans_config_ne_plante_pas():
    assert agent.executer_outil("ed_devoirs") == agent.MESSAGE_ED_HORS_LIGNE
    assert agent.executer_outil("ed_devoirs", "", {"relais_url": ""}) == agent.MESSAGE_ED_HORS_LIGNE


def test_formater_devoirs():
    data = [
        {"subject": "Maths", "description": "Exercices 12 et 13 p. 84", "due_date": "2026-12-04", "done": False},
        {"subject": "Anglais", "description": "", "due_date": "2026-12-05", "done": True},
    ]
    texte = agent._formater("ed_devoirs", data)
    assert "Devoirs à faire" in texte
    assert "Maths" in texte and "Exercices 12" in texte
    assert "(fait)" in texte


def test_formater_liste_vide():
    assert "rien à afficher" in agent._formater("ed_notes", [])


# ── règle de prompt ─────────────────────────────────────────────────────────

def test_regle_agent_cite_les_cinq_outils():
    regle = agent.regle_agent()
    for outil in ("horloge", "calcul", "ed_devoirs", "ed_notes", "ed_cours"):
        assert outil in regle
    assert "RÉSULTATS DE TES OUTILS" in regle

# ── outil web (recherche gratuite, sans clé, sans base de données) ──────────

def test_web_requete_vide():
    assert agent.executer_outil("web", "   ").startswith("erreur")


def test_web_desactive_par_env(monkeypatch):
    monkeypatch.setenv("BLOCKUS_WEB", "0")
    assert "désactivée" in agent.executer_outil("web", "capitale du Japon")


def test_nettoyer_html():
    assert agent._nettoyer_html("<b>La Tour Eiffel</b> &amp; suite") == "La Tour Eiffel & suite"


def test_lien_reel_extrait_l_url_duckduckgo():
    redirection = "//duckduckgo.com/l/?uddg=https%3A%2F%2Ffr.wikipedia.org%2Fwiki%2FEurope&rut=abc"
    assert agent._lien_reel(redirection) == "https://fr.wikipedia.org/wiki/Europe"
    assert agent._lien_reel("https://exemple.fr/page") == "https://exemple.fr/page"


def test_regle_agent_cite_la_population_multi_agent(monkeypatch):
    monkeypatch.setattr(agent, "MULTI_AGENT_BETA", True)
    regle = agent.regle_agent()
    assert "<outil:agent:NOM>" in regle
    assert "<outil:equipe:MISSION>" in regle
    assert "<outil:population>" in regle


def test_agent_virtuel_et_population_sont_executables(monkeypatch):
    monkeypatch.setattr(agent, "MULTI_AGENT_BETA", True)
    assert "/" in agent.executer_outil("agent", "horloge")
    assert "1,000,000 agents" in agent.executer_outil("population")


def test_population_refusee_hors_beta(monkeypatch):
    monkeypatch.setattr(agent, "MULTI_AGENT_BETA", False)
    assert "fonctionnalité bêta" in agent.executer_outil("population")


def test_regle_agent_cite_six_outils():
    regle = agent.regle_agent()
    for outil in ("horloge", "calcul", "web", "ed_devoirs", "ed_notes", "ed_cours"):
        assert outil in regle


def test_web_query_normalization():
    assert agent._WEB_QUERY_SPACE_RE.sub(" ", "  bonjour   monde  ".strip()) == "bonjour monde"


def test_web_parser_patterns_are_precompiled():
    assert hasattr(agent, "_DDG_RESULT_RE")
    assert hasattr(agent, "_DDG_UDDG_RE")
    assert hasattr(agent, "_DDG_VQD_RE")
    assert hasattr(agent, "_HTML_TAG_RE")


# ── coaching devoirs ────────────────────────────────────────────────────────

def test_exercice_detecte_sans_demande_de_reponse():
    assert garde_securite.est_exercice("aide moi avec mon exo de maths")
    assert garde_securite.est_exercice("résous cette équation : 2x + 6 = 14")
    assert not garde_securite.est_exercice("c'est quoi une équation ?")


def test_devoir_en_cours_conserve_le_mode_guide():
    messages = [
        {"role": "user", "content": "aide-moi avec mon exercice : 2x + 6 = 14"},
        {"role": "assistant", "content": "Commence par isoler le terme en x. À toi !"},
        {"role": "user", "content": "jsp"},
    ]
    assert garde_securite.devoir_en_cours(messages)


def test_note_exercice_impose_que_leleve_donne_la_reponse_finale():
    note = garde_securite.note_exercice("fais mon exercice de maths")
    assert "JAMAIS la réponse finale" in note
    assert "réponse finale doit venir de l'élève" in note


def test_note_exercice_ne_bloque_pas_une_question_de_cours():
    assert garde_securite.note_exercice("c'est quoi une équation ?") == ""


def test_recherche_images_desactivee_par_env(monkeypatch):
    monkeypatch.setattr(agent, 'IMAGE_SEARCH_ENABLED', False)
    assert 'désactivée par BLOCKUS_IMAGE_SEARCH=0' in agent.executer_outil('image', 'chat robot')

def test_images_depuis_json_normalise_les_resultats():
    payload = {'results': [
        {'title': '<b>Robot</b> 🤖', 'image': 'https://cdn.example/robot.png', 'url': 'https://example.com/robot'},
        {'title': 'vignette', 'thumbnail': 'https://cdn.example/thumb.jpg', 'source': 'https://example.com/page'},
    ]}
    images = agent._images_depuis_json(payload)
    assert len(images) == 2
    assert images[0]['title'] == 'Robot 🤖'
    assert images[0]['image_url'].endswith('robot.png')
    assert images[1]['url'] == 'https://example.com/page'

def test_recherche_images_publique_est_exposee_dans_la_regle(monkeypatch):
    monkeypatch.setattr(agent, 'IMAGE_SEARCH_ENABLED', True)
    assert '<outil:image: requête>' in agent.regle_agent()


def test_web_parser_keep_titles_urls_and_snippets():
    page = '''
    <a class="result__a" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fexample.com%2Factualite">Actualité &amp; sources</a>
    <a class="result__snippet">Un extrait utile pour vérifier le fait.</a>
    '''
    results = agent._parser_resultats_web(page)
    assert len(results) == 1
    assert results[0].startswith('- Actualité & sources — https://example.com/actualite')
    assert 'Extrait : Un extrait utile pour vérifier le fait.' in results[0]


def test_web_parser_limits_results_and_ignores_invalid_links():
    page = ''.join(
        f'<a class="result__a" href="https://example.com/{index}">Résultat {index}</a>'
        for index in range(agent.MAX_WEB_RESULTATS + 2)
    )
    page += '<a class="result__a" href="javascript:alert(1)">Invalide</a>'
    results = agent._parser_resultats_web(page)
    assert len(results) == agent.MAX_WEB_RESULTATS
    assert all('javascript:' not in result for result in results)
