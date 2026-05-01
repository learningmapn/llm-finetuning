> [🇻🇳 Tiếng Việt](../05_api_reference.md) · 🇬🇧 **English** (this page)

# API Reference

All endpoints require the `Authorization: Bearer <APP_API_TOKEN>` header, except `/health`.

Base URL: `http://<host>:8000/api/v1`

## Health

```
GET /health → 200 {"status": "ok", "version": "0.1.0"}
```

## System

```
GET /system/info
```
Returns Python, torch, device (cuda/mps/cpu), RAM, and GPU info.

## Datasets

```
GET    /datasets                  # list
POST   /datasets                  # multipart/form-data: name, format, file, notes
GET    /datasets/{id}             # detail + stats
DELETE /datasets/{id}             # archive
GET    /datasets/{id}/preview     # ?limit=20&offset=0
POST   /datasets/{id}/process     # create dataset version (tokenize + split)
GET    /datasets/{id}/versions
```

### Dataset format support
- `alpaca`: `[{instruction, input, output}]`
- `sharegpt`: `[{conversations: [{from, value}]}]`
- `chatml`: `[{messages: [{role, content}]}]`
- `freeform_jsonl`: any object with mapping config.

## Training

```
GET    /training/jobs
POST   /training/jobs             # body = TrainingJobCreate
GET    /training/jobs/{id}
POST   /training/jobs/{id}/cancel
GET    /training/jobs/{id}/metrics?since_step=0
GET    /training/jobs/{id}/logs?tail=200
```

### `TrainingJobCreate`
```jsonc
{
  "name": "qwen15b-alpaca-v1",
  "base_model": "Qwen/Qwen2.5-1.5B-Instruct",
  "dataset_version_id": 7,
  "lora": {
    "r": 16,
    "alpha": 32,
    "dropout": 0.05,
    "target_modules": ["q_proj","k_proj","v_proj","o_proj","gate_proj","up_proj","down_proj"]
  },
  "training": {
    "num_train_epochs": 3,
    "per_device_train_batch_size": 1,
    "gradient_accumulation_steps": 16,
    "learning_rate": 2e-4,
    "warmup_ratio": 0.03,
    "lr_scheduler_type": "cosine",
    "weight_decay": 0.0,
    "max_seq_length": 2048,
    "packing": true,
    "gradient_checkpointing": true,
    "bf16": true,
    "fp16": false,
    "eval_steps": 50,
    "save_steps": 100,
    "logging_steps": 5
  },
  "quantization": {
    "load_in_4bit": true,
    "bnb_4bit_quant_type": "nf4",
    "bnb_4bit_compute_dtype": "bfloat16",
    "bnb_4bit_use_double_quant": true
  },
  "notes": "first run"
}
```

## Adapters / Models

```
GET    /models/adapters
GET    /models/adapters/{id}
DELETE /models/adapters/{id}
POST   /models/adapters/{id}/infer    # body = {messages, generation}
POST   /models/adapters/{id}/merge    # merge adapter into base, export safetensors
```

### `InferRequest`
```jsonc
{
  "messages": [
    {"role": "system", "content": "You are a helpful assistant."},
    {"role": "user", "content": "Summarize special relativity."}
  ],
  "generation": {
    "temperature": 0.7,
    "top_p": 0.9,
    "max_new_tokens": 256,
    "repetition_penalty": 1.05
  }
}
```

## WebSocket

```
ws://<host>:8000/ws/jobs/{job_id}
```

Auth via query: `?token=<APP_API_TOKEN>` (or sub-protocol `bearer.<APP_API_TOKEN>`).

Server push:

```jsonc
{"type":"metric","step":120,"loss":1.832,"lr":1.95e-4,"grad_norm":0.78,"throughput_tps":1340,"ts":"2026-05-01T08:00:00Z"}
{"type":"log","level":"info","message":"saved checkpoint to ..."}
{"type":"status","status":"running","current_step":120,"total_steps":600}
{"type":"eval","step":150,"eval_loss":1.71}
{"type":"done","adapter_id":42}
{"type":"error","message":"CUDA OOM"}
```

## Standard error format

```jsonc
{
  "error": {
    "code": "DATASET_VALIDATION_FAILED",
    "message": "row 12 missing field 'output'",
    "details": {"row": 12, "field": "output"}
  }
}
```

Status codes: `400` invalid input, `401` missing token, `403` wrong token, `404` not found, `409` state conflict, `422` validation, `500` server error.
