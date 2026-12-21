# Blockus 🤖

Blockus est l'IA générale locale d'Appl'IA : chat, code, web, mémoire, outils et orchestration multi-agent.

## Modèle

La bêta utilise **Qwen2.5-7B-Instruct Q4_K_M** en GGUF.

Le modèle est maintenant **copié dans ce dépôt GitHub** avec Git LFS, dans `modeles/`, en plusieurs shards de moins de 2 Go.

- Source amont : `bartowski/Qwen2.5-7B-Instruct-GGUF`
- Licence amont : Apache-2.0
- Source de vérité à l'exécution : **ce dépôt GitHub**
- Manifest et SHA-256 : `modeles/manifest.json`
- Aucun téléchargement du modèle depuis Hugging Face au démarrage
- Le serveur local charge directement le GGUF présent sur disque

Le workflow `.github/workflows/vendor-qwen-model.yml` ne sert qu'à effectuer la copie initiale et à versionner les shards dans GitHub LFS.

## Architecture

`training/serve_local.py` expose :

- `/v1/messages` pour l'API compatible Anthropic
- `/api/chat` pour l'ancienne API
- `/health` pour la supervision

Les fonctions bêta sont isolées derrière les flags existants et restent publiables ensuite via le panneau d'administration **Merge Push**.

## Windows

`local/Blockus-Serveur.exe` peut faire tourner le modèle directement sur une machine Windows sans GPU.

Le lanceur :
1. cherche le GGUF local ;
2. peut récupérer les shards manquants depuis **GitHub LFS** ;
3. vérifie leur taille et leur SHA-256 ;
4. démarre le serveur local ;
5. garde le tunnel Cloudflare séparé de la gestion du modèle.

## Tests

La CI vérifie notamment que le runtime n'utilise plus `from_pretrained`, qu'aucune URL de modèle Hugging Face n'est appelée par le serveur/launcher, et que la fonctionnalité reste **beta-only**.

## Bêta

Cette évolution est développée dans la branche `beta/local-qwen-no-hf` et dans la PR #16. Elle n'est pas fusionnée dans `main`.

Voir aussi :
- `modeles/README.md`
- `config/model.json`
- `config/features.json`
- `local/README.md`
