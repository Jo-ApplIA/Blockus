# Blockus

**Blockus** est l'**IA générative** de Joseph (fondateur d'Appl'IA, appl-ia.fr) : un modèle de langage, de la même famille technologique que Claude (Anthropic) ou ChatGPT (OpenAI), mais plus petit et 100 % local — site prévu : **appl-ia.fr**.

## Arborescence
- `prompts/system.collegihein.md` : **prompt par défaut du serveur** (Collégi'hein, ton « pote », court). `BLOCKUS_PERSONA=collegihein` (défaut) garde l'identité Collégi'hein même si l'appli envoie son propre prompt ; `BLOCKUS_SYSTEM_PROMPT=prompts/system.safe.md` pour revenir à l'ancien.
- `prompts/system.safe.md` : ancien prompt système renforcé (« safe ») — **bêta uniquement**
- `prompts/system.safe.en.md` : version anglaise du prompt
- `training/memoire.py` : mémoire vectorielle 100 % locale (TF-IDF + JSONL, zéro database) — `BLOCKUS_MEMOIRE=0` pour couper
- `config/features.json` : flags de fonctionnalités (bêta / Merge Push)

## Règle de déploiement
Toute nouveauté est réservée aux bêta-testeurs (`betaOnly: true`, `publishedToAll: false`)
jusqu'à publication manuelle dans l'onglet **« Merge Push »** du panel admin d'Appl'IA.

## Workflow de contribution
Branche dédiée -> pull request -> merge. Pas de push direct sur `main` (sauf bootstrap initial).

## Génération d'images 100 % locale (bêta)
- Nouveau flag "imageGenerationLocal" dans "config/features.json" (bêta-only, Merge Push).
- Modèles libres : **Stable Diffusion 1.5** (CreativeML Open RAIL-M) sur 8 Go, **SDXL** (Open RAIL++) prévu pour les 20 Go cibles.
- Voir "image/README.md" : diffusers (GPU/20 Go) ou stable-diffusion.cpp ggml q8 (~2,1 Go, CPU/8 Go).
- Sécurité : "image/safety.py" (blocklist FR/EN) + safety checker ON. Voir "prompts/system.safe.md" v1.3.
- Entrée : python image/generate.py "un robot gentil" out.png  ou  python image/serve_images.py → POST /api/image {"prompt": "..."}

## Serveur local v2 — rapide et compatible chat Appl'IA (2026-11-13)
- `training/serve_local.py` v2 : sert **/v1/messages compatible Anthropic** (JSON + stream SSE),
  plus l'ancienne route `/api/chat` et un `/health`. Toujours **100 % local, sans API externe**.
- Le chat d'Appl'IA s'y connecte avec `BLOCKUS_BASE_URL` (ex. `http://blockus.railway.internal:8080`)
  + `BLOCKUS_API_KEY` (= `BLOCKUS_AUTH_TOKEN` du serveur).
- **Vitesse** : cache KV réutilisé entre les tours (`cache_prompt`), `n_batch` 512, serveur threadé,
  modèle chargé en arrière-plan (le port répond tout de suite), streaming token par token.
- **Mémoire** : Blockus émet des balises `<memory:...>` quand l'outil `save_memory` est proposé —
  Appl'IA les enregistre dans la page /memory de l'élève.
- **Railway** : `Dockerfile` + `requirements.txt` à la racine. Volume conseillé : monter `/data`
  et mettre `HF_HOME=/data/hf` pour ne télécharger le GGUF qu'une seule fois.
- **Trace d'activité** (repo applia) : le chat affiche en direct 🧠 réflexion, 🔧 outils, 💾 mémoire.

## Persona « Assistant IA » + recherche web gratuite (bêta, 2026-12-10)
- `prompts/system.assistant.md` + `BLOCKUS_PERSONA=assistant` : Blockus devient un assistant IA général (même famille que ChatGPT ou Claude) ; dès qu'on lui demande un devoir, il applique la **méthode Collégi'hein** (il guide, donne des indices, ne livre jamais la réponse finale d'un coup).
- Nouveau outil agent `<outil:web:requête>` : **recherche web gratuite** (DuckDuckGo HTML), sans clé API, **sans base de données** (petit cache RAM de 60 requêtes). `BLOCKUS_WEB=0` pour désactiver.
- Stratégie données : **zéro database** — historique en RAM par requête, mémoire via balises `<memory:...>`, fiches = JSON statique. Si un jour il faut une vraie base : APIs gratuites (Supabase, Neon, Upstash, Turso). Voir `docs/RECHERCHE_WEB_ET_DONNEES.md`.

## Mémoire vectorielle locale (bêta, 2026-12-11)
- `training/memoire.py` : l'étape « mémoire intelligente » du plan v4 — embeddings → base vectorielle → recherche — en restant **zéro database, zéro API, zéro dépendance** : vecteurs creux TF-IDF calculés en Python pur, recherche par cosinus, persistance en JSONL (`data/memoire_local.jsonl`, déplaçable avec `BLOCKUS_MEMOIRE_PATH`).
- Boucle fermée en local : le serveur extrait lui-même les balises `<memory:...>` des réponses et les stocke (elles continuent aussi leur chemin vers l'appli, inchangées) ; à la question suivante, les souvenirs liés sont injectés en fin de dernier message (comme les fiches, le début du prompt reste en cache).
- Les souvenirs sont séparés par élève (`metadata.user_id` de la requête, comme chez Anthropic ; sinon « anonyme »).
- Tests : `python -m pytest training/test_memoire.py -v` (sans modèle, sans réseau). CLI : `python training/memoire.py ajouter|chercher|compter`.
