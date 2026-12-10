#!/usr/bin/env python3
"""fiches.py — « fiches de cours » : Blockus va chercher dans le cours écrit par
Appl'IA avant de répondre (recherche BM25, 100 % locale, sans IA ni dépendance).

Pourquoi : un modèle 7B invente des dates et des définitions (« prise de la
Bastille le 10 août », « un nombre relatif c'est le deuxième »…). Si une fiche
du curriculum Collégi'hein parle de la question, on la glisse dans le message
pour que le modèle s'appuie dessus.

  python training/fiches.py --construire          → data/fiches.json (depuis training/curriculum)
  python training/fiches.py "c koi un nombre relatif"   → teste la recherche
"""

import json
import math
import pathlib
import re
import sys
import unicodedata

ROOT = pathlib.Path(__file__).resolve().parent.parent
FICHIER = ROOT / "data" / "fiches.json"

# Modules dont les dialogues sont des réponses de connaissance (pas du guidage).
DIALOGUES_FIABLES = {"questions_directes", "techno_mbot", "ia_moderne", "identite_blockus",
                     "matieres_extra"}

STOP = set("""
a ai as au aux avec ce ces cet cette c ca ça comme comment dans de des du elle elles en est et etre eu
il ils je j l la le les leur lui ma mais me meme mes moi mon ne ni nos notre nous on ou où par pas pour
qu que quel quelle quels quelles qui sa se ses si son sur ta te tes toi ton tu un une vos votre vous y
c'est qu'est quoi koi cest kesk explique expliquer moi stp svp slt salut wsh jsuis suis jai j'ai g ai
fait faire veux peux peut dois aide aider merci bien tres trop plus moins quand pourquoi donc alors
controle control controle demain devoir devoirs exo exercice cours prof vite rapide dis sais savoir truc chose
besoin question reponse
the a an of to in is are what how why who and or for on with my me you your i it this that
about from please can could would will some any have has does did whats tell give need want get just help homework
""".split())


def norm(t):
    t = unicodedata.normalize("NFD", (t or "").lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return t


def mots(t):
    out = []
    for w in re.findall(r"[a-z0-9]+", norm(t)):
        if len(w) < 3 or w in STOP:
            continue
        # racinisation très simple (pluriels, féminins) pour le français
        for suf in ("ements", "ement", "ations", "ation", "ions", "ees", "ee", "es", "s", "e", "x"):
            if len(w) > len(suf) + 3 and w.endswith(suf):
                w = w[: -len(suf)]
                break
        out.append(w)
    return out


def construire():
    sys.path.insert(0, str(ROOT / "training" / "curriculum"))
    import importlib
    import build_curriculum as b
    fiches = []
    for m in b.MATIERES:
        try:
            mod = importlib.import_module(m)
        except ModuleNotFoundError:
            continue
        for n in mod.NOTIONS:
            if n.get("cours"):
                fiches.append({"titre": n["notion"], "matiere": m, "niveau": n.get("niveau", ""),
                               "lang": n.get("lang", "fr"), "texte": n["cours"]})
            if m in DIALOGUES_FIABLES:
                for d in n.get("dialogues", []):
                    if len(d) >= 2:
                        fiches.append({"titre": d[0], "matiere": m, "niveau": n.get("niveau", ""),
                                       "lang": n.get("lang", "fr"), "texte": d[1]})
    FICHIER.write_text(json.dumps(fiches, ensure_ascii=False, indent=0) + "\n", encoding="utf-8")
    print(f"{len(fiches)} fiches → {FICHIER}")


class Index:
    """BM25 sur titre (poids x5) + texte."""

    def __init__(self, fiches, k1=1.4, b=0.75):
        self.fiches, self.k1, self.b = fiches, k1, b
        self.docs = [mots(f["titre"]) * 5 + mots(f["texte"]) for f in fiches]
        self.titres = [set(mots(f["titre"])) for f in fiches]
        self.avg = sum(map(len, self.docs)) / max(1, len(self.docs))
        df = {}
        for d in self.docs:
            for w in set(d):
                df[w] = df.get(w, 0) + 1
        n = len(self.docs)
        self.idf = {w: math.log(1 + (n - c + 0.5) / (c + 0.5)) for w, c in df.items()}
        self.tf = [{} for _ in self.docs]
        for i, d in enumerate(self.docs):
            for w in d:
                self.tf[i][w] = self.tf[i].get(w, 0) + 1

    def chercher(self, question, k=2, seuil=7.0, lang=None):
        q = [w for w in dict.fromkeys(mots(question)) if w in self.idf]
        if not q:
            return []
        res = []
        for i, tf in enumerate(self.tf):
            s, communs = 0.0, 0
            L = len(self.docs[i])
            for w in q:
                f = tf.get(w, 0)
                if f:
                    communs += 1
                    s += self.idf[w] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * L / self.avg))
            if lang and self.fiches[i].get("lang", "fr") != lang:
                continue
            # un seul mot en commun : seulement s'il est dans le TITRE de la fiche
            # (sinon « homework » tirait une fiche sur… un ex qui triche)
            un_seul_ok = communs == 1 and any(w in self.titres[i] for w in q)
            if s >= seuil and (communs >= 2 or un_seul_ok):
                res.append((s, i))
        res.sort(reverse=True)
        # on ne garde une 2e fiche que si elle est presque aussi pertinente que la 1re
        # (sinon le modèle mélange : « 1re Guerre mondiale » + fiche « 2de Guerre mondiale »)
        res = [r for r in res if r[0] >= 0.8 * res[0][0]] if res else res
        return [(round(s, 1), self.fiches[i]) for s, i in res[:k]]


_INDEX = None


def index():
    global _INDEX
    if _INDEX is None:
        fiches = json.loads(FICHIER.read_text(encoding="utf-8")) if FICHIER.exists() else []
        _INDEX = Index(fiches)
    return _INDEX


def langue(texte):
    t = norm(texte)
    en = len(re.findall(r"\b(the|what|how|why|who|is|are|my|you|can|does|do|explain|help)\b", t))
    fr = len(re.findall(r"\b(le|la|les|un|une|des|est|c'est|quoi|koi|comment|pourquoi|je|tu|mon|ma|explique)\b", t))
    return "en" if en > fr else "fr"


def contexte(question, max_car=650):
    """Texte à ajouter au message de l'élève (vide si aucune fiche pertinente)."""
    trouves = index().chercher(question, lang=langue(question))
    if not trouves:
        return ""
    blocs = []
    for _, f in trouves:
        t = f["texte"]
        if len(t) > max_car:
            t = t[:max_car].rsplit(" ", 1)[0] + "…"
        blocs.append(f"• {f['titre']} : {t}")
    return ("\n\n[Fiche de cours Collégi'hein (fiable). Utilise-la pour les faits SEULEMENT si elle "
            "répond à la question posée, avec tes propres mots ; ne parle pas d'autre chose que la "
            "question ; sinon ignore-la. Ne la mentionne pas.]\n"
            + "\n".join(blocs))


if __name__ == "__main__":
    if "--construire" in sys.argv:
        construire()
    else:
        q = " ".join(a for a in sys.argv[1:]) or "c koi un nombre relatif"
        for s, f in index().chercher(q, k=3):
            print(s, "|", f["matiere"], "|", f["titre"][:70])
