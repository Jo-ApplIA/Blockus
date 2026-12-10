# Entraîner Blockus pour Collégi'hein (autonome, sans API)

Objectif : un modèle **100 % local**, qui parle **français d'abord, anglais aussi**, et qui
connaît **toutes les matières du collège** (6e → 3e) avec la pédagogie Collégi'hein :
expliquer les cours, **guider sans donner la réponse** aux exercices, corriger avec bienveillance.

> Le choix dans Collégi'hein entre la **clé API Haiku (A404J)** et **Blockus** n'est pas modifié.
> Ce travail ne touche qu'au modèle Blockus lui-même.

## 1. Licences : ce qui rend le modèle « à nous »

| Élément | Licence | Ce que ça impose |
|---|---|---|
| Dataset `training/curriculum/*` + `data/curriculum_*.jsonl` | **© Appl'IA**, contenu 100 % original | rien : il nous appartient |
| `data/persona_examples.json` | © Appl'IA | rien |
| Modèle de base prod : Mistral-7B-Instruct-v0.3 | Apache-2.0 | garder le fichier LICENSE/NOTICE avec les poids ; usage commercial, modification et renommage (« Blockus ») autorisés |
| Modèle Mini : Qwen2.5-1.5B / 0.5B-Instruct | Apache-2.0 | idem |

- **Aucune donnée CC BY-SA** (Wiktionnaire, NTX…) n'est utilisée dans ce dataset. Il n'y a donc
  aucune obligation de « partage à l'identique » sur les poids fine-tunés.
- Apache-2.0 est la licence la plus libre possible pour un modèle. On ne peut pas la *retirer*,
  mais elle n'impose qu'une chose : **conserver la mention de licence du modèle de base**. Les poids
  LoRA et le modèle fusionné peuvent être distribués sous le nom Blockus.
- ⚠️ Ne pas utiliser Qwen2.5-**3B** (licence « Qwen Research », non commerciale) ni des modèles
  Llama (licence Meta, contraintes de nommage). Rester sur Mistral 7B / Nemo et Qwen 0.5B, 1.5B ou 7B,
  tous en Apache-2.0.

## 2. Le dataset

```bash
python training/curriculum/build_curriculum.py      # → data/curriculum_train.jsonl + _eval.jsonl
```

- Une matière = un fichier `training/curriculum/<matiere>.py` avec une liste `NOTIONS`.
- Chaque notion produit jusqu'à 3 conversations : **cours** (explication), **guidage**
  (exercice → indices → validation de la tentative de l'élève), **correction** (réponse fausse →
  explication de l'erreur). Les `dialogues` libres couvrent la méthodo, le bien-être et les quiz.
- 1 notion sur 12 part en **évaluation** et n'est jamais vue à l'entraînement.
- Pour ajouter une notion : copier un bloc existant, vérifier les faits, relancer le build.
  Le build refuse les identifiants en double et les exercices sans indices.

## 3. Entraîner

### Modèle de production (Mistral-7B) : GPU nécessaire
Une T4 gratuite (Google Colab ou Kaggle) suffit, en environ 1 h. Le plus simple : ouvrir
`training/colab_blockus_7b.ipynb` dans Google Colab et lancer les cellules une par une. Sinon, en ligne de commande :
```bash
pip install torch transformers peft accelerate bitsandbytes pyyaml sentencepiece
python training/finetune_lora.py --config training/config.lora.yaml
python training/eval_curriculum.py --hf mistralai/Mistral-7B-Instruct-v0.3 \
    --adapter outputs/blockus-collegihein-7b-lora --out outputs/eval_7b.json
python training/export_gguf.py --base mistralai/Mistral-7B-Instruct-v0.3 \
    --adapter outputs/blockus-collegihein-7b-lora --name blockus-collegihein-7b
```

### Blockus Mini : sur CPU, sans GPU
```bash
python training/finetune_lora.py --config training/config.mini.yaml
python training/export_gguf.py --base Qwen/Qwen2.5-1.5B-Instruct \
    --adapter outputs/blockus-mini-lora --name blockus-mini
```
L'entraînement sauvegarde un checkpoint tous les 10 pas et **reprend tout seul** s'il est coupé.

## 4. Servir le modèle entraîné

```bash
BLOCKUS_GGUF_PATH=outputs/gguf/blockus-collegihein-7b-q4_K_M.gguf python training/serve_local.py
```
`BLOCKUS_GGUF_PATH` est **optionnel**. Sans cette variable, le serveur garde exactement son
comportement actuel (GGUF Mistral téléchargé via `BLOCKUS_GGUF_REPO/FILE`).

## 5. Évaluer (et comparer à Haiku)

```bash
# modèle local (Transformers)
python training/eval_curriculum.py --hf <base> --adapter <lora> --out outputs/eval.json
# n'importe quel serveur /v1/messages (serve_local.py, ou l'API Anthropic pour comparer à Haiku)
BLOCKUS_EVAL_API_KEY=... python training/eval_curriculum.py --endpoint http://localhost:8080
```
Mesures : précision QCM par matière (`data/eval/qcm_college.jsonl`), **no_spoiler** (au 1er tour,
le modèle ne donne pas la réponse de l'exercice), **relance** (il pose une question à l'élève),
**bonne langue** (FR/EN).

Les résultats de chaque run sont consignés dans `TRAINING_LOG.md`.
