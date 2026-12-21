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
