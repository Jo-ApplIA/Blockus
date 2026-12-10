from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import code_coach

def test_curriculum_has_core_languages():
    for lang in ("python","html","css","javascript"):
        assert lang in code_coach.LANGS

def test_python_static_check_does_not_execute():
    result=code_coach.check_code("python","x = 2\nprint(x)")
    assert result["ok"] and "non exécuté" in result["note"]

def test_python_syntax_error():
    result=code_coach.check_code("python","def broken(:")
    assert not result["ok"]

def test_html_check():
    result=code_coach.check_code("html","<html><body><h1>Salut</h1></body></html>")
    assert result["ok"]

def test_lesson_progression():
    result=code_coach.lesson("python","variables")
    assert result["language"]=="python"
    assert result["next_topic"]=="types"

def test_unknown_language():
    try: code_coach.check_code("rust","fn main() {}")
    except code_coach.CodeCoachError: pass
    else: assert False
