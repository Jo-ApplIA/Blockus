# Modèle Blockus — Qwen2.5-7B-Instruct Q4_K_M

Le modèle de production de cette bêta est **vendu dans GitHub** avec Git LFS.

- Base : `Qwen/Qwen2.5-7B-Instruct`
- Quantification : `Q4_K_M`
- Format : GGUF
- Licence amont : Apache-2.0
- Source de vérité runtime : `Jo-ApplIA/Blockus/modeles/`
- Aucun téléchargement du modèle depuis Hugging Face au démarrage.
- Les fichiers `.gguf` sont découpés en plusieurs shards pour respecter la limite Git LFS par fichier.
- Le serveur llama.cpp charge automatiquement le premier shard et retrouve les suivants dans le même dossier.

## Vérification

`modeles/manifest.json` contient la taille et le SHA-256 de chaque shard afin de détecter un téléchargement incomplet ou corrompu.

Le workflow `.github/workflows/vendor-qwen-model.yml` effectue la copie initiale depuis le modèle amont Hugging Face vers GitHub LFS. Après cette étape, l'exécution de Blockus ne dépend plus de Hugging Face.
