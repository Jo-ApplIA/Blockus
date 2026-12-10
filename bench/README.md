# Blockus Battle Arena

Benchmark local pour le concours **Blockus vs autres modèles**.

Le benchmark ne prétend pas mesurer « l'intelligence générale » d'un modèle : il mesure seulement une série de comportements définis à l'avance. Les modèles doivent être branchés derrière une API compatible Anthropic `POST /v1/messages`.

## Lancer

```bash
python bench/run.py --endpoint Blockus=http://127.0.0.1:8080
```

Plusieurs concurrents peuvent être comparés avec plusieurs `--endpoint`.

## Catégories v1

Français, raisonnement, maths, code, suivi d'instruction, gestion de l'incertitude, accompagnement scolaire et confidentialité.

Le classement privilégie d'abord le score, puis la latence moyenne. Les critères sont transparents dans `battle_cases.json`.

## Important

Cette arène est une fonctionnalité **bêta**. Elle ne modifie pas le comportement du chat d'Appl'IA et ne publie aucun résultat automatiquement.
