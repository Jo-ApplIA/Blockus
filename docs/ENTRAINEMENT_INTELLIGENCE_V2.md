# Blockus Intelligence Training v2

Cette bêta renforce le comportement général de Blockus sans copier de poids, prompts privés ou données propriétaires de Mistral, Qwen, DeepSeek ou Llama.

## Ce qui est entraîné
Le dataset `data/intelligence_sft_v2.jsonl` contient des exemples originaux couvrant :
- vérification et incertitude ;
- code et prévention des régressions ;
- raisonnement mathématique ;
- réponses courtes et multilingues ;
- orchestration multi-agent ;
- choix d'architecture ;
- prévention du surapprentissage ;
- distinction mémoire / entraînement ;
- mode devoirs : guidage sans donner la dernière étape.

## Base
La cible est Qwen2.5-7B-Instruct, déjà utilisé par Blockus. Le fine-tune est LoRA/QLoRA afin de limiter les ressources.

## Important
Le dépôt peut préparer et versionner l'entraînement, mais le calcul des poids nécessite une machine GPU. Cette PR ne prétend pas avoir exécuté l'entraînement.

Après entraînement :
1. évaluer sur un jeu indépendant jamais vu ;
2. comparer au Qwen de base ;
3. lancer les tests Blockus existants ;
4. exporter le résultat en GGUF ;
5. ne publier qu'après validation bêta.

## Données de style et séparation des évaluations (21/12/2026)

Le dataset SFT v2 a été enrichi avec 24 dialogues originaux, notamment des demandes familières (« wesh », « hein ? », « grave », « en vrai »), des demandes de réponses courtes, du code et des questions générales. Le SFT passe de 38 à 62 exemples.

**Correction importante :** l'ancien YAML utilisait le même JSONL dans `train_files` et `eval_files`. Cette fuite est corrigée : `data/intelligence_sft_v2.jsonl` sert à l'entraînement et `data/intelligence_eval_v2.jsonl` contient 8 prompts séparés. `training/prepare_sft.py` vérifie les JSONL, retire les doublons exacts et refuse les prompts identiques entre train et eval.

L'adaptation du style en direct (par compte) est distincte du fine-tuning : seuls les compteurs d'une liste fermée d'expressions sont mémorisés, jamais les messages. Elle reste réservée à la bêta.
