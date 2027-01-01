# Comptes et badges Blockus

## Architecture

Les comptes, les sessions et la progression sont stockés dans la base Cloudflare D1 `blockus-badges`. Le binding Pages Functions est nommé `DB` dans `wrangler.toml` et dans les configurations preview/production de Pages.

La migration est versionnée dans `migrations/0001_blockus_accounts_badges.sql`.

- `users` contient l’e-mail, le mot de passe hashé, le pseudo facultatif et les préférences.
- `sessions` contient uniquement le hash du jeton de session.
- `usage_events` contient des métadonnées d’action limitées, jamais le texte des messages.
- `user_badges` contient les badges gagnés et leur date.
- `rate_limits` limite les actions côté serveur.

Les 50 définitions et leurs règles sont dans `functions/lib/badges.js`. L’attribution est faite côté serveur et chaque couple utilisateur/badge est unique.

## Endpoints

- `POST /api/auth/register`
- `POST /api/auth/login`
- `POST /api/auth/logout`
- `GET /api/account`
- `PATCH /api/account`
- `GET /api/badges`
- `POST /api/badge-events`
- `POST /api/feedback`

Le chat appelle `/v1/messages`. Après une réponse réussie, il enregistre un événement de message pour l’utilisateur connecté. Les événements `feature.used` et `agent.used` peuvent être transmis dans `metadata.badge_events`, sans contenu de message.

L’API publique `/api/badge-events` n’accepte pas les événements de message, de profil, de feedback, de mémoire, Synora ou newsletter. Ces événements sont réservés à leurs endpoints métier ou à une intégration backend vérifiée.

## Intégrations externes

Le badge Synora et le badge Newsletter sont définis dans le catalogue, mais ne sont pas attribués par l’API publique. Ils devront être déclenchés par une intégration vérifiée :

- liaison Synora via un flux OAuth ou équivalent ;
- inscription newsletter effective avec consentement.

## Vérification

```bash
npm run test:badges
npm run build
npm run build:worker
```

Les tests utilisent SQLite en mémoire via `node:sqlite`, sans dépendance supplémentaire. Ils couvrent l’authentification, les sessions, les préférences, la validation des événements, l’idempotence, le rate limiting et le déblocage des 50 badges.
