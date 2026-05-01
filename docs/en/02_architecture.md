> [🇻🇳 Tiếng Việt](../02_architecture.md) · 🇬🇧 **English** (this page)

# Architecture

## 1. Overview

The system has three layers: **Frontend (React)**, **Backend (FastAPI)**, **Training Engine (HuggingFace)**. SQLite serves as the metadata store in development (replaceable with Postgres). Background jobs run in the same process via `asyncio` + `concurrent.futures.ProcessPoolExecutor`, isolated from the API to keep GPU memory clean.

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
- `session.py` — SQLAlchemy engine/session.
- `init_db.py` — first-time schema bootstrap.

### 2.3 `app/models` (SQLAlchemy)
- `Dataset` — metadata + raw/processed paths.
- `DatasetVersion` — processed version with tokenizer hash.
- `TrainingJob` — config snapshot, status (queued/running/done/failed/cancelled).
- `TrainingMetric` — point-in-time metrics (step, loss, lr, grad_norm, eval_loss…).
- `Adapter` — registered LoRA adapter (linked to job, base_model, path).

### 2.4 `app/schemas`
Pydantic v2 for request/response. Separate `*Create`, `*Read`, `*Update`.

### 2.5 `app/services`
- `dataset_service.py` — dataset CRUD, validate, tokenize.
- `training_service.py` — create/dispatch jobs, write metrics.
- `model_service.py` — adapter registry, inference helper.
- `job_queue.py` — minimal: 1 worker process, async queue.

### 2.6 `app/training`
- `pipeline.py` — worker entry point (load model → train → save).
- `config.py` — dataclass-normalized hyperparameters.
- `callbacks.py` — callback that pushes metrics through an IPC pipe → service writes DB + WS broadcast.
- `data_collator.py` — instruction tuning collator.
- `trainers/sft.py` — TRL `SFTTrainer` wrapper (default).

### 2.7 `app/data`
- `loaders.py` — read JSON/JSONL/CSV.
- `validators.py` — schema check per `format`.
- `formatters.py` — convert to canonical ChatML.
- `tokenizer.py` — streaming tokenize, packing.
- `stats.py` — length stats, vocab coverage.

### 2.8 `app/api` (routers)
- `health.py`, `auth.py`, `datasets.py`, `training.py`, `models.py`, `monitoring.py`.

### 2.9 `app/websocket`
- `manager.py` — connection manager grouped by `job_id`.
- `routes.py` — endpoint `/ws/jobs/{job_id}`.

## 3. Main data flows

### 3.1 Upload + process dataset
```
UI ── POST /datasets ──► services.dataset_service
                         ├─ save file to data/raw/<id>/
                         ├─ data.loaders.read(...)
                         ├─ data.validators.check(format)
                         ├─ data.formatters.to_chatml(...)
                         ├─ data.stats.summarize(...)
                         └─ DB.insert(Dataset)
```

### 3.2 Create training job
```
UI ── POST /training ──► services.training_service.create
                         ├─ snapshot config + dataset version
                         ├─ DB.insert(TrainingJob, status=queued)
                         └─ job_queue.enqueue(job_id)

job_queue worker ──► training.pipeline.run(job_id)
                     ├─ load tokenizer + model (4-bit)
                     ├─ apply LoRA
                     ├─ build dataset from DatasetVersion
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

## 4. Frontend architecture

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
├── contexts/          (AuthContext, LanguageContext)
├── i18n/translations.js (VI/EN dictionary)
└── App.jsx, main.jsx
```

State uses React Context + custom hooks (no Redux). Real-time charts via Recharts with a ring buffer to avoid full re-render.

## 5. Data design (DB schema)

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

## 6. Technical decisions

- **TRL `SFTTrainer`** instead of writing a loop from scratch: standardized, supports packing, handles EOS for Qwen well.
- **PEFT LoRA + bitsandbytes 4-bit (NF4)** for memory efficiency. On macOS MPS: fall back to fp16/fp32 without quantization.
- **In-process job queue** keeps the stack simple. `ProcessPoolExecutor(max_workers=1)` ensures GPU memory is released when a job ends.
- **SQLite (dev) / Postgres (prod)** via `DATABASE_URL`.
- **WebSocket broadcast** uses `asyncio.Queue` + IPC pipe so worker can push metrics to parent without depending on DB write success.
- **Dark theme**: Tailwind with a custom palette (`bg-slate-950`, accent `indigo-500`/`violet-500`); no third-party UI kit to keep bundle small.

## 7. Extensibility

| Scenario | Direction |
|---|---|
| Add DPO/ORPO | Create `trainers/dpo.py`, register in `get_trainer(kind)` factory |
| Distributed training | Wrap pipeline as CLI and launch via `accelerate launch` |
| Multi-tenant | Add `users`, `projects` tables; add FK; tenant-aware filter middleware |
| Heavier queue | Replace `job_queue.py` with Celery + Redis, keep service interface |
| Object storage | Abstract `Storage` interface (Local/S3) instead of hard paths |
