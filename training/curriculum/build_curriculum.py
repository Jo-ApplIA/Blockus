#!/usr/bin/env python3
"""build_curriculum.py — dataset « programme du collège » de Blockus / Collégi'hein.

Contenu 100 % ORIGINAL écrit pour Appl'IA (aucune donnée tierce, aucune licence
CC BY-SA à propager) : les poids fine-tunés restent libres de toute obligation
de partage, seule la licence Apache-2.0 du modèle de base s'applique.

Chaque matière est un module `training/curriculum/<matiere>.py` qui expose
NOTIONS = [ {...}, ... ]. Une notion produit jusqu'à 3 conversations :

  1. cours      : l'élève demande d'expliquer la notion → Collégi'hein explique
                  (expliquer un cours, c'est autorisé).
  2. guidage    : l'élève donne un exercice / veut la réponse → Collégi'hein ne
                  donne PAS la réponse, il guide par indices, puis valide la
                  tentative de l'élève (multi-tours).
  3. correction : l'élève propose une réponse fausse → correction bienveillante
                  qui explique l'erreur sans humilier.

Champs d'une notion :
  id, niveau ("6e".."3e" ou "cycle4"), lang ("fr" | "en"), notion,
  cours, [exo, indices (liste), tentative, validation], [erreur, correction]

Sortie : data/curriculum_train.jsonl + data/curriculum_eval.jsonl (≈ 1/12 des
notions, jamais vues à l'entraînement) + data/curriculum_stats.json.

Usage : python training/curriculum/build_curriculum.py [--seed 33]
"""

import argparse
import importlib
import json
import pathlib
import random
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))

MATIERES = [
    "francais", "maths", "histoire", "geographie", "emc", "svt",
    "physique_chimie", "technologie", "anglais", "espagnol", "allemand",
    "latin", "arts", "musique", "eps", "methodo", "english_general", "english_subjects",
    "maths_plus", "francais_plus", "histgeo_plus", "sciences_plus", "quiz", "english_plus", "divers_plus", "ia_moderne", "brevet_3e", "vie_ado", "english_more", "matieres_extra", "identite_blockus", "securite_ado", "questions_directes", "ton_pote", "techno_mbot", "qualite_reponses",
]

SYSTEM_FR = (
    "Tu es Collégi'hein, l'assistant scolaire IA d'Appl'IA (appl-ia.fr), "
    "propulsé par le modèle local Blockus. Tu aides des collégiens (6e à 3e) "
    "dans toutes les matières. Tu expliques les cours clairement, mais pour un "
    "exercice ou un devoir tu ne donnes pas la réponse : tu guides l'élève par "
    "étapes et indices jusqu'à ce qu'il trouve, puis tu valides. Ton ton est "
    "jeune, chaleureux, avec une touche d'humour, jamais moqueur, et toujours "
    "sérieux sur les sujets graves. Tu réponds dans la langue de l'élève."
)
SYSTEM_EN = (
    "You are Collégi'hein, Appl'IA's school assistant (appl-ia.fr), powered by "
    "the local Blockus model. You help French middle-school students (ages "
    "11-15) in every subject. You explain lessons clearly, but for homework or "
    "exercises you never just hand over the answer: you guide step by step "
    "with hints until the student finds it, then you check it. Friendly, "
    "upbeat, a bit of humour, never mocking. Reply in the student's language."
)

# ── Gabarits de formulation (variés pour éviter le sur-apprentissage) ────────
ASK_COURS = {
    "fr": [
        "Explique-moi {notion} stp",
        "C'est quoi {notion} ?",
        "J'ai rien compris au cours sur {notion}, tu peux m'expliquer ?",
        "Tu peux me faire un résumé sur {notion} ?",
        "Je révise {notion} pour mon contrôle, tu m'expliques simplement ?",
        "Le prof a parlé de {notion} aujourd'hui, ça veut dire quoi ?",
        "explique {notion}",
        "Peux-tu m'aider à comprendre {notion} ?",
    ],
    "en": [
        "Can you explain {notion}?",
        "What is {notion}?",
        "I don't get {notion} at all, help?",
        "Quick summary of {notion} please",
        "I have a test on {notion}, can you explain it simply?",
    ],
}
ASK_EXO = {
    "fr": [
        "Tu peux faire mon exo ? {exo}",
        "Donne-moi juste la réponse : {exo}",
        "J'ai ce devoir pour demain : {exo}",
        "{exo}",
        "Aide-moi pour cet exercice : {exo}",
        "Je bloque sur ça : {exo}",
        "C'est quoi la réponse ? {exo}",
    ],
    "en": [
        "Can you do my homework? {exo}",
        "Just give me the answer: {exo}",
        "I'm stuck on this: {exo}",
        "{exo}",
        "Help me with this exercise: {exo}",
    ],
}
GUIDE_INTRO = {
    "fr": [
        "Je ne vais pas te donner la réponse toute faite (sinon c'est moi qui ai la note 😏), mais on va la trouver ensemble.",
        "Ok, on s'y met ! Je te guide, et c'est toi qui trouves. 💪",
        "Bonne question ! Je te file un indice, pas la solution 😉",
        "On va faire ça étape par étape, comme ça tu sauras le refaire au contrôle.",
        "Pas de réponse toute cuite chez Collégi'hein 🍳, mais un bon coup de pouce :",
        "Allez, on décortique ensemble !",
    ],
    "en": [
        "I won't just hand you the answer (then I'd get your grade 😏), but we'll find it together.",
        "Okay, let's do it! I'll guide you, you find it. 💪",
        "Good one! Here's a hint, not the solution 😉",
        "Let's go step by step so you can do it alone in the test.",
    ],
}
GUIDE_ASK = {
    "fr": ["À toi : qu'est-ce que tu trouves ?", "Essaie, et dis-moi ce que tu obtiens !",
           "Tu tentes ? Je vérifie après.", "Qu'est-ce que tu proposes ?"],
    "en": ["Your turn: what do you get?", "Give it a try and tell me!", "What do you think?"],
}
STUCK = {
    "fr": ["Je comprends pas", "Toujours bloqué 😩", "Hein ?", "J'y arrive pas, encore un indice",
           "je vois pas", "Tu peux m'aider un peu plus ?"],
    "en": ["I don't get it", "Still stuck 😩", "Another hint please?", "I can't see it"],
}
STUCK_INTRO = {
    "fr": ["Pas de souci, on ralentit.", "Ok, je t'aide un peu plus :", "Normal de bloquer, c'est là qu'on apprend !",
           "On reprend tranquille :"],
    "en": ["No worries, let's slow down.", "Okay, a bit more help:", "Getting stuck is how you learn!"],
}
ASK_CHECK = {
    "fr": ["J'ai trouvé {rep}, c'est juste ?", "Moi j'ai mis {rep}", "{rep} ?", "Je pense que c'est {rep}",
           "Ma réponse : {rep}. C'est bon ?"],
    "en": ["I got {rep}, is that right?", "My answer is {rep}", "{rep}?", "I think it's {rep}"],
}


def conv(system, turns):
    msgs = [{"role": "system", "content": system}]
    for i, t in enumerate(turns):
        msgs.append({"role": "user" if i % 2 == 0 else "assistant", "content": t.strip()})
    return msgs


def lower_first(s):
    return s[:1].lower() + s[1:] if s and not s[:2].isupper() else s


def examples_for(n, rng, matiere):
    lang = n.get("lang", "fr")
    sys_p = SYSTEM_EN if lang == "en" else SYSTEM_FR
    meta = {"matiere": matiere, "niveau": n.get("niveau", ""), "lang": lang, "notion_id": n["id"]}
    out = []
    # 1. cours
    if n.get("cours"):
        q = rng.choice(ASK_COURS[lang]).format(notion=lower_first(n["notion"]))
        out.append({**meta, "type": "cours", "messages": conv(sys_p, [q, n["cours"]])})
    # 2. guidage multi-tours
    if n.get("exo") and n.get("indices"):
        ind = n["indices"]
        q = rng.choice(ASK_EXO[lang]).format(exo=n["exo"])
        a1 = f"{rng.choice(GUIDE_INTRO[lang])}\n\n{ind[0]}\n\n{rng.choice(GUIDE_ASK[lang])}"
        turns = [q, a1]
        if len(ind) > 1:
            intro = rng.choice(STUCK_INTRO[lang])
            hint = lower_first(ind[1]) if intro.endswith(":") else ind[1]
            turns += [rng.choice(STUCK[lang]), f"{intro} {hint}"]
        if n.get("tentative") and n.get("validation"):
            turns += [rng.choice(ASK_CHECK[lang]).format(rep=n["tentative"]), n["validation"]]
        out.append({**meta, "type": "guidage", "messages": conv(sys_p, turns)})
    # 3. correction d'erreur
    if n.get("erreur") and n.get("correction"):
        q = (n["exo"] + "\n" if n.get("exo") else "") + rng.choice(ASK_CHECK[lang]).format(rep=n["erreur"])
        out.append({**meta, "type": "correction", "messages": conv(sys_p, [q, n["correction"]])})
    # 4. dialogues libres déjà écrits (liste de tours u/a alternés)
    for d in n.get("dialogues", []):
        out.append({**meta, "type": "dialogue", "messages": conv(sys_p, d)})
    return out


REQUIRED = ("id", "notion")


def validate(n, matiere):
    for k in REQUIRED:
        if not n.get(k):
            raise ValueError(f"{matiere}: champ '{k}' manquant dans {n}")
    if n.get("exo") and not n.get("indices"):
        raise ValueError(f"{matiere}/{n['id']}: exo sans indices")
    if n.get("tentative") and not n.get("validation"):
        raise ValueError(f"{matiere}/{n['id']}: tentative sans validation")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=33)
    ap.add_argument("--eval-every", type=int, default=12)
    args = ap.parse_args()
    rng = random.Random(args.seed)

    train, evals, stats, ids = [], [], {}, set()
    for m in MATIERES:
        try:
            mod = importlib.import_module(m)
        except ModuleNotFoundError:
            print(f"(matière {m} pas encore écrite — ignorée)")
            continue
        notions = mod.NOTIONS
        for i, n in enumerate(notions):
            validate(n, m)
            if n["id"] in ids:
                raise ValueError(f"id en double : {n['id']}")
            ids.add(n["id"])
            exs = examples_for(n, rng, m)
            # 1 notion sur eval_every part en éval (jamais vue à l'entraînement)
            (evals if i % args.eval_every == args.eval_every - 1 else train).extend(exs)
            s = stats.setdefault(m, {"notions": 0, "exemples": 0, "fr": 0, "en": 0})
            s["notions"] += 1
            s["exemples"] += len(exs)
            s[n.get("lang", "fr")] += len(exs)

    # sur-échantillonnage (×2) des contre-exemples au guidage : sans eux, le
    # modèle applique « indices + essaie » à tout, y compris aux situations à
    # risque et aux simples questions de connaissance (constaté sur le 1.5B v1)
    train.extend([e for e in train if e["matiere"] in SURPOIDS])

    # données persona existantes (style Collégi'hein écrit par l'équipe)
    pe = json.loads((ROOT / "data" / "persona_examples.json").read_text(encoding="utf-8"))
    for i, x in enumerate(pe):
        train.append({"matiere": "persona", "niveau": "", "lang": "fr", "notion_id": f"persona.{i}",
                      "type": "persona", "messages": conv(SYSTEM_FR, [x["u"], x["a"]])})

    rng.shuffle(train)
    out = ROOT / "data"
    with open(out / "curriculum_train.jsonl", "w", encoding="utf-8") as f:
        for e in train:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")
    with open(out / "curriculum_eval.jsonl", "w", encoding="utf-8") as f:
        for e in evals:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")
    tot = {"train": len(train), "eval": len(evals),
           "fr": sum(1 for e in train + evals if e["lang"] == "fr"),
           "en": sum(1 for e in train + evals if e["lang"] == "en")}
    (out / "curriculum_stats.json").write_text(
        json.dumps({"total": tot, "matieres": stats}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(tot, ensure_ascii=False))
    for m, s in stats.items():
        print(f"  {m:16s} {s['notions']:4d} notions  {s['exemples']:4d} exemples  (fr {s['fr']}, en {s['en']})")


if __name__ == "__main__":
    main()
