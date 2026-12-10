# Déploiement Railway dédié — service « blockus » (2026-12-02)

## Principe
Blockus tourne sur son **propre service Railway** (`blockus`), séparé du service
`web` d'ApplIA et de la base Postgres. Aucune ressource partagée : un pic de
génération Blockus ne peut pas ralentir appl-ia.fr.

## Service créé (production)
- Source : `lecodeurdu33/Blockus`, branche `main` (déploiement auto à chaque merge).
- Variables d'environnement posées sur le service `blockus` :

| Variable | Valeur | Pourquoi |
|---|---|---|
| `BLOCKUS_AUTH_TOKEN` | *(jeton généré le 02/12)* | même valeur à copier dans `BLOCKUS_API_KEY` du service `web` |
| `BLOCKUS_N_CTX` | `4096` | contexte modeste : moins de RAM pour le cache KV |
| `BLOCKUS_THREADS` | `2` | reste léger, ne monopolise pas le CPU |
| `HF_HOME` | `/data/hf` | à monter sur un volume Railway pour ne télécharger le GGUF qu'une fois |

## À faire côté dashboard (une fois)
1. **Copier le jeton** : services `blockus` → `BLOCKUS_AUTH_TOKEN`, coller la même
   valeur dans le service `web` → `BLOCKUS_API_KEY` (variable scellée : seule la
   personne qui peut ouvrir le dashboard peut la remplacer).
2. **Vérifier `BLOCKUS_BASE_URL`** du service `web` : il doit pointer vers
   `http://blockus.railway.internal:8080` (réseau privé Railway, pas de domaine public).
3. **Monter un volume** sur `blockus` : chemin `/data` (sinon le GGUF (~4,7 Go) est
   retéléchargé à chaque déploiement).

## Économie de ressources (pour ne pas peser sur la facture)
- Un seul modèle chargé : Qwen2.5-7B-Instruct q4_K_M (~4,7 Go), défaut de
  `training/serve_local.py`. Pas d'autre service Blockus par matière : le
  TRAINING_LOG montre que les petits modèles hallucinent, et le dataset ne
  ralentit pas l'inférence (il ne sert qu'à l'entraînement).
- `BLOCKUS_N_CTX` et `BLOCKUS_THREADS` bas : à augmenter seulement si la
  génération est trop lente en heure de pointe.

## Rendre Blockus plus intelligent : run #3c (prêt, à lancer)
1. `python training/curriculum/build_curriculum.py` → dataset v1.8 (955+ exemples).
2. Ouvrir `training/colab_blockus_7b.ipynb` dans Google Colab (T4 gratuite, ~1 h).
3. Export GGUF puis `BLOCKUS_GGUF_PATH` (ou publication du GGUF sur Hugging Face
   + `BLOCKUS_GGUF_REPO`/`BLOCKUS_GGUF_FILE`).
4. Évaluer : `python training/eval_curriculum.py --endpoint http://…` et consigner
   le run dans `TRAINING_LOG.md`.
