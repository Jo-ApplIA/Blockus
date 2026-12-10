#!/usr/bin/env python3
# serveur_local_machinevirtuelle.py — lanceur Blockus local, source de l'exe.
#
# Role (machine Windows TOUJOURS allumee) :
#   1. demarrer la VM VirtualBox "blockus-vm" en headless si elle est eteinte ;
#   2. attendre le SSH de la VM (port redirige 2222 -> 22) ;
#   3. synchroniser /opt/blockus/app avec CE depot (scp) puis (re)demarrer le
#      service systemd blockus (vm-setup.sh cree le venv au premier lancement) ;
#   4. attendre que http://localhost:8080/health reponde "ok" ;
#   5. lancer le tunnel cloudflared et afficher l'URL publique a mettre dans
#      BLOCKUS_BASE_URL cote Railway ;
#   6. rester resident : surveille la sante toutes les 30 s, redemarre si besoin.
#
# Aucune dependance obligatoire : ssh/scp (integres a Windows 10/11), socket, urllib.

import configparser
import os
import socket
import subprocess
import sys
import time
import urllib.request

APP_DIR = os.path.dirname(os.path.abspath(sys.argv[0]))

DEFAULTS = {
    "vm_name": "blockus-vm",
    "vboxmanage": "C:\\Program Files\\Oracle\\VirtualBox\\VBoxManage.exe",
    "ssh_user": "blockus",
    "ssh_host": "127.0.0.1",
    "ssh_port": "2222",
    "local_port": "8080",
    "cloudflared": "cloudflared",
}


def load_config():
    cfg = dict(DEFAULTS)
    ini = os.path.join(APP_DIR, "serveur-local.ini")
    if os.path.exists(ini):
        cp = configparser.ConfigParser()
        cp.read(ini, encoding="utf-8")
        for k in cfg:
            if cp.has_option("blockus", k):
                cfg[k] = cp.get("blockus", k)
    return cfg


def log(msg):
    print(time.strftime("[%H:%M:%S] ") + msg, flush=True)


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def vm_running(vbox, name):
    r = run([vbox, "showvminfo", name, "--machinereadable"])
    for line in (r.stdout or "").splitlines():
        if line.startswith("VMState="):
            return "running" in line
    return False


def wait_port(host, port, timeout_s):
    end = time.time() + timeout_s
    while time.time() < end:
        try:
            with socket.create_connection((host, port), timeout=3):
                return True
        except OSError:
            time.sleep(3)
    return False


def health_ok(port):
    try:
        with urllib.request.urlopen("http://127.0.0.1:%s/health" % port, timeout=5) as r:
            return b'"ok"' in r.read()
    except Exception:
        return False


def ssh(cfg, remote_cmd, timeout=60):
    return run([
        "ssh", "-o", "StrictHostKeyChecking=no", "-o", "BatchMode=yes",
        "-p", cfg["ssh_port"], "%s@%s" % (cfg["ssh_user"], cfg["ssh_host"]), remote_cmd], timeout=timeout)


def scp(cfg, src, dst):
    return run([
        "scp", "-o", "StrictHostKeyChecking=no", "-o", "BatchMode=yes",
        "-P", cfg["ssh_port"], src, "%s@%s:%s" % (cfg["ssh_user"], cfg["ssh_host"]), dst], timeout=300)


def sync_and_restart(cfg):
    # synchronise les fichiers du depot vers la VM puis redemarre le service
    ssh(cfg, "mkdir -p /opt/blockus/app/config /opt/blockus/app/prompts")
    for src, dst in ((
        ("training/serve_local.py", "/opt/blockus/app/serve_local.py"),
        ("requirements.txt", "/opt/blockus/app/requirements.txt"),
        ("local/vm-setup.sh", "/opt/blockus/vm-setup.sh"),
    )):
        r = scp(cfg, os.path.join(APP_DIR, src), dst)
        if r.returncode != 0:
            log("ECHEC scp " + src + " : " + (r.stderr or "").strip()[:200])
            return False
    for d, name in (("config", "inference.json"), ("prompts", "system.safe.md")):
        p = os.path.join(APP_DIR, d, name)
        if os.path.exists(p):
            scp(cfg, p, "/opt/blockus/app/" + d + "/" + name)
    r = ssh(cfg, "test -f /opt/blockus/.setup_done && echo OK || echo FIRST")
    if "FIRST" in (r.stdout or ""):
        log("Premiere installation dans la VM (venv + service)...")
        r = ssh(cfg, "sh /opt/blockus/vm-setup.sh", timeout=1800)
        if r.returncode != 0:
            log("ECHEC vm-setup : " + (r.stderr or "").strip()[:300])
            return False
    else:
        ssh(cfg, "sudo systemctl restart blockus")
    return True


def start_tunnel(cfg):
    try:
        t = subprocess.Popen(
            [cfg["cloudflared"], "tunnel", "--url", "http://127.0.0.1:" + cfg["local_port"]],
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        deadline = time.time() + 60
        while time.time() < deadline:
            line = t.stdout.readline()
            if "trycloudflare.com" in line:
                log("URL publique : " + line.strip())
                log("-> mets cette URL dans BLOCKUS_BASE_URL cote Railway.")
                return t
        log("Tunnel demarre mais URL non lue (verifier cloudflared).")
        return t
    except FileNotFoundError:
        log("cloudflared absent : pas de tunnel (mode local seul).")
        return None


def main():
    cfg = load_config()
    log("Blockus local — VM " + cfg["vm_name"])
    if not os.path.exists(cfg["vboxmanage"]):
        alt = "C:\\Program Files\\Oracle\\VirtualBox\\VBoxManage.exe"
        if os.path.exists(alt):
            cfg["vboxmanage"] = alt
    if not vm_running(cfg["vboxmanage"], cfg["vm_name"]):
        log("Demarrage headless de la VM...")
        run([cfg["vboxmanage"], "startvm", cfg["vm_name"], "--type", "headless"])
    if not wait_port(cfg["ssh_host"], int(cfg["ssh_port"]), 180):
        log("ERREUR : SSH de la VM injoignable (VM lancee ? cle SSH ?).")
        return 1
    if not sync_and_restart(cfg):
        return 1
    log("Attente du modele (chargement ~60-120 s)...")
    if not wait_port("127.0.0.1", int(cfg["local_port"]), 600):
        log("ERREUR : le port " + cfg["local_port"] + " n'est pas pret.")
        return 1
    tunnel = start_tunnel(cfg)
    log("Blockus local PRET. Surveillance toutes les 30 s (Ctrl+C pour quitter).")
    while True:
        time.sleep(30)
        if tunnel is not None and tunnel.poll() is not None:
            log("Tunnel mort, relance...")
            tunnel = start_tunnel(cfg)
        if not health_ok(cfg["local_port"]):
            log("Sante KO, redemarrage du service blockus...")
            ssh(cfg, "sudo systemctl restart blockus")
    return 0


if __name__ == "__main__":
    sys.exit(main())
