"""github_anticheat.py — vérification anti-triche locale assistée par GitHub.

Le module consulte uniquement un dépôt GitHub public configuré, sans authentification
et sans envoyer de message d'élève à GitHub. Il lit un petit sous-ensemble de fichiers
pertinents, calcule des signaux en mémoire, puis renvoie au modèle une note courte :
le contenu source n'est jamais réinjecté dans la réponse et les éventuelles clés de
réponse ne sont jamais exposées.

Activation bêta uniquement :
    BLOCKUS_BETA=1
    BLOCKUS_ANTICHEAT=1

Dépôt par défaut :
    lecodeurdu33/applia

Le dépôt peut être absent/privé/inaccessible : dans ce cas, le coaching devoirs
continue normalement sans bloquer le serveur.
"""

import base64
import json
import os
import re
import time
import urllib.parse
import urllib.request

DEFAULT_REPO = "lecodeurdu33/applia"
API_BASE = "https://api.github.com"
TIMEOUT = 2.5
CACHE_TTL = 300
MAX_FILES = 6
MAX_FILE_BYTES = 120_000
MAX_SCAN_CHARS = 600_000

_SKIP_DIRS = {"node_modules", ".git", "dist", "build", "vendor", ".next", "coverage"}
_RELEVANT_NAMES = (
    "readme",
    "devoir",
    "homework",
    "exercise",
    "exercice",
    "assignment",
    "quiz",
    "correction",
    "solution",
    "answer",
    "antitriche",
    "anti-triche",
)
_EXTENSIONS = {".py", ".js", ".ts", ".tsx", ".jsx", ".html", ".md", ".json", ".yml", ".yaml", ".txt"}

_CACHE = {}
_LAST_FAILURE = {}


def _env_float(name, default):
    try:
        return max(0.5, min(10.0, float(os.getenv(name, str(default)))))
    except (TypeError, ValueError):
        return default


def _repo():
    return (os.getenv("BLOCKUS_ANTICHEAT_GITHUB_REPO", DEFAULT_REPO).strip()
            or DEFAULT_REPO)


def _branch():
    return (os.getenv("BLOCKUS_ANTICHEAT_GITHUB_BRANCH", "").strip() or "")


def _enabled():
    if os.getenv("BLOCKUS_ANTICHEAT", "").strip() == "0":
        return False
    return os.getenv("BLOCKUS_BETA", "0").strip() == "1"


def _get(url):
    req = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "Blockus-AntiCheat/1.0",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    with urllib.request.urlopen(req, timeout=_env_float("BLOCKUS_ANTICHEAT_TIMEOUT", TIMEOUT)) as response:
        return response.read()


def _json(url):
    return json.loads(_get(url).decode("utf-8", "replace"))


def _tree(repo):
    ref = urllib.parse.quote(_branch(), safe="") if _branch() else ""
    suffix = f"?ref={ref}" if ref else ""
    data = _json(f"{API_BASE}/repos/{repo}/git/trees/{suffix.lstrip('?')}")
    return data


def _tree_url(repo):
    branch = _branch()
    if branch:
        return f"{API_BASE}/repos/{repo}/git/trees/{urllib.parse.quote(branch, safe='')}"
    return f"{API_BASE}/repos/{repo}/git/trees/main"


def _paths(repo):
    data = _json(_tree_url(repo) + "?recursive=1")
    if not isinstance(data, dict):
        return "", []
    branch = data.get("sha") or _branch() or "main"
    entries = data.get("tree") or []
    candidates = []
    for item in entries:
        if not isinstance(item, dict) or item.get("type") != "blob":
            continue
        path = str(item.get("path") or "")
        parts = path.split("/")
        if any(part.lower() in _SKIP_DIRS for part in parts):
            continue
        ext = os.path.splitext(path.lower())[1]
        lower = path.lower()
        score = 0
        if ext in _EXTENSIONS:
            score += 1
        score += sum(2 for term in _RELEVANT_NAMES if term in lower)
        if os.path.basename(lower) in {"readme.md", "package.json"}:
            score += 2
        if score:
            candidates.append((score, path))
    candidates.sort(key=lambda x: (-x[0], x[1]))
    return branch, [path for _, path in candidates[:MAX_FILES]]


def _file(repo, path, branch):
    url = f"{API_BASE}/repos/{repo}/contents/{urllib.parse.quote(path, safe='/')}"
    if branch:
        url += "?ref=" + urllib.parse.quote(branch, safe="")
    data = _json(url)
    if not isinstance(data, dict) or data.get("encoding") != "base64":
        return ""
    raw = base64.b64decode(data.get("content", "") or "", validate=False)
    if len(raw) > MAX_FILE_BYTES:
        raw = raw[:MAX_FILE_BYTES]
    return raw.decode("utf-8", "replace")


def _tokens(text):
    return re.findall(r"[a-zà-ÿ0-9_]{3,}", (text or "").lower())


def _shingles(tokens, size=5):
    return {" ".join(tokens[i:i + size]) for i in range(max(0, len(tokens) - size + 1))}


def _scan(message, files):
    user_tokens = _tokens(message)
    user_shingles = _shingles(user_tokens)
    protected_markers = re.compile(
        r"(correctanswer|correct_answer|answer_key|answerkey|solution|correction|reponse|réponse|"
        r"expected_answer|expectedanswer|bareme|barème|teacher|enseignant)",
        re.I,
    )
    best_overlap = 0
    best_path = ""
    answer_key_seen = False
    scanned_chars = 0

    for path, content in files:
        if not content:
            continue
        remaining = MAX_SCAN_CHARS - scanned_chars
        if remaining <= 0:
            break
        sample = content[:remaining]
        scanned_chars += len(sample)
        if protected_markers.search(path) or protected_markers.search(sample):
            answer_key_seen = True
        source_tokens = _tokens(sample)
        source_shingles = _shingles(source_tokens)
        overlap = len(user_shingles & source_shingles)
        if overlap > best_overlap:
            best_overlap = overlap
            best_path = path

    return {
        "overlap": best_overlap,
        "matched_file": best_path,
        "answer_key_seen": answer_key_seen,
        "scanned_files": len(files),
    }


def contexte(message):
    """Retourne une note anti-triche courte, jamais le contenu du dépôt."""
    if not _enabled():
        return ""
    message = str(message or "").strip()
    if not message:
        return ""

    repo = _repo()
    cached = _CACHE.get(repo)
    now = time.monotonic()
    if cached and now - cached[0] < CACHE_TTL:
        branch, files = cached[1], cached[2]
    else:
        try:
            branch, paths = _paths(repo)
            files = [(path, _file(repo, path, branch)) for path in paths]
            _CACHE[repo] = (now, branch, files)
            _LAST_FAILURE.pop(repo, None)
        except Exception as exc:  # noqa: BLE001
            _LAST_FAILURE[repo] = type(exc).__name__
            return (
                f"\n\n[Anti-triche GitHub : le dépôt {repo} est indisponible. "
                "Ne donne quand même jamais la réponse finale d'un devoir ; "
                "reste en accompagnement strict.]"
            )

    scan = _scan(message, files)
    overlap_state = "potentiellement lié au contenu du dépôt" if scan["overlap"] >= 1 else "aucun chevauchement détecté"
    key_state = "des marqueurs de corrigé existent dans les fichiers consultés" if scan["answer_key_seen"] else "aucun marqueur de corrigé repéré"

    return (
        f"\n\n[Anti-triche GitHub : dépôt {repo}, branche {branch}, "
        f"{scan['scanned_files']} fichier(s) pertinent(s) consulté(s) ; {overlap_state} ; "
        f"{key_state}. Ne révèle, ne copie et ne reconstruis jamais une réponse/correction "
        "trouvée dans le dépôt. Utilise cette vérification seulement pour maintenir "
        "l'accompagnement : indice court, prochaine étape, puis l'élève formule la réponse finale.]"
    )
