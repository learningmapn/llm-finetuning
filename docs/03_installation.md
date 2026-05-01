> 🇻🇳 **Tiếng Việt** (bản này) · [🇬🇧 English](en/03_installation.md)

# Tài liệu cài đặt

## 1. Yêu cầu hệ thống

| Thành phần | Tối thiểu | Khuyến nghị |
|---|---|---|
| OS | macOS 13+, Linux x86_64, Windows 11 + WSL2 | Ubuntu 22.04 |
| **Python** | **3.10** | **3.12** ⭐ |
| Node | 18 | 20 LTS |
| RAM | 16 GB (Qwen 1.5B) | 32 GB+ |
| GPU | Không bắt buộc (CPU debug) | NVIDIA ≥ 12 GB VRAM |
| Đĩa | 30 GB | 100 GB SSD |

> ⚠️ **PyTorch chưa hỗ trợ Python 3.13 / 3.14**. Bắt buộc dùng **3.10 / 3.11 / 3.12**. Tài liệu này dùng **Python 3.12** — phiên bản ổn định mới nhất tương thích với toàn bộ stack ML (`torch ≥ 2.2`, `transformers ≥ 4.40`, `peft`, `trl`).

## 2. Cài đặt backend bằng venv (khuyến nghị)

### 2.1 (Nếu cần) cài Python 3.12

**macOS** — qua Homebrew:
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

**Windows**: tải installer chính thức từ <https://www.python.org/downloads/release/python-3120/>, tích "Add to PATH".

**Cross-platform** (qua `pyenv`):
```bash
pyenv install 3.12.7
pyenv local 3.12.7
```

Verify:
```bash
python3.12 --version       # Python 3.12.x
```

### 2.2 Tạo venv và cài dependencies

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
python --version                     # phải là 3.12.x
python -c "import torch; print(torch.__version__)"
```

> Nếu chỉ muốn dùng UI quản lý dataset, **không train**: dùng `pip install -r requirements-base.txt` (không kèm torch).

### 2.3 Biến môi trường

Tạo `backend/.env` (sao chép từ `.env.example`):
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

### 2.4 Khởi tạo DB & chạy backend

```bash
# Đảm bảo venv đang active (xem dấu (.venv) trong prompt)
source .venv/bin/activate            # nếu chưa active

python -m app.db.init_db
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Health: <http://localhost:8000/health>

## 3. (Thay thế) Cài đặt bằng Conda

Nếu bạn thích quản lý Python qua conda thay vì venv hệ thống:

```bash
# Một lần — cài Miniforge
brew install --cask miniforge        # macOS
# Linux: curl -L -O https://github.com/conda-forge/miniforge/releases/latest/download/Miniforge3-Linux-x86_64.sh && bash Miniforge3-Linux-x86_64.sh
conda init zsh && exec $SHELL

# Tạo env
conda env create -f environment.yml  # tạo env 'llmft' với Python 3.12 + pip deps
conda activate llmft
```

File [environment.yml](../environment.yml) tự gọi `pip install -r backend/requirements.txt` ở cuối.

## 4. Cài đặt frontend

```bash
cd frontend
npm install
cp .env.example .env
npm run dev                 # http://localhost:5173
```

Build production: `npm run build` (output ở `dist/`).

## 5. Kiểm tra cài đặt

```bash
# (venv đã active)

# Kiểm tra môi trường
python scripts/check_env.py

# Smoke test data pipeline (không cần torch)
python scripts/smoke_pipeline.py

# Smoke test API (cần backend đang chạy)
curl -H "Authorization: Bearer $APP_API_TOKEN" http://localhost:8000/api/v1/system/info

# Smoke test fine-tune nhanh (cần torch + transformers)
python scripts/train_cli.py configs/qwen15b_vi.yaml --max-steps 5
```

## 6. Cài đặt cho training thực tế

### 6.1 NVIDIA GPU (Linux/Windows-WSL)

```bash
nvidia-smi                                # CUDA driver ≥ 12.1
pip install bitsandbytes>=0.43.0
# pip install flash-attn --no-build-isolation   # tuỳ chọn, build từ source
```

Bật QLoRA 4-bit:
```env
ENABLE_4BIT=true
```

### 6.2 Apple Silicon (M1/M2/M3)

- KHÔNG cài `bitsandbytes`, KHÔNG bật `ENABLE_4BIT`.
- Hệ thống tự fallback fp16/fp32 trên MPS.
- Đặt `TORCH_DEVICE=mps` nếu muốn ép.
- Với model 3B: hạ `per_device_train_batch_size=1`, `max_seq_length≤1024`.

### 6.3 CPU only

- Chỉ để debug pipeline với vài step.
- Tắt `bf16/fp16`, bật `gradient_checkpointing`.

## 7. Triển khai sản xuất (gợi ý)

```
[Nginx] ──► /api/* ──► uvicorn (FastAPI) — systemd service
        └─► /     ──► dist/ (frontend build)
```

Trong systemd unit, gọi đúng python của venv:
```
ExecStart=/path/to/LLMFinetuning/backend/.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000
```

## 8. Quản lý venv

| Thao tác | Lệnh |
|---|---|
| Activate | `source backend/.venv/bin/activate` (Linux/macOS), `backend\.venv\Scripts\activate` (Windows) |
| Deactivate | `deactivate` |
| Xoá venv | `rm -rf backend/.venv` |
| Update deps | `pip install -r backend/requirements.txt --upgrade` |
| Lock chính xác versions hiện tại | `pip freeze > backend/requirements.lock.txt` |
| Cài lại từ lock | `pip install -r backend/requirements.lock.txt` |

## 9. Gỡ rối thường gặp

### 9.1 `Could not find a version that satisfies the requirement torch>=...`

**Nguyên nhân**: Python hoặc kiến trúc không có torch wheel tương ứng.

Chẩn đoán nhanh — chạy trong venv đã active:
```bash
python -c "import sys, platform; print('Python:', sys.version.split()[0]); print('Arch:', platform.machine())"
```

| Kết quả | Trường hợp | Cách xử lý |
|---|---|---|
| Python 3.13 / 3.14 | Python quá mới | Tạo lại venv với `python3.12 -m venv .venv` |
| Arch `x86_64` trên Mac ARM | Python là **bản x86** chạy qua Rosetta | Cài Python 3.12 native arm64 (mục 9.2) |
| Arch `arm64` mà vẫn lỗi | Lock file cũ / cache pip | `pip cache purge` rồi cài lại |
| Linux/Windows | Mạng kém | `pip install --index-url https://pypi.org/simple/ -r requirements.txt` |

> Requirements pin `torch>=2.2.0` nên hệ thống tự chọn version phù hợp với platform — Mac x86 cũ sẽ lấy `2.2.x`, các nơi khác lấy mới hơn.

### 9.2 Python x86_64 trên Mac Apple Silicon

```bash
# 1. Gỡ Python x86 (nếu cài qua brew)
arch -x86_64 brew uninstall python@3.12 2>/dev/null

# 2. Cài lại bản native arm64
brew install python@3.12
which python3.12               # /opt/homebrew/bin/python3.12 (đường dẫn arm64)

# 3. Tạo lại venv
cd backend
rm -rf .venv
python3.12 -m venv .venv
source .venv/bin/activate
python -c "import platform; print(platform.machine())"   # phải là 'arm64'
pip install --upgrade pip
pip install -r requirements.txt
```

### 9.3 Các lỗi khác

| Vấn đề | Cách xử lý |
|---|---|
| `OSError: ... bitsandbytes` trên macOS | Tắt 4-bit (`ENABLE_4BIT=false`) hoặc bỏ `bitsandbytes` khỏi requirements |
| `CUDA OOM` | Giảm batch, bật `gradient_checkpointing`, giảm `max_seq_length` |
| Frontend 401 | Sai `APP_API_TOKEN`; kiểm tra `.env` của backend |
| WebSocket không stream | Reverse proxy chưa bật `Upgrade` header (xem cấu hình Nginx) |
| `subprocess-exited-with-error` build sentencepiece | Cài thêm: macOS `brew install cmake pkg-config`, Ubuntu `sudo apt install build-essential cmake pkg-config` |
| pip cài chậm/treo | Đặt `PIP_INDEX_URL=https://pypi.org/simple/` hoặc dùng mirror |
| `command not found: python3.12` | Đã cài đúng Python 3.12 chưa? Kiểm tra `which python3.12` hoặc cài lại theo §2.1 |
