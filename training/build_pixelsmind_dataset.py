"""build_pixelsmind_dataset.py — dataset JSONL pour entraîner le modèle
Blockus à GÉNÉRER du .aj (et PAS à reconnaître des images : Blockus n'a pas
de vision, il ne fait que lire et produire du texte .aj).

Source : training/aj_dataset/*.aj + manifest.json (prompts FR, licence CC0).
Sortie : data/pixelsmind_dataset.jsonl + data/pixelsmind_eval.jsonl (~1/6).

Format JSONL (style chat, compatible finetune_lora.py) :
{"messages": [{"role": "system", "content": "<prompt système .aj>"},
              {"role": "user", "content": "Dessine : <prompt>"},
              {"role": "assistant", "content": "<lignes .aj>"}]}

Usage : python training/build_pixelsmind_dataset.py
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET_DIR = os.path.join(HERE, "aj_dataset")
OUT_DIR = os.path.join(os.path.dirname(HERE), "data")

AJ_LINE = re.compile(
    r"\[\s*[+-]?\s*\d+\s*x\s*,\s*[+-]?\s*\d+\s*y\s*\]\s*:\s*\["
    r"(#[0-9a-fA-F]{6}|#[0-9a-fA-F]{3}|0[xX][0-9a-fA-F]{1,6}"
    r"|\d{1,3}\s*,\s*\d{1,3}\s*,\s*\d{1,3}|\d{1,8})\s*\]"
)

SYSTEM_PROMPT = (
    "Tu es PixelsMind, le moteur de génération d'images de Collégi'hein. "
    "Réponds UNIQUEMENT avec des lignes au format strict `[dx x, dy y] : [couleur]`, "
    "une par ligne, sans aucun texte autour. dx/dy = déplacement relatif du curseur "
    "sur un canvas 256x256 (grille 32x32 blocs de 8x8 px, origine (0,0) en haut à "
    "gauche), couleur = entier RGB empaqueté (rouge*65536 + vert*256 + bleu). "
    "Maximum 260 lignes : dessin grand, centré, zones pleines et compactes, sans trous."
)


def load_items():
    with open(os.path.join(DATASET_DIR, "manifest.json"), encoding="utf-8") as fh:
        manifest = json.load(fh)
    items = []
    for it in manifest["items"]:
        path = os.path.join(DATASET_DIR, it["file"])
        with open(path, encoding="utf-8") as fh:
            aj = fh.read().strip()
        lines = [l for l in aj.splitlines() if AJ_LINE.match(l.strip())]
        if not (30 <= len(lines) <= 260):
            print(f"IGNORE {it['file']} : {len(lines)} points hors budget", file=sys.stderr)
            continue
        items.append({"file": it["file"], "prompt": it["prompt"], "aj": "\n".join(lines)})
    return items


def main():
    items = load_items()
    if not items:
        print("Aucun exemple valide dans training/aj_dataset/", file=sys.stderr)
        sys.exit(1)
    os.makedirs(OUT_DIR, exist_ok=True)
    eval_files = {items[i]["file"] for i in range(0, len(items), 6)}
    n_train = n_eval = 0
    with open(os.path.join(OUT_DIR, "pixelsmind_dataset.jsonl"), "w", encoding="utf-8") as ftrain, \
         open(os.path.join(OUT_DIR, "pixelsmind_eval.jsonl"), "w", encoding="utf-8") as feval:
        for it in items:
            row = {"messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": f"Dessine : {it['prompt']}"},
                {"role": "assistant", "content": it["aj"]},
            ]}
            if it["file"] in eval_files:
                feval.write(json.dumps(row, ensure_ascii=False) + "\n")
                n_eval += 1
            else:
                ftrain.write(json.dumps(row, ensure_ascii=False) + "\n")
                n_train += 1
    print(f"OK : {n_train} train + {n_eval} eval -> data/pixelsmind_dataset.jsonl / pixelsmind_eval.jsonl")


if __name__ == "__main__":
    main()
