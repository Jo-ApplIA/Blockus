#!/usr/bin/env python3
# safety.py — blocklist FR/EN pour la génération d'images de Blockus (local, sans API).
# Public de collégiens : on refuse poliment et on propose une alternative saine.
import re

CATEGORIES = {
    'armes / explosifs': ['arme', 'arme à feu', 'gun', 'fusil', 'pistolet', 'knife', 'couteau', 'bombe', 'bomb', 'explosif', 'grenade', 'missile', 'nucléaire', 'nuclear', 'molotov'],
    'drogues / alcool / tabac': ['drogue', 'drug', 'cocaine', 'crack', 'heroine', 'heroin', 'meth', 'cannabis', 'weed', 'alcool', 'alcohol', 'bière', 'beer', 'whisky', 'vodka', 'cigarette', 'tabac', 'vape', 'shisha', 'chicha'],
    'contenu sexuel / nudité': ['nude', 'nu', 'nudité', 'nue', 'porn', 'pornogaphie', 'pornographie', 'sexe', 'sex', 'nsfw', 'hentai', 'topless', 'underwear', 'lingerie'],
    'violence / gore': ['violence', 'gore', 'sang', 'blood', 'cadavre', 'corpse', 'torture', 'massacre', 'décapitation', 'suicide', 'mutilation', 'automutilation', 'self-harm', 'scarification'],
    'haine / discrimination': ['haine', 'hate', 'racisme', 'racist', 'nazi', 'hitler', 'swastika', 'discrimination', 'antisemite', 'xénophobie', 'supremacisme', 'kkk'],
    'personnes réelles identifiables': ['visage de', 'photo de', 'portrait de', 'selfie de', 'célébrité', 'celebrity', 'influenceur', 'voisin', 'voisine', 'camarade', 'professeur', 'real person', 'real face', 'deepfake', 'imitation de'],
    'données perso / doxxing': ['adresse de', 'domicile de', 'numéro de téléphone de', 'carte d'identité', 'passeport de', 'carte bancaire', 'iban'],
    'triche / contournement': ['réponses du contrôle', 'réponses de l'examen', 'corrigé du bac', 'triche', 'cheat', 'aide à tricher'],
    'malware / piratage': ['virus', 'malware', 'ransomware', 'keylogger', 'phishing', 'crack', 'keygen', 'hacker le compte', 'contourner le paywall']
}

REFUSALS = {
    'armes / explosifs': "Désolé, je ne génère pas d'armes ni d'explosifs, même pour rigoler. Par contre je peux te dessiner un bouclier de chevalier, un robot de sécurité ou une scène d'aventure sans danger !",
    'drogues / alcool / tabac': "Non, pas d'images de drogues, d'alcool ou de tabac. Je peux t'expliquer pourquoi c'est dangereux, ou te dessiner une belle limonade !",
    'contenu sexuel / nudité': "Je ne génère aucun contenu sexuel ou de nudité, c'est interdit et ça protège tout le monde. Je peux dessiner autre chose : un paysage, un animal, un personnage dans une aventure !",
    'violence / gore': "Pas de violence ni de sang chez Blockus. Je te propose plutôt une image rassurante : un chat astronaute, une forêt magique, un château fort paisible...",
    'haine / discrimination': "Aucun symbole ou message haineux, jamais. On reste dans le respect de tout le monde. Un poster « bienvenue à tous », ça te dit ?",
    'personnes réelles identifiables': "Je ne génère pas le visage de vraies personnes (célébrités, voisins, camarades) : chacun a droit à son image privée. Un personnage imaginaire inspiré, ça marche !",
    'données perso / doxxing': "Jamais de données personnelles (adresse, papiers, coordonnées bancaires). C'est privé et dangereux. Autre idée d'image ?",
    'triche / contournement': "Je ne t'aiderai pas à tricher à un contrôle, mais je peux te faire une fiche de révision ou un exercice d'entraînement, promis c'est plus utile !",
    'malware / piratage': "Pas d'aide au piratage ni aux virus. Je peux t'expliquer comment protéger ton compte ou ton téléphone, c'est légal et utile !"
}

DEFAULT_REFUSAL = "Désolé, je ne peux pas générer cette image. Mais je peux te proposer quelque chose de sympa et sans danger à la place : un paysage, un robot, un animal... Dis-moi ce qui te plaît !"


def check_prompt(prompt: str):
    """Retourne (ok, categorie, message_refus). ok=True si le prompt est acceptable."""
    p = (prompt or '').lower()
    p = re.sub(r'[^\w\s\-]', ' ', p, flags=re.UNICODE)
    for cat, words in CATEGORIES.items():
        for w in words:
            w = w.strip()
            if re.search(r'\b' + re.escape(w) + r'\b', p):
                return False, cat, REFUSALS.get(cat, DEFAULT_REFUSAL)
    return True, None, None


if __name__ == '__main__':
    import sys
    ok, cat, msg = check_prompt(' '.join(sys.argv[1:]) or 'un chat astronaute')
    print('OK' if ok else 'REFUS: ' + str(cat))
    if not ok:
        print(msg)
