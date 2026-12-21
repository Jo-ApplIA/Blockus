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

## Intelligence Core (bêta)

La branche bêta ajoute un routeur de tâches, des consignes de vérification et un profil de style léger par utilisateur. Blockus s'inspire d'idées publiques associées à Mistral (agents), Qwen (multilingue et code), DeepSeek (vérification) et Llama (suivi d'instructions), sans copier leurs poids ni leurs éléments privés.

Le profil de style ne conserve que des compteurs d'expressions familières autorisées, isolés par un hash de l'identifiant utilisateur. Aucun message complet, faute, identifiant brut ou information personnelle n'est enregistré. Désactivation globale : `BLOCKUS_USER_STYLE=0`. Désactivation par requête : `metadata.user_style=false`. Le fichier local généré est ignoré par Git ; sur Railway, utiliser `BLOCKUS_STYLE_PATH` pour le placer sur un volume persistant.

Le fine-tuning LoRA reste une étape séparée : le modèle de base Transformers doit être fourni localement et le résultat doit réussir les évaluations avant tout remplacement du GGUF.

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

Les fonctions expérimentales restent isolées dans les branches `beta/*` et ne sont publiées aux utilisateurs finaux qu'après validation via l'onglet « Merge Push ».

Voir aussi :
- `modeles/README.md`
- `config/model.json`
- `config/features.json`
- `local/README.md`
