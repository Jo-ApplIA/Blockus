# Blockus Mobile — bêta

Blockus Mobile est le prototype **tout-en-un** : l'interface de discussion et l'inférence tournent dans la même app Android.

- pas de serveur Blockus/Railway requis pour discuter ;
- le GGUF est téléchargé et mis en cache sur l'appareil au premier lancement ;
- l'inférence est locale après le téléchargement ;
- le prototype utilise un petit modèle Qwen3 0.6B Q4_K_M pour rester testable sur smartphone.

## Tester

Le workflow GitHub Actions `Blockus Android beta APK` compile automatiquement l'APK sur la branche bêta.

Dans GitHub :
**Actions → Blockus Android beta APK → dernier run → Artifacts → Blockus-Mobile-beta**.

Après installation de l'APK, le premier message télécharge le modèle ; les messages suivants sont traités localement.

## Limites de la bêta

Le modèle de test est volontairement compact. Le futur modèle GGUF Blockus mobile pourra être branché sans changer l'architecture de l'app.

Cette fonctionnalité reste **beta-only** jusqu'à validation et publication via **Merge Push**.
