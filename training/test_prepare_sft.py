from pathlib import Path
import sys
import json

sys.path.insert(0, str(Path(__file__).resolve().parent))
from prepare_sft import check_no_leakage, validate


def _row(question, answer="Réponse"):
    return {"messages":[{"role":"user","content":question},{"role":"assistant","content":answer}]}


def test_validate_accepts_and_deduplicates_jsonl(tmp_path):
    path = tmp_path / "train.jsonl"
    row = _row("Question test")
    path.write_text(json.dumps(row)+"\n"+json.dumps(row)+"\n", encoding="utf-8")
    assert len(validate(path)) == 1


def test_validate_rejects_bad_jsonl(tmp_path):
    path = tmp_path / "bad.jsonl"
    path.write_text("{bad json\n", encoding="utf-8")
    try:
        validate(path)
    except ValueError as exc:
        assert "JSON invalide" in str(exc)
    else:
        raise AssertionError("Un JSON invalide doit être refusé")


def test_eval_prompts_must_not_overlap():
    try:
        check_no_leakage([_row("Même question")], [_row("  Même   question ")])
    except ValueError as exc:
        assert "fuite train/eval" in str(exc)
    else:
        raise AssertionError("Une fuite train/eval doit être refusée")


def test_independent_eval_is_accepted():
    assert check_no_leakage([_row("Question A")], [_row("Question B")])
