"""Blockus Code Academy: safe, deterministic code-learning assistant.

The model can ask this module for lessons and verification. User code is NEVER
executed by Blockus. Python and JSON use real parsers; HTML/CSS/JS and the other
languages use conservative static checks and explicitly report their limits.
"""
from __future__ import annotations

import ast
import json
import re
from html.parser import HTMLParser
from pathlib import Path
from auto_learning import teach, get as get_learned, lesson as learned_lesson

ROOT = Path(__file__).resolve().parents[1]
CURRICULUM_PATH = ROOT / "data" / "coding_curriculum.json"
LANGS = {x["id"]: x for x in json.loads(CURRICULUM_PATH.read_text(encoding="utf-8"))["languages"]}

ALIASES = {
    "py": "python", "py3": "python", "htm": "html",
    "js": "javascript", "node": "javascript", "ts": "typescript",
    "yml": "yaml", "sh": "bash", "shell": "bash",
    "c++": "cpp", "c#": "csharp", "cs": "csharp",
    "golang": "go", "rs": "rust", "rb": "ruby", "kt": "kotlin",
}

class CodeCoachError(ValueError):
    pass

def normalize_language(language: str) -> str:
    lang = (language or "").lower().strip()
    return ALIASES.get(lang, lang)

class _HTMLChecker(HTMLParser):
    VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input",
            "link", "meta", "param", "source", "track", "wbr"}

    def __init__(self):
        super().__init__()
        self.errors = []
        self.stack = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() not in self.VOID:
            self.stack.append(tag.lower())

    def handle_startendtag(self, tag, attrs):
        return

    def handle_endtag(self, tag):
        tag = tag.lower()
        if not self.stack:
            self.errors.append(f"balise fermante inattendue : </{tag}>")
            return
        if self.stack[-1] != tag:
            self.errors.append(
                f"balises mal imbriquées : attendu </{self.stack[-1]}> avant </{tag}>"
            )
            if tag in self.stack:
                self.stack.remove(tag)
        else:
            self.stack.pop()

def _balanced_delimiters(code: str):
    """Ignore quoted strings and comments before checking (), [] and {}."""
    pairs = {"(": ")", "[": "]", "{": "}"}
    closing = set(pairs.values())
    stack = []
    quote = None
    escape = False
    i = 0
    while i < len(code):
        ch = code[i]
        nxt = code[i + 1] if i + 1 < len(code) else ""
        if quote:
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == quote:
                quote = None
            i += 1
            continue
        if ch in {"'", '"'}:
            quote = ch
        elif ch == "/" and nxt == "/":
            i = code.find("\\n", i)
            if i == -1:
                break
        elif ch == "/" and nxt == "*":
            end = code.find("*/", i + 2)
            if end == -1:
                return ["commentaire /* non fermé"]
            i = end + 1
        elif ch in pairs:
            stack.append(pairs[ch])
        elif ch in closing:
            if not stack or stack.pop() != ch:
                return ["délimiteurs déséquilibrés"]
        i += 1
    if quote:
        return ["chaîne non fermée"]
    if stack:
        return ["délimiteurs non fermés"]
    return []

def check_python(code):
    try:
        ast.parse(code)
    except SyntaxError as e:
        return {"ok": False, "language": "python",
                "errors": [f"ligne {e.lineno}: {e.msg}"], "level": "parser",
                "note": "Syntaxe Python analysée par le parseur Python ; code non exécuté."}
    return {"ok": True, "language": "python", "errors": [], "level": "parser",
            "note": "Syntaxe Python valide ; code non exécuté."}

def check_html(code):
    parser = _HTMLChecker()
    try:
        parser.feed(code)
        parser.close()
    except Exception as exc:
        parser.errors.append(str(exc))
    if parser.stack:
        parser.errors.extend(f"balise non fermée : <{tag}>" for tag in parser.stack[-8:])
    return {"ok": not parser.errors, "language": "html", "errors": parser.errors[:8],
            "level": "parser", "note": "Structure HTML analysée statiquement ; code non exécuté."}

def check_json(code):
    try:
        json.loads(code)
    except json.JSONDecodeError as e:
        return {"ok": False, "language": "json",
                "errors": [f"ligne {e.lineno}: {e.msg}"], "level": "parser",
                "note": "JSON analysé par le parseur Python ; aucune action externe."}
    return {"ok": True, "language": "json", "errors": [], "level": "parser",
            "note": "JSON valide ; aucune action externe exécutée."}

def check_delimiters(language, code):
    errors = _balanced_delimiters(code)
    return {"ok": not errors, "language": language, "errors": errors[:8],
            "level": "static", "note": "Vérification statique prudente ; le code n'est pas exécuté."}

def check_css(code):
    errors = _balanced_delimiters(code)
    if code.count("{") != code.count("}"):
        errors.append("accolades déséquilibrées")
    return {"ok": not errors, "language": "css", "errors": errors[:8],
            "level": "static", "note": "Structure CSS vérifiée statiquement ; propriétés non exécutées."}

def check_yaml(code):
    errors = _balanced_delimiters(code)
    for i, line in enumerate(code.splitlines(), 1):
        if "\\t" in line[:len(line) - len(line.lstrip())]:
            errors.append(f"ligne {i}: indentation par tabulation")
    return {"ok": not errors, "language": "yaml", "errors": errors[:8],
            "level": "static", "note": "Vérification YAML légère ; pas de parseur YAML embarqué."}

PARSER_LANGUAGES = {"python", "html", "json"}
STATIC_LANGUAGES = {
    "css", "javascript", "typescript", "sql", "bash", "java", "c", "cpp",
    "csharp", "go", "rust", "php", "ruby", "kotlin", "swift", "yaml",
}

def check_code(language, code):
    lang = normalize_language(language)
    if lang not in LANGS:
        raise CodeCoachError(f"langage non pris en charge : {language}")
    if not isinstance(code, str):
        raise CodeCoachError("code invalide")
    if len(code) > 20000:
        raise CodeCoachError("code trop long (maximum 20 000 caractères)")
    if lang == "python":
        return check_python(code)
    if lang == "html":
        return check_html(code)
    if lang == "json":
        return check_json(code)
    if lang == "css":
        return check_css(code)
    if lang == "yaml":
        return check_yaml(code)
    if lang in STATIC_LANGUAGES:
        return check_delimiters(lang, code)
    raise CodeCoachError(f"vérificateur manquant pour : {lang}")

def lesson(language, topic=None):
    lang = normalize_language(language)
    if lang not in LANGS:
        raise CodeCoachError(f"langage non pris en charge : {language}")
    topics = LANGS[lang]["topics"]
    wanted = (topic or "").lower().strip()
    selected = next((x for x in topics if wanted in x.lower()), topics[0])
    idx = topics.index(selected)
    return {
        "language": lang, "topic": selected,
        "explain": f"Commence par {selected}. Explique l'idée, montre un mini-exemple, puis demande une petite modification à l'élève.",
        "next_topic": topics[min(idx + 1, len(topics) - 1)],
        "progress": f"{idx + 1}/{len(topics)}",
        "exercise": f"Crée un mini-exemple sur « {selected} », puis modifie-le sans changer le reste.",
    }

def verification_suite():
    """Regression suite indépendante du modèle : aucune exécution utilisateur."""
    cases = [
        ("python", "x = 2\\nprint(x)", True),
        ("python", "def broken(:", False),
        ("html", "<html><body><h1>Salut</h1></body></html>", True),
        ("html", "<div><span></div>", False),
        ("json", '{"ok": true}', True),
        ("json", '{"ok": }', False),
        ("javascript", 'const x = "{not syntax}";', True),
        ("javascript", "function x() {", False),
        ("typescript", "const x: number = 2;", True),
        ("rust", 'fn main() { println!("ok"); }', True),
        ("go", "package main\\nfunc main() {}", True),
        ("csharp", "class App { static void Main() {} }", True),
    ]
    failures = []
    for language, code, expected in cases:
        got = check_code(language, code)["ok"]
        if got != expected:
            failures.append({"language": language, "expected": expected, "got": got})
    return {"ok": not failures, "cases": len(cases), "failures": failures}

def executer_codecoach(argument):
    """Commandes: languages | lesson LANGAGE [TOPIC] | check LANGAGE | CODE | verify."""
    raw = (argument or "").strip()
    cmd, _, rest = raw.partition(" ")
    cmd, rest = cmd.lower(), rest.strip()
    try:
        if cmd == "languages":
            return "Langages : " + ", ".join(sorted(LANGS))
        if cmd == "lesson":
            lang, _, topic = rest.partition(" ")
            return json.dumps(lesson(lang, topic), ensure_ascii=False)
        if cmd == "check":
            lang, sep, code = rest.partition("|")
            if not sep:
                return "erreur : check attend LANGAGE | CODE"
            return json.dumps(check_code(lang, code), ensure_ascii=False)
        if cmd == "verify":
            return json.dumps(verification_suite(), ensure_ascii=False)
        if cmd == "teach":
            lang, sep, payload = rest.partition("|")
            if not sep:
                return "erreur : teach attend LANGAGE | REGLE [| EXEMPLE]"
            fact, sep2, example = payload.partition("|")
            return json.dumps(teach(lang, fact, example if sep2 else ""), ensure_ascii=False)
        if cmd == "learned":
            return json.dumps(get_learned(rest), ensure_ascii=False)
        if cmd == "learned-lesson":
            return json.dumps(learned_lesson(rest), ensure_ascii=False)
        return "erreur : commande codecoach inconnue"
    except CodeCoachError as exc:
        return f"erreur : {exc}"
