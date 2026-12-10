#!/usr/bin/env python3
"""export_gguf.py — LoRA entraîné → modèle fusionné → GGUF quantifié pour serve_local.py.

Étapes (toutes locales) :
  1. fusion de l'adaptateur LoRA dans le modèle de base (float16) ;
  2. conversion en GGUF avec convert_hf_to_gguf.py de llama.cpp
     (récupéré dans l'archive source de llama-cpp-python sur PyPI si
     LLAMA_CPP_DIR n'est pas fourni) ;
  3. quantification (q4_K_M par défaut) via l'API de llama-cpp-python.

Usage :
  python training/export_gguf.py --base Qwen/Qwen2.5-1.5B-Instruct \
      --adapter outputs/blockus-mini-lora --name blockus-mini
  → outputs/gguf/blockus-mini-q4_K_M.gguf
  puis : BLOCKUS_GGUF_PATH=outputs/gguf/blockus-mini-q4_K_M.gguf python training/serve_local.py
"""

import argparse
import glob
import os
import pathlib
import subprocess
import sys
import tarfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
QTYPES = {"q4_K_M": 15, "q5_K_M": 17, "q8_0": 7, "f16": 1}  # enum llama_ftype


def find_convert_script(work):
    d = os.getenv("LLAMA_CPP_DIR")
    if d and (pathlib.Path(d) / "convert_hf_to_gguf.py").exists():
        return pathlib.Path(d) / "convert_hf_to_gguf.py"
    hits = glob.glob(str(work / "llama_cpp_python-*/vendor/llama.cpp/convert_hf_to_gguf.py"))
    if hits:
        return pathlib.Path(hits[0])
    print("Téléchargement des sources de llama-cpp-python (PyPI) pour le script de conversion…", flush=True)
    work.mkdir(parents=True, exist_ok=True)
    subprocess.check_call([sys.executable, "-m", "pip", "download", "--no-deps", "--no-binary", ":all:",
                           "llama-cpp-python", "-d", str(work)])
    sdist = sorted(work.glob("llama_cpp_python-*.tar.gz"))[-1]
    with tarfile.open(sdist) as t:
        t.extractall(work, filter="data")
    return pathlib.Path(glob.glob(str(work / "llama_cpp_python-*/vendor/llama.cpp/convert_hf_to_gguf.py"))[0])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True)
    ap.add_argument("--adapter", required=True)
    ap.add_argument("--name", required=True)
    ap.add_argument("--qtype", default="q4_K_M", choices=list(QTYPES))
    args = ap.parse_args()
    out = ROOT / "outputs"
    merged = out / f"{args.name}-merged"
    gguf_dir = out / "gguf"
    gguf_dir.mkdir(parents=True, exist_ok=True)
    f16 = gguf_dir / f"{args.name}-f16.gguf"
    final = gguf_dir / f"{args.name}-{args.qtype}.gguf"

    # 1. fusion
    if not (merged / "config.json").exists():
        import torch
        from peft import PeftModel
        from transformers import AutoModelForCausalLM, AutoTokenizer
        print("Fusion LoRA →", merged, flush=True)
        model = AutoModelForCausalLM.from_pretrained(args.base, dtype=torch.float16)
        model = PeftModel.from_pretrained(model, ROOT / args.adapter).merge_and_unload()
        model.save_pretrained(merged, safe_serialization=True)
        AutoTokenizer.from_pretrained(ROOT / args.adapter).save_pretrained(merged)

    # 2. conversion GGUF f16
    if not f16.exists():
        script = find_convert_script(out / "_llamacpp_src")
        sys.path.insert(0, str(script.parent / "gguf-py"))
        env = dict(os.environ, PYTHONPATH=str(script.parent / "gguf-py"))
        subprocess.check_call([sys.executable, str(script), str(merged), "--outtype", "f16",
                               "--outfile", str(f16)], env=env)

    # 3. quantification
    if args.qtype == "f16":
        final = f16
    else:
        import llama_cpp
        params = llama_cpp.llama_model_quantize_default_params()
        params.ftype = QTYPES[args.qtype]
        params.nthread = os.cpu_count() or 4
        rc = llama_cpp.llama_model_quantize(str(f16).encode(), str(final).encode(), params)
        if rc != 0:
            sys.exit(f"Échec de la quantification (code {rc})")
    print(f"GGUF prêt : {final} ({final.stat().st_size / 1e9:.2f} Go)")
    print(f"Lancer : BLOCKUS_GGUF_PATH={final} python training/serve_local.py")


if __name__ == "__main__":
    main()
