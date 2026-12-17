# Blockus-Serveur.exe — Blockus sur ta VM Windows (16 Go, sans GPU)

**Répartition :** Appl'IA reste sur **Railway**. Blockus (le modèle) tourne sur la **VM Windows**,
qui a 16 Go de RAM rien que pour lui. Railway appelle la VM par un tunnel HTTPS sécurisé
(Cloudflare) avec une clé secrète. Pas de VirtualBox, pas de Docker, pas de Python à installer.

## 0. Installation express dans C:\lab
⚠️ Le dépôt est **privé** : `irm https://raw.githubusercontent.com/…` répond **404** (pas d'accès anonyme).
1. Sur la VM, dans un navigateur **connecté à GitHub** : https://github.com/lecodeurdu33/Blockus/releases/latest
   → cliquer sur **Blockus-Serveur.exe** (il arrive dans « Téléchargements »).
2. PowerShell **en administrateur**, coller :
   ```powershell
   New-Item -ItemType Directory -Force C:\lab | Out-Null
   Move-Item "$env:USERPROFILE\Downloads\Blockus-Serveur.exe" C:\lab\ -Force
   Unblock-File C:\lab\Blockus-Serveur.exe
   C:\lab\Blockus-Serveur.exe --installer-demarrage
   Start-Process C:\lab\Blockus-Serveur.exe -WorkingDirectory C:\lab
   ```
   (même chose que `local/installer_c_lab.ps1`). Si Windows affiche « Windows a protégé votre
   ordinateur » (exe non signé) : **Informations complémentaires → Exécuter quand même**.

## 1. Récupérer l'exe
- GitHub → dépôt Blockus → **Releases** → dernière « Blockus-Serveur.exe » → télécharger.
  (L'exe est reconstruit automatiquement par GitHub Actions à chaque changement du serveur.)
- Le mettre dans un dossier dédié, par ex. `C:\Blockus\` (il y créera ses fichiers).

## 2. Premier lancement (double-clic)
1. Il crée `blockus-serveur.ini` avec une **clé secrète** générée au hasard.
2. Il télécharge le modèle **Qwen2.5-7B-Instruct q4_K_M (~4,7 Go)** dans `modeles\`
   (une seule fois ; reprend tout seul si la connexion coupe).
3. Il charge Blockus (30 à 120 s), puis ouvre un tunnel Cloudflare.
4. Il affiche, et écrit dans **`A_COPIER_DANS_RAILWAY.txt`** :
   ```
   BLOCKUS_BASE_URL = https://xxxx.trycloudflare.com
   BLOCKUS_API_KEY  = blk_...
   ```
5. Dans Railway → service **web** d'Appl'IA → Variables : coller ces deux valeurs, redéployer.

Test rapide sur la VM : ouvrir `http://127.0.0.1:8080/health` dans un navigateur → `"status": "ok"`.

**Discuter avec Blockus dans le navigateur :** ouvrir `http://127.0.0.1:8080/` sur la VM (ou l'URL du tunnel), coller la clé `cle_api` quand la page la demande. Aperçu : `docs/essais/chat_navigateur.png`.

## 3. URL fixe (recommandé pour « toujours allumé »)
Le tunnel par défaut (« rapide ») est gratuit et sans compte, mais **son URL change à chaque
redémarrage** : il faudrait la recopier dans Railway à chaque fois. Pour une URL fixe :
1. Compte Cloudflare gratuit, avec le domaine appl-ia.fr géré par Cloudflare.
2. Zero Trust → Networks → **Tunnels** → Create → « Cloudflared » → nommer « blockus ».
3. Public hostname : `blockus.appl-ia.fr` → service `http://localhost:8080`.
4. Copier le **jeton** du tunnel, puis dans `blockus-serveur.ini` :
   ```ini
   tunnel = token
   cloudflare_tunnel_token = eyJ...
   url_publique = https://blockus.appl-ia.fr
   ```
5. Relancer l'exe ; dans Railway : `BLOCKUS_BASE_URL = https://blockus.appl-ia.fr` (une fois pour toutes).

## 4. Démarrage automatique (même sans session ouverte)
Clic droit sur l'exe → **Exécuter en tant qu'administrateur**, avec l'option :
```
Blockus-Serveur.exe --installer-demarrage
```
(via une invite de commandes administrateur dans le dossier de l'exe). Blockus démarre alors
avec Windows, sous le compte SYSTEM. Les messages vont dans `logs\`. Pour retirer :
`Blockus-Serveur.exe --desinstaller-demarrage`.

## Réglages (`blockus-serveur.ini`)
| Réglage | Défaut | Rôle |
|---|---|---|
| `cle_api` | générée | clé secrète = `BLOCKUS_API_KEY` dans Railway |
| `port` | 8080 | port local |
| `threads` | 0 (auto) | cœurs CPU utilisés (auto = cœurs physiques) |
| `modele_fichier` | `Qwen2.5-7B-Instruct-Q4_K_M.gguf` | fichier GGUF local dans `modeles\\` |\n| `modele_local` | vide | chemin local facultatif vers le GGUF |
| `tunnel` | `rapide` | `rapide`, `token` (URL fixe) ou `aucun` (port ouvert à la main, non chiffré) |

Plus tard, le modèle **entraîné** Collégi'hein (sortie de `training/export_gguf.py`) se met dans
`modeles\` et son nom dans `modele_fichier`.

## Ce qu'il faut attendre de cette VM
Xeon E5-2630 v4 à 2,2 GHz, sans GPU : environ **3 à 6 tokens par seconde** (≈ 2 à 5 mots/s) avec le 7B, à vérifier sur place
(similaire au test sur 4 cœurs : 4,6 tokens/s). Une réponse de 100 mots prend ~20-40 s.
Les 16 Go permettent d'éviter tout manque de mémoire (le 7B q4 utilise ~6 Go en marche).

## Construire l'exe à la main (optionnel)
Sur Windows avec Python 3.11 et Visual Studio Build Tools (C++) : `local\build_exe.bat`
depuis la racine du dépôt.

## Ancien lanceur (VirtualBox)
`serveur_local_machinevirtuelle.py` + `vm-setup.sh` : ancienne méthode (Windows hôte →
VM Ubuntu VirtualBox). Inutile si Blockus tourne directement sur la VM Windows.
