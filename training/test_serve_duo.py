"""Regression tests for the beta duo request gate in serve_local.py."""

import ast
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SERVE_LOCAL = ROOT / "training" / "serve_local.py"


def load_duo_requested(duo_on=True):
    source = SERVE_LOCAL.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(SERVE_LOCAL))
    node = next(
        item for item in tree.body
        if isinstance(item, ast.FunctionDef) and item.name == "_duo_requested"
    )
    namespace = {
        "DUO_ON": duo_on,
        "_tour_social": lambda text: str(text).strip().lower() in {"salut", "bonjour"},
        "note_exercice": lambda text, lang: "MODE DEVOIR" if "exercice" in str(text).lower() else "",
    }
    exec(compile(ast.Module(body=[node], type_ignores=[]), str(SERVE_LOCAL), "exec"), namespace)
    return namespace["_duo_requested"]


def user_body(text="Explique la photosynthèse.", metadata=None):
    return {
        "messages": [{"role": "user", "content": text}],
        "metadata": metadata or {},
    }


def test_duo_is_disabled_outside_beta():
    assert load_duo_requested(duo_on=False)(user_body()) is False


def test_duo_accepts_normal_user_request_in_beta():
    assert load_duo_requested()(user_body()) is True


def test_duo_can_be_disabled_per_request():
    body = user_body(metadata={"duo": False})
    assert load_duo_requested()(body) is False


def test_duo_skips_social_messages():
    assert load_duo_requested()(user_body("salut")) is False


def test_duo_skips_homework():
    assert load_duo_requested()(user_body("aide-moi avec mon exercice de maths")) is False


def test_duo_requires_a_last_user_message():
    body = {"messages": [{"role": "assistant", "content": "Réponse"}], "metadata": {}}
    assert load_duo_requested()(body) is False
