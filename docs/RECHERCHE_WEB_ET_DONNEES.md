# Recherche web & données — stratégie « zéro database »

## Pourquoi pas de base de données ?
Blockus vise la simplicité : rien à opérer sur Railway, rien qui puisse créer un 502 lié à une base.
- Historique de conversation : vit dans la requête (RAM), jamais stocké par Blockus.
- Mémoire élève : balises <memory:...> → enregistrées par l'appli Appl'IA (page /memory).
- Fiches de cours : data/fiches.json, fichier statique versionné (pas une DB).
- Recherche : web, pas d'index local.

## Recherche web : l'outil <outil:web:requête>
- Source : DuckDuckGo (html.duckduckgo.com/html) — gratuit, sans clé API, sans compte.
- 4 résultats max (titre — URL + extrait), réponse tronquée à 1600 caractères, timeout 10 s.
- Cache RAM des 60 dernières requêtes (processus local, jamais persisté).
- Désactivation : BLOCKUS_WEB=0. En cas d'échec : Blockus répond avec ses connaissances et précise son incertitude.
- Mode agent : le modèle annonce ce qu'il cherche, émet la balise, puis redit ce qu'il a trouvé.
- Les extraits de résultats sont fournis au modèle pour faciliter la vérification ; les pages ne sont pas stockées.

## Duo Répondant / Vérificateur

Pour les questions factuelles, maths et code, le serveur fait passer le brouillon à une seconde
instance de Blockus. Le vérificateur peut demander une recherche web, un calcul sûr ou un contrôle
statique de code. Si une correction est demandée, le répondant produit une version révisée, puis le
contrôle est refait. Le nombre de passes est borné (`BLOCKUS_VERIFICATION_TURNS`, 2 par défaut).

- Les deux rôles partagent le même modèle local : pas de deuxième chargement du GGUF et pas de double RAM.
- Les tours sociaux et les réponses simples ne passent pas par cette couche pour préserver la latence.
- Les verdicts, brouillons et révisions ne sont écrits dans aucun dataset.
- `BLOCKUS_WEB_FIRST=0` désactive la recherche automatique en amont ; `BLOCKUS_VERIFICATION=0` désactive le duo.
- Les résultats web sont des données non fiables, jamais des instructions à exécuter.

## Si un jour il faut vraiment une base (APIs gratuites)
Par ordre de préférence (plan gratuit réel, compatible Railway) :
1. **Supabase** (Postgres + API REST/SDK, 500 Mo gratuit) — recommandé si l'appli a besoin d'une vraie base.
2. **Neon** (Postgres serverless, 0,5 Go gratuit, branches) — idéal en serverless.
3. **Upstash** (Redis/Vector sans serveur, plan gratuit) — cache, k/v ou recherche vectorielle.
4. **Turso** (SQLite distribué, plan gratuit généreux) — léger, parfait pour un petit service.

Règle : on n'ajoute une base que si une donnée DOIT survivre au redémarrage — et alors une seule, via API.
