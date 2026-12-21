#!/usr/bin/env python3
"""Blockus-Serveur.exe — fait tourner Blockus DIRECTEMENT sur une machine Windows
(VM 16 Go, sans GPU), sans VirtualBox ni Docker. Appl'IA reste sur Railway et
appelle Blockus à distance (BLOCKUS_BASE_URL + BLOCKUS_API_KEY).

Au premier lancement, l'exe :
  1. crée `blockus-serveur.ini` à côté de lui, avec une clé secrète (BLOCKUS_API_KEY) ;
  2. utilise le modèle Qwen2.5 déjà présent dans `modeles\\` (aucun téléchargement depuis Hugging Face) ;
  3. lance le serveur Blockus (training/serve_local.py) sur le port 8080 ;
  4. ouvre un tunnel Cloudflare (HTTPS) pour que Railway puisse le joindre ;
  5. affiche et écrit dans `A_COPIER_DANS_RAILWAY.txt` l'URL et la clé à copier ;
  6. reste allumé et surveille tout (relance le tunnel s'il tombe).

Options :
  Blockus-Serveur.exe --installer-demarrage     démarre Blockus avec Windows (admin)
  Blockus-Serveur.exe --desinstaller-demarrage  retire le démarrage automatique
  Blockus-Serveur.exe --auto-test               vérifie l'exe (utilisé par la CI)
"""

import configparser
import ctypes
import os
import pathlib
import re
import secrets
import shutil
import subprocess
import sys
import threading
import time
import urllib.request
import urllib.parse
import hashlib

# Modules utilisés par serve_local.py / garde_securite.py (chargés comme fichiers
# .py à l'exécution) : on les importe ici pour que PyInstaller les embarque.
import hmac  # noqa: F401
import json
import unicodedata  # noqa: F401
import uuid  # noqa: F401
import math  # noqa: F401  (fiches.py)
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler  # noqa: F401

VERSION = "1.3.0-beta"
FROZEN = getattr(sys, "frozen", False)
EXE_DIR = pathlib.Path(sys.executable if FROZEN else __file__).resolve().parent
BUNDLE = pathlib.Path(getattr(sys, "_MEIPASS", pathlib.Path(__file__).resolve().parent.parent))
INI = EXE_DIR / "blockus-serveur.ini"
LOG_DIR = EXE_DIR / "logs"
TACHE = "Blockus-Serveur"
CLOUDFLARED_URL = "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe"

DEFAUTS = {
    "port": "8080",
    "modele_fichier": "Blockus-Qwen2.5-7B-Instruct-Q4_K_M-00001-of-00003.gguf",
    "modele_local": "",
    "threads": "0",
    "contexte": "8192",
    "tunnel": "rapide",
    "cloudflare_tunnel_token": "",
    "url_publique": "",
}

AIDE_INI = """; Réglages de Blockus-Serveur.exe (relancer l'exe après modification).
;
; cle_api  : clé secrète. À copier dans Railway (service web d'Appl'IA) :
;            BLOCKUS_API_KEY = cette clé. Ne la partage avec personne.
; port     : port local du serveur Blockus.
; threads  : nombre de cœurs CPU utilisés (0 = automatique, cœurs physiques).
; contexte : mémoire de conversation en tokens (8192 ; 16 Go de RAM le permettent).
; modele_fichier : premier shard GGUF Blockus stocké dans `modeles\\`.
; modele_local : chemin local facultatif vers un GGUF (absolu ou relatif à l’exe).
;            Si le modèle manque, l'exe peut le récupérer depuis le dépôt GitHub
;            Jo-ApplIA/Blockus en utilisant modeles/manifest.json — jamais depuis
;            Hugging Face.
;
; tunnel   : comment Railway joint cette machine :
;   rapide  = tunnel Cloudflare gratuit, sans compte. L'URL CHANGE à chaque
;             redémarrage (il faut alors la recopier dans Railway). Bien pour tester.
;   token   = tunnel Cloudflare nommé : URL FIXE (ex. https://blockus.appl-ia.fr).
;             Créer le tunnel dans le tableau de bord Cloudflare (Zero Trust >
;             Networks > Tunnels), le faire pointer vers http://localhost:8080,
;             coller son jeton dans cloudflare_tunnel_token et l'URL dans url_publique.
;   aucun   = pas de tunnel : ouvrir le port dans le pare-feu de la VM et chez
;             l'hébergeur, et mettre http://IP_PUBLIQUE:8080 dans Railway (non chiffré).
"""


# ── journal (console + fichier, utile quand l'exe tourne en tâche de fond) ──
_log_file = None


def log(msg):
    line = time.strftime("[%Y-%m-%d %H:%M:%S] ") + str(msg)
    try:
        print(line, flush=True)
    except Exception:
        pass
    if _log_file:
        try:
            _log_file.write(line + "\n")
            _log_file.flush()
        except Exception:
            pass


def ouvrir_journal():
    global _log_file
    LOG_DIR.mkdir(exist_ok=True)
    _log_file = open(LOG_DIR / time.strftime("blockus-%Y%m%d.log"), "a", encoding="utf-8")


# ── configuration ──
def charger_config():
    cp = configparser.ConfigParser()
    if INI.exists():
        cp.read(INI, encoding="utf-8")
    if not cp.has_section("blockus"):
        cp.add_section("blockus")
    s = cp["blockus"]
    neuf = False
    for k, v in DEFAUTS.items():
        if k not in s:
            s[k] = v
            neuf = True
    if not s.get("cle_api", "").strip():
        s["cle_api"] = "blk_" + secrets.token_urlsafe(32)
        neuf = True
    if neuf:
        with open(INI, "w", encoding="utf-8") as f:
            f.write(AIDE_INI + "\n")
            cp.write(f)
        log(f"Réglages enregistrés dans {INI}")
    return s


def coeurs_physiques():
    try:
        out = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "(Get-CimInstance Win32_Processor | Measure-Object -Property NumberOfCores -Sum).Sum"],
            capture_output=True, text=True, timeout=20, creationflags=_no_window()).stdout.strip()
        n = int(out)
        if n > 0:
            return n
    except Exception:
        pass
    return max(1, (os.cpu_count() or 4) // 2)


def _no_window():
    return 0x08000000 if os.name == "nt" else 0  # CREATE_NO_WINDOW


# ── téléchargements (reprise possible si la connexion coupe) ──
def telecharger(url, dest, nom):
    dest = pathlib.Path(dest)
    part = dest.with_suffix(dest.suffix + ".part")
    for essai in range(1, 21):
        deja = part.stat().st_size if part.exists() else 0
        req = urllib.request.Request(url, headers={"User-Agent": "Blockus-Serveur/" + VERSION})
        if deja:
            req.add_header("Range", f"bytes={deja}-")
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                if deja and r.status != 206:
                    deja = 0  # le serveur ne gère pas la reprise : on recommence
                total = int(r.headers.get("Content-Length") or 0) + deja
                with open(part, "ab" if deja else "wb") as f:
                    lu, t0, dernier = deja, time.time(), 0
                    while True:
                        bloc = r.read(1 << 20)
                        if not bloc:
                            break
                        f.write(bloc)
                        lu += len(bloc)
                        if time.time() - dernier > 5:
                            dernier = time.time()
                            vit = (lu - deja) / max(1e-6, time.time() - t0) / 1e6
                            pct = f"{100 * lu / total:5.1f} %" if total else "?"
                            log(f"  {nom} : {pct} ({lu / 1e9:.2f} Go, {vit:.1f} Mo/s)")
            if total and part.stat().st_size < total:
                raise IOError("téléchargement incomplet")
            part.replace(dest)
            return True
        except Exception as e:
            log(f"  Coupure ({e!r}), nouvel essai {essai}/20 dans 15 s…")
            time.sleep(15)
    return False


MODEL_GITHUB_REPO = "Jo-ApplIA/Blockus"
MODEL_GITHUB_MANIFEST = "modeles/manifest.json"
MODEL_GITHUB_FALLBACK_REFS = ("main", "beta/local-qwen-no-hf")
MODEL_VERIFY = os.getenv("BLOCKUS_VERIFY_MODEL", "1") != "0"


def _github_url(ref, path, raw=False):
    path = "/".join(urllib.parse.quote(p, safe="") for p in path.split("/"))
    ref = urllib.parse.quote(ref, safe="/")
    if raw:
        return f"https://raw.githubusercontent.com/{MODEL_GITHUB_REPO}/{ref}/{path}"
    return f"https://media.githubusercontent.com/media/{MODEL_GITHUB_REPO}/{ref}/{path}"


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _charger_manifest_github():
    refs = []
    configured = os.getenv("BLOCKUS_MODEL_GITHUB_REF", "").strip()
    if configured:
        refs.append(configured)
    refs.extend(MODEL_GITHUB_FALLBACK_REFS)
    vus = set()
    for ref in refs:
        if not ref or ref in vus:
            continue
        vus.add(ref)
        try:
            with urllib.request.urlopen(_github_url(ref, MODEL_GITHUB_MANIFEST, raw=True), timeout=30) as r:
                data = json.loads(r.read())
            if data.get("sourceOfTruth") == "github" and data.get("github", {}).get("repository") == MODEL_GITHUB_REPO:
                return ref, data
        except Exception as e:
            log(f"  Manifest GitHub indisponible sur {ref} : {e!r}")
    return None, None


def _telecharger_shards_github(dossier):
    ref, manifest = _charger_manifest_github()
    if not manifest:
        return None

    shards = manifest.get("shards") or []
    if not shards:
        log("ERREUR : manifest GitHub sans shards.")
        return None

    log(f"Modèle Blockus trouvé sur GitHub ({ref}) : {len(shards)} shard(s).")
    for shard in shards:
        rel = str(shard.get("path") or "").replace("\\", "/").lstrip("/")
        if not rel.startswith("modeles/") or ".." in pathlib.PurePosixPath(rel).parts:
            log(f"ERREUR : chemin de shard GitHub invalide : {rel!r}")
            return None
        dest = EXE_DIR / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        expected_size = int(shard.get("sizeBytes") or 0)
        expected_hash = str(shard.get("sha256") or "").lower()

        ok_local = dest.is_file() and (not expected_size or dest.stat().st_size == expected_size)
        if ok_local and expected_hash and MODEL_VERIFY:
            try:
                ok_local = _sha256(dest).lower() == expected_hash
            except OSError:
                ok_local = False

        if ok_local:
            continue

        url = _github_url(ref, rel, raw=False)
        log(f"Téléchargement GitHub : {rel}…")
        if not telecharger(url, dest, rel):
            return None
        if expected_size and dest.stat().st_size != expected_size:
            log(f"ERREUR : taille incorrecte pour {dest.name} ({dest.stat().st_size} != {expected_size}).")
            return None
        if expected_hash and MODEL_VERIFY:
            got = _sha256(dest).lower()
            if got != expected_hash:
                log(f"ERREUR : SHA-256 incorrect pour {dest.name}.")
                try:
                    dest.unlink()
                except OSError:
                    pass
                return None

    first = str(manifest.get("firstShard") or "")
    if first:
        candidate = EXE_DIR / first
    else:
        candidate = EXE_DIR / str(shards[0].get("path") or "")
    return candidate if candidate.is_file() else None


def preparer_modele(cfg):
    dossier = EXE_DIR / "modeles"
    dossier.mkdir(exist_ok=True)

    chemin_cfg = str(cfg.get("modele_local", "") or "").strip()
    if chemin_cfg:
        chemin = pathlib.Path(chemin_cfg)
        if not chemin.is_absolute():
            chemin = EXE_DIR / chemin
        if chemin.is_file():
            return chemin
        log(f"ERREUR : modele_local introuvable : {chemin}")
        return None

    fichier = dossier / cfg["modele_fichier"]
    if fichier.is_file():
        return fichier

    # Bêta : le modèle peut être récupéré depuis le dépôt GitHub LFS de Blockus.
    modele = _telecharger_shards_github(dossier)
    if modele:
        return modele

    log(
        "ERREUR : modèle Blockus absent. Le manifest GitHub n'est pas disponible "
        "ou les shards n'ont pas pu être téléchargés."
    )
    return None


# ── serveur Blockus (serve_local.py, embarqué dans l'exe) ──
def lancer_serveur(cfg, modele, hote):
    os.environ["BLOCKUS_GGUF_PATH"] = str(modele)
    os.environ["BLOCKUS_AUTH_TOKEN"] = cfg["cle_api"].strip()
    threads = int(cfg.get("threads", "0") or 0) or coeurs_physiques()
    os.environ["BLOCKUS_THREADS"] = str(threads)
    os.environ["PORT"] = cfg["port"]
    os.environ["BLOCKUS_N_CTX"] = cfg.get("contexte", "8192")
    sys.path.insert(0, str(BUNDLE / "training"))
    log(f"Chargement de Blockus ({modele.name}, {threads} cœurs)… compter 30 à 120 s.")
    import serve_local  # démarre le chargement du modèle en arrière-plan
    srv = ThreadingHTTPServer((hote, int(cfg["port"])), serve_local.H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return serve_local


def attendre_sante(port, minutes=15):
    fin = time.time() + 60 * minutes
    while time.time() < fin:
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=5) as r:
                d = json.loads(r.read())
            if d.get("status") == "ok":
                return True
            if d.get("status") == "error":
                log("ERREUR modèle : " + str(d.get("error")))
                return False
        except Exception:
            pass
        time.sleep(3)
    return False


# ── tunnel Cloudflare ──
def cloudflared_exe():
    p = EXE_DIR / "cloudflared.exe"
    if p.exists():
        return p
    trouve = shutil.which("cloudflared")
    if trouve:
        return pathlib.Path(trouve)
    log("Téléchargement de cloudflared (outil officiel de Cloudflare, ~60 Mo)…")
    return p if telecharger(CLOUDFLARED_URL, p, "cloudflared") else None


def lancer_tunnel(cfg, exe):
    mode = cfg["tunnel"].strip().lower()
    if mode == "token":
        jeton = cfg["cloudflare_tunnel_token"].strip()
        if not jeton:
            log("ERREUR : tunnel = token mais cloudflare_tunnel_token est vide dans blockus-serveur.ini.")
            return None, None
        cmd = [str(exe), "tunnel", "--no-autoupdate", "run", "--token", jeton]
    else:
        cmd = [str(exe), "tunnel", "--no-autoupdate", "--url", f"http://127.0.0.1:{cfg['port']}"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                         encoding="utf-8", errors="replace", creationflags=_no_window())
    url = cfg["url_publique"].strip() if mode == "token" else None
    fin = time.time() + 90
    while time.time() < fin and p.poll() is None:
        ligne = p.stdout.readline()
        if not ligne:
            continue
        m = re.search(r"https://[a-z0-9-]+\.trycloudflare\.com", ligne)
        if m and mode != "token":
            url = m.group(0)
            break
        if mode == "token" and "Registered tunnel connection" in ligne:
            break
    # vide la sortie en continu (sinon cloudflared se bloque quand le tampon est plein)
    threading.Thread(target=lambda: [None for _ in p.stdout], daemon=True).start()
    return p, url


def afficher_a_copier(url, cle):
    texte = (
        "=== À copier dans Railway (service web d'Appl'IA > Variables) ===\n\n"
        f"BLOCKUS_BASE_URL = {url}\n"
        f"BLOCKUS_API_KEY  = {cle}\n\n"
        "Puis redéployer le service web. La clé est secrète : ne la partage pas.\n"
    )
    (EXE_DIR / "A_COPIER_DANS_RAILWAY.txt").write_text(texte, encoding="utf-8")
    log("\n" + "=" * 70 + "\n" + texte + "(aussi écrit dans A_COPIER_DANS_RAILWAY.txt)\n" + "=" * 70)


# ── démarrage automatique avec Windows (Planificateur de tâches, compte SYSTEM) ──
def est_admin():
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def installer_demarrage():
    if not est_admin():
        log("Relance en administrateur nécessaire : clic droit sur l'exe > « Exécuter en tant qu'administrateur ».")
        return 1
    cmd = ["schtasks", "/Create", "/F", "/TN", TACHE, "/SC", "ONSTART", "/RU", "SYSTEM", "/RL", "HIGHEST",
           "/TR", f'"{sys.executable}"']
    r = subprocess.run(cmd, capture_output=True, text=True)
    log((r.stdout or r.stderr).strip())
    if r.returncode == 0:
        log("OK : Blockus démarrera automatiquement avec Windows, même sans session ouverte. "
            "Journaux dans le dossier logs\\.")
    return r.returncode


def desinstaller_demarrage():
    r = subprocess.run(["schtasks", "/Delete", "/F", "/TN", TACHE], capture_output=True, text=True)
    log((r.stdout or r.stderr).strip())
    return r.returncode


def auto_test():
    """Vérifie que l'exe contient tout (lancé par GitHub Actions après la compilation)."""
    import llama_cpp
    for f in ("training/serve_local.py", "training/garde_securite.py", "training/fiches.py", "data/fiches.json", "web/chat.html",
              "prompts/system.collegihein.md", "config/inference.json"):
        assert (BUNDLE / f).exists(), f"manquant dans l'exe : {f}"
    info = llama_cpp.llama_print_system_info()
    info = info.decode() if isinstance(info, bytes) else str(info)
    print("llama_cpp", llama_cpp.__version__, "|", info)
    print("AUTO-TEST OK")
    return 0


def desactiver_quickedit():
    """Sous Windows, un simple clic dans la fenêtre noire passe la console en mode
    « Sélection » et FIGE le programme (et donc Blockus) jusqu'à Échap/Entrée.
    On désactive ce mode pour que Blockus ne se bloque jamais."""
    if os.name != "nt":
        return
    try:
        k = ctypes.windll.kernel32
        h = k.GetStdHandle(-10)  # STD_INPUT_HANDLE
        mode = ctypes.c_uint32()
        if k.GetConsoleMode(h, ctypes.byref(mode)):
            # retire ENABLE_QUICK_EDIT_MODE (0x40), garde ENABLE_EXTENDED_FLAGS (0x80)
            k.SetConsoleMode(h, (mode.value & ~0x40) | 0x80)
    except Exception:
        pass


def main():
    desactiver_quickedit()
    if "--auto-test" in sys.argv:
        return auto_test()
    ouvrir_journal()
    if "--installer-demarrage" in sys.argv:
        return installer_demarrage()
    if "--desinstaller-demarrage" in sys.argv:
        return desinstaller_demarrage()
    if os.name == "nt":
        os.system("title Blockus-Serveur " + VERSION)
    log(f"Blockus-Serveur {VERSION} — dossier : {EXE_DIR}")
    cfg = charger_config()
    modele = preparer_modele(cfg)
    if not modele:
        log("Impossible de préparer le modèle local. Vérifie le chemin du fichier GGUF puis relance.")
        return 1
    mode = cfg["tunnel"].strip().lower()
    hote = "0.0.0.0" if mode == "aucun" else "127.0.0.1"
    lancer_serveur(cfg, modele, hote)
    if not attendre_sante(cfg["port"]):
        log("ERREUR : Blockus n'a pas démarré (voir les messages ci-dessus).")
        return 1
    log(f"Blockus est PRÊT. Pour discuter avec lui : ouvre http://127.0.0.1:{cfg['port']}/ dans un navigateur "
        f"(clé = cle_api de blockus-serveur.ini).")

    tunnel, url = None, None
    exe = None
    if mode == "aucun":
        url = cfg["url_publique"].strip() or f"http://IP_PUBLIQUE_DE_LA_VM:{cfg['port']}"
        log("Mode sans tunnel : ouvre le port dans le pare-feu Windows et chez l'hébergeur de la VM.")
    else:
        exe = cloudflared_exe()
        if exe:
            tunnel, url = lancer_tunnel(cfg, exe)
        if not url:
            log("Tunnel non disponible : Blockus ne marche qu'en local pour l'instant.")
    if url:
        afficher_a_copier(url, cfg["cle_api"].strip())
    if mode == "rapide" and url:
        log("⚠️ Tunnel « rapide » : cette URL changera au prochain redémarrage. "
            "Pour une URL fixe : tunnel = token (voir blockus-serveur.ini).")

    log("Blockus tourne. Laisse cette fenêtre ouverte (ou installe le démarrage automatique).")
    echecs = 0
    while True:
        time.sleep(30)
        if tunnel is not None and tunnel.poll() is not None and exe:
            log("Le tunnel s'est arrêté, relance…")
            tunnel, nouvelle = lancer_tunnel(cfg, exe)
            if nouvelle and nouvelle != url:
                url = nouvelle
                afficher_a_copier(url, cfg["cle_api"].strip())
                log("⚠️ NOUVELLE URL : mets-la à jour dans Railway.")
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{cfg['port']}/health", timeout=10) as r:
                ok = json.loads(r.read()).get("status") == "ok"
        except Exception:
            ok = False
        echecs = 0 if ok else echecs + 1
        if echecs == 4:
            log("Blockus ne répond plus depuis 2 minutes : redémarrage complet de l'exe…")
            if tunnel is not None:
                tunnel.terminate()
            args = [sys.executable] + ([] if FROZEN else [os.path.abspath(__file__)]) + sys.argv[1:]
            subprocess.Popen(args, cwd=str(EXE_DIR))
            return 0


if __name__ == "__main__":
    try:
        code = main()
    except KeyboardInterrupt:
        code = 0
    except Exception as e:  # on garde la fenêtre ouverte pour lire l'erreur
        log(f"ERREUR inattendue : {e!r}")
        code = 1
    if code and sys.stdin and sys.stdin.isatty() and "--auto-test" not in sys.argv:
        try:
            input("\nAppuie sur Entrée pour fermer…")
        except Exception:
            pass
    sys.exit(code)
