# Génération d'images 100 % locale — Blockus (sans API)

Aucune clé API, aucun appel externe : tout tourne en local.

## Deux runtimes selon la RAM

### 1) Plan actuel : 8 Go (Railway Hobby, CPU) → stable-diffusion.cpp
Modèle **Stable Diffusion 1.5** en ggml q8_0 (~2,1 Go) — tient dans 8 Go, ~30-60 s/image en 512x512, 20 étapes.

    git clone https://github.com/leejet/stable-diffusion.cpp && cd stable-diffusion.cpp
    cmake -B build && cmake --build build --config Release
    # modèle libre (CreativeML Open RAIL-M) : runwayml/stable-diffusion-v1-5, converti en ggml q8_0 (~2,1 Go)
    ./build/bin/sd -m sd-v1-5-q8_0.gguf -p "un chat astronaute dans l'espace, cartoon" -o out.png --steps 20 -W 512 -H 512 --cfg-scale 7.5

### 2) 20 Go cibles → diffusers (Python)
- **8-16 Go** : SD 1.5 fp32/fp16 via image/generate.py (512x512, ~4,3 Go fp16).
- **20 Go** : **SDXL** (1024x1024, ~7 Go fp16) — meilleure qualité, option --model sdxl.

    pip install torch diffusers transformers accelerate pillow safetensors
    python image/generate.py "un robot gentil dans un jardin, style cartoon" out.png --steps 25 --size 512
    python image/generate.py "un paysage de montagne au coucher du soleil" out.png --model sdxl --size 1024

## Service HTTP local
    python image/serve_images.py   # PORT=8081 par défaut
    curl -X POST http://localhost:8081/api/image -d '{"prompt": "un dragon gentil"}' -H 'Content-Type: application/json'

## Modèles et licences (libres, légaux)
- runwayml/stable-diffusion-v1-5 — CreativeML Open RAIL-M — https://huggingface.co/runwayml/stable-diffusion-v1-5
- stabilityai/stable-diffusion-xl-base-1.0 — Open RAIL++ — https://huggingface.co/stabilityai/stable-diffusion-xl-base-1.0

## Sécurité (public de collégiens)
- image/safety.py : blocklist FR/EN (armes, drogues, sexe/nudité, violence, haine, personnes réelles, données perso, triche, malware) → refus poli + alternative proposée.
- safety_checker de diffusers **toujours ON** (requires_safety_checker=True).
- Règles aussi dans prompts/system.safe.md v1.3 (« Règles images »).
- Plafond de taille : 512 px recommandé sur 8 Go, max 1024 px (20 Go).
