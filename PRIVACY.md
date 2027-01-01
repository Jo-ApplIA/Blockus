# Politique de confidentialité — Blockus

Dernière mise à jour : 31 décembre 2026.

Cette page décrit, de façon simple, les principaux traitements prévus par le code actuel de Blockus. Elle ne remplace pas une analyse juridique spécifique au déploiement utilisé.

## Principe

Blockus privilégie une architecture locale et minimise les données conservées.

Le comportement exact dépend toutefois du déploiement : serveur local, interface GitHub Pages/Cloudflare Pages ou autre infrastructure configurée par l'administrateur.

## Mémoire et profil de style

Lorsque ces fonctions sont activées, Blockus peut conserver localement :

- des souvenirs explicitement extraits pour la mémoire ;
- des compteurs d'expressions pour l'adaptation légère du style.

Le profil de style est séparé par un hash de l'identifiant utilisateur. Le code est conçu pour ne pas enregistrer les messages complets dans ce profil.

La mémoire vectorielle locale est stockée sous forme JSONL lorsqu'elle est activée. Les paramètres de chemin et les fonctions peuvent être désactivés par les variables prévues par le projet.

## Recherche web

Lorsque la recherche web est activée, la requête nécessaire à la recherche peut être envoyée au moteur de recherche configuré par Blockus. Le code actuel documente notamment l'utilisation de DuckDuckGo HTML pour cette fonction.

N'utilise pas la recherche web avec des informations que tu ne souhaites pas transmettre à un service externe.

## Clé d'accès

Selon le déploiement, une clé peut être demandée par l'interface et conservée dans le navigateur pour authentifier les requêtes. Les clés et secrets ne doivent jamais être publiés dans le dépôt Git.

## Journaux et infrastructure

Les journaux et données techniques éventuellement produits par l'hébergement dépendent de l'infrastructure choisie (par exemple GitHub Pages, Cloudflare ou un serveur local).

Cette page ne prétend pas décrire les journaux internes d'un fournisseur d'hébergement que Blockus ne contrôle pas. Consulte la politique du fournisseur concerné pour les traitements réalisés par son infrastructure.

## Enfants et données personnelles

Ne fournis pas à Blockus de données personnelles inutiles. Pour un mineur, évite notamment de saisir une adresse, un numéro de téléphone, un mot de passe ou toute autre donnée sensible lorsqu'elle n'est pas nécessaire.

## Suppression et désactivation

Les fonctions de mémoire et de profil de style peuvent être désactivées selon les mécanismes prévus par la version utilisée. Pour une installation locale, les fichiers de données peuvent être gérés directement par l'administrateur de l'installation.

## Comptes et badges

Lorsque la fonctionnalité de comptes est activée, Cloudflare D1 conserve l’adresse e-mail, le hash du mot de passe, le pseudo facultatif, les préférences et la progression des badges. Les jetons de session sont stockés sous forme de hash.

Les événements de badges ne conservent pas le texte des conversations. Ils limitent les informations à un type d’action, une fonctionnalité ou section, un identifiant de session technique et une date. La liaison Synora et l’inscription newsletter ne sont pas simulées : elles nécessitent leur propre intégration vérifiée et leur consentement.

## Évolution de la politique

Toute modification importante du comportement de collecte ou de conservation doit entraîner une mise à jour de cette page et de sa date de révision.
