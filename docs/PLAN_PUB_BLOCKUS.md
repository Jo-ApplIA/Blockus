# Plan — affiche / PDF publicitaire Blockus

## Format général

- Support : feuille verticale pensée comme **format téléphone / poster**.
- Composition en **3 tiers horizontaux**.
- Le visuel final sera produit **après validation de ce plan**.
- Direction artistique : futuriste, premium, technologique, très lisible même sur téléphone.
- Palette dominante : identité Blockus issue du site, avec un halo/lumière dorée autour du logo au centre.
- Arrière-plan global : ambiance data-center / calcul IA, sans surcharge qui gêne les textes.

## 1 — Tiers inférieur : les modèles

### Composition

- Placement : **tiers inférieur de la feuille**.
- Point de fuite visuel vers le bas-centre.
- Les modèles sont disposés en **arc de cercle**.
- **Mistral** est le modèle principal : le plus grand, le plus proche du bas de l'affiche et visuellement dominant.
- En s'éloignant du centre :
  - les modèles montent progressivement en hauteur ;
  - leur taille diminue progressivement ;
  - l'arc crée une profondeur de champ.
- Les noms doivent rester lisibles et ne pas donner l'impression que tous sont simultanément chargés en mémoire.

### Modèles à représenter

D'après le dépôt actuel :

1. **Qwen2.5-7B-Instruct** — modèle par défaut actuel de Blockus.
2. **Mistral-Nemo-Instruct-2407** — modèle d'upgrade prévu.
3. **Mistral-7B-Instruct-v0.3** — ancien modèle par défaut / modèle testé.
4. **Mistral / famille Mistral** — identité visuelle dominante demandée pour l'affiche.

### Important pour la fidélité technique

Le visuel ne doit pas écrire que DeepSeek ou Llama sont des modèles actuellement chargés par défaut : le dépôt les décrit comme des profils/inspirations de l'Intelligence Core. Si on les montre, leur libellé devra être **« inspirations / profils »** et non **« modèles actifs »**.

### Arrière-plan

- Vue aérienne / drone de grands **data centers**.
- Rangées de bâtiments, toits techniques, routes et unités de refroidissement visibles.
- Atmosphère légèrement brumeuse avec **fumées/vapeur de refroidissement** ; pas de catastrophe ni d'incendie.
- Perspective réaliste, comme une prise de vue drone cinématographique.
- Les data centers doivent rester assez contrastés pour comprendre la scène, mais assez discrets pour laisser les modèles au premier plan.

## 2 — Tiers central : Blockus et ses agents

### Logo

- **Logo Blockus fourni par Jo** : conserver sa forme et son identité, ne pas le redessiner arbitrairement.
- Placement : **exactement au centre de l'affiche**.
- Taille : grande, immédiatement identifiable.
- Derrière le logo : **lumière dorée + rayons lumineux** partant du centre.
- Le halo doit créer l'effet « cœur / centre de calcul » de Blockus.

### Agents

Autour du logo :

- agents représentés comme des **blocs/entités spécialisées**, dans l'esprit visuel de l'interface Blockus et avec une finition premium proche de l'esthétique des interfaces d'IA modernes ;
- organisation en couronne / nuage autour du logo ;
- les agents doivent donner l'impression de **s'assembler pour travailler ensemble**, idée centrale de Blockus.

Agents à privilégier d'après le dépôt :

- Orchestrateur / Généraliste
- Web
- Calcul
- Vérification
- Mémoire
- Code
- Style
- Sécurité
- éventuellement Cours / Coach devoirs / Navigateur selon la place disponible

La bêta peut mobiliser jusqu'à **8 agents matérialisés par requête** sur une population virtuelle pouvant atteindre **1 000 000 d'agents logiques**. L'affiche peut utiliser cette idée comme élément graphique sans représenter un million de personnages.

### Texte éventuel autour du centre

Court et secondaire :

> Des agents. Un même objectif.

À ne pas faire si cela surcharge le logo : le centre doit rester immédiatement lisible.

## 3 — Tiers supérieur : slogan

- Le slogan occupe le **tiers supérieur**.
- Grande typographie, très lisible sur écran de téléphone.
- Hiérarchie :
  1. slogan principal ;
  2. petite phrase explicative éventuelle ;
  3. aucun long paragraphe.

### Proposition de slogan principal

> **Une IA qui assemble les bons blocs pour être plus forte ensemble.**

Cette idée reprend le positionnement de Blockus : les agents spécialisés coopèrent au lieu de fonctionner comme une seule boîte noire.

### Sous-accroche possible

> **Blockus — agents, modèles, outils. Ensemble.**

À valider avant le rendu final.

## Fidélité au site Blockus

Le visuel doit reprendre l'identité présente dans le dépôt et sur le site :

- cœur/logo **BLOCKUS** ;
- blocs-agents autour du cœur ;
- vocabulaire : agents, orchestration, recherche, calcul, vérification, mémoire, code, sécurité ;
- ambiance futuriste / interface IA ;
- ne pas transformer Blockus en simple chatbot.

Référence visuelle à consulter avant le rendu :
- site : https://jo-applia.github.io/Blockus
- dépôt : https://github.com/Jo-ApplIA/Blockus

## Déroulé de production

1. **Validation du plan GitHub**.
2. Préparer le visuel en format vertical haute définition.
3. Intégrer le **logo joint** comme élément central.
4. Construire séparément les 3 tiers pour garder une composition propre.
5. Générer la version image.
6. Contrôler :
   - lisibilité mobile ;
   - orthographe ;
   - hiérarchie visuelle ;
   - cohérence des modèles représentés ;
   - logo non déformé ;
   - contraste ;
   - absence d'éléments techniques faux.
7. Exporter ensuite en **PDF prêt à partager / imprimer**.
8. Conserver image source + PDF dans un emplacement dédié du dépôt, après validation.

## Statut

**PLAN — en attente de validation avant création du visuel final.**
