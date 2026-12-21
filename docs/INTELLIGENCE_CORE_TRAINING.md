# Blockus Intelligence Core — training notes

## What the beta change does

The local Qwen GGUF remains the inference model. The beta adds an adaptive task router, verification instructions, and per-account style adaptation. Inspiration is limited to publicly described engineering ideas from Mistral, Qwen, DeepSeek and Llama; no third-party weights, hidden prompts or private training data are copied.

## Training workflow

1. Prepare and validate the original Appl'IA dataset:
   `python training/prepare_sft.py`
2. Provide a **local Transformers checkpoint** matching the base model. The vendored GGUF is inference-only and is not accepted as a Transformers training checkpoint.
3. On a CUDA GPU, run:
   `python training/finetune_intelligence_lora.py --base-model /path/to/local/qwen-transformers`
4. Compare the adapter against the unchanged base with the held-out evaluation conversations and the existing Blockus battle/API benchmarks.
5. Export a candidate GGUF only after the candidate passes code, factuality, style, safety and homework-coaching gates. Do not overwrite the current inference model automatically.

The script uses 4-bit NF4 QLoRA, gradient checkpointing, an independent evaluation file, and the best validation loss checkpoint. It fails fast on CPU instead of trying to load a 7B training checkpoint into an undersized machine.

## Dataset

- `data/intelligence_sft.jsonl`: original, manually authored SFT conversations.
- `data/intelligence_eval.jsonl`: separate held-out conversations.
- The preparation step rejects malformed records and overlapping user prompts.

The dataset is intentionally a starting curriculum, not a claim that a 7B model has already been retrained. Increase it with reviewed examples and fresh hold-out tests; do not train on private user conversations without explicit consent.
