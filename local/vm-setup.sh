#!/bin/sh
# vm-setup.sh — installation one-shot de Blockus dans la VM (Ubuntu 24.04).
# Lance par serveur-local-machinevirtuelle.exe via SSH, au premier demarrage.
set -e
sudo python3 -m venv /opt/blockus/venv
sudo /opt/blockus/venv/bin/pip install --upgrade pip
sudo /opt/blockus/venv/bin/pip install -r /opt/blockus/app/requirements.txt
sudo tee /etc/systemd/system/blockus.service > /dev/null <<'UNIT'
[Unit]
Description=Blockus — IA locale (serve_local.py)
After=network.target

[Service]
User=blockus
WorkingDirectory=/opt/blockus/app
ExecStart=/opt/blockus/venv/bin/python serve_local.py
Environment=PORT=8080
Environment=BLOCKUS_THREADS=0
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
UNIT
sudo systemctl daemon-reload
sudo systemctl enable --now blockus
sudo touch /opt/blockus/.setup_done
echo "vm-setup OK"
