# Blockus 🤖

Blockus est l'IA générale locale de SYNORA par Jo/Joseph, **(sur https://jo-applia.github.io/)** : chat, code, web, mémoire, outils et orchestration multi-agent.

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

La bêta ajoute un routeur de tâches, des consignes de vérification, un dataset SFT v2 et une adaptation légère du style par utilisateur. Les inspirations sont les approches publiquement décrites de Mistral (agents), Qwen (multilingue et code), DeepSeek (vérification) et Llama (suivi d'instructions), sans copier leurs poids ni leurs éléments privés.

Le profil de style ne conserve que des compteurs d'expressions familières autorisées, isolés par un hash de l'identifiant utilisateur. Aucun message complet ni identifiant brut n'est enregistré. Désactivation globale : `BLOCKUS_USER_STYLE=0`. Désactivation par requête : `metadata.user_style=false`. Le fichier local est placé dans `~/.blockus/user_style_profiles.json` ; utilise `BLOCKUS_STYLE_PATH` pour choisir un emplacement persistant.

Entraînement et évaluation : voir [docs/ENTRAINEMENT_INTELLIGENCE_V2.md](docs/ENTRAINEMENT_INTELLIGENCE_V2.md). Le fine-tuning requiert un checkpoint Transformers local et un GPU ; le GGUF vendored sert à l'inférence, pas directement au fine-tuning.

La bêta `duo` ajoute un Répondeur et un Vérificateur Blockus avec révisions récursives bornées et export SFT opt-in : voir [docs/DUO_VERIFICATION.md](docs/DUO_VERIFICATION.md).

## Architecture

`training/serve_local.py` expose :

- `/v1/messages` pour l'API compatible Anthropic
- `/api/chat` pour l'ancienne API
- `/health` pour la supervision

Pour les faits, maths et code, `training/verification.py` ajoute une boucle bornée
**Blockus Répondant → Blockus Vérificateur → correction**, avec recherche web en amont lorsque
c'est utile. Les deux rôles partagent le modèle local ; aucun dataset n'est écrit pendant cette
boucle. Voir [docs/RECHERCHE_WEB_ET_DONNEES.md](docs/RECHERCHE_WEB_ET_DONNEES.md).

Les fonctions bêta sont isolées derrière les flags existants et restent publiables ensuite via le panneau d'administration **Merge Push**.

## Déploiement Cloudflare Pages

Le projet Cloudflare Pages **blockus** ([blockus.pages.dev](https://blockus.pages.dev)) est relié à ce dépôt GitHub :

- chaque push sur `main` déclenche un déploiement de production automatique ;
- le site statique est servi depuis `web/`, les fonctions depuis `functions/` ;
- `/v1/messages` et `/api/media` proxifient vers le serveur Blockus local via le tunnel Cloudflare `blockus-server`.

Variables d'environnement à définir dans Cloudflare Pages (production et preview) :

- `BLOCKUS_BACKEND_URL` : URL publique du tunnel `blockus-server` ;
- `BLOCKUS_BACKEND_TOKEN` : clé secrète vérifiée par le serveur local.

Les comptes et badges utilisent la base D1 `blockus-badges` via le binding `DB`. La migration est dans `migrations/0001_blockus_accounts_badges.sql` et la documentation fonctionnelle dans `docs/BADGES.md`.

Le site vitrine reste sur GitHub Pages ([jo-applia.github.io](https://jo-applia.github.io/)) : GitHub garde le code et la vitrine, Cloudflare sert l'application Blockus et son API.

## Windows

`local/Blockus-Serveur.exe` peut faire tourner le modèle directement sur une machine Windows sans GPU.

Le lanceur :
1. cherche le GGUF local ;
2. peut récupérer les shards manquants depuis **GitHub LFS** ;
3. vérifie leur taille et leur SHA-256 ;
4. démarre le serveur local ;
5. garde le tunnel Cloudflare séparé de la gestion du modèle.

## Tests

La CI vérifie notamment que le runtime n'utilise plus `from_pretrained`, qu'aucune URL de modèle Hugging Face n'est appelée par le serveur/launcher, et que toutes les fonctionnalités sont déclarées publiques dans `config/features.json`.

## Publication

Les fonctionnalités de Blockus sont disponibles pour tous les utilisateurs (`betaOnly: false`, `publishedToAll: true` dans `config/features.json`). Les changements restent validés par branches et pull requests avant publication.

## Documentation du projet

- [`LEGAL.md`](LEGAL.md) — informations légales et licences
- [`PRIVACY.md`](PRIVACY.md) — confidentialité et données
- [`TERMS.md`](TERMS.md) — conditions d'utilisation
- [`SECURITY.md`](SECURITY.md) — signalement des vulnérabilités
- [`CONTRIBUTING.md`](CONTRIBUTING.md) — règles de contribution

Voir aussi :
- `modeles/README.md`
- `config/model.json`
- `config/features.json`
- `local/README.md`
