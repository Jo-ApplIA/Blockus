@echo off
REM Construit Blockus-Serveur.exe a la main (sinon : GitHub Actions le fait tout seul).
REM A lancer a la racine du depot Blockus, sur Windows, avec Python 3.11 et
REM "Visual Studio Build Tools" (C++) installes.
set CMAKE_ARGS=-DGGML_NATIVE=OFF -DGGML_AVX=ON -DGGML_AVX2=ON -DGGML_FMA=ON -DGGML_F16C=ON -DGGML_AVX512=OFF
set FORCE_CMAKE=1
python -m pip install --upgrade pip
python -m pip install llama-cpp-python==0.3.37 pyinstaller
python -m PyInstaller --noconfirm --onefile --console --name Blockus-Serveur ^
  --add-data "training/serve_local.py;training" --add-data "training/garde_securite.py;training" --add-data "training/fiches.py;training" --add-data "data/fiches.json;data" --add-data "web/chat.html;web" ^
  --add-data "prompts;prompts" --add-data "config;config" --collect-all llama_cpp ^
  local/blockus_windows.py
dist\Blockus-Serveur.exe --auto-test
echo.
echo Exe genere : dist\Blockus-Serveur.exe
pause
