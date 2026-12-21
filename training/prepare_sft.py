"""Validate and prepare Blockus SFT data."""
from __future__ import annotations
import argparse, json, pathlib

def validate(path: pathlib.Path):
    rows = []
    for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        row = json.loads(line)
        messages = row.get("messages")
        if not isinstance(messages, list) or len(messages) < 2:
            raise ValueError(f"ligne {line_no}: messages invalide")
        if messages[0].get("role") != "user" or messages[-1].get("role") != "assistant":
            raise ValueError(f"ligne {line_no}: ordre user/assistant invalide")
        if not all(isinstance(m.get("content"), str) and m["content"].strip() for m in messages):
            raise ValueError(f"ligne {line_no}: contenu vide")
        rows.append(row)
    if not rows:
        raise ValueError("dataset vide")
    return rows

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="data/intelligence_sft.jsonl")
    parser.add_argument("--output", default="data/intelligence_sft_clean.jsonl")
    args = parser.parse_args()
    rows = validate(pathlib.Path(args.input))
    out = pathlib.Path(args.output)
    out.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")
    print(f"{len(rows)} exemples validés → {out}")

if __name__ == "__main__":
    main()
