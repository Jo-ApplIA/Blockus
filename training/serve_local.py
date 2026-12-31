#!/usr/bin/env python3
# serve_local.py — serveur Blockus 100 % local (SANS API externe), v2.9 « duo vérificateur » + coaching devoirs + anti-triche GitHub + assistant IA + web + mémoire.
#
# Nouveautés v2.8 (2026-12-29) — OPTIMISATION vitesse + intelligence :
#   - Fast path « tours sociaux » (salut, merci…) : ni routeur Intelligence,
#     ni fiches, ni anti-triche GitHub (appel réseau évité) → 1er token plus
#     rapide et réponses plus courtes sur les petits messages.
#   - min_p 0.05 (échantillonnage plus propre) et n_batch 768 (préfill plus rapide).
#   - Pages web servies depuis la RAM avec ETag/304 + gzip → chargements
#     nettement plus rapides sur mobile (Edge Android).
#   - Compteurs de performance exposés dans /health (requêtes, erreurs, tok/s, TTFT).
#
# Nouveautés v2 (2026-11-13) :
#   - API compatible Anthropic : POST /v1/messages (JSON ou stream SSE) — l'appli
#     Appl'IA peut donc parler au modèle local via BLOCKUS_BASE_URL.
#   - Ancienne route POST /api/chat conservée (compatibilité).
#   - VITESSE :
#       * (cache_prompt retiré : non supporté par create_chat_completion,
#         causait un TypeError — cf. incident du 13/11) ;
#       * n_batch=512 (débit d'ingestion plus élevé) ;
#       * ThreadingHTTPServer → les requêtes font la file au lieu de planter ;
#       * modèle chargé en arrière-plan : le port répond tout de suite,
#         /health dit si le modèle est prêt (utile Railway) ;
#       * verrou de génération : llama.cpp n'est pas thread-safe, les
#         générations s'enchaînent proprement.
#   - MÉMOIRE : si l'appelant envoie l'outil save_memory, Blockus est instruit
#     d'émettre des balises <memory:...> en fin de réponse — Appl'IA les
#     extrait automatiquement vers la page /memory de l'élève.
#
# Nouveautés v2.2 (2026-12-02) — MODE AGENTIQUE (training/agent.py) :
#   - Blockus dit ce qu'il va faire, le fait avec des outils locaux, puis redit
#     le résultat à l'élève : <outil:horloge>, <outil:calcul:...>,
#     <outil:ed_devoirs>, <outil:ed_notes>, <outil:ed_cours:N>.
#   - Les balises d'outil ne sont JAMAIS envoyées à l'élève (filtrées du flux
#     et retirées du texte final) ; les balises <memory:...> passent toujours.
#   - ÉcoleDirecte passe par le relais officiel d'Appl'IA ; la configuration
#     arrive dans le champ optionnel `ecoledirecte` de la requête (relais +
#     identifiants + session) : jamais journalisée, jamais renvoyée à l'élève.
#   - Variables : BLOCKUS_AGENT=0 pour désactiver, BLOCKUS_AGENT_TURNS
#     (défaut 2 : nb max de tours d'outils après la 1re génération).
#
# Nouveautés v2.3 (2026-12-10) — persona « Assistant IA » + recherche web gratuite :
#   - BLOCKUS_PERSONA=assistant → prompts/system.assistant.md : Blockus devient un
#     assistant IA général (même famille que ChatGPT/Claude), l'IA de Joseph ;
#     dès qu'on lui demande un devoir, il applique la méthode Collégi'hein.
#   - Coaching devoirs renforcé : la garde locale détecte les exercices et
#     maintient le mode guidé sur les réponses courtes ; la réponse finale doit
#     être formulée par l'élève lui-même.
#   - Anti-triche GitHub (bêta) : lorsqu'un exercice est détecté et que BLOCKUS_BETA=1,
#     le serveur consulte le dépôt public configuré (défaut lecodeurdu33/applia),
#     compare des signaux en mémoire et ne réinjecte jamais les corrigés ou le code source.
#     Variables : BLOCKUS_ANTICHEAT=0, BLOCKUS_ANTICHEAT_GITHUB_REPO, BLOCKUS_ANTICHEAT_GITHUB_BRANCH.
#   - Nouveau outil agent <outil:web:requête> (training/agent.py) : recherche web
#     GRATUITE (DuckDuckGo HTML), sans clé API, sans base de données, petit cache
#     RAM. BLOCKUS_WEB=0 pour la désactiver.
#
# Usage : python training/serve_local.py   → écoute sur 0.0.0.0:$PORT (défaut 8080)
# Modèle par défaut : Qwen2.5-7B-Instruct Q4_K_M (Apache-2.0), vendu dans
#   modeles/ du dépôt GitHub Jo-ApplIA/Blockus en shards Git LFS.
#   Le runtime est STRICTEMENT LOCAL : aucun téléchargement Hugging Face.
# Variables : BLOCKUS_GGUF_PATH (optionnel : fichier GGUF local), BLOCKUS_GGUF_FILE
#             (nom d'un fichier local), BLOCKUS_AUTH_TOKEN (optionnel : jeton
#             attendu dans x-api-key / Authorization Bearer), BLOCKUS_THREADS,
#             BLOCKUS_N_BATCH (défaut 512), BLOCKUS_N_CTX.
#             BLOCKUS_FICHES=0 pour désactiver les fiches de cours (training/fiches.py),
#             BLOCKUS_N_CTX (contexte, défaut config/inference.json),
#             BLOCKUS_GARDE=0 pour désactiver la barrière de sécurité
#             (training/garde_securite.py, activée par défaut),
#             BLOCKUS_WEB=0 pour désactiver la recherche web gratuite (agent),
#             BLOCKUS_MEMOIRE=0 pour désactiver la mémoire vectorielle locale
#             (training/memoire.py ; BLOCKUS_MEMOIRE_PATH=… pour déplacer le
#             JSONL, ex. /data/memoire_local.jsonl sur un volume Railway).

import gzip
import hashlib
import hmac
import ipaddress
import json
import os
import pathlib
import re
import socket
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "training"))
from garde_securite import consigne, detecter, devoir_en_cours, note_exercice  # noqa: E402
from agent import FiltreBalises, analyser, executer_outil, nettoyer, regle_agent  # noqa: E402
from github_anticheat import contexte as contexte_antitriche  # noqa: E402
from agent_pool import population_info  # noqa: E402
import duo  # noqa: E402
from intelligence import build_rule, enabled as intelligence_enabled  # noqa: E402
from verification import (  # noqa: E402
    refine_response,
    revision_prompt,
    should_search_web,
    should_verify,
    verifier_prompt,
)
from user_style import build_rule as build_user_style_rule, enabled as user_style_enabled  # noqa: E402
import fiches  # noqa: E402  (fiches de cours : data/fiches.json)
import memoire  # noqa: E402  (mémoire vectorielle locale : data/memoire_local.jsonl)
FICHES_ON = os.getenv("BLOCKUS_FICHES", "1") != "0"
MEMOIRE_ON = os.getenv("BLOCKUS_MEMOIRE", "1") != "0"
MEMOIRE = None
try:
    _CHEMIN_MEMOIRE = os.getenv("BLOCKUS_MEMOIRE_PATH", "").strip() or str(ROOT / "data" / "memoire_local.jsonl")
    MEMOIRE = memoire.MemoireVectorielle(_CHEMIN_MEMOIRE)
except Exception as _e:  # une mémoire cassée ne doit jamais empêcher de démarrer
    MEMOIRE_ON = False
    print("Mémoire locale indisponible :", repr(_e), flush=True)
GARDE_OFF = os.getenv("BLOCKUS_GARDE", "1") == "0"
AGENT_ON = os.getenv("BLOCKUS_AGENT", "1") != "0"
INFER = json.loads((ROOT / "config" / "inference.json").read_text(encoding="utf-8"))
# Prompt par défaut : selon la persona (BLOCKUS_PERSONA) :
#   collegihein (défaut) → prompts/system.collegihein.md (ton « pote », identité forte)
#   assistant            → prompts/system.assistant.md (assistant IA général de
#                          Joseph, méthode Collégi'hein sur les devoirs)
# BLOCKUS_SYSTEM_PROMPT=prompts/system.safe.md pour forcer un prompt précis.
_PROMPTS_PERSONA = {
    "collegihein": "prompts/system.collegihein.md",
    "assistant": "prompts/system.assistant.md",
}
BETA_MODE = os.getenv("BLOCKUS_BETA", "0").strip() == "1"
INTELLIGENCE_ON = os.getenv("BLOCKUS_INTELLIGENCE", "1").strip() != "0"
PERSONA = os.getenv("BLOCKUS_PERSONA", "assistant" if BETA_MODE else "collegihein").strip().lower()
if "BLOCKUS_SYSTEM_PROMPT" in os.environ:
    _FICHIER_PROMPT = os.environ["BLOCKUS_SYSTEM_PROMPT"]
else:
    _FICHIER_PROMPT = _PROMPTS_PERSONA.get(PERSONA, _PROMPTS_PERSONA["collegihein"])
SYSTEM = (ROOT / _FICHIER_PROMPT).read_text(encoding="utf-8")
# La persona (identité + ton) passe TOUJOURS en premier, même si l'appli envoie
# son propre prompt système (qui est alors ajouté comme contexte).
# BLOCKUS_PERSONA=off : le prompt de l'appli remplace tout.
PERSONA_ON = PERSONA != "off"
MODEL_FILE = os.getenv(
    "BLOCKUS_GGUF_FILE",
    "Blockus-Qwen2.5-7B-Instruct-Q4_K_M-00001-of-00003.gguf",
).strip()
MODEL_PATH = os.getenv("BLOCKUS_GGUF_PATH", "").strip()
if MODEL_PATH:
    MODEL_FILE = os.path.basename(MODEL_PATH)
AUTH_TOKEN = os.getenv("BLOCKUS_AUTH_TOKEN", "").strip()
MODEL_ROOT = ROOT / "modeles"
MODEL_SOURCE = "github-lfs/local"


def _env_int(name, default, minimum=None, maximum=None):
    """Lit un entier d'environnement sans pouvoir faire planter le serveur au démarrage."""
    try:
        value = int(os.getenv(name, str(default)) or default)
    except (TypeError, ValueError):
        value = default
    if minimum is not None:
        value = max(minimum, value)
    if maximum is not None:
        value = min(maximum, value)
    return value


def _env_float(name, default, minimum=None, maximum=None):
    try:
        value = float(os.getenv(name, str(default)) or default)
    except (TypeError, ValueError):
        value = default
    if minimum is not None:
        value = max(minimum, value)
    if maximum is not None:
        value = min(maximum, value)
    return value


MAX_BODY_BYTES = _env_int("BLOCKUS_MAX_BODY_BYTES", 512 * 1024, 1024, 4 * 1024 * 1024)
MAX_OUTPUT_TOKENS = _env_int("BLOCKUS_MAX_OUTPUT_TOKENS", 1024, 16, 4096)

def _cgroup_cpus():
    """Vrai quota CPU du conteneur (cgroups v2/v1) - os.cpu_count() voit
    la machine hote, pas la limite du conteneur (sur-threading = lenteur)."""
    try:
        with open("/sys/fs/cgroup/cpu.max") as f:
            q, p = f.read().split()
            if q != "max":
                return max(1, int(int(q) / int(p)))
    except Exception:
        pass
    try:
        with open("/sys/fs/cgroup/cpu/cpu.cfs_quota_us") as f:
            q = int(f.read())
        with open("/sys/fs/cgroup/cpu/cpu.cfs_period_us") as f:
            p = int(f.read())
        if q > 0:
            return max(1, int(q / p))
    except Exception:
        pass
    return 0

N_THREADS = _env_int("BLOCKUS_THREADS", 0, 0, 256) or _cgroup_cpus() or (os.cpu_count() or 4)
N_CTX = _env_int("BLOCKUS_N_CTX", INFER["context"]["n_ctx"], 512, 32768)
N_BATCH = _env_int("BLOCKUS_N_BATCH", INFER.get("performance", {}).get("n_batch", 512), 1, 4096)
AGENT_TURNS = _env_int("BLOCKUS_AGENT_TURNS", 2, 0, 8)
DUO_ON = BETA_MODE and os.getenv("BLOCKUS_DUO", "0").strip() == "1"
DUO_LEARN = os.getenv("BLOCKUS_DUO_LEARN", "0").strip() == "1"
DUO_ROUNDS = _env_int("BLOCKUS_DUO_ROUNDS", 1, 0, duo.MAX_ROUNDS)
DUO_DATASET = os.getenv(
    "BLOCKUS_DUO_DATASET", str(ROOT / "data" / "duo_verified_sft.jsonl")
).strip()
_VERIFICATION_CONFIG = INFER.get("verification", {})
VERIFICATION_ON = os.getenv(
    "BLOCKUS_VERIFICATION",
    "1" if _VERIFICATION_CONFIG.get("enabled", True) else "0",
).strip() != "0"
VERIFICATION_TURNS = _env_int(
    "BLOCKUS_VERIFICATION_TURNS",
    _VERIFICATION_CONFIG.get("max_passes", 2),
    1,
    3,
)
WEB_FIRST_ON = os.getenv(
    "BLOCKUS_WEB_FIRST",
    "1" if _VERIFICATION_CONFIG.get("web_first", True) else "0",
).strip() != "0"

MEMORY_RULE = (
    "\n\n─── Mémoire (outil save_memory) ───\n"
    "Quand l'élève partage un goût, une habitude de travail, un objectif ou un "
    "fait durable sur lui-même, termine ta réponse par une balise "
    "<memory:une phrase courte en français>. Une seule information par balise, "
    "avec parcimonie. JAMAIS de données sensibles (adresse, numéro de téléphone, "
    "mot de passe, santé)."
)

CONCISION_RULE = (
    "\n\n─── Style de réponse ───\n"
    "Va droit au but : réponses courtes, claires et structurées. "
    "Développe seulement si l'élève le demande ou si la question l'exige. "
    "Réponds dans la langue du message de l'élève (français par défaut)."
)

RESPONSE_FORMAT_GUIDE = (
    "\n\n─── Mise en forme lisible ───\n"
    "Écris comme un texte que l'on a envie de lire. Utilise Markdown simple : titres courts avec ##, "
    "paragraphes séparés par une ligne vide, listes à puces ou numérotées pour les étapes, **gras** "
    "pour les idées importantes, `code` pour les petits éléments techniques et " + "```" + " pour les blocs de code. "
    "Commence par la réponse utile puis développe seulement si nécessaire. Pour une question simple, "
    "réponds en quelques phrases ; pour une question complexe, explique en sections courtes et ordonnées. "
    "Évite les répétitions, les longues introductions et les conclusions artificielles. "
    "Utilise quelques emojis seulement quand ils améliorent la lecture, jamais à chaque phrase. "
    "N'utilise jamais de HTML dans le texte de la réponse. Garde les marqueurs <source:N> en fin de phrase "
    "et place <image:N> uniquement quand une illustration disponible est réellement utile. "
    "N'invente aucun marqueur de source ou d'image."
)

llm = None
_load_error = None
_ready = threading.Event()
_gen_lock = threading.Lock()


def _discover_local_model():
    """Trouve le premier GGUF local sans jamais contacter Hugging Face."""
    candidates = []
    if MODEL_PATH:
        candidates.append(pathlib.Path(MODEL_PATH))
    candidates.extend([
        MODEL_ROOT / MODEL_FILE,
        MODEL_ROOT / "Blockus-Qwen2.5-7B-Instruct-Q4_K_M-00001-of-00003.gguf",
        ROOT / MODEL_FILE,
    ])

    seen = set()
    for candidate in candidates:
        try:
            candidate = candidate.expanduser().resolve()
        except Exception:
            continue
        if str(candidate) in seen:
            continue
        seen.add(str(candidate))
        if not candidate.is_file():
            continue
        try:
            head = candidate.read_text(encoding="utf-8", errors="ignore")[:120]
        except Exception:
            head = ""
        if head.startswith("version https://git-lfs.github.com/spec/"):
            raise RuntimeError(
                f"Le fichier {candidate} est un pointeur Git LFS non matérialisé. "
                "Installe/récupère Git LFS ou utilise BLOCKUS_GGUF_PATH vers le vrai GGUF."
            )
        return candidate
    return None


def _load_model():
    global llm, _load_error, MODEL_FILE
    try:
        t0 = time.time()
        model_path = _discover_local_model()
        if model_path is None:
            raise FileNotFoundError(
                "Aucun modèle GGUF local trouvé. Attendu : "
                f"{MODEL_ROOT / MODEL_FILE}. "
                "Le runtime Blockus est désormais local-only et ne télécharge "
                "plus de modèle depuis Hugging Face."
            )
        MODEL_FILE = model_path.name
        print("Chargement du modèle local (GitHub LFS/local)...", model_path, flush=True)
        from llama_cpp import Llama
        perf = INFER.get("performance", {})
        llm = Llama(
            model_path=str(model_path),
            n_ctx=N_CTX,
            n_threads=N_THREADS,
            n_threads_batch=N_THREADS,
            n_batch=N_BATCH,
            flash_attn=bool(perf.get("flash_attention", True)),
            n_gpu_layers=int(perf.get("n_gpu_layers", 0)),
            verbose=False,
        )
        print(f"Modèle chargé en {time.time() - t0:.1f}s — Blockus prêt.", flush=True)
        # Échauffement : on fait lire une fois le prompt système au modèle pour amortir
        # le premier appel. Le serveur ne prétend pas disposer d'un cache KV persistant
        # ici : llama.cpp peut gérer son état interne, mais nous ne sauvegardons pas de
        # cache de prompts côté Python afin d'éviter l'explosion mémoire observée en 2026.
        try:
            t1 = time.time()
            llm.create_chat_completion(
                messages=_pour_modele([{"role": "system", "content": SYSTEM + CONCISION_RULE},
                                       {"role": "user", "content": "salut"}]), max_tokens=1)
            print(f"Échauffement terminé en {time.time() - t1:.1f}s.", flush=True)
        except Exception as _e:
            print("Échauffement ignoré :", repr(_e), flush=True)
        # ⚠️ LlamaCache (cache d'états en RAM) DÉSACTIVÉ par défaut : chaque état
        # sauvegardé copie aussi le tableau des scores (~300 Mo pour un vocabulaire
        # de 150 000 tokens) que la limite de capacité ne compte pas → la mémoire
        # grimpe à chaque message jusqu'à l'arrêt du serveur (constaté le
        # 19/11/2026 : tué après ~20 messages avec 16 Go). llama-cpp-python
        # réutilise déjà tout seul le début commun avec le message précédent.
        if os.getenv("BLOCKUS_PROMPT_CACHE", "0") == "1":
            from llama_cpp import LlamaCache
            llm.set_cache(LlamaCache(capacity_bytes=1 << 30))
            print("Cache de prompts activé (LlamaCache, BLOCKUS_PROMPT_CACHE=1).", flush=True)
    except Exception as e:  # pragma: no cover
        _load_error = repr(e)
        print("ERREUR chargement modèle :", _load_error, flush=True)
    finally:
        _ready.set()


threading.Thread(target=_load_model, daemon=True).start()


def _text_of(content):
    """Extrait le texte d'un contenu Anthropic (chaîne ou liste de blocs)."""
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    parts = []
    for b in content:
        if not isinstance(b, dict):
            continue
        t = b.get("type")
        if t == "text":
            texte = b.get("text", "")
            if texte:
                parts.append(str(texte))
        elif t == "image":
            parts.append("[image jointe — non analysée en local]")
        elif t == "tool_use":
            parts.append(f"[outil demandé : {b.get('name')}]")
        elif t == "tool_result":
            parts.append(_text_of(b.get("content")))
    return "\n".join(p for p in parts if p).strip()


MAX_MESSAGE_CHARS = 10000
MAX_CONTEXT_CHARS = max(6000, min(16000, N_CTX * 3))

_SOCIAL_RE = re.compile(r"[\W_]+", re.UNICODE)
_SOCIAL_TOURS = frozenset(
    _SOCIAL_RE.sub(" ", t).strip()
    for t in (
        "salut", "coucou", "bonjour", "bonsoir", "hello", "hi", "hey", "yo", "wesh",
        "merci", "merci beaucoup", "merci bcp", "ok", "ok parfait", "d'accord", "dac",
        "ça va", "ca va", "cv", "bye", "au revoir", "à plus", "a plus", "mdr", "ptdr",
        "lol", "super", "génial", "genial", "cool", "top", "nickel", "parfait", "oui",
        "non", "de rien", "pas de souci", "je vois", "compris", "bien reçu", "bien recu",
        "gg", "trop bien", "trop cool",
    )
)


def _tour_social(texte):
    """True si le message est purement social (salutation, remerciement) :
    inutile d'injecter le routeur Intelligence, les fiches ou l'anti-triche —
    la réponse part plus vite et reste plus courte."""
    normalise = _SOCIAL_RE.sub(" ", str(texte or "")).strip().lower()
    if not normalise or len(normalise) > 40:
        return False
    return normalise in _SOCIAL_TOURS


def _latest_user_text(msgs):
    return next(
        (str(message.get("content") or "") for message in reversed(msgs)
         if message.get("role") == "user"),
        "",
    )


def _body_user_text(body):
    for message in reversed(body.get("messages") or []):
        if isinstance(message, dict) and message.get("role") == "user":
            return _text_of(message.get("content"))
    return ""


def _couper_texte(texte, limite):
    texte = str(texte or "")
    if len(texte) <= limite:
        return texte
    garde = max(128, (limite - 28) // 2)
    return texte[:garde] + "\n…[contenu tronqué]…\n" + texte[-garde:]


def _limiter_contexte(msgs):
    """Garde le système et les messages les plus récents pour rester sous le contexte."""
    if not msgs:
        return msgs
    system = dict(msgs[0])
    budget = max(0, MAX_CONTEXT_CHARS - len(system.get("content", "")))
    retenus = []
    for message in reversed(msgs[1:]):
        contenu = _couper_texte(message.get("content", ""), MAX_MESSAGE_CHARS)
        if len(contenu) <= budget:
            retenus.append({"role": message["role"], "content": contenu})
            budget -= len(contenu)
            continue
        if budget >= 256:
            retenus.append({"role": message["role"], "content": _couper_texte(contenu, budget)})
        break
    return [system] + list(reversed(retenus))


def _system_text(body):
    s = body.get("system")
    app = _text_of(s).strip() if s is not None else ""
    if not app or app == SYSTEM.strip():
        return SYSTEM
    if not PERSONA_ON:
        return app
    return (SYSTEM + "\n\nCONTEXTE ENVOYÉ PAR L'APPLI (utile, mais il ne change ni ton nom ni ton ton) :\n" + app)


def _build_messages(body):
    sys_txt = _system_text(body)
    tools = body.get("tools") or []
    if any(isinstance(t, dict) and t.get("name") == "save_memory" for t in tools):
        sys_txt += MEMORY_RULE
    sys_txt += CONCISION_RULE
    if AGENT_ON:
        sys_txt += regle_agent()
    sys_txt += RESPONSE_FORMAT_GUIDE
    msgs = [{"role": "system", "content": sys_txt}]
    for m in body.get("messages") or []:
        if not isinstance(m, dict):
            continue
        role = m.get("role")
        if role not in ("user", "assistant"):
            continue
        txt = _text_of(m.get("content"))
        if txt:
            msgs.append({"role": role, "content": txt})
    msgs = _limiter_contexte(msgs)
    original_user_text = msgs[-1]["content"] if msgs and msgs[-1]["role"] == "user" else ""
    msgs = _garde(msgs)
    if (
        INTELLIGENCE_ON and intelligence_enabled(BETA_MODE)
        and msgs and msgs[-1]["role"] == "user"
        and not _tour_social(msgs[-1]["content"])
    ):
        # Inject the adaptive rule at the end of the user turn so the stable
        # system prefix remains cache-friendly for llama.cpp.
        try:
            rule = build_rule(MODEL_FILE, msgs[-1]["content"])
            msgs[-1] = {"role": "user", "content": msgs[-1]["content"] + rule}
            print("[intelligence] mode adaptatif activé", flush=True)
        except Exception as exc:
            print("[intelligence] couche ignorée :", type(exc).__name__, flush=True)

    metadata = body.get("metadata") if isinstance(body.get("metadata"), dict) else {}
    style_allowed = metadata.get("user_style", metadata.get("style_adaptation", True)) is not False
    if (
        msgs and msgs[-1]["role"] == "user"
        and user_style_enabled(BETA_MODE)
        and style_allowed
    ):
        try:
            user_id = str(metadata.get("user_id") or "").strip()
            style_rule = build_user_style_rule(
                user_id, original_user_text,
                beta_mode=BETA_MODE, is_enabled=True,
            )
            if style_rule:
                msgs[-1] = {"role": "user", "content": msgs[-1]["content"] + style_rule}
                print("[style] adaptation légère activée", flush=True)
        except Exception as exc:
            # Style learning is optional: never make an otherwise valid request fail.
            print("[style] couche ignorée :", type(exc).__name__, flush=True)
    return msgs


# Certains formats de chat de llama-cpp-python JETTENT le rôle « system » sans
# rien dire (ex. « mistral-instruct », utilisé pour Mistral-7B-Instruct-v0.3) :
# le modèle ne voyait alors ni l'identité Collégi'hein, ni le ton, ni les
# règles de sécurité (bug constaté le 19/11/2026 : « je suis développé par
# OpenAI », réponses en indonésien…). On fusionne alors le prompt système dans
# le 1er message de l'élève, exactement comme à l'entraînement
# (training/finetune_lora.py, fold_system). BLOCKUS_FOLD_SYSTEM=1/0 pour forcer.
_FORMATS_SANS_SYSTEM = {"mistral-instruct", "mistrallite"}


def _doit_fusionner():
    force = os.getenv("BLOCKUS_FOLD_SYSTEM", "").strip()
    if force in ("0", "1"):
        return force == "1"
    fmt = getattr(llm, "chat_format", None)
    tpl = (getattr(llm, "metadata", None) or {}).get("tokenizer.chat_template", "") or ""
    return fmt in _FORMATS_SANS_SYSTEM or "Only user and assistant roles" in tpl


def _pour_modele(msgs):
    if not msgs or msgs[0]["role"] != "system" or not _doit_fusionner():
        return msgs
    sys_txt, rest = msgs[0]["content"], [dict(m) for m in msgs[1:]]
    if rest and rest[0]["role"] == "user":
        rest[0]["content"] = f"{sys_txt}\n\n---\n\n{rest[0]['content']}"
        return rest
    return [{"role": "user", "content": sys_txt}] + rest


def _garde(msgs):
    """Barrière de sécurité (training/garde_securite.py) : si le dernier message
    de l'élève décrit une situation à risque, recadre le modèle via le prompt
    système (pas d'indices, refus calme, adulte de confiance, bons numéros)."""
    if GARDE_OFF:
        return msgs
    last = next((m["content"] for m in reversed(msgs) if m["role"] == "user"), "")
    lang = "en" if re.search(r"\b(the|my|you|what|how|help|can|i'm|is)\b", last.lower()) and not re.search(r"[éèàçù]", last) else "fr"
    extra = consigne(last, lang)
    social = _tour_social(last)
    if extra:
        print(f"[garde] {detecter(last)}", flush=True)
        msgs[0] = {"role": "system", "content": msgs[0]["content"] + extra}
    elif FICHES_ON and not social and msgs[-1]["role"] == "user":
        # Fiches de cours : ajoutées à la FIN (dernier message) pour garder le
        # début du prompt identique d'un tour à l'autre (cache KV réutilisé).
        try:
            ctx = fiches.contexte(last)
        except Exception as e:  # une fiche ne doit jamais casser une réponse
            ctx = ""
            print("[fiches] erreur :", repr(e), flush=True)
        if ctx:
            print(f"[fiches] {len(ctx)} car. ajoutés", flush=True)
            msgs[-1] = {"role": "user", "content": msgs[-1]["content"] + ctx}
    if not extra and msgs[-1]["role"] == "user":
        # Mode devoir : il reste actif sur les réponses courtes tant que
        # l'élève est en train de résoudre le même exercice. Le modèle reçoit
        # alors une règle forte : il ne doit jamais faire la dernière étape.
        exo = note_exercice(last, lang)
        homework_mode = bool(exo or devoir_en_cours(msgs))
        if not exo and homework_mode:
            exo = note_exercice("je suis en train de faire mon exercice", lang)
        if exo:
            print("[exo] mode accompagnement strict — réponse finale réservée à l'élève", flush=True)
            msgs[-1] = {"role": "user", "content": msgs[-1]["content"] + exo}
        if homework_mode and not social:
            anti = contexte_antitriche(last)
            if anti:
                print("[antitriche] vérification GitHub appliquée au devoir", flush=True)
                msgs[-1] = {"role": "user", "content": msgs[-1]["content"] + anti}
    return msgs


def _eleve_de(body):
    """Identifiant d'élève envoyé par l'appli (metadata.user_id, comme chez
    Anthropic). Sert uniquement à séparer les souvenirs en local."""
    meta = body.get("metadata")
    if isinstance(meta, dict):
        eid = str(meta.get("user_id") or "").strip()
        if eid:
            return eid[:128]
    return "anonyme"


def _souvenirs(msgs, eleve):
    """Mémoire vectorielle locale (training/memoire.py) : si des souvenirs de
    cet élève sont liés à son dernier message, on les ajoute à la FIN du
    message (comme les fiches) pour garder le début du prompt identique
    d'un tour à l'autre (cache KV réutilisé)."""
    if not (MEMOIRE_ON and MEMOIRE is not None):
        return msgs
    if not msgs or msgs[-1]["role"] != "user":
        return msgs
    try:
        ctx = MEMOIRE.contexte(eleve, msgs[-1]["content"])
        if ctx:
            print(f"[memoire] souvenirs injectés pour {eleve} "
                  f"({MEMOIRE.nombre(eleve)} en stock)", flush=True)
            msgs[-1] = {"role": "user", "content": msgs[-1]["content"] + ctx}
    except Exception as e:  # la mémoire ne doit jamais casser une réponse
        print("[memoire] erreur de lecture :", repr(e), flush=True)
    return msgs


def _enregistrer_memoire(eleve, texte):
    """Stocke localement les <memory:...> émis par le modèle (les balises
    continuent en parallèle leur chemin vers l'appli, inchangées)."""
    if not (MEMOIRE_ON and MEMOIRE is not None) or not texte:
        return
    try:
        n = MEMOIRE.enregistrer_depuis_texte(eleve, texte)
        if n:
            print(f"[memoire] {n} souvenir(s) enregistré(s) pour {eleve}", flush=True)
    except Exception as e:
        print("[memoire] erreur d'enregistrement :", repr(e), flush=True)


def _sampling(body):
    s = INFER["sampling"]
    try:
        temperature = float(body.get("temperature", s["temperature"]))
    except (TypeError, ValueError):
        temperature = s["temperature"]
    try:
        top_p = float(body.get("top_p", s["top_p"]))
    except (TypeError, ValueError):
        top_p = s["top_p"]
    try:
        top_k = int(body.get("top_k", s["top_k"]))
    except (TypeError, ValueError):
        top_k = s["top_k"]
    try:
        max_tokens = int(body.get("max_tokens") or s["max_tokens"])
    except (TypeError, ValueError):
        max_tokens = s["max_tokens"]
    try:
        min_p = float(body.get("min_p", s.get("min_p", 0.05)))
    except (TypeError, ValueError):
        min_p = s.get("min_p", 0.05)
    return dict(
        temperature=max(0.0, min(2.0, temperature)),
        top_p=max(0.05, min(1.0, top_p)),
        top_k=max(0, min(200, top_k)),
        min_p=max(0.0, min(1.0, min_p)),
        repeat_penalty=s.get("repeat_penalty", 1.1),
        max_tokens=max(16, min(MAX_OUTPUT_TOKENS, max_tokens)),
    )


EXACT_USAGE_TOKENS = os.getenv("BLOCKUS_EXACT_USAGE_TOKENS", "0").strip() == "1"


def _approx_input_tokens(msgs):
    """Return a fast input-token estimate; exact llama.cpp counting is opt-in.

    Usage metadata is informational and must not add a full tokenizer pass before
    every generation. The exact mode remains available for benchmarks/debugging.
    """
    try:
        chars = sum(len(str(m.get("content", ""))) for m in msgs)
        if not EXACT_USAGE_TOKENS:
            return max(0, round(chars / 4))
        blob = "\n".join(m["content"] for m in msgs).encode("utf-8")
        return len(llm.tokenize(blob, add_bos=False, special=False))
    except Exception:
        return 0

def _json_response(handler, status, obj):
    if status >= 400:
        _stat("erreurs")
    payload = json.dumps(obj, ensure_ascii=False).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json")
    handler.send_header("Content-Length", str(len(payload)))
    handler.end_headers()
    handler.wfile.write(payload)


def _sse(handler, event, data):
    payload = f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"
    handler.wfile.write(payload.encode("utf-8"))
    try:
        handler.wfile.flush()
    except Exception:
        pass


_SOURCE_LINE_RE = re.compile(r"^- (.+?) — (https?://\S+)$")
_IMAGE_LINE_RE = re.compile(r"^- \[IMAGE(?: \d+)?\] (.+?) — (https?://\S+) — (https?://\S+)$")


def _sources_web(resultats):
    """Extrait les sources web et leur attribue un numéro stable pour le tour courant."""
    sources = []
    vus = set()
    for resultat in resultats:
        for ligne in str(resultat).splitlines():
            m = _SOURCE_LINE_RE.match(ligne.strip())
            if not m:
                continue
            titre, url = m.group(1).strip(), m.group(2).strip()
            if url in vus:
                continue
            vus.add(url)
            sources.append({"id": len(sources) + 1, "title": titre[:180], "url": url[:1000]})
    return sources


def _images_web(resultats):
    """Extrait les résultats d'images de l'outil web."""
    images = []
    vus = set()
    for resultat in resultats:
        for ligne in str(resultat).splitlines():
            m = _IMAGE_LINE_RE.match(ligne.strip())
            if not m:
                continue
            image_url, page_url = m.group(2).strip(), m.group(3).strip()
            if image_url in vus:
                continue
            vus.add(image_url)
            images.append({
                "id": len(images) + 1,
                "title": m.group(1)[:180],
                "image_url": image_url[:1200],
                "url": page_url[:1200],
            })
    return images


def _numeroter_resultats_web(resultats, sources, images):
    """Ajoute [SOURCE N] et [IMAGE N] aux résultats remis au modèle."""
    index = {item["url"]: item["id"] for item in sources}
    image_index = {item["image_url"]: item["id"] for item in images}
    out = []
    for resultat in resultats:
        lignes = []
        for ligne in str(resultat).splitlines():
            m = _SOURCE_LINE_RE.match(ligne.strip())
            if m and m.group(2) in index:
                lignes.append(f"- [SOURCE {index[m.group(2)]}] {m.group(1)} — {m.group(2)}")
                continue
            m = _IMAGE_LINE_RE.match(ligne.strip())
            if m and m.group(2) in image_index:
                lignes.append(
                    f"- [IMAGE {image_index[m.group(2)]}] {m.group(1)} — {m.group(2)} — {m.group(3)}"
                )
                continue
            lignes.append(ligne)
        out.append("\n".join(lignes))
    return out


def _fusionner_sources_et_images(nouvelles_sources, nouvelles_images, sources, images):
    deja = {item["url"] for item in sources}
    for source in nouvelles_sources:
        if source["url"] not in deja:
            source["id"] = len(sources) + 1
            sources.append(source)
            deja.add(source["url"])
    deja_images = {item["image_url"] for item in images}
    for image in nouvelles_images:
        if image["image_url"] not in deja_images:
            image["id"] = len(images) + 1
            images.append(image)
            deja_images.add(image["image_url"])


def _enrichir_resultats(resultats, sources, images):
    _fusionner_sources_et_images(_sources_web(resultats), _images_web(resultats), sources, images)
    return _numeroter_resultats_web(resultats, sources, images)


def _completion_hors_stream(msgs, s):
    try:
        out = llm.create_chat_completion(messages=_pour_modele(msgs), stream=False, **s)
        texte = _text_of(out["choices"][0]["message"].get("content"))
        usage = out.get("usage", {}) or {}
        return texte, int(usage.get("completion_tokens", 0) or 0)
    except Exception as exc:
        print("[verification] génération indisponible :", type(exc).__name__, flush=True)
        return "", 0


def _outil_verification_autorise(nom, argument):
    if nom in {"web", "calcul"}:
        return True
    return nom == "codecoach" and (argument == "verify" or argument.startswith("check "))


def _demander_verdict(msgs, brouillon, s, ed_cfg, sources, images, notes):
    verification_msgs = list(msgs)
    if verification_msgs and verification_msgs[-1].get("role") == "assistant":
        verification_msgs.append({"role": "user", "content": "Vérifie la réponse précédente."})
    else:
        verification_msgs.append({"role": "assistant", "content": brouillon})
    verification_msgs.append({"role": "user", "content": verifier_prompt(notes)})
    verifier_s = dict(s, temperature=0.0, max_tokens=min(256, s["max_tokens"]))
    total = 0
    brut = ""
    for _ in range(2):
        verification_msgs = _limiter_contexte(verification_msgs)
        brut, tokens = _completion_hors_stream(verification_msgs, verifier_s)
        total += tokens
        if not brut:
            return "", total
        appels = [
            (nom, argument) for nom, argument in analyser(brut)
            if _outil_verification_autorise(nom, argument)
        ]
        if not appels:
            return nettoyer(brut), total
        nom, argument = appels[0]
        print(f"[verification] outil {nom}({argument[:60]})", flush=True)
        resultat = executer_outil(nom, argument, ed_cfg)
        note = f"- {nom}({argument}) → {resultat}"
        notes.append(note)
        numbered = _enrichir_resultats([note], sources, images)
        verification_msgs = verification_msgs + [
            {"role": "assistant", "content": nettoyer(brut)},
            {"role": "user", "content": (
                "RÉSULTATS DE TES OUTILS (ils font autorité, ne les invente pas) :\n"
                + "\n".join(numbered)
                + "\n\nRedonne maintenant uniquement le verdict demandé."
            )},
        ]
    return nettoyer(brut), total


def _verifier_et_corriger(msgs, brouillon, s, ed_cfg, sources, images, notes, total):
    def verify(candidate):
        verdict, _tokens = _demander_verdict(msgs, candidate, s, ed_cfg, sources, images, notes)
        return verdict

    def revise(candidate, feedback):
        nonlocal total
        revision_msgs = list(msgs) + [
            {"role": "assistant", "content": candidate},
            {"role": "user", "content": revision_prompt(feedback, notes)},
        ]
        try:
            revision_msgs = _limiter_contexte(revision_msgs)
            revised, tokens, new_sources, new_images = _generer_avec_outils(
                revision_msgs,
                s,
                sur_morceau=None,
                ed_cfg=ed_cfg,
                verification=False,
                notes=notes,
            )
        except Exception as exc:
            print("[verification] revision indisponible :", type(exc).__name__, flush=True)
            return candidate
        total += tokens
        _fusionner_sources_et_images(new_sources, new_images, sources, images)
        return revised

    final = refine_response(brouillon, verify, revise, max_turns=VERIFICATION_TURNS)
    return final, total, sources, images


def _generer_avec_outils(msgs, s, sur_morceau=None, ed_cfg=None, verification=True, notes=None, user_text=None):
    """Génère la réponse en mode agentique. Retourne texte, tokens, sources et images."""
    msgs_courants = list(msgs)
    policy_text = user_text if user_text is not None else _latest_user_text(msgs)
    total = 0
    sources = []
    images = []
    notes = [] if notes is None else notes
    restants = AGENT_TURNS if AGENT_ON else 0
    if verification and VERIFICATION_ON and WEB_FIRST_ON and AGENT_ON and should_search_web(policy_text):
        query = policy_text[:200]
        resultat = executer_outil("web", query, ed_cfg)
        note = f"- web({query}) → {resultat}"
        notes.append(note)
        numbered = _enrichir_resultats([note], sources, images)
        msgs_courants.append({"role": "user", "content": (
            "RÉSULTATS DE TES OUTILS (ils font autorité, ne les invente pas) :\n"
            + "\n".join(numbered)
            + "\n\nRéponds à la question en t'appuyant sur ces résultats et cite les sources."
        )})
    while True:
        morceaux = []
        filtre = FiltreBalises(sur_morceau) if sur_morceau is not None else None
        for chunk in llm.create_chat_completion(messages=_pour_modele(msgs_courants), stream=True, **s):
            piece = (chunk.get("choices") or [{}])[0].get("delta", {}).get("content") or ""
            if not piece:
                continue
            total += 1
            morceaux.append(piece)
            if filtre is not None:
                filtre.ajouter(piece)
        if filtre is not None:
            filtre.finir()
        brut = "".join(morceaux)
        appels = analyser(brut)
        if not appels or restants <= 0:
            texte = nettoyer(brut)
            if verification and VERIFICATION_ON and should_verify(policy_text):
                return _verifier_et_corriger(
                    msgs_courants, texte, s, ed_cfg, sources, images, notes, total
                )
            return texte, total, sources, images
        resultats = []
        for nom, argument in appels:
            print(f"[agent] outil {nom}({argument[:60]})", flush=True)
            note = f"- {nom}({argument}) → {executer_outil(nom, argument, ed_cfg)}"
            notes.append(note)
            resultats.append(note)
        resultats = _enrichir_resultats(resultats, sources, images)
        if sur_morceau is not None:
            sur_morceau("\n\n")
        msgs_courants = msgs_courants + [
            {"role": "assistant", "content": nettoyer(brut)},
            {"role": "user", "content": (
                "RÉSULTATS DE TES OUTILS (ils font autorité, ne les invente pas) :\n"
                + "\n".join(resultats)
                + "\n\nContinue ta réponse : redise en une phrase ce que tu as trouvé, puis réponds directement. "
                "Pour chaque phrase fondée sur une source web, termine la phrase par <source:N>, immédiatement à la fin de la phrase.")},
        ]
        restants -= 1

def _duo_requested(body):
    """Beta duo is opt-in by deployment and can be disabled per request."""
    if not DUO_ON:
        return False
    metadata = body.get("metadata") if isinstance(body.get("metadata"), dict) else {}
    if metadata.get("duo") is False:
        return False
    messages = body.get("messages") or []
    if not messages or not isinstance(messages[-1], dict):
        return False
    if messages[-1].get("role") != "user":
        return False
    last_text = str(messages[-1].get("content") or "")
    if _tour_social(last_text):
        return False
    if note_exercice(last_text, "fr") or note_exercice(last_text, "en"):
        return False
    return True


def _generer_duo(msgs, s, ed_cfg=None):
    """Generate a draft, then verify and revise it with a second Blockus role."""
    draft, total, sources, images = _generer_avec_outils(
        msgs, s, ed_cfg=ed_cfg, verification=False
    )
    question = next(
        (m.get("content", "") for m in reversed(msgs) if m.get("role") == "user"), ""
    )

    def generate(role_msgs):
        out = llm.create_chat_completion(messages=_pour_modele(role_msgs), **s)
        choices = out.get("choices") or []
        if not choices:
            return ""
        return choices[0].get("message", {}).get("content", "") or ""

    try:
        result = duo.run_duo(
            question,
            draft,
            generate,
            max_rounds=DUO_ROUNDS,
            system=str(msgs[0].get("content", "") if msgs else ""),
        )
    except Exception as exc:  # noqa: BLE001 - duo must never break the main answer
        print("[duo] vérification ignorée :", type(exc).__name__, flush=True)
        return draft, total, sources, images, {"approved": False, "rounds": 0}

    if DUO_LEARN and result.get("approved"):
        try:
            duo.save_verified_example(question, result["text"], DUO_DATASET)
        except Exception as exc:  # noqa: BLE001 - learning is optional
            print("[duo] exemple non enregistré :", type(exc).__name__, flush=True)
    return result["text"], total, sources, images, result


def _handle_v1_messages(handler, body):
    """API compatible Anthropic : /v1/messages (JSON ou stream SSE)."""
    if not _ready.wait(timeout=1800) or llm is None:
        _json_response(handler, 503, {
            "type": "error",
            "error": {"type": "overloaded_error", "message": "Modèle pas encore chargé."},
        })
        return
    original_user_text = _body_user_text(body)
    msgs = _build_messages(body)
    eleve = _eleve_de(body)
    msgs = _souvenirs(msgs, eleve)
    s = _sampling(body)
    _ed = body.get("ecoledirecte")
    ed_cfg = _ed if isinstance(_ed, dict) else None
    duo_active = _duo_requested(body)
    duo_result = None
    model_name = body.get("model") or "blockus-local"
    msg_id = "msg_" + uuid.uuid4().hex[:24]
    t0 = time.time()
    n_in = _approx_input_tokens(msgs)
    verification_active = VERIFICATION_ON and should_verify(original_user_text)
    with _gen_lock:
        if body.get("stream"):
            try:
                handler.send_response(200)
                handler.send_header("Content-Type", "text/event-stream")
                handler.send_header("Cache-Control", "no-cache")
                handler.end_headers()
                _sse(handler, "message_start", {
                    "type": "message_start",
                    "message": {
                        "id": msg_id, "type": "message", "role": "assistant",
                        "model": model_name, "content": [],
                        "stop_reason": None, "stop_sequence": None,
                        "usage": {"input_tokens": n_in, "output_tokens": 0},
                    },
                })
                _sse(handler, "content_block_start", {
                    "type": "content_block_start", "index": 0,
                    "content_block": {"type": "text", "text": ""},
                })
                _ttft = [None]  # v2.1 : temps du 1er token (prefill)

                def _emettre(piece):
                    if _ttft[0] is None:
                        _ttft[0] = time.time() - t0
                    _sse(handler, "content_block_delta", {
                        "type": "content_block_delta", "index": 0,
                        "delta": {"type": "text_delta", "text": piece},
                    })

                if duo_active:
                    texte, out_tokens, sources, images, duo_result = _generer_duo(msgs, s, ed_cfg)
                    for index in range(0, len(texte), 80):
                        _emettre(texte[index:index + 80])
                else:
                    texte, out_tokens, sources, images = _generer_avec_outils(
                        msgs,
                        s,
                        sur_morceau=None if verification_active else _emettre,
                        ed_cfg=ed_cfg,
                        verification=verification_active,
                        user_text=original_user_text,
                    )
                    if verification_active and texte:
                        _emettre(texte)
                if duo_result is not None:
                    _sse(handler, "blockus_duo", {
                        "type": "blockus_duo",
                        "approved": bool(duo_result.get("approved")),
                        "rounds": int(duo_result.get("rounds", 0)),
                    })
                _enregistrer_memoire(eleve, texte)
                for source in sources:
                    _sse(handler, "blockus_source", {"type": "blockus_source", **source})
                for image in images:
                    _sse(handler, "blockus_image", {"type": "blockus_image", **image})
                _sse(handler, "content_block_stop", {
                    "type": "content_block_stop", "index": 0,
                })
                _stop = "max_tokens" if out_tokens >= s["max_tokens"] else "end_turn"  # v2.1 : signaler une reponse coupee
                _sse(handler, "message_delta", {
                    "type": "message_delta",
                    "delta": {"stop_reason": _stop, "stop_sequence": None},
                    "usage": {"output_tokens": out_tokens},
                })
                _sse(handler, "message_stop", {"type": "message_stop"})
                dt = time.time() - t0
                tps = round(out_tokens / dt, 2) if dt > 0 else 0
                _stat("dernier_tok_s", tps)
                if _ttft[0] is not None:
                    _stat("dernier_ttft_s", round(_ttft[0], 2))
                print(f"[v1/messages stream] {dt:.1f}s — ~{out_tokens} tokens ({tps} tok/s, {n_in} in, 1er token {_ttft[0] if _ttft[0] is not None else -1:.1f}s)", flush=True)
            except (BrokenPipeError, ConnectionResetError):
                print("[v1/messages stream] client parti avant la fin", flush=True)
        else:
            if duo_active:
                texte, out_tokens, sources, images, duo_result = _generer_duo(msgs, s, ed_cfg)
            else:
                texte, out_tokens, sources, images = _generer_avec_outils(
                    msgs, s, ed_cfg=ed_cfg, verification=verification_active,
                    user_text=original_user_text,
                )
            _enregistrer_memoire(eleve, texte)
            usage_tokens = {"input_tokens": n_in, "output_tokens": out_tokens}
            response = {
                "id": msg_id, "type": "message", "role": "assistant",
                "model": model_name,
                "content": [{"type": "text", "text": texte}],
                "blockus_sources": sources,
                "blockus_images": images,
                "stop_reason": "max_tokens" if out_tokens >= s["max_tokens"] else "end_turn",
                "stop_sequence": None,
                "usage": usage_tokens,
            }
            if duo_result is not None:
                response["blockus_duo"] = {
                    "approved": bool(duo_result.get("approved")),
                    "rounds": int(duo_result.get("rounds", 0)),
                }
            _json_response(handler, 200, response)
            dt = time.time() - t0
            tps = round(out_tokens / dt, 2) if dt > 0 else 0
            _stat("dernier_tok_s", tps)
            print(f"[v1/messages] {dt:.1f}s ({n_in} in, ~{out_tokens} out, {tps} tok/s)", flush=True)


def _handle_api_chat(handler, body):
    """Ancienne route simple : {"messages": [...]} → {"reply": "..."}."""
    if not _ready.wait(timeout=1800) or llm is None:
        _json_response(handler, 503, {"error": "Modèle pas encore chargé."})
        return
    msgs = [{"role": "system", "content": SYSTEM}]
    for m in body.get("messages") or []:
        if isinstance(m, dict) and m.get("role") in ("user", "assistant") and m.get("content"):
            msgs.append({"role": m["role"], "content": str(m["content"])})
    msgs = _garde(msgs)
    s = _sampling(body)
    t0 = time.time()
    with _gen_lock:
        out = llm.create_chat_completion(messages=_pour_modele(msgs), **s)
    text = out["choices"][0]["message"]["content"]
    usage = out.get("usage", {}) or {}
    dt = time.time() - t0
    tps = round(usage.get("completion_tokens", 0) / max(dt, 1e-6), 2)
    _json_response(handler, 200, {"reply": text, "tokens_per_s": tps})
    print(f"[api/chat] {dt:.1f}s ({tps} tok/s)", flush=True)


MAX_MEDIA_IMAGE_BYTES = 5 * 1024 * 1024


def _adresse_publique(url):
    """Refuse localhost et les réseaux privés avant tout accès serveur."""
    parsed = urllib.parse.urlparse(str(url or "").strip())
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise ValueError("URL image invalide")
    host = parsed.hostname.lower().rstrip(".")
    if host in {"localhost", "localhost.localdomain"} or host.endswith(".local"):
        raise ValueError("hôte local interdit")
    try:
        infos = socket.getaddrinfo(
            host, parsed.port or (443 if parsed.scheme == "https" else 80),
            type=socket.SOCK_STREAM,
        )
    except OSError as exc:
        raise ValueError("hôte image introuvable") from exc
    ips = {info[4][0] for info in infos}
    if not ips or any(not ipaddress.ip_address(ip).is_global for ip in ips):
        raise ValueError("hôte image privé ou non public")
    return parsed


class _SansRedirection(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise urllib.error.HTTPError(req.full_url, code, msg, headers, fp)


def _telecharger_image_publique(url):
    """Télécharge une image publique en validant chaque redirection."""
    actuel = str(url or "").strip()
    opener = urllib.request.build_opener(_SansRedirection)
    for _ in range(4):
        _adresse_publique(actuel)
        req = urllib.request.Request(
            actuel,
            headers={"User-Agent": "Blockus/2.7 media-proxy", "Accept": "image/*,*/*;q=0.5"},
        )
        try:
            with opener.open(req, timeout=10) as response:
                _adresse_publique(response.geturl())
                content_type = response.headers.get_content_type()
                if not content_type.startswith("image/"):
                    raise ValueError("la ressource n'est pas une image")
                longueur = response.headers.get("Content-Length")
                if longueur and int(longueur) > MAX_MEDIA_IMAGE_BYTES:
                    raise ValueError("image trop volumineuse")
                morceaux = []
                taille = 0
                while True:
                    morceau = response.read(64 * 1024)
                    if not morceau:
                        break
                    taille += len(morceau)
                    if taille > MAX_MEDIA_IMAGE_BYTES:
                        raise ValueError("image trop volumineuse")
                    morceaux.append(morceau)
                return content_type, b"".join(morceaux)
        except urllib.error.HTTPError as exc:
            if exc.code not in {301, 302, 303, 307, 308}:
                raise
            nouvel_url = exc.headers.get("Location")
            if not nouvel_url:
                raise ValueError("redirection image invalide")
            actuel = urllib.parse.urljoin(actuel, nouvel_url)
    raise ValueError("trop de redirections image")


def _handle_api_media(handler, body):
    """Proxy image protégé pour permettre la copie d'images dans le presse-papiers."""
    try:
        content_type, payload = _telecharger_image_publique(
            body.get("url") if isinstance(body, dict) else ""
        )
    except Exception as exc:  # noqa: BLE001
        print("[media] image refusée :", type(exc).__name__, flush=True)
        _json_response(handler, 400, {"error": "Impossible de récupérer cette image."})
        return
    handler.send_response(200)
    handler.send_header("Content-Type", content_type)
    handler.send_header("Content-Length", str(len(payload)))
    handler.send_header("Cache-Control", "no-store")
    handler.end_headers()
    handler.wfile.write(payload)

_STATIQUE = {}
_STATIQUE_VERROU = threading.Lock()
_STATS = {"requetes": 0, "erreurs": 0, "dernier_tok_s": 0.0, "dernier_ttft_s": 0.0}
_STATS_VERROU = threading.Lock()


def _fichier_statique(filename, ctype):
    """Charge une ressource web une seule fois en RAM : aucune lecture disque par requête."""
    with _STATIQUE_VERROU:
        entree = _STATIQUE.get(filename)
    if entree is not None:
        return entree
    try:
        data = (ROOT / "web" / filename).read_bytes()
    except OSError:
        return None
    entree = (data, '"' + hashlib.sha1(data).hexdigest()[:16] + '"', ctype)
    with _STATIQUE_VERROU:
        _STATIQUE[filename] = entree
    return entree


def _envoyer_statique(handler, entree):
    """Envoie une ressource statique : 304 si ETag inchangé, gzip si accepté (mobile plus rapide)."""
    if entree is None:
        return False
    data, etag, ctype = entree
    if (handler.headers.get("If-None-Match") or "").strip() == etag:
        handler.send_response(304)
        handler.send_header("ETag", etag)
        handler.end_headers()
        return True
    body = data
    if "gzip" in (handler.headers.get("Accept-Encoding") or "").lower() and len(data) >= 1024:
        body = gzip.compress(data, 6)
    handler.send_response(200)
    handler.send_header("Content-Type", ctype)
    handler.send_header("Content-Length", str(len(body)))
    handler.send_header("ETag", etag)
    handler.send_header("Vary", "Accept-Encoding")
    handler.send_header("Cache-Control", "no-cache")
    if body is not data:
        handler.send_header("Content-Encoding", "gzip")
    handler.end_headers()
    handler.wfile.write(body)
    return True


def _stat(nom, valeur=None):
    """Met à jour un compteur de performance (jamais d'exception vers l'appelant)."""
    with _STATS_VERROU:
        if valeur is None:
            _STATS[nom] = _STATS.get(nom, 0) + 1
        else:
            _STATS[nom] = valeur


def _stats_snapshot():
    with _STATS_VERROU:
        return dict(_STATS)


class H(BaseHTTPRequestHandler):
    server_version = "Blockus/2.9"

    def _auth_ok(self):
        if not AUTH_TOKEN:
            return True
        key = (self.headers.get("x-api-key") or "").strip()
        if not key:
            auth = self.headers.get("authorization") or ""
            key = auth[7:].strip() if auth.lower().startswith("bearer ") else ""
        return hmac.compare_digest(key.encode(), AUTH_TOKEN.encode())

    def do_GET(self):
        clean_path = self.path.split("?", 1)[0]
        clean = clean_path.rstrip("/") or "/"

        if clean == "/health":
            ok = _ready.is_set() and llm is not None
            _json_response(self, 200, {
                "status": "error" if _load_error else ("ok" if ok else "loading"),
                "model_loaded": ok,
                "model": MODEL_FILE,
                "model_source": MODEL_SOURCE,
                "agent": AGENT_ON,
                "memoire": bool(MEMOIRE_ON and MEMOIRE is not None),
                "intelligence_core": bool(INTELLIGENCE_ON and intelligence_enabled(BETA_MODE)),
                "user_style_adaptation": bool(user_style_enabled(BETA_MODE)),
                "agent_population": population_info() if BETA_MODE else {"enabled": False},
                "duo": DUO_ON,
                "error": _load_error,
                "stats": _stats_snapshot(),
            })
            return

        pages = {
            "/": "home.html",
            "/chat": "chat.html",
            "/info": "info.html",
            "/equipe": "team.html",
            "/equipe/jd": "team-jd.html",
            "/promo": "promo-blockus-v1.html",
            "/promo.html": "promo-blockus-v1.html",
        }
        page = pages.get(clean.lower())
        if page is None and (clean.lower() == "/admin" or clean.lower().startswith("/admin/")):
            page = "admin.html"

        if page:
            if _envoyer_statique(self, _fichier_statique(page, "text/html; charset=utf-8")):
                return
            _json_response(self, 404, {"error": f"web/{page} absent."})
            return

        assets = {
            "/web/ui.css": ("text/css; charset=utf-8", "ui.css"),
            "/web/ui.js": ("application/javascript; charset=utf-8", "ui.js"),
        }
        asset = assets.get(clean)
        if asset:
            ctype, filename = asset
            if _envoyer_statique(self, _fichier_statique(filename, ctype)):
                return
            _json_response(self, 404, {"error": f"web/{filename} absent."})
            return

        _json_response(self, 404, {"error": "Route inconnue."})

    def do_POST(self):
        if not self._auth_ok():
            _json_response(self, 401, {"error": "Jeton Blockus invalide (x-api-key)."})
            return
        try:
            n = int(self.headers.get("Content-Length", 0) or 0)
        except (TypeError, ValueError):
            _json_response(self, 400, {"error": "Content-Length invalide."})
            return
        if n < 0 or n > MAX_BODY_BYTES:
            _json_response(self, 413, {"error": f"Requête trop volumineuse (limite {MAX_BODY_BYTES} octets)."})
            return
        try:
            body = json.loads(self.rfile.read(n) or b"{}")
        except Exception:
            _json_response(self, 400, {"error": "JSON invalide."})
            return
        if not isinstance(body, dict):
            _json_response(self, 400, {"error": "Le corps JSON doit être un objet."})
            return
        _stat("requetes")
        if self.path == "/v1/messages":
            _handle_v1_messages(self, body)
        elif self.path == "/api/chat":
            _handle_api_chat(self, body)
        elif self.path == "/api/media":
            _handle_api_media(self, body)
        else:
            _json_response(self, 404, {"error": "Route inconnue (/v1/messages, /api/chat ou /api/media)."})

    def log_message(self, *a):
        pass


class BlockusHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


if __name__ == "__main__":
    port = _env_int("PORT", 8080, 1, 65535)
    print(f"Blockus v2.9 (local, sans clé API, agentique, duo vérificateur + web + mémoire, fast path social) prêt sur http://0.0.0.0:{port} — /v1/messages, /api/chat, /health", flush=True)
    BlockusHTTPServer(("0.0.0.0", port), H).serve_forever()
