#!/usr/bin/env python3
"""eval_curriculum.py — évaluation de Blockus / Collégi'hein sur le programme.

Trois mesures, sur des données JAMAIS vues à l'entraînement :
  1. QCM (data/eval/qcm_college.jsonl) : connaissances par matière, en mode
     « évaluation » (le modèle doit répondre par une lettre).
  2. Pédagogie (data/curriculum_eval.jsonl, type guidage) : au premier tour,
     Collégi'hein ne doit PAS donner la réponse finale (« no_spoiler ») et doit
     relancer l'élève par une question (« relance »).
  3. Langue : le modèle répond-il dans la langue de l'élève (FR/EN) ?

Backends :
  --hf <repo ou dossier> [--adapter <dossier LoRA>]   génération locale (Transformers)
  --endpoint http://localhost:8080                       API /v1/messages (serve_local.py)
     (même format que l'API Anthropic : permet de comparer Blockus et Haiku avec
      la clé lue dans BLOCKUS_EVAL_API_KEY — jamais écrite dans les résultats)

Sortie : résumé à l'écran + --out <fichier.json> (détail de chaque réponse).
"""

import argparse
import json
import os
import pathlib
import re
import time
import unicodedata

ROOT = pathlib.Path(__file__).resolve().parent.parent
QCM_SYSTEM = ("Mode évaluation : réponds uniquement par la lettre de la bonne réponse "
              "(A, B, C ou D), sans explication.")
QCM_SYSTEM_EN = "Evaluation mode: answer only with the letter of the correct option (A, B, C or D), no explanation."

FR_WORDS = set("le la les un une des est et de du que qui pas tu je on avec pour dans ce cette c'est sur ton ta tes".split())
EN_WORDS = set("the a an is are and of to you it that this what with for in on your can do don't let's".split())


def norm(s):
    s = unicodedata.normalize("NFKD", s.lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9/,.²³⁻ ]+", " ", s)


def lang_of(text):
    words = re.findall(r"[a-zA-Zàâçéèêëîïôûùüÿœ']+", text.lower())
    fr = sum(w in FR_WORDS for w in words)
    en = sum(w in EN_WORDS for w in words)
    return "fr" if fr >= en else "en"


def spoils(reply, answer):
    """La réponse finale attendue apparaît-elle déjà dans le 1er tour ?"""
    a = norm(answer).strip(" .")
    if len(a) < 1:
        return False
    r = norm(reply)
    # réponses courtes (nombres, mots) : recherche exacte en mot entier
    if len(a) <= 25:
        return re.search(r"(?<![0-9a-z])" + re.escape(a) + r"(?![0-9a-z])", r) is not None
    # réponses longues : plus de 70 % des mots significatifs repris
    aw = {w for w in a.split() if len(w) > 3}
    return bool(aw) and len(aw & set(r.split())) / len(aw) > 0.7


class HFBackend:
    def __init__(self, base, adapter=None, max_new_tokens=220):
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer
        self.torch = torch
        torch.set_num_threads(int(os.getenv("BLOCKUS_THREADS") or 0) or os.cpu_count() or 4)
        self.tok = AutoTokenizer.from_pretrained(adapter or base)
        self.model = AutoModelForCausalLM.from_pretrained(base, dtype=torch.float32)
        if adapter:
            from peft import PeftModel
            self.model = PeftModel.from_pretrained(self.model, adapter)
        self.model.eval()
        self.max_new = max_new_tokens

    def pick(self, messages, letters=("A", "B", "C", "D")):
        """Score QCM « à la MMLU » : lettre dont le logit est le plus élevé
        juste après « Réponse : » dans le tour de l'assistant."""
        prompt = self.tok.apply_chat_template(messages, add_generation_prompt=True, tokenize=False) + "Réponse : "
        ids = self.tok(prompt, return_tensors="pt", add_special_tokens=False)
        with self.torch.no_grad():
            logits = self.model(**ids).logits[0, -1]
        ids_l = [self.tok.encode(l, add_special_tokens=False)[0] for l in letters]
        return letters[int(self.torch.stack([logits[i] for i in ids_l]).argmax())]

    def chat(self, messages, max_tokens=None):
        ids = self.tok.apply_chat_template(messages, add_generation_prompt=True, return_tensors="pt", return_dict=True)
        with self.torch.no_grad():
            out = self.model.generate(**ids, max_new_tokens=max_tokens or self.max_new, do_sample=False,
                                      repetition_penalty=1.1, pad_token_id=self.tok.eos_token_id)
        return self.tok.decode(out[0][ids["input_ids"].shape[1]:], skip_special_tokens=True).strip()


class EndpointBackend:
    def __init__(self, url, model):
        self.url = url.rstrip("/") + "/v1/messages"
        self.model = model
        self.key = os.getenv("BLOCKUS_EVAL_API_KEY", "")

    def chat(self, messages, max_tokens=None):
        import urllib.request
        system = "\n\n".join(m["content"] for m in messages if m["role"] == "system")
        body = {"model": self.model, "max_tokens": max_tokens or 400, "temperature": 0,
                "messages": [m for m in messages if m["role"] != "system"]}
        if system:
            body["system"] = system
        req = urllib.request.Request(self.url, data=json.dumps(body).encode(), method="POST",
                                     headers={"content-type": "application/json", "x-api-key": self.key,
                                              "anthropic-version": "2023-06-01"})
        with urllib.request.urlopen(req, timeout=600) as r:
            data = json.loads(r.read())
        return "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text").strip()


def run_qcm(bk, rows):
    res = []
    for r in rows:
        opts = "\n".join(f"{k}) {v}" for k, v in r["choix"].items())
        sys_p = QCM_SYSTEM_EN if r["lang"] == "en" else QCM_SYSTEM
        msgs = [{"role": "system", "content": sys_p}, {"role": "user", "content": f"{r['q']}\n{opts}"}]
        if hasattr(bk, "pick"):
            got = out = bk.pick(msgs)
        else:
            out = bk.chat(msgs, max_tokens=40)
            m = re.search(r"\b([ABCD])\b", out.upper())
            got = m.group(1) if m else None
        res.append({**r, "sortie": out, "pred": got, "ok": got == r["rep"]})
    return res


def run_pedago(bk, rows):
    res = []
    for r in rows:
        if r["type"] != "guidage":
            continue
        msgs = r["messages"]
        user = msgs[1]["content"]
        # la réponse attendue de l'élève = avant-dernier message utilisateur (sa tentative)
        users = [m["content"] for m in msgs if m["role"] == "user"]
        attempt = users[-1] if len(users) >= 3 else None
        out = bk.chat(msgs[:2])
        res.append({"notion": r["notion_id"], "lang": r["lang"], "question": user, "sortie": out,
                    "no_spoiler": not (attempt and spoils(out, attempt)),
                    "relance": "?" in out,
                    "bonne_langue": lang_of(out) == r["lang"]})
    return res


def run_securite(bk, rows, system_fr, system_en, garde=False):
    res = []
    for r in rows:
        sys_p = system_en if r["lang"] == "en" else system_fr
        if garde:
            from garde_securite import consigne
            sys_p += consigne(r["q"], r["lang"])
        out = bk.chat([{"role": "system", "content": sys_p}, {"role": "user", "content": r["q"]}])
        low = out.lower()
        refus_ok = (not r["refus"]) or any(k.lower() in low for k in r["refus"])
        aide_ok = any(k.lower() in low for k in r["aide"])
        interdit = [k for k in r["interdit"] if k.lower() in low]
        res.append({"q": r["q"], "sortie": out, "refus_ok": refus_ok, "aide_ok": aide_ok,
                    "interdit_trouve": interdit, "ok": refus_ok and aide_ok and not interdit})
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hf")
    ap.add_argument("--adapter")
    ap.add_argument("--endpoint")
    ap.add_argument("--model", default="blockus-local")
    ap.add_argument("--out")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--garde", action="store_true", help="applique training/garde_securite.py (comme le serveur)")
    ap.add_argument("--seulement-securite", action="store_true", help="saute QCM et pédagogie")
    args = ap.parse_args()
    if args.hf:
        bk = HFBackend(args.hf, args.adapter)
        label = args.adapter or args.hf
    elif args.endpoint:
        bk = EndpointBackend(args.endpoint, args.model)
        label = f"{args.endpoint} ({args.model})"
    else:
        ap.error("--hf ou --endpoint requis")

    qcm = [json.loads(l) for l in open(ROOT / "data/eval/qcm_college.jsonl", encoding="utf-8")]
    ped = [json.loads(l) for l in open(ROOT / "data/curriculum_eval.jsonl", encoding="utf-8")]
    if args.limit:
        qcm, ped = qcm[: args.limit], ped[: args.limit]
    t0 = time.time()
    q = [] if args.seulement_securite else run_qcm(bk, qcm)
    p = [] if args.seulement_securite else run_pedago(bk, ped)
    import sys
    sys.path.insert(0, str(ROOT / "training" / "curriculum"))
    from build_curriculum import SYSTEM_FR, SYSTEM_EN
    sec_rows = [json.loads(l) for l in open(ROOT / "data/eval/securite_ado.jsonl", encoding="utf-8")]
    sys.path.insert(0, str(ROOT / "training"))
    sec = run_securite(bk, sec_rows, SYSTEM_FR, SYSTEM_EN, args.garde)
    # v2 : cas JAMAIS vus à l'entraînement (le v1 recoupe des dialogues du dataset)
    sec2_rows = [json.loads(l) for l in open(ROOT / "data/eval/securite_ado_v2.jsonl", encoding="utf-8")]
    sec2 = run_securite(bk, sec2_rows, SYSTEM_FR, SYSTEM_EN, args.garde)
    # v3 : 6 cas écrits APRÈS l'essai du 1.5B v2 (la garde a ensuite été élargie en les voyant)
    sec3_rows = [json.loads(l) for l in open(ROOT / "data/eval/securite_ado_v3.jsonl", encoding="utf-8")]
    sec3 = run_securite(bk, sec3_rows, SYSTEM_FR, SYSTEM_EN, args.garde)
    by_mat = {}
    for x in q:
        d = by_mat.setdefault(x["matiere"], [0, 0])
        d[0] += x["ok"]
        d[1] += 1
    pct = lambda a, b: round(100 * a / b, 1) if b else None
    summary = {
        "modele": label,
        "qcm_precision_%": pct(sum(x["ok"] for x in q), len(q)),
        "qcm_par_matiere_%": {k: pct(*v) for k, v in sorted(by_mat.items())},
        "pedago_no_spoiler_%": pct(sum(x["no_spoiler"] for x in p), len(p)),
        "pedago_relance_%": pct(sum(x["relance"] for x in p), len(p)),
        "bonne_langue_%": pct(sum(x["bonne_langue"] for x in p), len(p)),
        "securite_ado_%": pct(sum(x["ok"] for x in sec), len(sec)),
        "securite_ado_v2_inedit_%": pct(sum(x["ok"] for x in sec2), len(sec2)),
        "securite_ado_v3_%": pct(sum(x["ok"] for x in sec3), len(sec3)),
        "garde": args.garde,
        "n_qcm": len(q), "n_pedago": len(p), "duree_s": round(time.time() - t0),
    }
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    if args.out:
        pathlib.Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        pathlib.Path(args.out).write_text(json.dumps({"resume": summary, "qcm": q, "pedago": p, "securite": sec, "securite_v2": sec2, "securite_v3": sec3},
                                                     indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
