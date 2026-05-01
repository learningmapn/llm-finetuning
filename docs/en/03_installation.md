> [🇻🇳 Tiếng Việt](../03_installation.md) · 🇬🇧 **English** (this page)

# Installation guide

## 1. System requirements

| Component | Minimum | Recommended |
|---|---|---|
| OS | macOS 13+, Linux x86_64, Windows 11 + WSL2 | Ubuntu 22.04 |
| **Python** | **3.10** | **3.12** ⭐ |
| Node | 18 | 20 LTS |
| RAM | 16 GB (Qwen 1.5B) | 32 GB+ |
| GPU | optional (CPU debug) | NVIDIA ≥ 12 GB VRAM |
| Disk | 30 GB | 100 GB SSD |

> ⚠️ **PyTorch does not yet support Python 3.13 / 3.14**. Use **3.10 / 3.11 / 3.12**. This guide uses **Python 3.12** — the latest stable version compatible with the full ML stack (`torch ≥ 2.2`, `transformers ≥ 4.40`, `peft`, `trl`).

## 2. Backend install via venv (recommended)

### 2.1 (If needed) install Python 3.12

**macOS** — via Homebrew:
```bash
brew install python@3.12
which python3.12           # /opt/homebrew/bin/python3.12 (Apple Silicon)
```

**Ubuntu/Debian**:
```bash
sudo add-apt-repository ppa:deadsnakes/ppa
sudo apt update
sudo apt install python3.12 python3.12-venv python3.12-dev
```

**Windows**: download the official installer from <https://www.python.org/downloads/release/python-3120/>, check "Add to PATH".

**Cross-platform** (via `pyenv`):
```bash
pyenv install 3.12.7
pyenv local 3.12.7
```

Verify:
```bash
python3.12 --version       # Python 3.12.x
```

### 2.2 Create venv and install dependencies

```bash
cd backend

python3.12 -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate

# Upgrade pip
pip install --upgrade pip

# Install all dependencies
pip install -r requirements.txt
```

Verify:
```bash
python --version                     # must be 3.12.x
python -c "import torch; print(torch.__version__)"
```

> If you only want the UI for dataset management, **without training**: use `pip install -r requirements-base.txt` (no torch).

### 2.3 Environment variables

Create `backend/.env` (copy from `.env.example`):
```env
APP_API_TOKEN=change-me-please
HF_HOME=./hf_cache
DATABASE_URL=sqlite:///./llmft.db
DATA_DIR=../data
OUTPUTS_DIR=../outputs
LOG_LEVEL=INFO
DEFAULT_BASE_MODEL=Qwen/Qwen2.5-1.5B-Instruct
HUGGINGFACE_HUB_TOKEN=
TORCH_DEVICE=auto      # auto|cuda|mps|cpu
ENABLE_4BIT=auto       # auto|true|false
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
MAX_UPLOAD_MB=200
```

### 2.4 Init DB & run backend

```bash
# Make sure venv is active (look for (.venv) in your prompt)
source .venv/bin/activate            # if not active

python -m app.db.init_db
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Health: <http://localhost:8000/health>

## 3. (Alternative) Conda install

If you prefer managing Python via conda instead of system venv:

```bash
# One-time — install Miniforge
brew install --cask miniforge        # macOS
# Linux: curl -L -O https://github.com/conda-forge/miniforge/releases/latest/download/Miniforge3-Linux-x86_64.sh && bash Miniforge3-Linux-x86_64.sh
conda init zsh && exec $SHELL

# Create env
conda env create -f environment.yml  # creates 'llmft' with Python 3.12 + pip deps
conda activate llmft
```

[environment.yml](../../environment.yml) auto-runs `pip install -r backend/requirements.txt` at the end.

## 4. Frontend install

```bash
cd frontend
npm install
cp .env.example .env
npm run dev                 # http://localhost:5173
```

Production build: `npm run build` (output in `dist/`).

## 5. Verify install

```bash
# (venv active)

# Environment check
python scripts/check_env.py

# Smoke test data pipeline (no torch needed)
python scripts/smoke_pipeline.py

# Smoke test API (backend must be running)
curl -H "Authorization: Bearer $APP_API_TOKEN" http://localhost:8000/api/v1/system/info

# Quick fine-tune smoke test (torch + transformers required)
python scripts/train_cli.py configs/qwen15b_vi.yaml --max-steps 5
```

## 6. Real training installs

### 6.1 NVIDIA GPU (Linux/Windows-WSL)

```bash
nvidia-smi                                # CUDA driver ≥ 12.1
pip install bitsandbytes>=0.43.0
# pip install flash-attn --no-build-isolation   # optional, builds from source
```

Enable QLoRA 4-bit:
```env
ENABLE_4BIT=true
```

### 6.2 Apple Silicon (M1/M2/M3)

- Do NOT install `bitsandbytes`, do NOT enable `ENABLE_4BIT`.
- The system falls back to fp16/fp32 on MPS.
- Set `TORCH_DEVICE=mps` to force.
- For 3B model: lower `per_device_train_batch_size=1`, `max_seq_length≤1024`.

### 6.3 CPU only

- Debug pipeline only, with a few steps.
- Disable `bf16/fp16`, enable `gradient_checkpointing`.

## 7. Production deployment (suggested)

```
[Nginx] ──► /api/* ──► uvicorn (FastAPI) — systemd service
        └─► /     ──► dist/ (frontend build)
```

In the systemd unit, point to the venv's python:
```
ExecStart=/path/to/LLMFinetuning/backend/.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000
```

## 8. venv management

| Action | Command |
|---|---|
| Activate | `source backend/.venv/bin/activate` (Linux/macOS), `backend\.venv\Scripts\activate` (Windows) |
| Deactivate | `deactivate` |
| Remove venv | `rm -rf backend/.venv` |
| Update deps | `pip install -r backend/requirements.txt --upgrade` |
| Lock current versions | `pip freeze > backend/requirements.lock.txt` |
| Reinstall from lock | `pip install -r backend/requirements.lock.txt` |

## 9. Troubleshooting

### 9.1 `Could not find a version that satisfies the requirement torch>=...`

**Cause**: the active Python or arch has no torch wheel.

Diagnose — inside the active venv:
```bash
python -c "import sys, platform; print('Python:', sys.version.split()[0]); print('Arch:', platform.machine())"
```

| Result | Case | Fix |
|---|---|---|
| Python 3.13 / 3.14 | Python too new | Recreate venv with `python3.12 -m venv .venv` |
| Arch `x86_64` on Apple Silicon | Python is the **x86 build** running under Rosetta | Install native arm64 Python 3.12 (§9.2) |
| Arch `arm64` and still failing | Stale pip cache | `pip cache purge` and reinstall |
| Linux/Windows | Network issue | `pip install --index-url https://pypi.org/simple/ -r requirements.txt` |

> Requirements pin `torch>=2.2.0` so the system picks a version suitable for your platform — old Mac x86 gets `2.2.x`, others get newer.

### 9.2 x86_64 Python on Apple Silicon

```bash
# 1. Remove x86 Python (if installed via brew)
arch -x86_64 brew uninstall python@3.12 2>/dev/null

# 2. Reinstall arm64 native version
brew install python@3.12
which python3.12               # /opt/homebrew/bin/python3.12 (arm64 path)

# 3. Recreate venv
cd backend
rm -rf .venv
python3.12 -m venv .venv
source .venv/bin/activate
python -c "import platform; print(platform.machine())"   # must print 'arm64'
pip install --upgrade pip
pip install -r requirements.txt
```

### 9.3 Other issues

| Issue | Fix |
|---|---|
| `OSError: ... bitsandbytes` on macOS | Disable 4-bit (`ENABLE_4BIT=false`) or remove `bitsandbytes` from requirements |
| `CUDA OOM` | Lower batch, enable `gradient_checkpointing`, lower `max_seq_length` |
| Frontend 401 | Wrong `APP_API_TOKEN`; check backend `.env` |
| WebSocket not streaming | Reverse proxy missing `Upgrade` header (see Nginx config) |
| `subprocess-exited-with-error` building sentencepiece | macOS `brew install cmake pkg-config`, Ubuntu `sudo apt install build-essential cmake pkg-config` |
| Slow / hanging pip install | Set `PIP_INDEX_URL=https://pypi.org/simple/` or use a mirror |
| `command not found: python3.12` | Did you install Python 3.12? Check `which python3.12` or reinstall via §2.1 |
