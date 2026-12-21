from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import code_coach

def test_curriculum_has_many_languages():
    expected = {
        "python","html","css","javascript","typescript","json","sql","bash","yaml",
        "java","c","cpp","csharp","go","rust","php","ruby","kotlin","swift"
    }
    assert expected.issubset(code_coach.LANGS)

def test_python_static_check_does_not_execute():
    result = code_coach.check_code("python", "x = 2\nprint(x)")
    assert result["ok"] and result["level"] == "parser" and "non exécuté" in result["note"]

def test_python_syntax_error():
    result = code_coach.check_code("python", "def broken(:")
    assert not result["ok"]

def test_html_check():
    result = code_coach.check_code("html", "<html><body><h1>Salut</h1></body></html>")
    assert result["ok"]

def test_html_bad_nesting():
    result = code_coach.check_code("html", "<div><span></div>")
    assert not result["ok"]

def test_json_parser():
    assert code_coach.check_code("json", '{"ok": true}')["ok"]
    assert not code_coach.check_code("json", '{"ok": }')["ok"]

def test_static_checker_ignores_braces_in_strings():
    result = code_coach.check_code("javascript", 'const x = "{not syntax}";')
    assert result["ok"]

def test_static_checker_catches_unclosed_block():
    assert not code_coach.check_code("typescript", "function x() {")["ok"]

def test_aliases():
    assert code_coach.check_code("py", "x = 1")["language"] == "python"
    assert code_coach.check_code("c#", "class A {}")["language"] == "csharp"

def test_lesson_progression():
    result = code_coach.lesson("python", "variables")
    assert result["language"] == "python"
    assert result["next_topic"] == "types"

def test_verification_suite_is_green():
    result = code_coach.verification_suite()
    assert result["ok"], result["failures"]
    assert result["cases"] >= 12

def test_unknown_language():
    try:
        code_coach.check_code("brainfuck", "+[]")
    except code_coach.CodeCoachError:
        pass
    else:
        assert False
