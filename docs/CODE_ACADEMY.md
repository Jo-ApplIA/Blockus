# Blockus Code Academy

Blockus apprend la programmation par progression, pas en récitant une énorme base de snippets.

## Parcours

Python → HTML → CSS → JavaScript → JSON → SQL → Bash → Java → C → C++.

Le parcours est stocké dans `data/coding_curriculum.json` et peut évoluer indépendamment du modèle.

## Sécurité

`training/code_coach.py` fait de l'analyse statique. Il n'exécute jamais le code fourni par l'utilisateur dans le processus du serveur.

Pour une future sandbox d'exécution, utiliser un environnement isolé séparé avec limites CPU/RAM/temps, système de fichiers éphémère et réseau désactivé.
