# Sécurité — Blockus

Dernière mise à jour : 31 décembre 2026.

## Signaler une vulnérabilité

Si tu trouves une vulnérabilité de sécurité, évite de publier des détails permettant son exploitation dans une issue publique.

Utilise de préférence un canal privé disponible sur le profil ou le dépôt GitHub du projet pour transmettre :

- une description claire du problème ;
- les versions ou commits concernés ;
- les étapes minimales pour reproduire le problème ;
- l'impact observé ;
- une proposition de correction si tu en as une.

Ne joins jamais de mots de passe, clés API, tokens ou données personnelles réelles.

## Secrets

Les secrets de déploiement doivent rester hors du dépôt. Utilise les variables d'environnement et les secrets du fournisseur d'hébergement.

## Dépendances

Les dépendances doivent être vérifiées avant mise à jour. Une mise à jour de sécurité ne doit pas être fusionnée sans vérifier qu'elle ne casse pas le runtime ou les tests.

## Modèles

Les fichiers de modèles volumineux et leurs licences doivent être vérifiés avant redistribution. Les fichiers provenant d'un fournisseur tiers ne doivent pas être présentés comme des modèles entraînés par Blockus sans preuve.

## Réponse aux incidents

En cas d'incident, la priorité est :

1. limiter l'exposition ;
2. identifier le composant concerné ;
3. corriger et tester ;
4. documenter le correctif ;
5. publier une information utile lorsque cela est nécessaire.
