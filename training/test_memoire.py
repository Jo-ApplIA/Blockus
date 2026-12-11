"""test_memoire.py — tests de la mémoire vectorielle locale (sans modèle, sans réseau).

Lancer : python -m pytest training/test_memoire.py -v
"""
import json
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import memoire  # noqa: E402


# ── tokeniser ───────────────────────────────────────────────────────────────

def test_tokeniser_minuscule_sans_accents_sans_mots_vides():
    assert memoire.tokeniser("J'adore l'Histoire et les Châteaux Forts !") == [
        "jadore", "histoire", "chateaux", "forts"]


def test_tokeniser_cas_limites():
    assert memoire.tokeniser("") == []
    assert memoire.tokeniser(None) == []
    assert memoire.tokeniser("le la et ou 12") == ["12"]


# ── ajouter ─────────────────────────────────────────────────────────────────

def test_ajouter_refuse_entrees_invalides(tmp_path):
    mem = memoire.MemoireVectorielle(tmp_path / "mem.jsonl")
    assert mem.ajouter("", "un souvenir bien assez long") is False
    assert mem.ajouter("alice", "ok") is False        # trop court (< 4 car.)
    assert mem.ajouter("alice", "x" * 401) is False   # trop long (> 400 car.)
    assert mem.nombre() == 0


def test_pas_de_doublon(tmp_path):
    mem = memoire.MemoireVectorielle(tmp_path / "mem.jsonl")
    assert mem.ajouter("alice", "Il aime le football au collège") is True
    assert mem.ajouter("alice", "Il aime le football au collège !") is False
    assert mem.nombre("alice") == 1


def test_le_quota_par_eleve_est_respecte(tmp_path):
    mem = memoire.MemoireVectorielle(tmp_path / "mem.jsonl", limite_par_eleve=3)
    for couleur in ("bleu", "rouge", "vert", "jaune", "violet"):
        mem.ajouter("alice", f"Ma couleur préférée est le {couleur}")
    assert mem.nombre("alice") == 3
    restants = [t for t, _score in mem.chercher("alice", "couleur")]
    assert all("bleu" not in t for t in restants)      # le plus vieux est parti
    assert any("violet" in t for t in restants)        # les récents restent


# ── chercher ────────────────────────────────────────────────────────────────

def test_ajouter_puis_chercher_le_bon_souvenir(tmp_path):
    mem = memoire.MemoireVectorielle(tmp_path / "mem.jsonl")
    assert mem.ajouter("alice", "J'adore le football, je joue au milieu de terrain") is True
    assert mem.ajouter("alice", "Mon anniversaire est le 14 mars") is True
    trouves = mem.chercher("alice", "tu connais mon sport préféré, le football ?")
    assert trouves and "football" in trouves[0][0]
    assert all(score >= 0 for _t, score in trouves)


def test_les_souvenirs_sont_separes_par_eleve(tmp_path):
    mem = memoire.MemoireVectorielle(tmp_path / "mem.jsonl")
    mem.ajouter("alice", "J'adore le football, je joue au milieu de terrain")
    mem.ajouter("bob", "Ma matière préférée est l'histoire géographie")
    assert mem.chercher("bob", "parlons football") == []
    assert mem.chercher("alice", "parlons football") != []
    assert mem.nombre("alice") == 1 and mem.nombre("bob") == 1


def test_chercher_sans_question_valide(tmp_path):
    mem = memoire.MemoireVectorielle(tmp_path / "mem.jsonl")
    mem.ajouter("alice", "Il adore le football")
    assert mem.chercher("alice", "le la les") == []   # que des mots vides
    assert mem.chercher("alice", "") == []
    assert mem.chercher("inconnu", "football") == []


# ── contexte (bloc de prompt) ───────────────────────────────────────────────

def test_contexte_vide_sans_souvenir_pertinent(tmp_path):
    mem = memoire.MemoireVectorielle(tmp_path / "mem.jsonl")
    mem.ajouter("alice", "Il aime le football au collège")
    assert mem.contexte("alice", "c'est quoi la photosynthèse ?") == ""
    assert mem.contexte("inconnu", "football") == ""


def test_contexte_injecte_les_souvenirs(tmp_path):
    mem = memoire.MemoireVectorielle(tmp_path / "mem.jsonl")
    mem.ajouter("alice", "Il aime le football au collège")
    ctx = mem.contexte("alice", "on parle de football ?")
    assert ctx.startswith("\n\n─── Souvenirs")
    assert "football" in ctx


# ── balises <memory:...> ────────────────────────────────────────────────────

def test_enregistrer_depuis_texte_extrait_les_balises_memory(tmp_path):
    mem = memoire.MemoireVectorielle(tmp_path / "mem.jsonl")
    reponse = ("Salut ! <memory:Il adore le football> <memory:xx> "
               "<memory:Il adore le football> Fin.")
    assert mem.enregistrer_depuis_texte("alice", reponse) == 1  # xx trop court, doublon ignoré
    assert mem.nombre("alice") == 1
    assert mem.chercher("alice", "football")[0][0] == "Il adore le football"


def test_enregistrer_depuis_texte_sans_balise(tmp_path):
    mem = memoire.MemoireVectorielle(tmp_path / "mem.jsonl")
    assert mem.enregistrer_depuis_texte("alice", "Réponse normale, sans balise.") == 0
    assert mem.enregistrer_depuis_texte("alice", "") == 0


# ── persistance ─────────────────────────────────────────────────────────────

def test_la_memoire_survit_au_redemarrage(tmp_path):
    chemin = tmp_path / "mem.jsonl"
    memoire.MemoireVectorielle(chemin).ajouter("alice", "Il adore le football")
    mem2 = memoire.MemoireVectorielle(chemin)
    assert mem2.nombre("alice") == 1
    assert mem2.chercher("alice", "football")


def test_les_lignes_corrompues_sont_ignorees(tmp_path):
    chemin = tmp_path / "mem.jsonl"
    bon = {"eleve": "alice", "texte": "Il adore le football", "date": "2026-12-11"}
    chemin.write_text(
        '{"eleve": "alice", "texte"\n' + json.dumps(bon, ensure_ascii=False) + "\npas du json\n",
        encoding="utf-8")
    mem = memoire.MemoireVectorielle(chemin)
    assert mem.nombre() == 1


def test_index_par_eleve_evite_les_scans_globaux(tmp_path):
    mem = memoire.MemoireVectorielle(tmp_path / "mem.jsonl")
    mem.ajouter("alice", "Alice aime le football")
    mem.ajouter("bob", "Bob préfère les sciences")
    assert set(mem._par_eleve) == {"alice", "bob"}
    assert len(mem._par_eleve["alice"]) == 1
    assert "alice aime le football" in mem._cles["alice"]


def test_index_par_eleve_reste_correct_apres_quota(tmp_path):
    mem = memoire.MemoireVectorielle(tmp_path / "mem.jsonl", limite_par_eleve=2)
    mem.ajouter("alice", "Premier souvenir de football")
    mem.ajouter("alice", "Deuxieme souvenir de maths")
    mem.ajouter("alice", "Troisieme souvenir de musique")
    assert len(mem._par_eleve["alice"]) == 2
    assert len(mem._cles["alice"]) == 2
    assert mem.nombre("alice") == 2
    assert "Premier souvenir de football" not in {s["texte"] for s in mem._par_eleve["alice"]}
