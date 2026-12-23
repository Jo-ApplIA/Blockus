# Déploiement Cloudflare de Blockus

Blockus utilise Cloudflare Pages pour l'interface et une Pages Function comme passerelle vers le serveur IA Blockus.

## Architecture

`Cloudflare Pages → /v1/messages → Pages Function → BLOCKUS_BACKEND_URL → serveur Blockus`

Le modèle Qwen reste sur le serveur Blockus. Il n'est pas chargé dans Pages.

## Variables Cloudflare

Dans **Workers et Pages → blockus → Settings → Variables and Secrets**, définir en production :

- `BLOCKUS_BACKEND_URL` : URL HTTPS publique qui atteint le serveur Blockus, sans slash final.
- `BLOCKUS_BACKEND_TOKEN` : facultatif, secret correspondant à `BLOCKUS_AUTH_TOKEN` du serveur Blockus.

Ne mets jamais le jeton dans le dépôt GitHub.

## Backend

Le serveur Blockus doit exposer :

- `POST /v1/messages`
- `POST /api/media` pour la copie d'images
- `GET /health`

Le serveur actuel accepte `x-api-key` ou `Authorization: Bearer ...` quand `BLOCKUS_AUTH_TOKEN` est activé.

## Cloudflare Pages

Production :

- branche : `main`
- build command : `exit 0`
- build output directory : `web`

Les Pages Functions restent dans `functions/`, à la racine du dépôt.

