# Plan — serveur-local-machinevirtuelle.exe

Objectif : faire tourner Blockus (IA 100 % locale, jamais d'API externe) sur une
machine virtuelle de 16 Go de RAM chez toi, au lieu du conteneur Railway 5 €
(RAM saturée = lenteur). Railway reste le plan B automatique.

## 1. Architecture

```
Windows (ta machine)
  └─ serveur-local-machinevirtuelle.exe   (icône systray, tout-en-un)
       ├─ VirtualBox : VM "blockus-vm" (Ubuntu Server 24.04, 16 Go RAM, 4-8 vCPU)
       │    └─ venv Python + training/serve_local.py (port 8080)
       └─ cloudflared tunnel  →  URL publique fixe
            └─ Railway (web) : BLOCKUS_BASE_URL pointe vers le tunnel
```

## 2. Phases

- **Phase 0 — VM** : installer VirtualBox, importer une Ubuntu Server 24.04,
  16 Go RAM / 4-8 vCPU / 40 Go disque, redirection de port 8080.
- **Phase 1 — serveur** : dans la VM, `pip install -r requirements.txt`,
  puis `BLOCKUS_THREADS=8 python training/serve_local.py` (le modèle se
  télécharge tout seul dans ~/.cache/huggingface).
- **Phase 2 — tunnel** : `cloudflared tunnel --url http://localhost:8080`
  (gratuit, sans ouvrir de port sur ta box). URL à mettre dans
  `BLOCKUS_BASE_URL` côté Railway (variable du service web).
- **Phase 3 — l'exe** : petit programme Windows (PyInstaller) qui :
  1. vérifie VirtualBox, 2. démarre la VM en headless (`VBoxManage startvm blockus-vm --type headless`),
  3. lance serve_local.py par SSH, 4. démarre cloudflared,
  5. affiche une icône systray (vert = prêt) et un log.
- **Phase 4 — bascule** : variable `BLOCKUS_BASE_URL` sur Railway → tunnel ;
  si la VM est éteinte, Railway retombe sur le conteneur blockus actuel.

## 3. Mashup de modèles open weight (Blockus plus rapide + plus malin)

Le modèle se change SANS code : variables `BLOCKUS_GGUF_REPO` / `BLOCKUS_GGUF_FILE`.

| Phase | Modèle (q4_K_M) | Pourquoi |
|---|---|---|
| A (jusqu'au 18/11/2026) | Mistral-7B-Instruct v0.3 | remplacé : français moyen |
| A2 (depuis le 19/11/2026) | Qwen2.5-7B-Instruct q4_K_M | défaut, meilleur en français (docs/essais/bench_*.md) |
| B | Qwen2.5-7B-Instruct | meilleur en français + raisonnement, même taille |
| B' | Qwen2.5-3B-Instruct | ~2-3x plus rapide, ⚠️ licence « Qwen Research » (pas Apache-2.0) : à éviter pour un usage commercial |
| C (VM 16 Go) | Qwen2.5-14B-Instruct | le plus malin qui rentre dans 16 Go |

Routeur prévu (Phase B) : question simple → 3B, question complexe → 7B/14B.

## 4. Recherche web (0 crédit API)

Ajouter dans serve_local.py un outil `web_search` qui interroge le HTML de
DuckDuckGo (aucune clé API, aucun coût) et réinjecte les 3 premiers résultats
dans le prompt. L'IA reste 100 % locale : seul l'extrait web passe par HTTP.

## 5. Honnêteté sur les perfs

Sur CPU, un 7B q4 tourne à ~2-8 tok/s (VM 16 Go, 8 threads) : plus rapide que
le conteneur Railway actuel, mais pas instantané comme une API. Le gain
qualité/prix est réel (gratuit, illimité, privé) ; la vitesse pure, non.

## 6. Checklist de mise en route

- [ ] VM créée, 16 Go RAM, port 8080 redirigé
- [ ] serve_local.py lancé, /health OK
- [ ] tunnel cloudflared actif, URL stable
- [ ] BLOCKUS_BASE_URL mise à jour sur Railway
- [ ] test : message dans Collégi'hein → réponse locale

## Phase 3 — fait (14/11/2026)

- `local/` : lanceur Windows `serveur_local_machinevirtuelle.py` (systray, VM headless, SSH, cloudflared) + `vm-setup.sh` (provisioning systemd) + `build_exe.bat` (PyInstaller) + README pas à pas.
- `serve_local.py` : cache de prompts (LlamaCache) — le préfixe commun n'est plus recalculé ; `BLOCKUS_N_BATCH` ; consigne de concision (moins de tokens = réponses plus rapides et moins de coupures à la limite).
- Railway : plafond du forfait = 8 Go/service (16 Go refusé par l'API) → les 16 Go viendront de la VM toujours allumée.

---

## Statut 2026-11-14 (v2.1)
- serve_local.py : prefill a plein regime (`n_threads_batch`), mesure du temps
  du 1er token dans les logs, `stop_reason: max_tokens` quand une reponse est coupee.
