"""Optional LoRA/QLoRA fine-tuning entry point for Blockus.

Important:
- This script trains a Transformers-format base model, not a GGUF file directly.
- The base model must already exist locally; no model is downloaded automatically.
- Use this on a machine with a suitable GPU. The resulting adapter can be merged
  or served by a compatible Transformers runtime before converting to GGUF.
"""
from __future__ import annotations
import argparse
from pathlib import Path

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-model", required=True, help="Local Transformers model directory")
    parser.add_argument("--dataset", default="data/intelligence_sft.jsonl")
    parser.add_argument("--output", default="artifacts/blockus-intelligence-lora")
    parser.add_argument("--epochs", type=float, default=2.0)
    parser.add_argument("--lr", type=float, default=1e-4)
    parser.add_argument("--rank", type=int, default=16)
    args = parser.parse_args()

    try:
        from datasets import load_dataset
        from peft import LoraConfig
        from transformers import AutoModelForCausalLM, AutoTokenizer
        from trl import SFTConfig, SFTTrainer
    except ImportError as exc:
        raise SystemExit(
            "Dépendances manquantes. Installe transformers, datasets, trl et peft "
            "sur la machine de training ; le serveur Blockus n'en dépend pas."
        ) from exc

    base = Path(args.base_model).expanduser().resolve()
    if not base.is_dir():
        raise SystemExit(f"Modèle local introuvable : {base}")

    tokenizer = AutoTokenizer.from_pretrained(str(base), local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(str(base), local_files_only=True)
    dataset = load_dataset("json", data_files=args.dataset, split="train")

    peft = LoraConfig(
        r=args.rank,
        lora_alpha=args.rank * 2,
        lora_dropout=0.05,
        bias="none",
        task_type="CAUSAL_LM",
    )
    config = SFTConfig(
        output_dir=args.output,
        num_train_epochs=args.epochs,
        learning_rate=args.lr,
        logging_steps=5,
        save_strategy="epoch",
        report_to=[],
    )
    trainer = SFTTrainer(
        model=model,
        args=config,
        train_dataset=dataset,
        processing_class=tokenizer,
        peft_config=peft,
    )
    trainer.train()
    trainer.save_model(args.output)
    tokenizer.save_pretrained(args.output)
    print(f"Adapter LoRA entraîné : {args.output}")

if __name__ == "__main__":
    main()
