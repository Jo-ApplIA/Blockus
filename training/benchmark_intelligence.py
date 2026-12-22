"""Small regression benchmark for the beta Intelligence Core.
It checks routing/rules without pretending to train model weights.
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "training"))

from intelligence import build_rule, classify_task, detect_model_profile, enabled


CASES = [
    ("Corrige ce code Python", "code"),
    ("Calcule 17 * 23", "math"),
    ("Quelle est la dernière version de ce logiciel ?", "factual"),
    ("Écris un slogan futuriste", "creative"),
    ("Wesh, explique-moi les agents IA", "general"),
]


def main():
    assert enabled(True)
    for prompt, expected in CASES:
        task = classify_task(prompt)
        assert task == expected, (prompt, task, expected)
        rule = build_rule(prompt, "Qwen2.5-7B-Instruct-Q4_K_M.gguf", beta=True)
        assert "vérifie" in rule.lower() or "verify" in rule.lower()
    assert detect_model_profile("Mistral-7B-Instruct-v0.3.gguf") == "mistral"
    assert detect_model_profile("Qwen2.5-7B-Instruct.gguf") == "qwen"
    assert detect_model_profile("DeepSeek-Coder.gguf") == "deepseek"
    print(f"Intelligence Core benchmark OK: {len(CASES)} routes + 3 profils")


if __name__ == "__main__":
    main()
