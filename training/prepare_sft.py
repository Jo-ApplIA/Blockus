"""Validate Blockus SFT data and prevent train/evaluation leakage."""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def validate(path: Path):
    rows = []
    fingerprints = set()
    for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"ligne {line_no}: JSON invalide ({exc.msg})") from exc
        messages = row.get("messages")
        if not isinstance(messages, list) or len(messages) < 2:
            raise ValueError(f"ligne {line_no}: messages invalide")
        if messages[0].get("role") != "user" or messages[-1].get("role") != "assistant":
            raise ValueError(f"ligne {line_no}: ordre user/assistant invalide")
        if any(m.get("role") not in {"user", "assistant"} for m in messages):
            raise ValueError(f"ligne {line_no}: rôle inconnu")
        if not all(isinstance(m.get("content"), str) and m["content"].strip() for m in messages):
            raise ValueError(f"ligne {line_no}: contenu vide")
        if any(len(m["content"]) > 12000 for m in messages):
            raise ValueError(f"ligne {line_no}: message trop long")
        fingerprint = json.dumps(messages, ensure_ascii=False, sort_keys=True)
        if fingerprint in fingerprints:
            continue
        fingerprints.add(fingerprint)
        rows.append(row)
    if not rows:
        raise ValueError("dataset vide")
    return rows


def check_no_leakage(train_rows, eval_rows):
    def prompts(rows):
        return {
            " ".join(m["content"].casefold().split())
            for row in rows for m in row["messages"] if m["role"] == "user"
        }
    overlap = prompts(train_rows) & prompts(eval_rows)
    if overlap:
        sample = next(iter(overlap))
        raise ValueError("fuite train/eval : prompt commun, début=" + sample[:80])
    return True


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="data/intelligence_sft_v2.jsonl")
    parser.add_argument("--output", default="data/intelligence_sft_v2_clean.jsonl")
    parser.add_argument("--eval-input", default="data/intelligence_eval_v2.jsonl")
    args = parser.parse_args()
    train_rows = validate(Path(args.input))
    eval_path = Path(args.eval_input)
    eval_rows = validate(eval_path) if eval_path.exists() else []
    if eval_rows:
        check_no_leakage(train_rows, eval_rows)
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in train_rows) + "\n",
        encoding="utf-8",
    )
    print(
        f"{len(train_rows)} exemples SFT validés ; "
        f"{len(eval_rows)} exemples d'évaluation indépendants → {out}"
    )


if __name__ == "__main__":
    main()
