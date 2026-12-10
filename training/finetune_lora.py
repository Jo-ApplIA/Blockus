#!/usr/bin/env python3
"""finetune_lora.py — fine-tuning LoRA de Blockus / Collégi'hein (100 % local).

• GPU (CUDA) : QLoRA 4 bits — Mistral-7B-Instruct-v0.3 tient sur une T4 16 Go
  (Colab / Kaggle gratuits) ou n'importe quel GPU ≥ 12 Go.
• CPU : LoRA en float32 pour les petits modèles (≤ 1,5B), lent mais faisable.

La perte n'est calculée QUE sur les réponses de l'assistant (les messages
système et élève sont masqués) : le modèle apprend à répondre comme
Collégi'hein, pas à réciter les questions.

Usage :
  python training/finetune_lora.py --config training/config.lora.yaml
  python training/finetune_lora.py --config training/config.mini.yaml   # CPU
Options utiles : --max-steps 20 (test rapide), --base <repo HF>, --out <dossier>
"""

import argparse
import json
import math
import os
import pathlib
import random
import time

import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent


def load_rows(paths):
    rows = []
    for p in paths:
        with open(ROOT / p, encoding="utf-8") as f:
            rows += [json.loads(l) for l in f if l.strip()]
    return rows


def fold_system(messages):
    """Pour les gabarits de chat qui refusent le rôle « system » : on le
    fusionne dans le 1er message utilisateur."""
    if messages and messages[0]["role"] == "system":
        sys_txt, rest = messages[0]["content"], [dict(m) for m in messages[1:]]
        if rest and rest[0]["role"] == "user":
            rest[0]["content"] = f"{sys_txt}\n\n{rest[0]['content']}"
        return rest
    return messages


def make_encoder(tok, max_len, use_system):
    def tmpl(msgs, gen):
        return tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=gen)

    def encode(messages):
        msgs = messages if use_system else fold_system(messages)
        full = tmpl(msgs, False)
        ids = tok(full, add_special_tokens=False)["input_ids"]
        labels = [-100] * len(ids)
        # repère chaque réponse assistant via le préfixe « jusqu'au tour i »
        for i, m in enumerate(msgs):
            if m["role"] != "assistant":
                continue
            start = len(tok(tmpl(msgs[:i], True), add_special_tokens=False)["input_ids"])
            end = len(tok(tmpl(msgs[: i + 1], False), add_special_tokens=False)["input_ids"])
            for j in range(start, min(end, len(ids))):
                labels[j] = ids[j]
        ids, labels = ids[:max_len], labels[:max_len]
        return {"input_ids": ids, "labels": labels}

    return encode


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="training/config.lora.yaml")
    ap.add_argument("--base")
    ap.add_argument("--out")
    ap.add_argument("--max-steps", type=int, default=-1)
    args = ap.parse_args()
    cfg = yaml.safe_load(open(ROOT / args.config, encoding="utf-8"))
    base = args.base or cfg["base_model"]
    out = ROOT / (args.out or cfg["output_dir"])

    import torch
    from transformers import (AutoModelForCausalLM, AutoTokenizer, Trainer,
                              TrainingArguments)
    from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training

    torch.manual_seed(cfg.get("seed", 33))
    random.seed(cfg.get("seed", 33))
    cuda = torch.cuda.is_available()
    if not cuda:
        torch.set_num_threads(int(os.getenv("BLOCKUS_THREADS") or 0) or os.cpu_count() or 4)
    print(f"Base : {base} — {'GPU ' + torch.cuda.get_device_name(0) if cuda else 'CPU'}", flush=True)

    tok = AutoTokenizer.from_pretrained(base)
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    # le gabarit accepte-t-il le rôle system ?
    try:
        tok.apply_chat_template([{"role": "system", "content": "x"}, {"role": "user", "content": "y"}], tokenize=False)
        use_system = True
    except Exception:
        use_system = False
    print("Rôle system natif :", use_system, flush=True)

    load_kw = {}
    if cuda and cfg.get("load_in_4bit", True):
        from transformers import BitsAndBytesConfig
        load_kw["quantization_config"] = BitsAndBytesConfig(
            load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_use_double_quant=True,
            bnb_4bit_compute_dtype=torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16)
        load_kw["device_map"] = "auto"
    else:
        load_kw["dtype"] = torch.float32 if not cuda else torch.bfloat16
    model = AutoModelForCausalLM.from_pretrained(base, **load_kw)
    if "quantization_config" in load_kw:
        model = prepare_model_for_kbit_training(model, use_gradient_checkpointing=True)
    elif cfg.get("gradient_checkpointing", True):
        model.gradient_checkpointing_enable()
        model.enable_input_require_grads()
    model.config.use_cache = False

    lora = cfg["lora"]
    model = get_peft_model(model, LoraConfig(
        r=lora["r"], lora_alpha=lora["alpha"], lora_dropout=lora["dropout"],
        target_modules=lora["target_modules"], bias="none", task_type="CAUSAL_LM"))
    model.print_trainable_parameters()

    enc = make_encoder(tok, cfg["max_seq_len"], use_system)
    train = [enc(r["messages"]) for r in load_rows(cfg["train_files"])]
    evals = [enc(r["messages"]) for r in load_rows(cfg["eval_files"])] if cfg.get("eval_files") else None
    train = [x for x in train if any(l != -100 for l in x["labels"])]
    n_tok = sum(len(x["input_ids"]) for x in train)
    print(f"{len(train)} exemples d'entraînement, {n_tok} tokens", flush=True)

    def collate(batch):
        m = max(len(x["input_ids"]) for x in batch)
        pad = tok.pad_token_id
        return {
            "input_ids": torch.tensor([x["input_ids"] + [pad] * (m - len(x["input_ids"])) for x in batch]),
            "labels": torch.tensor([x["labels"] + [-100] * (m - len(x["labels"])) for x in batch]),
            "attention_mask": torch.tensor([[1] * len(x["input_ids"]) + [0] * (m - len(x["input_ids"])) for x in batch]),
        }

    t = cfg["train"]
    steps_per_epoch = math.ceil(len(train) / (t["batch_size"] * t["grad_accum"]))
    total_steps = args.max_steps if args.max_steps > 0 else steps_per_epoch * t["epochs"]
    warmup_steps = max(1, round(total_steps * t.get("warmup_ratio", 0.05)))
    targs = TrainingArguments(
        output_dir=str(out / "checkpoints"),
        num_train_epochs=t["epochs"],
        max_steps=args.max_steps,
        per_device_train_batch_size=t["batch_size"],
        per_device_eval_batch_size=t["batch_size"],
        gradient_accumulation_steps=t["grad_accum"],
        learning_rate=float(t["lr"]),
        lr_scheduler_type="cosine",
        warmup_steps=warmup_steps,
        weight_decay=0.0,
        logging_steps=t.get("logging_steps", 5),
        eval_strategy="epoch" if evals else "no",
        save_strategy="steps",
        save_steps=t.get("save_steps", 10),
        save_total_limit=2,
        bf16=cuda and torch.cuda.is_bf16_supported(),
        fp16=cuda and not torch.cuda.is_bf16_supported(),
        report_to=[],
        dataloader_num_workers=0,
        remove_unused_columns=False,
        seed=cfg.get("seed", 33),
    )
    trainer = Trainer(model=model, args=targs, train_dataset=train, eval_dataset=evals, data_collator=collate)
    t0 = time.time()
    ckpt_dir = out / "checkpoints"
    resume = ckpt_dir.exists() and any(ckpt_dir.glob("checkpoint-*"))
    if resume:
        print("Reprise depuis le dernier checkpoint :", ckpt_dir, flush=True)
    res = trainer.train(resume_from_checkpoint=True if resume else None)
    dt = time.time() - t0
    metrics = {"base_model": base, "train_examples": len(train), "train_tokens": n_tok,
               "train_loss": res.training_loss, "duration_s": round(dt), "device": "cuda" if cuda else "cpu"}
    if evals:
        ev = trainer.evaluate()
        metrics["eval_loss"] = ev["eval_loss"]
        metrics["eval_perplexity"] = math.exp(ev["eval_loss"])
    out.mkdir(parents=True, exist_ok=True)
    model.save_pretrained(out)
    tok.save_pretrained(out)
    (out / "train_metrics.json").write_text(json.dumps(metrics, indent=2, ensure_ascii=False))
    (out / "train_log.json").write_text(json.dumps(trainer.state.log_history, indent=2))
    print(json.dumps(metrics, indent=2, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
