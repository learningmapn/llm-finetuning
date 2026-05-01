> [🇻🇳 Tiếng Việt](../06_training_guide.md) · 🇬🇧 **English** (this page)

# Training guide (QLoRA for Qwen2.5)

## 1. Training architecture

```
HF model (Qwen2.5-1.5B/3B)  ──►  bitsandbytes 4-bit (NF4) load
              │
              ▼
       prepare_model_for_kbit_training (gradient_checkpointing, dtype cast)
              │
              ▼
       PEFT LoRA inject (target_modules: q,k,v,o,gate,up,down)
              │
              ▼
       TRL SFTTrainer
              │
              ▼
       MetricsCallback ── IPC ──► Backend service ──► WS
```

## 2. Hyperparameter starter pack

| Dataset size | r | alpha | lr | epochs | batch×grad | max_len |
|---|---|---|---|---|---|---|
| 500–2k samples | 8 | 16 | 2e-4 | 3 | 1×16 | 1024 |
| 2k–20k samples | 16 | 32 | 1.5e-4 | 3 | 1×16 | 2048 |
| 20k+ samples | 32 | 64 | 1e-4 | 1–2 | 2×8 | 2048 |

Default `target_modules` for Qwen2.5:
```
["q_proj","k_proj","v_proj","o_proj","gate_proj","up_proj","down_proj"]
```

`lr_scheduler_type=cosine`, `warmup_ratio=0.03`, `weight_decay=0.0`.

## 3. Canonical data format (ChatML)

Internal format after passing through `formatters` is always:
```jsonc
{"messages":[
  {"role":"system","content":"..."},
  {"role":"user","content":"..."},
  {"role":"assistant","content":"..."}
]}
```

`SFTTrainer` accepts this and applies `tokenizer.apply_chat_template(...)`. Make sure Qwen2.5's `tokenizer.chat_template` is intact (already shipped with the HF tokenizer).

## 4. Loss masking

By default the Qwen2.5 backbone runs loss over the full sequence. To compute loss on `assistant` only:

- Enable `train_on_responses_only=true` (supported via custom collator in `app/training/data_collator.py`).

## 5. Evaluation

- `eval_loss` (cross entropy) is the quick metric.
- Optional: BLEU/ROUGE by running `scripts/eval_lite.py`, comparing generated outputs to `output` in eval set.
- Perplexity = exp(eval_loss).

## 6. Checkpoint strategy

- `save_strategy=steps`, `save_steps=N`, `save_total_limit=3`.
- The final adapter is copied to `outputs/adapters/<job_id>/`.
- Merge an adapter into base via `/models/adapters/{id}/merge`.

## 7. Practical tips

- Always run `--max_steps 50` on a new dataset to smoke test before full training.
- `loss` not decreasing: check ChatML format, verify `eos_token_id` is correct.
- `eval_loss` rising while `train_loss` falling: reduce `epochs`, raise LoRA `dropout`, or lower `r`.
- OOM: reduce `max_seq_length` or disable `packing`.
