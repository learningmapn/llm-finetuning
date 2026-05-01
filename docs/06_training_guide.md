> 🇻🇳 **Tiếng Việt** (bản này) · [🇬🇧 English](en/06_training_guide.md)

# Hướng dẫn training (QLoRA cho Qwen2.5)

## 1. Kiến trúc training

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

| Quy mô dataset | r | alpha | lr | epochs | batch×grad | max_len |
|---|---|---|---|---|---|---|
| 500–2k mẫu | 8 | 16 | 2e-4 | 3 | 1×16 | 1024 |
| 2k–20k mẫu | 16 | 32 | 1.5e-4 | 3 | 1×16 | 2048 |
| 20k+ mẫu | 32 | 64 | 1e-4 | 1–2 | 2×8 | 2048 |

`target_modules` mặc định cho Qwen2.5:
```
["q_proj","k_proj","v_proj","o_proj","gate_proj","up_proj","down_proj"]
```

`lr_scheduler_type=cosine`, `warmup_ratio=0.03`, `weight_decay=0.0`.

## 3. Format dữ liệu chuẩn (ChatML)

Internal format sau khi qua `formatters` luôn là:
```jsonc
{"messages":[
  {"role":"system","content":"..."},
  {"role":"user","content":"..."},
  {"role":"assistant","content":"..."}
]}
```

`SFTTrainer` nhận về và áp `tokenizer.apply_chat_template(...)`. Đảm bảo `tokenizer.chat_template` của Qwen2.5 (đã có sẵn trong tokenizer của HF).

## 4. Loss masking

Mặc định backbone Qwen2.5 dùng nguyên loss trên toàn chuỗi. Khi muốn chỉ tính loss trên `assistant`:

- Bật `train_on_responses_only=true` (hỗ trợ qua collator tuỳ chỉnh trong `app/training/data_collator.py`).

## 5. Đánh giá

- `eval_loss` (cross entropy) là chỉ số nhanh.
- Optional: BLEU/ROUGE bằng cách chạy script `scripts/eval_lite.py` so sánh kết quả sinh ra với `output` trong tập eval.
- Perplexity = exp(eval_loss).

## 6. Chiến lược checkpoint

- `save_strategy=steps`, `save_steps=N`, `save_total_limit=3`.
- Adapter cuối cùng được copy ra `outputs/adapters/<job_id>/`.
- Có thể gộp adapter vào base bằng endpoint `/models/adapters/{id}/merge`.

## 7. Tips thực dụng

- Luôn chạy `--max_steps 50` cho dataset mới để smoke test trước.
- Khi `loss` không giảm: kiểm tra format ChatML, xem `eos_token_id` có đúng không.
- Khi `eval_loss` tăng dù `train_loss` giảm: giảm `epochs`, tăng `dropout` LoRA, hoặc giảm r.
- Khi OOM: giảm `max_seq_length` hoặc tắt `packing`.
