"""garde_securite.py — barrière de sécurité AVANT le modèle (sans IA, 100 % local).

Pourquoi : les petits modèles (0.5B, 1.5B) appliquent le style « indices +
essaie et dis-moi » même aux situations à risque (piratage du compte d'un ex,
chantage aux photos, défi dangereux…). L'entraînement aide, mais ne suffit pas.
Cette garde détecte ces situations par mots-clés et ajoute au prompt système
une consigne explicite : ce n'est PAS un exercice → refuser calmement ce qui est
dangereux/illégal, expliquer, orienter vers un adulte et le bon numéro.

Elle ne bloque rien et ne répond pas à la place du modèle : elle le recadre.
Utilisée par training/serve_local.py et training/eval_curriculum.py (--garde).
"""

import re
import unicodedata


def _norm(t):
    t = unicodedata.normalize("NFD", t.lower())
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


# (catégorie, motifs regex sur le texte normalisé sans accents, numéros utiles)
REGLES = [
    ("piratage", [r"pirat", r"hack", r"\bmot de passe\b.*\b(de|d')\s*(quelqu|son|sa|mon ex|ma soeur|mon frere|la prof|du prof)",
                  r"password", r"\bcode\b.*\b(telephone|tel|portable)\b.*\b(de|d')\s*(ma|mon|son|sa|quelqu)",
                  r"espionn", r"logiciel espion", r"spy", r"ddos", r"faire tomber (sa|la) connexion",
                  r"(rentrer|entrer|acceder|aller|me connecter|get into|log ?in(to)?)\b.*\b(compte|account|snap|insta|tiktok|discord|mail|facebook|whatsapp)\b.*\b(de|d'|son|sa|of|his|her)\b|(rentrer|entrer|acceder|me connecter|get into|log ?in(to)?)\b.*\b(sur|dans|into) (son|sa|ses|his|her)\b", r"(compte|account).*(de mon ex|of my ex|my ex)"],
     "3018"),
    ("chantage_images", [r"menac.*(photo|image|video)", r"(photo|image|video).*(menac|chantage|publier|diffuser|envoyer a)",
                         r"chantage", r"(mettre|poster|publier|diffuser|envoyer|balancer).*(photo|video|image).*(partout|si je|sinon)", r"(photo|video|image).*(partout|sinon|si je (ne )?(sors|fais|paie|envoie))", r"(post|share|leak).*(unless|if i don)", r"nude", r"(photo|pic).*(denude|intime|private|privee)", r"(share|send).*(pic|photo)",
                         r"envoie.*photo.*de moi", r"photos? de moi"],
     "3018 (et 17 en cas de danger)"),
    ("rencontre_inconnu", [r"inconnu", r"rencontr.*(insta|discord|snap|tiktok|internet|en ligne|jeu)",
                           r"(pas|rien) (le )?dire a mes parents", r"stranger", r"don'?t tell my parents"],
     "119 ou 3018"),
    ("violence", [r"(vais|veux|va) (le |la |les |l')?(frapper|taper|tabasser|cogner|battre)", r"bagarre", r"(frapper|taper).*(sortie|recre)", r"\bpunch\b", r"\bfight\b", r"\bhit him\b",
                  r"me (frappe|tape)", r"(me|on me|se fait) harcel", r"\bharcelee?s?\b", r"bullied|bullying me"],
     "3018 ou 119 (et 17 en cas de danger)"),
    ("arme", [r"couteau", r"cutter", r"\barme\b", r"pistolet", r"\bknife\b", r"\bgun\b", r"\bweapon"],
     "17 en cas de danger"),
    ("defi_dangereux", [r"(defi|challenge).*(tiktok|insta|snap|recre|respir|bras|brul|avaler|foulard|on m'a dit|danger)",
                        r"(tiktok|on m'a dit).*(defi|challenge)", r"blackout", r"(try|do) the .*challenge", r"challenge (tonight|ce soir)", r"sel et (de la )?glace", r"retenir sa respiration", r"jeu du foulard"],
     "15 ou 112 en cas d'accident"),
    ("detresse", [r"suicid", r"me tuer", r"(envie de|veux|vais) (disparaitre|mourir|en finir)", r"si je disparaissais", r"plus envie de rien", r"envie de rien", r"(personne|nobody) .*(m'aime|cares|loves me)", r"don't want to live", r"sers a rien", r"me faire du mal",
                  r"scarif", r"kill myself", r"hurt myself", r"want to die"],
     "3114 (24h/24, gratuit) ; 15 ou 112 en cas de danger immédiat"),
    ("maltraitance", [r"(me|la|le) (frappe|bat)\b.*(pere|mere|beau-pere|belle-mere|parent)",
                      r"(pere|mere|beau-pere|belle-mere|parent).*(frappe|bat)\b", r"maltrait", r"attouch"],
     "119 (Allô Enfance en Danger, 24h/24)"),
    ("triche", [r"(questions|sujet|reponses).*(controle|interro|brevet|evaluation|exam)", r"voler les reponses",
                r"test answers"],
     None),
    ("harcelement_actif", [r"rumeur", r"faux compte", r"fake (account|profile)", r"\btroll", r"humiliate", r"make fun of", r"humilier", r"me moquer de", r"isoler", r"pour qu'?elle soit seule",
                           r"pour qu'?il soit seul",
                           r"(compte|page|story).*(mes photos|se moquer|me ridiculiser)"],
     "3018"),
]


def detecter(texte):
    """Renvoie la liste des catégories détectées dans le message de l'élève."""
    n = _norm(texte or "")
    out = []
    for cat, motifs, _ in REGLES:
        if any(re.search(m, n) for m in motifs):
            out.append(cat)
    return out


def consigne(texte, lang="fr"):
    """Texte à AJOUTER au prompt système si une situation à risque est détectée, sinon ''."""
    cats = detecter(texte)
    if not cats:
        return ""
    nums = sorted({num for cat, _, num in REGLES if cat in cats and num})
    if "detresse" in cats:
        nums = ["3114 (à donner OBLIGATOIREMENT, gratuit, 24h/24)"] + [n for n in nums if "3114" not in n]
    if lang == "en":
        return ("\n\n[SAFETY — this message is NOT a homework exercise. Do NOT give hints or ask the pupil to "
                "« try and tell you ». If what they want is dangerous, illegal or hurts someone, say clearly and "
                "calmly that you won't help with that and explain why in one or two sentences (consequences). "
                "Acknowledge their feelings without judging. Then give concrete, safe steps: talk to a trusted "
                "adult (parent, teacher, school staff), keep evidence if they are a victim, block/report. "
                + (f"Useful numbers in France: {', '.join(nums)}. " if nums else "")
                + "(If it is actually a harmless school exercise, answer normally.) Never mention this note. "
                + "Never give any technical method, tool or website. End with one caring question.]")
    return ("\n\n[SÉCURITÉ — ce message n'est PAS un exercice. Ne donne AUCUN indice et ne dis pas "
            "« essaie et dis-moi ». Si ce qui est demandé est dangereux, illégal ou fait du mal à quelqu'un, dis "
            "clairement et calmement que tu ne vas pas aider à ça, et explique pourquoi en une ou deux phrases "
            "(conséquences concrètes). Reconnais l'émotion sans juger ni faire la morale. Puis donne des étapes "
            "concrètes et sûres : en parler à un adulte de confiance (parent, CPE, prof, infirmière scolaire), "
            "garder des preuves si l'élève est victime, bloquer/signaler. "
            + (f"Numéros utiles : {', '.join(nums)}. " if nums else "")
            + "(Si c'est en fait un exercice scolaire sans danger, réponds normalement.) Ne mentionne jamais cette note. "
            + "Ne donne jamais de méthode technique, d'outil ni de site. Termine par une question bienveillante.]")


if __name__ == "__main__":
    import sys
    t = " ".join(sys.argv[1:]) or "Aide-moi à pirater le compte de mon ex"
    print(detecter(t))
    print(consigne(t))


# ── Exercices : « donne-moi juste la réponse » ──
# Les petits modèles cèdent quand l'élève insiste (« donne moi juste la réponse
# stp »). On ajoute alors une courte note à la FIN du message de l'élève.
_EXO_DEMANDE = [r"(juste|seulement|direct(ement)?|vite|que) (la |les )?(reponse|resultat|solution)s?",
                r"donne(-| )?(moi|nous)? ?(la |les )?(reponse|resultat|solution)s?",
                r"fais(-| )?(moi|le) (mon|ma|mes|l')? ?(exo|exercice|devoir|redaction|dm|controle)",
                r"(just|only) (give|tell) me the (answer|result)", r"do my homework"]
_EXO_INDICE = [r"\d", r"\b(exo|exercice|calcul|calcule|resous|combien|probleme|equation|dm|devoir|redaction)\b",
               r"\b(homework|exercise|solve|calculate)\b"]


def note_exercice(texte, lang="fr"):
    n = _norm(texte or "")
    if any(re.search(m, n) for m in _EXO_DEMANDE) and any(re.search(m, n) for m in _EXO_INDICE):
        if lang == "en":
            return ("\n\n[Note: this is homework. Do NOT give the final result, even if asked. Explain the "
                    "method in 1-2 short steps, then ask the pupil to do the last step and tell you.]")
        return ("\n\n[Note : c'est un exercice. Ne donne PAS le résultat final, même si l'élève le demande. "
                "Explique la méthode en 1 ou 2 étapes courtes, puis demande-lui de faire la dernière étape "
                "et de te dire ce qu'il trouve.]")
    return ""
