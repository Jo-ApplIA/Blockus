# Navigateur et jeux dans Blockus

Le mode navigateur est bêta et désactivé par défaut.

## Activation

Définir BLOCKUS_BROWSER=1 et BLOCKUS_BROWSER_ALLOWED_DOMAINS=exemple.com,autre-site.fr.

Le navigateur utilise Playwright + Chromium dans l'image Docker.

## Actions

Le modèle peut demander :

<outil:navigateur:go URL>
<outil:navigateur:snapshot>
<outil:navigateur:click SELECTEUR>
<outil:navigateur:fill SELECTEUR | Texte à saisir>
<outil:navigateur:press [SELECTEUR |] ArrowUp>
<outil:navigateur:wait 500>

Pour un jeu web, les touches directionnelles, WASD, Espace, Entrée, Échap et Tab sont disponibles. Cela permet de contrôler des jeux simples ou des interfaces interactives ; les jeux qui dessinent uniquement dans un canvas sans texte exploitable nécessiteront plus tard une couche de vision.

## Protections

Le navigateur n'est jamais autorisé à sortir de la liste de domaines configurée. robots.txt est consulté avant chaque navigation. Un refus est appliqué en cas de doute ou d'erreur réseau.

Les champs de mot de passe, fichiers, jetons, codes de vérification et informations de paiement sont refusés. Les actions transactionnelles ou destructrices courantes sont également bloquées.

Il n'existe volontairement aucun mode ignore-robots.txt, aucun contournement d'authentification et aucun contournement de contrôle d'accès. Le navigateur doit servir à automatiser des actions autorisées, pas à contourner les règles d'un site.
