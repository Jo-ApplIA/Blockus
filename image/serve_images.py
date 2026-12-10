#!/usr/bin/env python3
# serve_images.py — endpoint HTTP LOCAL de génération d'images pour Blockus (sans API).
# Usage : python image/serve_images.py → écoute sur 0.0.0.0:$PORT (défaut 8081)
# POST /api/image {"prompt": "...", "steps": 25, "size": 512, "model": "sd15", "seed": 42}
# Réponse : {"ok": true, "image_base64": "...", ...} ou {"ok": false, "reason": ..., "refusal": "..."}
import json, os, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'image'))
from http.server import BaseHTTPRequestHandler, HTTPServer
from generate import generate


class H(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path != '/api/image':
            self.send_response(404); self.end_headers(); return
        n = int(self.headers.get('Content-Length', 0))
        body = json.loads(self.rfile.read(n) or b'{}')
        prompt = str(body.get('prompt', '')).strip()
        if not prompt:
            payload = json.dumps({'ok': False, 'reason': 'empty_prompt', 'refusal': "Donne-moi une idée d'image à dessiner !"}).encode()
        else:
            size = int(body.get('size', 0)) or None
            if size and size > 1024:
                size = 1024  # plafond 20 Go cible ; 512 recommandé sur 8 Go CPU
            r = generate(prompt, body.get('negative_prompt'), body.get('steps'), size, body.get('model'), body.get('seed'))
            payload = json.dumps(r).encode()
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, *a):
        pass


if __name__ == '__main__':
    port = int(os.getenv('PORT', '8081'))
    print('Blockus images prêt sur http://0.0.0.0:' + str(port) + '/api/image (100 % local, aucune API externe)')
    HTTPServer(('0.0.0.0', port), H).serve_forever()
