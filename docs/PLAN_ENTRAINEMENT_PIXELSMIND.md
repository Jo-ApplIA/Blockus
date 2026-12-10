# PLAN_ENTRAINEMENT_PIXELSMIND — dataset .aj, sources libres & pipeline image → .aj

> PixelsMind génère des dessins au format `.aj` (grille 32×32 blocs de 8 px,
> canvas 256×256, budget 260 points, codec `aj_codec.py`).
> **Principe ferme : Blockus n'a PAS de vision et ne sera PAS entraîné à la
> reconnaissance d'images.** Tout passe par du TEXTE `.aj` :
>
> - **Génération** : le modèle produit lui-même des lignes `.aj`
>   (few-shot dans le prompt + fine-tune LoRA sur le dataset ci-dessous).
> - **Image jointe** : l'image est **traduite en `.aj` localement** (Pillow,
>   `aj_from_image.py`) et c'est le texte `.aj` que Blockus **lit** — jamais
>   les pixels de l'image.

## 1. Les deux chantiers

| Chantier | But | Où |
|---|---|---|
| A. Dataset `.aj` | Fine-tune LoRA du modèle Blockus pour mieux **générer** du `.aj` (grand, centré, zones pleines, texte bloc par bloc) | `training/aj_dataset/` + `training/build_pixelsmind_dataset.py` → `data/pixelsmind_dataset.jsonl` |
| B. Traduction runtime | Image uploadée → `.aj` → Blockus **lit** le `.aj` (chat + PixelsMind « réinterprète cette image ») | `aj_from_image.py` (applia + Blockus), branché dans `views/media.py` et `app_colegiain.py` |

## 2. Sources d'images SANS droits (vérifiées novembre 2026)

⚠️ **Important (2026)** : les licences **Pixabay, Pexels et Unsplash interdisent
désormais explicitement l'usage de leurs contenus pour entraîner des modèles
d'IA / constituer des datasets** (extraction massive et machine learning
prohibés). Elles restent OK pour un usage personnel, mais **pas pour ce dataset**.

Sites utilisables pour l'entraînement (privilégier CC0, attribution sinon) :

| Site | Licence | Entraînement IA |
|---|---|---|
| [Openverse](https://openverse.org) (WordPress) | filtre **CC0** / CC-BY / domaine public | ✅ en CC0 ; CC-BY = OK avec attribution (tenir un fichier `CREDITS.md`) |
| [Wikimedia Commons](https://commons.wikimedia.org) | variable par fichier | ✅ filtrer « CC0 » / « domaine public » ; vérifier chaque fichier |
| [Kenney.nl](https://kenney.nl/assets) | **CC0** | ✅ packs d'assets 2D/pixel idéaux (objets, personnages, icônes) |
| [OpenGameArt.org](https://opengameart.org) | filtre **CC0** | ✅ sprites et tuiles pixel-art |
| [Smithsonian Open Access](https://www.si.edu/openaccess) | **CC0** | ✅ 4,5 M+ objets numérisés |
| [The Met Open Access](https://www.metmuseum.org/about-the-met/policies-and-documents/open-access) | **CC0** | ✅ œuvres du domaine public |
| [game-icons.net](https://game-icons.net) | CC BY 3.0 | ✅ avec attribution (7 000+ icônes vectorielles) |
| [Rawpixel](https://www.rawpixel.com) (section domaine public / CC0) | CC0 / PD | ✅ filtrer « Public Domain » |

Règle simple : **CC0 = prêt à l'emploi** ; CC-BY = OK en notant l'auteur dans
`training/aj_dataset/CREDITS.md` ; tout le reste (y compris « gratuit »
Pixabay/Pexels/Unsplash) = interdit pour l'entraînement.

## 3. Catégories d'images utiles pour le dataset

Le modèle apprend par imitation : viser ~50-100 exemples répartis ainsi
(chaque exemple = 1 prompt FR court + 1 fichier `.aj` ≤ 260 points) :

1. **Objets scolaires** : règle, cahier, calculatrice, sac à dos, ciseaux, trousse, livre.
2. **Animaux** : chat, chien, oiseau, papillon, poisson, tortue, escargot, lapin.
3. **Nature** : arbre, fleur, soleil, lune, nuage, montagne, vague, arc-en-ciel, flocon.
4. **Symboles / pictos** : cœur, étoile, éclair, coche, flèche, point d'interrogation, smiley.
5. **Nourriture** : pomme, banane, pizza, gâteau, glace, bonbon.
6. **Transport** : voiture, vélo, fusée, bateau, avion, train.
7. **Sport / loisirs** : ballon, raquette, médaille, trophée, manette de jeu.
8. **Texte dans l'image** : bandeaux colorés avec un mot en police 5×7 (comme
   l'exemple SUNO) — c'est le plus dur à apprendre, en mettre plusieurs.
9. **Scènes simples** : maison + arbre + soleil, île, champ de fleurs.
10. **Formes géométriques / logos génériques** : cercles concentriques, pyramide, atome, diamant.

Le premier lot (26 dessins, `training/aj_dataset/`, CC0 Appl'IA) couvre déjà
les catégories 2-4, 6, 9-10.

## 4. Pipeline image → .aj (automatisé)

`aj_from_image.py` (aucune dépendance hors Pillow) :

1. **Décodage** PNG/JPEG/WebP → RGB (fond transparent → blanc).
2. **Resize** 32×32 (LANCZOS).
3. **Quantification** de la palette à 24 couleurs (MEDIANCUT) — couleurs
   propres, points dupliqués fusionnés.
4. **Fond ignoré** : couleur dominante du pourtour détectée, cellules
   proches (tolérance 30) exclues → économise des dizaines de points.
5. **Recadrage/réduction** si budget dépassé : crop sur le sujet puis
   réduction progressive jusqu'à ≤ `max_points`.
6. **Émission** en format relatif `[+dx x, +dy y] : [couleur]` (curseur à
   (0,0), compatible `aj_codec.py` : clamp géré côté décodage).

```bash
# CLI
python aj_from_image.py photo.png 260 > dessin.aj
# Python
from aj_from_image import image_b64_to_aj
aj_text, n_points = image_b64_to_aj(image_base64, max_points=260)
```

### Entraîner le modèle Blockus à générer (chantier A)

```bash
python training/build_pixelsmind_dataset.py   # → data/pixelsmind_dataset.jsonl (+ eval)
python training/finetune_lora.py              # pipeline LoRA existant du dépôt Blockus
```

Ajouter ensuite les meilleurs résultats comme exemples few-shot dans
`aj_examples.py` (applia) et les référencer dans `AJ_PROMPT_EXAMPLE_KEYS`
(garder 2-3 exemples max dans le prompt : prefill CPU).

### Brancher la lecture d'images (chantier B — fait en v1.95.1)

- `views/media.py` (PixelsMind) : image jointe + `PIXELSMIND_ENGINE=blockus`
  → traduction `.aj` locale, puis « À partir de CE dessin, crée TA version .aj ».
- `app_colegiain.py` (chat Blockus) : image jointe → traduction `.aj`
  (budget 150 points pour rester rapide en prefill CPU) envoyée en texte
  dans `<image-aj>...</image-aj>`.
- Le moteur `anthropic` historique conserve la vision Claude (bloc image
  base64), inchangé.

## 5. Checklist qualité d'un exemple .aj

- [ ] ≤ 260 points, ≥ 30 points (sinon trop vide).
- [ ] Chaque ligne matche la regex du codec (format relatif ou absolu).
- [ ] Sujet grand et centré, zones pleines (pas de contours en pointillé).
- [ ] Palette réduite (≤ ~10 couleurs par dessin).
- [ ] Rendu PNG de contrôle via `aj_codec.decode_aj_to_png` avant d'ajouter au dataset.
- [ ] Prompt FR court et descriptif dans `manifest.json`.
