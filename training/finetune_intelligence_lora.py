"""QLoRA training entry point for Blockus Intelligence Core.

Requires a LOCAL Transformers checkpoint of the exact base model. The checked-in
GGUF is for inference and cannot be fine-tuned directly with this script.
Training is GPU-only by default; the live Blockus server never imports these
training dependencies and never downloads a model.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-model", required=True, help="Local Transformers model directory")
    parser.add_argument("--dataset", default="data/intelligence_sft.jsonl")
    parser.add_argument("--eval-dataset", default="data/intelligence_eval.jsonl")
    parser.add_argument("--output", default="artifacts/blockus-intelligence-lora")
    parser.add_argument("--epochs", type=float, default=2.0)
    parser.add_argument("--lr", type=float, default=8e-5)
    parser.add_argument("--rank", type=int, default=16)
    parser.add_argument("--max-steps", type=int, default=-1, help="Use a small positive value for a smoke run")
    args = parser.parse_args()

    try:
        import torch
        from datasets import load_dataset
        from peft import LoraConfig, prepare_model_for_kbit_training
        from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
        from trl import SFTConfig, SFTTrainer
    except ImportError as exc:
        raise SystemExit(
            "Dépendances manquantes : installe torch, transformers, datasets, "
            "trl, peft et bitsandbytes sur le poste GPU de training."
        ) from exc

    base = Path(args.base_model).expanduser().resolve()
    train_path = Path(args.dataset).expanduser().resolve()
    eval_path = Path(args.eval_dataset).expanduser().resolve()
    if not base.is_dir():
        raise SystemExit(f"Checkpoint Transformers local introuvable : {base}")
    if not train_path.is_file():
        raise SystemExit(f"Dataset SFT introuvable : {train_path}")
    if not eval_path.is_file():
        raise SystemExit(f"Dataset d'évaluation introuvable : {eval_path}")
    if not torch.cuda.is_available():
        raise SystemExit(
            "Entraînement 7B stoppé : aucun GPU CUDA détecté. "
            "Ne tente pas de charger le 7B complet en RAM CPU."
        )
    if not 4 <= args.rank <= 64:
        raise SystemExit("--rank doit être compris entre 4 et 64.")
    if args.epochs <= 0 or args.lr <= 0:
        raise SystemExit("--epochs et --lr doivent être positifs.")

    # Validate JSONL rows and ensure prompts do not leak from train into eval.
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from prepare_sft import validate, check_no_leakage
    train_rows = validate(train_path)
    eval_rows = validate(eval_path)
    check_no_leakage(train_rows, eval_rows)
    if len(train_rows) < 20 or len(eval_rows) < 5:
        raise SystemExit("Datasets trop petits : minimum 20 train et 5 eval pour ce run.")

    tokenizer = AutoTokenizer.from_pretrained(str(base), local_files_only=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    tokenizer.padding_side = "right"

    compute_dtype = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
    quantization = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_use_double_quant=True,
        bnb_4bit_compute_dtype=compute_dtype,
    )
    model = AutoModelForCausalLM.from_pretrained(
        str(base),
        local_files_only=True,
        quantization_config=quantization,
        device_map="auto",
        torch_dtype=compute_dtype,
    )
    model = prepare_model_for_kbit_training(model, use_gradient_checkpointing=True)
    model.config.use_cache = False

    peft = LoraConfig(
        r=args.rank,
        lora_alpha=args.rank * 2,
        lora_dropout=0.05,
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
        bias="none",
        task_type="CAUSAL_LM",
    )
    train_dataset = load_dataset("json", data_files=str(train_path), split="train")
    eval_dataset = load_dataset("json", data_files=str(eval_path), split="train")

    config = SFTConfig(
        output_dir=args.output,
        num_train_epochs=args.epochs,
        max_steps=args.max_steps,
        learning_rate=args.lr,
        per_device_train_batch_size=1,
        per_device_eval_batch_size=1,
        gradient_accumulation_steps=8,
        gradient_checkpointing=True,
        eval_strategy="epoch",
        save_strategy="epoch",
        save_total_limit=2,
        load_best_model_at_end=True,
        metric_for_best_model="eval_loss",
        greater_is_better=False,
        bf16=torch.cuda.is_bf16_supported(),
        fp16=not torch.cuda.is_bf16_supported(),
        logging_steps=5,
        report_to=[],
        seed=33,
        packing=False,
    )
    trainer = SFTTrainer(
        model=model,
        args=config,
        train_dataset=train_dataset,
        eval_dataset=eval_dataset,
        processing_class=tokenizer,
        peft_config=peft,
    )
    result = trainer.train()
    metrics = dict(result.metrics)
    metrics.update({
        "base_model_path": str(base),
        "train_examples": len(train_rows),
        "eval_examples": len(eval_rows),
        "adapter": args.output,
    })
    trainer.save_model(args.output)
    tokenizer.save_pretrained(args.output)
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    (output / "blockus_metrics.json").write_text(
        json.dumps(metrics, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(metrics, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
