> [🇻🇳 Tiếng Việt](../01_requirements.md) · 🇬🇧 **English** (this page)

# Requirements — LLM Fine-tuning Platform

## 1. Goals

A fine-tuning platform for Qwen2.5 (1.5B / 3B) that lets users:
- Manage instruction datasets through a web UI.
- Run QLoRA fine-tuning with real-time progress monitoring.
- Register, compare, and export LoRA adapters / checkpoints.
- Test inference with fine-tuned models directly in the web UI.

## 2. Scope

### In scope
- Supervised fine-tuning (SFT) with 4-bit QLoRA.
- Two backbones: `Qwen/Qwen2.5-1.5B-Instruct`, `Qwen/Qwen2.5-3B-Instruct`.
- Data formats: Alpaca, ShareGPT, ChatML, free-form JSONL (with mapping).
- Web UI (dark theme) + REST API + WebSocket for metrics.

### Out of scope (this phase)
- Pretraining from scratch, RLHF/DPO/PPO (extension targets).
- Distributed multi-node training; first version focuses on single-GPU / CPU debug.
- Multi-tenant with complex RBAC; simple API token only.

## 3. Functional requirements

### 3.1 Data management (FR-DATA)
| ID | Description | Priority |
|----|-------------|----------|
| FR-DATA-01 | Upload JSON/JSONL/CSV via UI or API | High |
| FR-DATA-02 | Schema validation per format (Alpaca/ShareGPT/ChatML) | High |
| FR-DATA-03 | Show stats: sample count, token length, distribution | High |
| FR-DATA-04 | Sample preview, keyword filter | Medium |
| FR-DATA-05 | Train/eval split with custom ratio | High |
| FR-DATA-06 | Pre-tokenize with target tokenizer, cache result | High |
| FR-DATA-07 | Deduplicate, filter by min/max length | Medium |
| FR-DATA-08 | Export processed dataset to disk (Arrow/Parquet) | Medium |

### 3.2 Training (FR-TRAIN)
| ID | Description | Priority |
|----|-------------|----------|
| FR-TRAIN-01 | Create training job from UI/API with YAML config | High |
| FR-TRAIN-02 | Choose backbone Qwen2.5-1.5B / 3B | High |
| FR-TRAIN-03 | Configure LoRA (r, alpha, dropout, target_modules) | High |
| FR-TRAIN-04 | Configure hyperparameters (lr, batch, epochs, scheduler, warmup, weight_decay) | High |
| FR-TRAIN-05 | Toggle 4-bit quantization, gradient checkpointing, packing | High |
| FR-TRAIN-06 | Background job execution without blocking API; simple queue | High |
| FR-TRAIN-07 | Cancel running job (graceful) | High |
| FR-TRAIN-08 | Resume from latest checkpoint | Medium |
| FR-TRAIN-09 | Auto-save checkpoint every N steps | High |
| FR-TRAIN-10 | Periodic eval on validation set | High |

### 3.3 Monitoring (FR-MON)
| ID | Description | Priority |
|----|-------------|----------|
| FR-MON-01 | Stream loss/lr/grad_norm/throughput via WebSocket | High |
| FR-MON-02 | Real-time charts (line) | High |
| FR-MON-03 | Stream stdout/stderr logs via WebSocket | High |
| FR-MON-04 | Show GPU/CPU/RAM utilization | Medium |
| FR-MON-05 | Job history with replay-able metrics | High |

### 3.4 Models (FR-MODEL)
| ID | Description | Priority |
|----|-------------|----------|
| FR-MODEL-01 | List fine-tuned adapters | High |
| FR-MODEL-02 | Show metadata: backbone, dataset, metrics, size | High |
| FR-MODEL-03 | Inference test on UI (chat box) | High |
| FR-MODEL-04 | Merge adapter into base, export safetensors | Medium |
| FR-MODEL-05 | Delete / archive adapter | Medium |

### 3.5 System (FR-SYS)
| ID | Description | Priority |
|----|-------------|----------|
| FR-SYS-01 | API token authentication | High |
| FR-SYS-02 | Show hardware / driver info | Medium |
| FR-SYS-03 | Configure HF cache directory, HF token | High |

## 4. Non-functional requirements

### Performance
- API list endpoints < 200 ms with ≤ 10k records.
- WebSocket log push latency < 500 ms.
- Tokenize 10k samples in ≤ 30 s on Apple M-series / modern x86.

### Extensibility
- Clear `services/` separation so the queue can be swapped to Celery/Redis later.
- Pluggable trainers: add DPO/ORPO by adding a new trainer module without touching core.

### Security
- API token required for all endpoints except `/health`.
- Token hashed in DB; raw tokens never logged.
- Whitelisted MIME types and upload size cap (default 200 MB).

### Observability
- Structured JSON logging.
- Each request has a request-id; each job has a job-id, both injected into all logs.

### Operability
- Backend runs on macOS (MPS), Linux (CUDA), CPU-only (debug).
- Frontend builds to static files, deployable via Nginx or any static host.

### Compatibility
- Python 3.10+ (3.10/3.11/3.12 verified).
- Node 18+.
- Browsers: latest Chrome/Edge/Firefox/Safari.

## 5. Personas

- **ML Engineer**: needs to fine-tune fast, monitor metrics, export adapters for serving.
- **Data Curator**: needs to ingest/clean data, inspect token distribution.
- **Product Engineer**: prompt-tests adapters; doesn't care about training internals.

## 6. Acceptance criteria

1. Upload a 1k Alpaca dataset → preview → split → tokenize without errors.
2. Run a 50-step QLoRA fine-tune on Qwen2.5-1.5B with that dataset; loss must decrease.
3. Web UI shows real-time loss chart and streaming logs.
4. After job completes, you can chat with the adapter from the Models page.
5. All `/docs` are present and complete.
