> 🇻🇳 **Tiếng Việt** (bản này) · [🇬🇧 English](en/02_architecture.md)

# Tài liệu kiến trúc

## 1. Tổng quan

Hệ thống gồm 3 lớp: **Frontend (React)**, **Backend (FastAPI)**, **Training Engine (HuggingFace)**. SQLite làm metadata store ở môi trường dev (có thể đổi sang Postgres). Background jobs chạy trong cùng process bằng `asyncio` + `concurrent.futures.ProcessPoolExecutor` để cô lập GPU memory.

```
┌──────────────────────────┐        WebSocket         ┌───────────────────┐
│  Frontend  (React+Vite)  │ ───────────────────────▶ │                   │
│  Tailwind dark theme     │ ◀─────── REST ─────────  │  Backend FastAPI  │
└──────────────────────────┘                          │   ┌─────────────┐ │
                                                      │   │  Services   │ │
                                                      │   ├─────────────┤ │
                                                      │   │  Datasets   │ │
                                                      │   │  Training   │ │
                                                      │   │  Models     │ │
                                                      │   │  Monitoring │ │
                                                      │   └──────┬──────┘ │
                                                      │          │        │
                                                      │   ┌──────┴──────┐ │
                                                      │   │   SQLite    │ │
                                                      │   └─────────────┘ │
                                                      │          │        │
                                                      │   ┌──────┴──────┐ │
                                                      │   │  Job Queue  │ │
                                                      │   │ (in-proc)   │ │
                                                      │   └──────┬──────┘ │
                                                      └──────────┼────────┘
                                                                 │  spawn
                                                       ┌─────────▼─────────┐
                                                       │  Training Worker  │
                                                       │  (HF + PEFT+TRL)  │
                                                       │  - QLoRA 4-bit    │
                                                       │  - Callbacks      │
                                                       └─────────┬─────────┘
                                                                 │ writes
                                                       ┌─────────▼─────────┐
                                                       │  outputs/         │
                                                       │  ├─ checkpoints/  │
                                                       │  ├─ adapters/     │
                                                       │  └─ logs/         │
                                                       └───────────────────┘
```

## 2. Backend modules

### 2.1 `app/core`
- `config.py` — Pydantic settings (env, paths, model defaults).
- `logging.py` — JSON logger + request-id middleware.
- `security.py` — API token verification.

### 2.2 `app/db`
- `session.py` — SQLAlchemy engine/session (sync + async).
- `init_db.py` — tạo schema lần đầu.

### 2.3 `app/models` (SQLAlchemy)
- `Dataset` — metadata + đường dẫn raw/processed.
- `DatasetVersion` — phiên bản đã xử lý kèm tokenizer hash.
- `TrainingJob` — config snapshot, trạng thái (queued/running/done/failed/cancelled).
- `TrainingMetric` — point-in-time metrics (step, loss, lr, grad_norm, eval_loss…).
- `Adapter` — adapter LoRA đã train (link tới job, base_model, path).

### 2.4 `app/schemas`
Pydantic v2 cho request/response. Tách `*Create`, `*Read`, `*Update`.

### 2.5 `app/services`
- `dataset_service.py` — CRUD dataset, validate, tokenize.
- `training_service.py` — tạo/dispatch job, ghi metrics.
- `model_service.py` — registry adapter, inference helper.
- `job_queue.py` — đơn giản: 1 worker process, queue async.

### 2.6 `app/training`
- `pipeline.py` — entrypoint của worker (load model → train → save).
- `config.py` — dataclass chuẩn hóa hyperparameters.
- `callbacks.py` — callback đẩy metrics ra IPC pipe → service ghi DB + WS broadcast.
- `data_collator.py` — collator cho instruction tuning.
- `trainers/sft.py` — wrapper TRL `SFTTrainer` (mặc định).

### 2.7 `app/data`
- `loaders.py` — đọc JSON/JSONL/CSV.
- `validators.py` — xác minh schema theo `format`.
- `formatters.py` — chuyển về ChatML chuẩn.
- `tokenizer.py` — tokenize streaming, packing.
- `stats.py` — thống kê độ dài, vocab coverage.

### 2.8 `app/api` (routers)
- `health.py`, `auth.py`, `datasets.py`, `training.py`, `models.py`, `monitoring.py`.

### 2.9 `app/websocket`
- `manager.py` — connection manager group theo `job_id`.
- `routes.py` — endpoint `/ws/jobs/{job_id}`.

## 3. Luồng dữ liệu chính

### 3.1 Upload + xử lý dataset
```
UI ── POST /datasets ──► services.dataset_service
                         ├─ lưu file vào data/raw/<id>/
                         ├─ data.loaders.read(...)
                         ├─ data.validators.check(format)
                         ├─ data.formatters.to_chatml(...)
                         ├─ data.stats.summarize(...)
                         └─ DB.insert(Dataset)
```

### 3.2 Tạo training job
```
UI ── POST /training ──► services.training_service.create
                         ├─ Snapshot config + dataset version
                         ├─ DB.insert(TrainingJob, status=queued)
                         └─ job_queue.enqueue(job_id)

job_queue worker ──► training.pipeline.run(job_id)
                     ├─ load tokenizer + model (4-bit)
                     ├─ apply LoRA
                     ├─ build dataset từ DatasetVersion
                     ├─ SFTTrainer.train()
                     │    └─ MetricsCallback → IPC → service.write_metric → WS broadcast
                     ├─ save adapter → outputs/adapters/<job_id>/
                     └─ DB.update(TrainingJob.status=done, adapter_id)
```

### 3.3 WebSocket metrics
```
Client ── ws://.../ws/jobs/{id} ──► manager.connect(job_id, socket)
Worker → metric event → service → manager.broadcast(job_id, payload)
```

## 4. Frontend kiến trúc

```
src/
├── pages/
│   ├── DashboardPage.jsx
│   ├── DatasetsPage.jsx
│   ├── DatasetDetailPage.jsx
│   ├── TrainingPage.jsx
│   ├── TrainingDetailPage.jsx
│   ├── ModelsPage.jsx
│   └── PlaygroundPage.jsx
├── components/        (Sidebar, Topbar, MetricChart, LogStream, FileDrop, Cards, Tables)
├── hooks/             (useApi, useWebSocket, useJobMetrics)
├── services/api.js    (fetch wrapper)
├── contexts/          (AuthContext, ThemeContext)
└── App.jsx, main.jsx
```

State đơn giản dùng React Context + hook tự viết (không cần Redux). Real-time charts bằng Recharts + buffer ring để không re-render toàn bộ.

## 5. Thiết kế dữ liệu (DB schema)

```sql
datasets(id, name, format, source_path, num_samples, num_tokens,
         created_at, updated_at, status, notes)

dataset_versions(id, dataset_id, tokenizer_id, max_length,
                 train_path, eval_path, num_train, num_eval, created_at)

training_jobs(id, name, base_model, dataset_version_id,
              config_json, status, started_at, finished_at,
              error_message, current_step, total_steps,
              latest_loss, eval_loss, adapter_id)

training_metrics(id, job_id, step, ts, loss, lr,
                 grad_norm, throughput, gpu_mem, eval_loss)

adapters(id, job_id, base_model, path, size_bytes,
         eval_loss, created_at, archived)
```

## 6. Quyết định kỹ thuật

- **TRL `SFTTrainer`** thay vì viết loop từ đầu: chuẩn hóa, hỗ trợ packing, EOS handling tốt cho Qwen.
- **PEFT LoRA + bitsandbytes 4-bit (NF4)** cho memory-efficient. Trên macOS MPS: fallback fp16 không quantize.
- **In-process job queue** để giữ stack đơn giản. `ProcessPoolExecutor(max_workers=1)` đảm bảo GPU memory được giải phóng khi job kết thúc.
- **SQLite (dev) / Postgres (prod)** qua biến `DATABASE_URL`.
- **WebSocket broadcast** dùng `asyncio.Queue` + IPC pipe để worker process push metrics về parent mà không phụ thuộc DB write thành công.
- **Dark theme**: Tailwind + tokens tự định nghĩa (`bg-slate-950`, accent `indigo-500`/`violet-500`), không dùng third-party UI kit để giữ bundle nhẹ.

## 7. Khả năng mở rộng

| Tình huống | Hướng mở rộng |
|---|---|
| Thêm DPO/ORPO | Tạo `trainers/dpo.py`, đăng ký trong factory `get_trainer(kind)` |
| Distributed training | Đóng gói pipeline thành CLI và gọi qua `accelerate launch` |
| Multi-tenant | Thêm bảng `users`, `projects`; gắn FK; middleware filter by tenant |
| Queue mạnh | Thay `job_queue.py` bằng Celery + Redis, giữ nguyên service interface |
| Object storage | Trừu tượng `Storage` interface (Local/S3) thay cho path cứng |
