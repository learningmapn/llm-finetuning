# LLM Fine-tuning Platform — Qwen2.5

> [🇻🇳 Tiếng Việt](README.md) · 🇬🇧 **English**

End-to-end LLM fine-tuning platform for Qwen2.5 (1.5B / 3B) with QLoRA, plus a bilingual (VI/EN) dark-theme web UI for data management, training monitoring, and model evaluation.
Note: Recommend using a server with GPU for training job. Learn more about LLM or support us at learningmap.net

## Key features

- **Full pipeline**: ingest → validate → preprocess → tokenize → train (QLoRA) → eval → export.
- **Dark-theme web UI** with **VI/EN bilingual toggle** in the top bar: dashboard, dataset manager, training console, model registry, real-time logs/metrics over WebSocket.
- **FastAPI backend**: REST + WebSocket, SQLite (dev) / PostgreSQL (prod-ready), background workers.
- **Training engine**: HuggingFace Transformers + PEFT + TRL, supports 4-bit QLoRA, gradient checkpointing, packing.
- **Data formats**: Alpaca, ShareGPT, ChatML, free-form JSONL with schema validator.
- **Tracking**: loss/lr/grad_norm/throughput, eval metrics (perplexity, BLEU/ROUGE optional), checkpoint manager.

## Project structure

```
LLMFinetuning/
├── backend/              # FastAPI + training engine
│   └── app/{api,core,data,training,services,models,schemas,db,websocket,utils}
├── frontend/             # React + Vite + Tailwind (dark + VI/EN i18n)
│   └── src/{pages,components,contexts,hooks,services,i18n}
├── configs/              # YAML training configs
├── data/                 # raw/processed/samples
├── outputs/              # checkpoints/adapters/logs
├── scripts/              # CLI tools (smoke_pipeline, train_cli, check_env)
└── docs/                 # docs (VI default, EN under docs/en/)
```

## Quick start

> ⚠️ The training stack requires **Python 3.12** (also supports 3.10/3.11). PyTorch doesn't yet support 3.13/3.14.

```bash
# 0. (If you don't have it) install Python 3.12
brew install python@3.12              # macOS
# Ubuntu: sudo apt install python3.12 python3.12-venv python3.12-dev

# 1. Create venv and install dependencies
cd backend
python3.12 -m venv .venv
source .venv/bin/activate              # Windows: .venv\Scripts\activate

# Upgrade pip
pip install --upgrade pip

# Install all dependencies
pip install -r requirements.txt

# 2. Init DB and run backend
cp .env.example .env                   # change APP_API_TOKEN
python -m app.db.init_db
uvicorn app.main:app --reload --port 8000

# 3. Run frontend (separate terminal)
cd frontend
npm install
npm run dev   # http://localhost:5173
```

Next time, just `source backend/.venv/bin/activate` and run steps 2/3 again.

**Alternative (Conda):** see [docs/en/03_installation.md §3](docs/en/03_installation.md). If you see `Could not find a version that satisfies torch>=...`, your Python is too new or arch is wrong — check section 9 of the same file.

## Documentation

| Document | 🇻🇳 Tiếng Việt | 🇬🇧 English |
|---|---|---|
| Functional & non-functional requirements | [docs/01_requirements.md](docs/01_requirements.md) | [docs/en/01_requirements.md](docs/en/01_requirements.md) |
| System architecture & component diagram | [docs/02_architecture.md](docs/02_architecture.md) | [docs/en/02_architecture.md](docs/en/02_architecture.md) |
| Installation guide | [docs/03_installation.md](docs/03_installation.md) | [docs/en/03_installation.md](docs/en/03_installation.md) |
| Web UI user guide | [docs/04_user_guide.md](docs/04_user_guide.md) | [docs/en/04_user_guide.md](docs/en/04_user_guide.md) |
| REST + WebSocket API | [docs/05_api_reference.md](docs/05_api_reference.md) | [docs/en/05_api_reference.md](docs/en/05_api_reference.md) |
| QLoRA & hyperparameter guide | [docs/06_training_guide.md](docs/06_training_guide.md) | [docs/en/06_training_guide.md](docs/en/06_training_guide.md) |
| **Terminal training** (server transfer) | [docs/07_terminal_training.md](docs/07_terminal_training.md) | [docs/en/07_terminal_training.md](docs/en/07_terminal_training.md) |

## Sample datasets

| Dataset | Samples | Language | Config |
|---|---|---|---|
| `data/samples/alpaca_vi_mini.json` | 50 | 🇻🇳 Vietnamese | [`configs/qwen15b_vi.yaml`](configs/qwen15b_vi.yaml) |
| `data/samples/alpaca_en_mini.json` | 50 | 🇬🇧 English | [`configs/qwen15b_en.yaml`](configs/qwen15b_en.yaml) |
| `data/samples/alpaca_bilingual_mini.json` | 100 | VI + EN interleaved | [`configs/qwen15b_bilingual.yaml`](configs/qwen15b_bilingual.yaml) |

See [data/samples/README.md](data/samples/README.md) for why **keeping them separate** is usually better for smoke testing, and when to prefer the bilingual version.

```bash
# Regenerate the bilingual dataset (interleave VI/EN)
python scripts/make_bilingual.py

# Quick fine-tune on each dataset
python scripts/train_cli.py configs/qwen15b_vi.yaml --max-steps 50
python scripts/train_cli.py configs/qwen15b_en.yaml --max-steps 50
python scripts/train_cli.py configs/qwen15b_bilingual.yaml --max-steps 50
```

## License

MIT
