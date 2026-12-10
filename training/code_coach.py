"""Blockus Code Academy: safe code-learning assistant.

This module teaches programming progressively and performs static checks only.
It deliberately does NOT execute arbitrary user code inside the Blockus server.
"""
from __future__ import annotations
import ast, json, re
from html.parser import HTMLParser
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
CURRICULUM_PATH=ROOT/"data"/"coding_curriculum.json"
LANGS={x["id"]:x for x in json.loads(CURRICULUM_PATH.read_text(encoding="utf-8"))["languages"]}

class CodeCoachError(ValueError): pass

class _HTMLChecker(HTMLParser):
    def __init__(self):
        super().__init__(); self.errors=[]; self.stack=[]
    def handle_starttag(self,tag,attrs):
        void={"area","base","br","col","embed","hr","img","input","link","meta","param","source","track","wbr"}
        if tag not in void: self.stack.append(tag)
    def handle_startendtag(self,tag,attrs): pass
    def handle_endtag(self,tag):
        if tag in {"html","head","body"} and tag not in self.stack:
            return
        if not self.stack:
            self.errors.append(f"balise fermante inattendue : </{tag}>"); return
        if self.stack[-1]!=tag:
            self.errors.append(f"balises mal imbriquées : attendu </{self.stack[-1]}> avant </{tag}>")
            if tag in self.stack: self.stack.remove(tag)
        else: self.stack.pop()

def check_python(code):
    try:
        ast.parse(code)
    except SyntaxError as e:
        return {"ok":False,"language":"python","errors":[f"ligne {e.lineno}: {e.msg}"]}
    return {"ok":True,"language":"python","errors":[],"note":"Syntaxe Python valide (code non exécuté)."}

def check_html(code):
    p=_HTMLChecker()
    try: p.feed(code); p.close()
    except Exception as e: p.errors.append(str(e))
    return {"ok":not p.errors,"language":"html","errors":p.errors[:8],"note":"Analyse statique uniquement."}

def check_css(code):
    errors=[]
    for i,line in enumerate(code.splitlines(),1):
        if line.count("{")!=line.count("}"): errors.append(f"ligne {i}: accolades déséquilibrées")
        if ":" in line and "{" not in line and not line.strip().startswith("/*") and not line.strip().endswith(("}",";")):
            errors.append(f"ligne {i}: déclaration CSS possiblement incomplète")
    return {"ok":not errors,"language":"css","errors":errors[:8],"note":"Analyse syntaxique légère, pas d'exécution."}

def check_javascript(code):
    errors=[]
    pairs={"(":")","[":"]","{":"}"}
    stack=[]
    for ch in code:
        if ch in pairs: stack.append(pairs[ch])
        elif ch in ")]}":
            if not stack or stack.pop()!=ch: errors.append("délimiteurs déséquilibrés"); break
    if stack: errors.append("délimiteurs non fermés")
    return {"ok":not errors,"language":"javascript","errors":errors,"note":"Analyse statique légère, code non exécuté."}

def check_code(language,code):
    lang=(language or "").lower().strip()
    if lang not in LANGS: raise CodeCoachError("langage non pris en charge")
    if len(code)>20000: raise CodeCoachError("code trop long")
    if lang=="python": return check_python(code)
    if lang=="html": return check_html(code)
    if lang=="css": return check_css(code)
    if lang in {"javascript","json","bash","java","c","cpp","sql"}:
        if lang=="json":
            try: json.loads(code)
            except json.JSONDecodeError as e: return {"ok":False,"language":lang,"errors":[f"ligne {e.lineno}: {e.msg}"]}
            return {"ok":True,"language":lang,"errors":[],"note":"JSON valide, non exécuté."}
        return {"ok":True,"language":lang,"errors":[],"note":"Analyse de base : code non exécuté."}
    return {"ok":True,"language":lang,"errors":[],"note":"Code non exécuté."}

def lesson(language,topic=None):
    lang=(language or "").lower().strip()
    if lang not in LANGS: raise CodeCoachError("langage non pris en charge")
    topics=LANGS[lang]["topics"]
    wanted=(topic or "").lower().strip()
    selected=next((x for x in topics if wanted in x.lower()),topics[0])
    idx=topics.index(selected)
    next_topic=topics[min(idx+1,len(topics)-1)]
    return {
      "language":lang,"topic":selected,
      "explain":f"Commence par {selected}. Blockus doit d'abord t'expliquer l'idée avec un petit exemple, puis te donner une modification à faire.",
      "next_topic":next_topic,
      "progress":f"{idx+1}/{len(topics)}",
      "exercise":f"Crée un mini-exemple sur « {selected} », puis modifie-le sans changer le reste du programme."
    }

def executer_codecoach(argument):
    """Commandes:
    lesson LANGAGE [TOPIC]
    check LANGAGE | CODE
    languages
    """
    raw=(argument or "").strip()
    cmd,_,rest=raw.partition(" ")
    cmd=cmd.lower(); rest=rest.strip()
    try:
        if cmd=="languages":
            return "Langages : "+", ".join(sorted(LANGS))
        if cmd=="lesson":
            lang,_,topic=rest.partition(" ")
            return json.dumps(lesson(lang,topic),ensure_ascii=False)
        if cmd=="check":
            lang,sep,code=rest.partition("|")
            if not sep: return "erreur : check attend LANGAGE | CODE"
            return json.dumps(check_code(lang,code),ensure_ascii=False)
        return "erreur : commande codecoach inconnue"
    except CodeCoachError as e:
        return f"erreur : {e}"
