> 🇻🇳 **Tiếng Việt** (bản này) · [🇬🇧 English](en/07_terminal_training.md)

# Hướng dẫn training qua terminal (không cần web UI)

Tài liệu này dành cho khi bạn muốn:
- Mang code + dữ liệu sang một server khác (vd. server có GPU mạnh) và chạy fine-tune chỉ qua terminal.
- Chạy training trong tmux/screen suốt nhiều giờ và chỉ kiểm tra log định kỳ.
- Tích hợp vào CI/CD pipeline.

## 1. Những thứ cần mang sang server

Tối thiểu (~vài chục MB, KHÔNG kèm checkpoint/cache):

```
LLMFinetuning/
├── backend/
│   ├── app/                   # 100% backend code (training engine)
│   ├── requirements.txt
│   └── .env.example
├── configs/                   # YAML configs sẵn cho 1.5B / 3B
├── data/samples/              # 3 dataset mẫu hoặc dataset của bạn
└── scripts/
    ├── train_cli.py
    ├── infer_cli.py
    ├── check_env.py
    └── make_bilingual.py
```

KHÔNG cần copy: `frontend/`, `outputs/`, `data/raw/*`, `data/processed/*`, `.venv/`, `node_modules/`, `hf_cache/`, `*.db`.

Cách nhanh nhất:

```bash
# Trên máy nguồn — đóng gói chỉ những gì cần
tar --exclude-from=- -czf llmft-train.tar.gz LLMFinetuning/ <<EOF
LLMFinetuning/frontend
LLMFinetuning/outputs
LLMFinetuning/data/raw
LLMFinetuning/data/processed
LLMFinetuning/backend/.venv
LLMFinetuning/backend/hf_cache
LLMFinetuning/backend/*.db
LLMFinetuning/.git
LLMFinetuning/node_modules
LLMFinetuning/**/__pycache__
EOF

# Hoặc đơn giản hơn nếu đã có git:
cd LLMFinetuning && git archive HEAD -o /tmp/llmft.tar.gz

# Copy sang server
scp llmft-train.tar.gz user@gpu-server:/workspace/

# Trên server — giải nén
ssh user@gpu-server
cd /workspace && tar xzf llmft-train.tar.gz && cd LLMFinetuning
```

## 2. Setup môi trường trên server

### 2.1 Yêu cầu

| Thành phần | Tối thiểu |
|---|---|
| OS | Linux x86_64 (Ubuntu 22.04+) hoặc Windows + WSL2 |
| Python | 3.12 (khuyến nghị) |
| GPU | NVIDIA driver ≥ 535, CUDA 12.1+, ≥ 8 GB VRAM |
| RAM | 32 GB |
| Đĩa | 50 GB (10-15 GB cho HF cache + checkpoint) |

Kiểm tra GPU:
```bash
nvidia-smi          # phải thấy GPU & VRAM
```

### 2.2 Cài Python 3.12 (nếu thiếu)

**Ubuntu/Debian:**
```bash
sudo add-apt-repository ppa:deadsnakes/ppa -y
sudo apt update
sudo apt install -y python3.12 python3.12-venv python3.12-dev build-essential
```

**RHEL/CentOS/Rocky:**
```bash
sudo dnf install -y python3.12 python3.12-devel gcc gcc-c++ make
```

**Hoặc qua pyenv (cross-platform):**
```bash
curl https://pyenv.run | bash
exec $SHELL
pyenv install 3.12.7
pyenv local 3.12.7
```

Verify:
```bash
python3.12 --version       # 3.12.x
```

### 2.3 Tạo venv & cài dependencies

```bash
cd LLMFinetuning/backend

python3.12 -m venv .venv
source .venv/bin/activate

# Upgrade pip
pip install --upgrade pip

# Install all dependencies
pip install -r requirements.txt

# (Linux + CUDA) Cài thêm bitsandbytes để bật QLoRA 4-bit
pip install "bitsandbytes>=0.43.0"
```

Verify:
```bash
python -c "import torch; print(torch.__version__, torch.cuda.is_available(), torch.cuda.device_count())"
# vd: 2.5.1 True 1
```

### 2.4 (Tuỳ chọn) HuggingFace token

Nếu base model là gated (vd. Qwen3 hay Llama 3 sau này) hoặc bạn muốn cache nhanh hơn:

```bash
export HUGGINGFACE_HUB_TOKEN=hf_xxx
# Hoặc tạo .env trong backend/:
cp .env.example .env
$EDITOR .env       # set HUGGINGFACE_HUB_TOKEN, HF_HOME nếu muốn
```

Qwen2.5 1.5B/3B-Instruct là **public** (Apache-2.0), không cần token.

## 3. Chạy training

### 3.1 Smoke test 50 step (~2 phút trên L4 GPU)

```bash
# Vẫn trong backend/ và venv đang active
cd ..                 # về project root
python scripts/train_cli.py configs/qwen15b_vi.yaml --max-steps 50
```

Output sẽ trông như:

```
┌───────────────┐
│  Environment  │
└───────────────┘
  Python:                3.12.7
  torch:                 2.5.1
  device:                cuda
  cuda:                  12.1
  GPU 0:                 NVIDIA L4 · 22.5 GB
  bnb:                   có

┌─────────────────────────┐
│  Dataset preprocessing  │
└─────────────────────────┘
  source:                /workspace/LLMFinetuning/data/samples/alpaca_vi_mini.json
  format:                alpaca
  eval_ratio:            0.1
  processed:             /workspace/LLMFinetuning/data/processed/qwen15b_vi
  samples:               train=45 eval=5

┌──────────────────┐
│  Training plan   │
└──────────────────┘
  name:                  qwen15b-alpaca-vi
  base_model:            Qwen/Qwen2.5-1.5B-Instruct
  ...

┌────────────┐
│  Training  │
└────────────┘
  [info] Tải tokenizer: Qwen/Qwen2.5-1.5B-Instruct
  [info] Tải model Qwen/Qwen2.5-1.5B-Instruct (device=cuda, 4bit=False)
  [info] Apply LoRA adapters...
  status running (0/50)
  step     1  loss=2.3845  lr=0.00e+00  gn=0.842 tp=12.4/s  [   0.5s]
  step     5  loss=1.8210  lr=2.00e-05  gn=0.621 tp=11.8/s  [   2.1s]
  ...
  eval @ step 25: loss=1.3120
  ...

┌───────────┐
│  Summary  │
└───────────┘
  status:                completed
  eval_loss:             0.9821
  adapter_dir:           /workspace/LLMFinetuning/outputs/checkpoints/qwen15b_vi
  elapsed:               118.4s (2.0m)

✓ Training done.

Test inference với adapter:
  python scripts/infer_cli.py /workspace/LLMFinetuning/outputs/checkpoints/qwen15b_vi
```

### 3.2 Training thực

Bỏ `--max-steps`, chạy hết epochs theo config:

```bash
python scripts/train_cli.py configs/qwen15b_vi.yaml
# hoặc 3B + QLoRA 4-bit (cần Linux + CUDA + bitsandbytes)
python scripts/train_cli.py configs/qwen3b_bilingual.yaml
```

### 3.3 Chạy nền với tmux/screen

Training Qwen 3B trên dataset 10k mẫu có thể mất hàng giờ — đừng chạy ngay trong SSH session:

```bash
tmux new -s train
cd /workspace/LLMFinetuning && source backend/.venv/bin/activate
python scripts/train_cli.py configs/qwen3b_bilingual.yaml | tee outputs/logs/run-$(date +%Y%m%d-%H%M).log

# Detach: Ctrl+b d
# Reattach: tmux attach -t train
# Liệt kê: tmux ls
```

Hoặc với `nohup`:
```bash
nohup python scripts/train_cli.py configs/qwen3b_bilingual.yaml > outputs/logs/run.log 2>&1 &
echo $! > outputs/logs/run.pid
tail -f outputs/logs/run.log
# Dừng: kill $(cat outputs/logs/run.pid)
```

## 4. Tham số `train_cli.py`

```
positional:
  config              File YAML config (vd. configs/qwen15b_vi.yaml)

options:
  --output PATH       Override output_dir
  --max-steps N       Override training.max_steps (vd. 50 cho smoke test)
  --skip-process      Bỏ qua preprocessing nếu data/processed/<name>/ đã có
  --dry-run           In plan rồi thoát, không load model
  --hf-token TOKEN    HuggingFace token (override env)
```

`--dry-run` hữu ích khi muốn xác nhận config + dataset trước khi train:

```bash
python scripts/train_cli.py configs/qwen3b_bilingual.yaml --dry-run
# in toàn bộ Environment + Plan rồi thoát
```

## 5. Tuỳ biến training

### 5.1 Sửa hyperparameters

Mở YAML config (vd. `configs/qwen15b_vi.yaml`):

```yaml
training:
  num_train_epochs: 3
  per_device_train_batch_size: 1
  gradient_accumulation_steps: 16    # effective batch = 1 × 16 = 16
  learning_rate: 0.0002
  max_seq_length: 1024
  packing: true
  bf16: true                         # bật khi GPU >= Ampere (RTX 30xx, A100, L4...)
  ...
quantization:
  load_in_4bit: true                 # QLoRA 4-bit, cần bitsandbytes
```

### 5.2 Đổi base model

Chỉ cần đổi `base_model:` trong YAML — bất kỳ HF model nào tương thích AutoModelForCausalLM đều dùng được. Đảm bảo đặt `lora.target_modules` đúng tên layer của model đó.

### 5.3 Dataset của riêng bạn

Format JSON đơn giản nhất (Alpaca):

```json
[
  {"instruction": "...", "input": "(optional)", "output": "..."},
  ...
]
```

Để vào `data/samples/my_dataset.json`, rồi sửa `dataset.source` trong YAML config trỏ tới file đó. Hoặc tạo config mới:

```bash
cp configs/qwen15b_vi.yaml configs/my_run.yaml
sed -i 's|alpaca_vi_mini.json|my_dataset.json|' configs/my_run.yaml
python scripts/train_cli.py configs/my_run.yaml
```

Hỗ trợ format khác: `sharegpt`, `chatml`, `freeform_jsonl` — sửa `dataset.format`.

## 6. Inference với adapter

Sau khi train xong, chat với adapter ngay trong terminal:

```bash
# Mode REPL
python scripts/infer_cli.py outputs/checkpoints/qwen15b_vi

# 1-shot
python scripts/infer_cli.py outputs/checkpoints/qwen15b_vi \
  --prompt "Định nghĩa fine-tuning."

# So sánh trước/sau fine-tune
python scripts/infer_cli.py outputs/checkpoints/qwen15b_vi --no-adapter --prompt "..."
python scripts/infer_cli.py outputs/checkpoints/qwen15b_vi             --prompt "..."

# Tunable sampling
python scripts/infer_cli.py outputs/checkpoints/qwen15b_vi \
  --temperature 0.3 --top-p 0.85 --max-new-tokens 128
```

Trong REPL:
- `/reset` xóa lịch sử chat
- `/system <text>` đổi system prompt + reset
- `/quit` hoặc Ctrl+D thoát

## 7. Merge adapter vào base (cho serving)

Khi muốn deploy adapter qua vLLM / TGI / Ollama, gộp adapter vào base model:

```bash
python -c "
from app.training.inference import merge_adapter
merge_adapter(
    base_model='Qwen/Qwen2.5-1.5B-Instruct',
    adapter_path='outputs/checkpoints/qwen15b_vi',
    out_path='outputs/merged/qwen15b-vi-merged',
)
" 
```

Sau đó load `outputs/merged/qwen15b-vi-merged/` như một model HF thông thường.

## 8. Theo dõi tài nguyên

Trong terminal khác:

```bash
# GPU
watch -n 1 nvidia-smi

# CPU & RAM
htop

# Đĩa
watch -n 5 'df -h /workspace; du -sh outputs/* hf_cache/* 2>/dev/null | sort -h'

# Log
tail -f outputs/logs/run.log
```

## 9. Lệnh tóm tắt — copy-paste cho server mới

```bash
# 1. Setup
sudo apt install -y python3.12 python3.12-venv python3.12-dev build-essential
cd /workspace/LLMFinetuning/backend
python3.12 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
pip install "bitsandbytes>=0.43.0"   # nếu có CUDA

# 2. Verify
python ../scripts/check_env.py
python -c "import torch; print('CUDA:', torch.cuda.is_available())"

# 3. Smoke test
cd ..
python scripts/train_cli.py configs/qwen15b_vi.yaml --max-steps 20

# 4. Real training (chạy nền)
tmux new -s train
python scripts/train_cli.py configs/qwen15b_bilingual.yaml | tee outputs/logs/run.log
# Ctrl+b d để detach

# 5. Sau khi xong — inference
python scripts/infer_cli.py outputs/checkpoints/qwen15b_bilingual
```

## 10. Gỡ rối

| Triệu chứng | Cách xử lý |
|---|---|
| `torch: CHƯA CÀI` | venv chưa active hoặc requirements chưa cài. `source backend/.venv/bin/activate && pip install -r backend/requirements.txt` |
| `CUDA out of memory` | Hạ `per_device_train_batch_size`, `max_seq_length`; bật `gradient_checkpointing`, bật `load_in_4bit: true` |
| `bitsandbytes: không` trên Linux + GPU | `pip install bitsandbytes>=0.43.0`. Trên macOS bỏ qua, tắt 4bit |
| Loss không giảm sau 100 step | Tăng `learning_rate` lên `3e-4` hoặc kiểm tra ChatML format dataset |
| `Queue objects should only be shared between processes through inheritance` | Bug cũ, đã fix bằng `Manager().Queue()` trong `JobQueue`. Pull code mới nhất |
| Training quá chậm (CPU) | Đảm bảo `device=cuda` ở phần Environment. Nếu là `cpu`, kiểm tra `nvidia-smi` |
| HF download timeout | `export HF_HUB_DOWNLOAD_TIMEOUT=300`; hoặc dùng mirror: `export HF_ENDPOINT=https://hf-mirror.com` |
| `RuntimeError: Expected all tensors to be on the same device` | Một số layer chưa được move sang GPU. Tắt `gradient_checkpointing` thử |
| Process bị OOM-killed (Linux) | `dmesg \| tail` xem kernel có log OOM. RAM ≥ 32 GB cho 1.5B, ≥ 64 GB cho 3B |

## 11. Liên kết liên quan

- Cài đặt chi tiết: [03_installation.md](03_installation.md)
- Hướng dẫn QLoRA chuyên sâu: [06_training_guide.md](06_training_guide.md)
- API reference (REST + WS): [05_api_reference.md](05_api_reference.md) — cho ai muốn integrate qua HTTP
