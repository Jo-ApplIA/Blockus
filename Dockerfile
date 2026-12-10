# Blockus — serveur IA 100 % local (sans API) pour Railway
FROM python:3.11-slim

# Outils de compilation pour llama-cpp-python si aucun wheel précompilé
RUN apt-get update && apt-get install -y --no-install-recommends build-essential cmake chromium \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV PORT=8080 \
    PYTHONUNBUFFERED=1 \
    BLOCKUS_BROWSER=0

EXPOSE 8080
CMD ["python", "training/serve_local.py"]
