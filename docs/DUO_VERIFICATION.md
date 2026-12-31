# Duo Blockus : Répondeur + Vérificateur

La fonctionnalité bêta `duo` fait relire une réponse par un second rôle Blockus avant de la présenter comme validée.

## Boucle

1. Le Répondeur produit une réponse initiale avec les outils existants.
2. Le Vérificateur audite la question et la réponse, puis retourne un JSON `{"ok": true|false, "feedback": "..."}`.
3. Si la réponse est refusée, le Répondeur la révise.
4. Le cycle recommence jusqu'à validation explicite ou jusqu'à la limite de révisions.

La boucle est bornée : `BLOCKUS_DUO_ROUNDS` définit le nombre maximal de révisions (défaut `1`, maximum `2`). Une réponse n'est marquée `approved` que si le Vérificateur accepte explicitement sa version finale. Le prompt système d'origine est transmis aux deux rôles pour préserver les consignes de sécurité.

Ce mécanisme améliore les réponses et peut produire des exemples SFT. Il ne modifie pas automatiquement les poids du modèle : le fine-tuning reste une étape GPU séparée.

## Activation bêta

```bash
BLOCKUS_BETA=1 BLOCKUS_DUO=1 python training/serve_local.py
```

- `BLOCKUS_DUO=1` active le duo uniquement quand `BLOCKUS_BETA=1`.
- `metadata.duo=false` désactive le duo pour une requête.
- Les messages purement sociaux et les exercices détectés contournent le duo.
- En streaming, le brouillon et la vérification sont bufferisés, puis la réponse finale est streamée. Le mode normal reste inchangé.
- La réponse JSON `/v1/messages` et l'événement SSE `blockus_duo` exposent `approved` et `rounds`.

Le duo ajoute plusieurs générations du modèle : la latence peut donc augmenter fortement.

## Apprentissage SFT opt-in

Par défaut, aucun message utilisateur n'est enregistré par le duo. Pour exporter uniquement les réponses explicitement validées :

```bash
BLOCKUS_BETA=1 BLOCKUS_DUO=1 BLOCKUS_DUO_LEARN=1 \
BLOCKUS_DUO_DATASET=/chemin/duo_verified_sft.jsonl \
python training/serve_local.py
```

Le fichier utilise le format JSONL `messages` attendu par `training/prepare_sft.py`. Il doit être relu, dédupliqué et évalué séparément avant tout fine-tuning.

## Tests

```bash
python -m pytest training/test_duo.py training/test_serve_duo.py -v
```

Les tests couvrent la validation directe, la révision récursive, les JSON invalides, la borne de récursion et la compatibilité SFT de l'export.
