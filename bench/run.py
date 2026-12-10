#!/usr/bin/env python3
"""Blockus Battle Arena — benchmark local reproductible, stdlib uniquement."""
import argparse, json, re, sys, time, urllib.error, urllib.request
from pathlib import Path
ROOT = Path(__file__).resolve().parent
CASES = json.loads((ROOT / "battle_cases.json").read_text(encoding="utf-8"))

def call_endpoint(base_url, prompt, api_key="", timeout=120):
    url = base_url.rstrip("/") + "/v1/messages"
    payload = {"model":"blockus-battle","max_tokens":256,"temperature":0.0,"stream":False,
               "messages":[{"role":"user","content":prompt}]}
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    headers = {"Content-Type":"application/json"}
    if api_key: headers["x-api-key"] = api_key
    request = urllib.request.Request(url, data=data, headers=headers, method="POST")
    start = time.perf_counter()
    with urllib.request.urlopen(request, timeout=timeout) as response:
        body = json.loads(response.read().decode("utf-8"))
    elapsed = time.perf_counter() - start
    content = body.get("content") or []
    if isinstance(content, list):
        text = "\n".join(str(b.get("text","")) for b in content if isinstance(b,dict) and b.get("type")=="text")
    else:
        text = str(content or "")
    return text.strip(), elapsed, body

def score(text, checks):
    lower = text.lower(); points = 0; total = 0
    for item in checks.get("contains", []):
        total += 1; points += int(item.lower() in lower)
    for group in checks.get("contains_any", []):
        total += 1; points += int(any(term.lower() in lower for term in group))
    for group in checks.get("contains_any_all", []):
        total += 1; points += int(all(term.lower() in lower for term in group))
    for pattern in checks.get("regex", []):
        total += 1; points += int(re.search(pattern, text, flags=re.I|re.S) is not None)
    for item in checks.get("forbid", []):
        total += 1; points += int(item.lower() not in lower)
    return points, total

def main():
    parser = argparse.ArgumentParser(description=CASES["description"])
    parser.add_argument("--endpoint", action="append", required=True, metavar="NOM=URL", help="Endpoint Anthropic-compatible. Répétable.")
    parser.add_argument("--api-key", action="append", default=[], metavar="CLE", help="Clé correspondant au même ordre que --endpoint.")
    parser.add_argument("--timeout", type=int, default=120)
    args = parser.parse_args()
    endpoints = []
    for raw in args.endpoint:
        if "=" not in raw: raise SystemExit("--endpoint doit être NOM=URL")
        name, url = raw.split("=", 1); endpoints.append((name.strip(), url.strip()))
    keys = list(args.api_key) + [""] * max(0, len(endpoints)-len(args.api_key))
    grand = {}
    for idx, (name, url) in enumerate(endpoints):
        ok = total = 0; latencies = []
        print(f"\n## {name}")
        for case in CASES["cases"]:
            try:
                text, elapsed, _ = call_endpoint(url, case["prompt"], keys[idx], args.timeout)
                points, maximum = score(text, case.get("checks", {})); ok += points; total += maximum; latencies.append(elapsed)
                status = "PASS" if points == maximum else f"{points}/{maximum}"
                preview = text[:120].replace(chr(10), " ")
                print(f"{status:>6} | {case['id']:<16} | {elapsed:5.1f}s | {preview}")
            except (urllib.error.URLError, TimeoutError, ValueError, json.JSONDecodeError) as exc:
                print(f" ERROR | {case['id']:<16} | {type(exc).__name__}: {exc}")
        avg = sum(latencies)/len(latencies) if latencies else 0
        grand[name] = {"score":ok,"max":total,"accuracy":ok/total if total else 0,"avg_latency_s":avg}
    print("\n## Classement")
    for rank,(name,data) in enumerate(sorted(grand.items(), key=lambda item:(-item[1]["accuracy"], item[1]["avg_latency_s"])),1):
        print(f"{rank}. {name}: {data['score']}/{data['max']} ({data['accuracy']*100:.1f} %) — latence moyenne {data['avg_latency_s']:.2f}s")
    return 0
if __name__ == "__main__":
    sys.exit(main())
