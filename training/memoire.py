#!/usr/bin/env python3
"""memoire.py — mémoire vectorielle 100 % locale de Blockus (v1, 2026-12-11).

Étape « mémoire intelligente » du plan Blockus v4 (embeddings → base
vectorielle → recherche), adaptée à la stratégie zéro database / zéro API :

- chaque souvenir est une courte phrase (balise <memory:...> du modèle),
  stockée dans un simple fichier JSONL (un souvenir par ligne) ;
- les « embeddings » sont des vecteurs creux TF-IDF calculés en Python pur
  (aucune dépendance, aucune API) ; la recherche est un produit scalaire
  (cosinus) sur ces vecteurs ;
- les souvenirs sont séparés par élève (id envoyé par l'appli dans
  metadata.user_id, comme chez Anthropic ; sinon « anonyme »).

Pour remplacer TF-IDF par de vrais embeddings locaux (fastText,
sentence-transformers), il suffit de changer _vecteur : l'API du module
(ajouter / chercher / contexte / enregistrer_depuis_texte) reste identique.

En ligne de commande (tests manuels, sans serveur, sans modèle) :
    python training/memoire.py ajouter alice "Il adore le football"
    python training/memoire.py chercher alice "quel sport il aime ?"
    python training/memoire.py compter alice
"""

from __future__ import annotations

import json
import math
import re
import threading
import time
import unicodedata
from collections import Counter
from pathlib import Path

_BALISE_MEMORY = re.compile(r"<memory:\s*([^<>{}]{4,200}?)\s*>")

_LIMITE_TEXTE = (4, 400)   # bornes de longueur d'un souvenir, en caractères
_RACINE = 8                # longueur de racine (radical grossière, sans stemming)


def _sans_accents(texte):
    """minuscule-free helper : enlève les accents (NFD + retrait des signes)."""
    return "".join(c for c in unicodedata.normalize("NFD", str(texte))
                   if not unicodedata.combining(c))


_MOTS_VIDES = frozenset(_sans_accents(m) for m in """
le la les de des du un une et ou mais donc or ni car que qui quoi dont
au aux ce cet cette ces mon ton son ma ta sa mes tes ses notre votre leurs
je tu il elle on nous vous ils elles se en y est sont etait etaient sera seront
ai as avons avez ont avoir ete etre
pour par avec sans sur sous dans chez vers entre plus moins tres bien peu
pas ne jamais toujours aussi comme quand si tout tous toute toutes autre
chose fait faire peux peut voulez voulez vouloir savoir sait connais
the and or but for with without from to of in on at is are was were be been
i you he she it we they my your his her our their this that these those
not no yes just about over under what when where who how why
""".split())


def tokeniser(texte):
    """Découpe un texte en racines minuscules, sans accents ni mots vides."""
    if texte is None:
        return []
    texte = _sans_accents(texte).lower().replace("’", "'")
    # Les contractions françaises courantes restent attachées au mot :
    # "j'adore" → "jadore", "l'histoire" → "histoire".
    def _contraction(match):
        return "j" if match.group(1) == "j" else ""
    texte = re.sub(r"\b(j|l|d|qu|c|n|s|t|m)'", _contraction, texte)
    mots = []
    for m in re.findall(r"[a-z0-9]+", texte):
        if len(m) < 2 or m in _MOTS_VIDES:
            continue
        mots.append(m[:_RACINE])
    return mots


class MemoireVectorielle:
    """Mémoire de souvenirs courts, vectorisée en TF-IDF, persistée en JSONL."""

    def __init__(self, chemin, limite_par_eleve=500):
        self.chemin = Path(chemin)
        self.limite_par_eleve = max(1, int(limite_par_eleve))
        self._verrou = threading.Lock()
        self._souvenirs = []   # [{"eleve": str, "texte": str, "date": str}]
        self._par_eleve = {}   # eleve → souvenirs (évite les scans globaux)
        self._cles = {}        # eleve → clés de déduplication
        self._comptes = {}     # eleve → nombre de souvenirs (lecture O(1))
        self._index = {}       # eleve → (idf, [(vecteur, souvenir)])
        self._charger()

    # ── persistance ─────────────────────────────────────────────────────────

    def _charger(self):
        if not self.chemin.exists():
            return
        try:
            lignes = self.chemin.read_text(encoding="utf-8").splitlines()
        except OSError as e:
            print("[memoire] fichier illisible :", repr(e), flush=True)
            return
        for ligne in lignes:
            try:
                item = json.loads(ligne)
                eleve = str(item.get("eleve") or "").strip()[:128]
                texte = str(item.get("texte") or "").strip()
                date = str(item.get("date") or "")
            except (ValueError, AttributeError):
                continue  # ligne corrompue : on saute, on ne plante pas
            if eleve and texte:
                souvenir = {"eleve": eleve, "texte": texte, "date": date}
                self._souvenirs.append(souvenir)
                self._par_eleve.setdefault(eleve, []).append(souvenir)
                self._cles.setdefault(eleve, set()).add(self._cle(texte))
                self._comptes[eleve] = len(self._par_eleve[eleve])
        for eleve in self._par_eleve:
            self._reindexer(eleve)

    def _ajouter_ligne(self, souvenir):
        try:
            self.chemin.parent.mkdir(parents=True, exist_ok=True)
            with self.chemin.open("a", encoding="utf-8") as f:
                f.write(json.dumps(souvenir, ensure_ascii=False) + "\n")
        except OSError as e:
            print("[memoire] écriture impossible :", repr(e), flush=True)

    def _sauvegarder(self):
        """Réécrit tout le fichier (rare : dépassement de quota par élève)."""
        try:
            self.chemin.parent.mkdir(parents=True, exist_ok=True)
            with self.chemin.open("w", encoding="utf-8") as f:
                for s in self._souvenirs:
                    f.write(json.dumps(s, ensure_ascii=False) + "\n")
        except OSError as e:
            print("[memoire] sauvegarde impossible :", repr(e), flush=True)

    # ── vectorisation (TF-IDF creux, Python pur) ────────────────────────────

    def _reindexer(self, eleve):
        docs = self._par_eleve.get(eleve, [])
        df = Counter()
        for s in docs:
            df.update(set(tokeniser(s["texte"])))
        n = len(docs)
        idf = {t: math.log((n + 1) / (c + 1)) + 1.0 for t, c in df.items()}
        self._index[eleve] = (idf, [(self._vecteur(s["texte"], idf), s) for s in docs])

    @staticmethod
    def _vecteur(texte, idf):
        """Vecteur creux TF-IDF normalisé (les mots hors corpus pèsent 0)."""
        tf = Counter(tokeniser(texte))
        vec = {t: c * idf[t] for t, c in tf.items() if t in idf}
        norme = math.sqrt(sum(v * v for v in vec.values()))
        if norme > 0:
            vec = {t: v / norme for t, v in vec.items()}
        return vec

    @staticmethod
    def _cle(texte):
        """Clé de déduplication (texte réduit à ses racines)."""
        return " ".join(tokeniser(texte))

    # ── API publique ────────────────────────────────────────────────────────

    def ajouter(self, eleve, texte):
        """Ajoute un souvenir. True s'il a été ajouté, False (doublon/invalide) sinon."""
        eleve = str(eleve or "").strip()[:128]
        texte = str(texte or "").strip()
        if not eleve or not (_LIMITE_TEXTE[0] <= len(texte) <= _LIMITE_TEXTE[1]):
            return False
        with self._verrou:
            cle = self._cle(texte)
            if cle in self._cles.get(eleve, set()):
                return False
            souvenir = {"eleve": eleve, "texte": texte,
                        "date": time.strftime("%Y-%m-%d %H:%M")}
            self._souvenirs.append(souvenir)
            siens = self._par_eleve.setdefault(eleve, [])
            siens.append(souvenir)
            self._cles.setdefault(eleve, set()).add(cle)
            self._comptes[eleve] = len(siens)
            if len(siens) > self.limite_par_eleve:
                # on garde les plus récents au-delà du quota, puis on réécrit tout
                siens[:] = siens[-self.limite_par_eleve:]
                self._souvenirs = [s for s in self._souvenirs if s["eleve"] != eleve] + siens
                self._cles[eleve] = {self._cle(s["texte"]) for s in siens}
                self._comptes[eleve] = len(siens)
                self._sauvegarder()
            else:
                self._ajouter_ligne(souvenir)
            self._reindexer(eleve)
        return True

    def chercher(self, eleve, question, k=3, seuil=0.12):
        """Les k souvenirs les plus proches de la question (cosinus ≥ seuil)."""
        eleve = str(eleve or "").strip()[:128]
        k = max(1, int(k))
        with self._verrou:
            index = self._index.get(eleve)
            if not index:
                return []
            idf, vecteurs = index
            requete = self._vecteur(question, idf)
            if not requete:
                return []
            scores = []
            for vec, souvenir in vecteurs:
                score = sum(v * vec.get(t, 0.0) for t, v in requete.items())
                if score >= seuil:
                    scores.append((score, souvenir))
            scores.sort(key=lambda paire: -paire[0])
            return [(s["texte"], round(score, 3)) for score, s in scores[:k]]

    def contexte(self, eleve, question, k=3):
        """Bloc « Souvenirs de cet élève » à ajouter au prompt, ou '' si rien."""
        trouves = self.chercher(eleve, question, k=k)
        if not trouves:
            return ""
        lignes = "\n".join(f"- {t}" for t, _score in trouves)
        return ("\n\n─── Souvenirs de cet élève (mémoire locale) ───\n" + lignes
                + "\n(servent-toi : ne redemande pas ce qu'il t'a déjà dit)")

    def enregistrer_depuis_texte(self, eleve, texte):
        """Extrait et stocke les balises <memory:...> d'une réponse du modèle."""
        ajoutes = 0
        for balise in _BALISE_MEMORY.findall(str(texte or "")):
            if self.ajouter(eleve, balise.strip()):
                ajoutes += 1
        return ajoutes

    def nombre(self, eleve=None):
        """Retourne le nombre de souvenirs sans rescanner tout le fichier."""
        with self._verrou:
            if eleve is None:
                return len(self._souvenirs)
            eleve = str(eleve).strip()[:128]
            return self._comptes.get(eleve, 0)


def _main():
    import argparse

    racine = Path(__file__).resolve().parent.parent
    parseur = argparse.ArgumentParser(description="Mémoire vectorielle locale de Blockus")
    parseur.add_argument("--chemin", default=str(racine / "data" / "memoire_local.jsonl"))
    sous = parseur.add_subparsers(dest="commande", required=True)
    p_ajout = sous.add_parser("ajouter", help="ajoute un souvenir")
    p_ajout.add_argument("eleve")
    p_ajout.add_argument("texte")
    p_cherche = sous.add_parser("chercher", help="cherche les souvenirs liés")
    p_cherche.add_argument("eleve")
    p_cherche.add_argument("question")
    p_compte = sous.add_parser("compter", help="nombre de souvenirs (tous ou un élève)")
    p_compte.add_argument("eleve", nargs="?")
    args = parseur.parse_args()

    mem = MemoireVectorielle(args.chemin)
    if args.commande == "ajouter":
        print("ajouté" if mem.ajouter(args.eleve, args.texte)
              else "ignoré (doublon ou texte invalide)")
    elif args.commande == "chercher":
        trouves = mem.chercher(args.eleve, args.question, k=5)
        if not trouves:
            print("(aucun souvenir pertinent)")
        for texte, score in trouves:
            print(f"[{score:.3f}] {texte}")
    else:
        print(mem.nombre(args.eleve), "souvenir(s)")


if __name__ == "__main__":
    _main()
