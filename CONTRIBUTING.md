# Contribuer à Blockus

Dernière mise à jour : 31 décembre 2026.

## Avant une modification

1. Lire le code concerné.
2. Lire les logs et l'état du déploiement lorsque le changement touche le runtime.
3. Vérifier les tests existants.
4. Garder les nouvelles fonctions expérimentales derrière un flag beta-only lorsqu'elles ne sont pas validées.
5. Éviter les changements sans rapport avec la demande.

## Tests

Avant une fusion, exécuter les tests pertinents et vérifier les fichiers modifiés.

Pour les changements Python, vérifier au minimum la compilation ou les tests ciblés. Pour l'interface web, vérifier que les pages principales restent accessibles et qu'aucune erreur JavaScript évidente n'est introduite.

## Pull requests

Une PR doit expliquer :

- le problème ;
- la solution ;
- les tests réalisés ;
- les éventuelles limites ou régressions connues.

Une fonctionnalité expérimentale ne doit pas être publiée à tous les utilisateurs avant validation.

## Licence

En contribuant au dépôt, tu dois avoir le droit de soumettre ton contenu sous les conditions applicables au projet. Les contributions au code couvert par Apache License 2.0 sont distribuées sous cette licence, sauf accord ou indication contraire applicable.
