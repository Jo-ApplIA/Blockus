# installer_c_lab.ps1 — installe Blockus-Serveur.exe dans C:\lab et le lance.
#
# ⚠️ Le dépôt est PRIVÉ : un téléchargement anonyme (irm … | iex) répond 404.
# Méthode qui marche : télécharger Blockus-Serveur.exe depuis la page Releases
# (navigateur connecté à GitHub) dans « Téléchargements », puis lancer ce script
# (ou ses commandes) dans PowerShell EN ADMINISTRATEUR. Il prend l'exe dans
# Téléchargements s'il y est ; sinon il essaie l'API GitHub (dépôt public ou
# variable $env:GITHUB_TOKEN avec un jeton en lecture seule).
#
# Le script : crée C:\lab, télécharge la dernière Blockus-Serveur.exe depuis les
# Releases GitHub, ouvre l'exe (qui télécharge le modèle ~4,7 Go et affiche les
# valeurs à coller dans Railway), et installe le démarrage automatique.

$ErrorActionPreference = "Stop"
$Dossier = "C:\lab"
$Exe = Join-Path $Dossier "Blockus-Serveur.exe"
$Api = "https://api.github.com/repos/lecodeurdu33/Blockus/releases/latest"

New-Item -ItemType Directory -Force -Path $Dossier | Out-Null
Write-Host "Dossier : $Dossier"

# Si une ancienne version tourne, on l'arrete avant de la remplacer.
Get-Process -Name "Blockus-Serveur" -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2

$Telecharge = Join-Path $env:USERPROFILE "Downloads\Blockus-Serveur.exe"
if (Test-Path $Telecharge) {
    Write-Host "Exe trouve dans Telechargements, copie vers $Dossier..."
    Copy-Item $Telecharge $Exe -Force
} else {
    Write-Host "Recherche de la derniere version sur GitHub..."
    $h = @{ "User-Agent" = "Blockus-Installeur" }
    if ($env:GITHUB_TOKEN) { $h["Authorization"] = "Bearer $env:GITHUB_TOKEN" }
    try {
        $rel = Invoke-RestMethod -Uri $Api -Headers $h
        $asset = $rel.assets | Where-Object { $_.name -eq "Blockus-Serveur.exe" } | Select-Object -First 1
        $h["Accept"] = "application/octet-stream"
        $ProgressPreference = "SilentlyContinue"
        Invoke-WebRequest -Uri $asset.url -Headers $h -OutFile $Exe -UseBasicParsing
    } catch {
        Write-Host "ERREUR : depot prive, telechargement impossible sans connexion GitHub." -ForegroundColor Red
        Write-Host "Telecharge Blockus-Serveur.exe dans ton navigateur (connecte a GitHub) :"
        Write-Host "  https://github.com/lecodeurdu33/Blockus/releases/latest"
        Write-Host "puis relance ce script."
        exit 1
    }
}
Unblock-File -Path $Exe

# Demarrage automatique avec Windows (tache planifiee SYSTEM), si on est administrateur.
$admin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole(
    [Security.Principal.WindowsBuiltInRole]::Administrator)
if ($admin) {
    & $Exe --installer-demarrage
} else {
    Write-Host "(Pas administrateur : demarrage automatique NON installe. Relance ce script en administrateur pour l'ajouter.)" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "Lancement de Blockus (premiere fois : telechargement du modele ~4,7 Go, puis 1-2 min de chargement)..."
Write-Host "Les valeurs a coller dans Railway seront dans : $Dossier\A_COPIER_DANS_RAILWAY.txt"
Start-Process -FilePath $Exe -WorkingDirectory $Dossier
