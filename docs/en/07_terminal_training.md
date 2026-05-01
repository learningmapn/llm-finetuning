> [🇻🇳 Tiếng Việt](../07_terminal_training.md) · 🇬🇧 **English** (this page)

# Terminal training guide (no web UI)

This document is for when you want to:
- Move code + data to another server (e.g., a beefier GPU box) and fine-tune via terminal only.
- Run training in tmux/screen for hours, checking logs occasionally.
- Integrate into a CI/CD pipeline.

## 1. What to copy to the server

Minimum (~tens of MB, **without** checkpoints/cache):

```
LLMFinetuning/
├── backend/
│   ├── app/                   # 100% backend code (training engine)
│   ├── requirements.txt
│   └── .env.example
├── configs/                   # Ready-made YAMLs for 1.5B / 3B
├── data/samples/              # 3 sample datasets or your own
└── scripts/
    ├── train_cli.py
    ├── infer_cli.py
    ├── check_env.py
    └── make_bilingual.py
```

Do NOT copy: `frontend/`, `outputs/`, `data/raw/*`, `data/processed/*`, `.venv/`, `node_modules/`, `hf_cache/`, `*.db`.

Fastest route:

```bash
# On the source machine — pack only what's needed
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

# Or simpler if you have git:
cd LLMFinetuning && git archive HEAD -o /tmp/llmft.tar.gz

# Send to server
scp llmft-train.tar.gz user@gpu-server:/workspace/

# On the server — extract
ssh user@gpu-server
cd /workspace && tar xzf llmft-train.tar.gz && cd LLMFinetuning
```

## 2. Server setup

### 2.1 Requirements

| Component | Minimum |
|---|---|
| OS | Linux x86_64 (Ubuntu 22.04+) or Windows + WSL2 |
| Python | 3.12 (recommended) |
| GPU | NVIDIA driver ≥ 535, CUDA 12.1+, ≥ 8 GB VRAM |
| RAM | 32 GB |
| Disk | 50 GB (10-15 GB for HF cache + checkpoints) |

Check the GPU:
```bash
nvidia-smi          # should show GPU & VRAM
```

### 2.2 Install Python 3.12 (if missing)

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

**Or via pyenv (cross-platform):**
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

### 2.3 Create venv & install dependencies

```bash
cd LLMFinetuning/backend

python3.12 -m venv .venv
source .venv/bin/activate

# Upgrade pip
pip install --upgrade pip

# Install all dependencies
pip install -r requirements.txt

# (Linux + CUDA) Add bitsandbytes for 4-bit QLoRA
pip install "bitsandbytes>=0.43.0"
```

Verify:
```bash
python -c "import torch; print(torch.__version__, torch.cuda.is_available(), torch.cuda.device_count())"
# e.g.: 2.5.1 True 1
```

### 2.4 (Optional) HuggingFace token

If your base model is gated (e.g. future Qwen3 / Llama 3) or you want faster pulls:

```bash
export HUGGINGFACE_HUB_TOKEN=hf_xxx
# Or create backend/.env:
cp .env.example .env
$EDITOR .env       # set HUGGINGFACE_HUB_TOKEN, HF_HOME if needed
```

Qwen2.5 1.5B/3B-Instruct are **public** (Apache-2.0); no token needed.

## 3. Run training

### 3.1 Smoke test 50 steps (~2 min on an L4 GPU)

```bash
# Still in backend/ with venv active
cd ..                 # back to project root
python scripts/train_cli.py configs/qwen15b_vi.yaml --max-steps 50
```

Output looks like:

```
┌───────────────┐
│  Environment  │
└───────────────┘
  Python:                3.12.7
  torch:                 2.5.1
  device:                cuda
  cuda:                  12.1
  GPU 0:                 NVIDIA L4 · 22.5 GB
  bnb:                   yes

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
  [info] Loading tokenizer: Qwen/Qwen2.5-1.5B-Instruct
  [info] Loading model Qwen/Qwen2.5-1.5B-Instruct (device=cuda, 4bit=False)
  [info] Applying LoRA adapters...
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

Test inference with the adapter:
  python scripts/infer_cli.py /workspace/LLMFinetuning/outputs/checkpoints/qwen15b_vi
```

### 3.2 Real training

Drop `--max-steps` to run all configured epochs:

```bash
python scripts/train_cli.py configs/qwen15b_vi.yaml
# Or 3B + 4-bit QLoRA (Linux + CUDA + bitsandbytes required)
python scripts/train_cli.py configs/qwen3b_bilingual.yaml
```

### 3.3 Background runs with tmux/screen

A 3B run on a 10k-sample dataset can take hours — never run it directly in an SSH session:

```bash
tmux new -s train
cd /workspace/LLMFinetuning && source backend/.venv/bin/activate
python scripts/train_cli.py configs/qwen3b_bilingual.yaml | tee outputs/logs/run-$(date +%Y%m%d-%H%M).log

# Detach: Ctrl+b d
# Reattach: tmux attach -t train
# List: tmux ls
```

Or with `nohup`:
```bash
nohup python scripts/train_cli.py configs/qwen3b_bilingual.yaml > outputs/logs/run.log 2>&1 &
echo $! > outputs/logs/run.pid
tail -f outputs/logs/run.log
# Stop: kill $(cat outputs/logs/run.pid)
```

## 4. `train_cli.py` arguments

```
positional:
  config              YAML config file (e.g. configs/qwen15b_vi.yaml)

options:
  --output PATH       Override output_dir
  --max-steps N       Override training.max_steps (e.g. 50 for smoke test)
  --skip-process      Skip preprocessing if data/processed/<name>/ exists
  --dry-run           Print plan and exit; do not load the model
  --hf-token TOKEN    HuggingFace token (overrides env)
```

`--dry-run` is great for sanity-checking config + dataset before a long run:

```bash
python scripts/train_cli.py configs/qwen3b_bilingual.yaml --dry-run
# prints the full Environment + Plan, then exits
```

## 5. Customizing training

### 5.1 Hyperparameters

Open the YAML config (e.g. `configs/qwen15b_vi.yaml`):

```yaml
training:
  num_train_epochs: 3
  per_device_train_batch_size: 1
  gradient_accumulation_steps: 16    # effective batch = 1 × 16 = 16
  learning_rate: 0.0002
  max_seq_length: 1024
  packing: true
  bf16: true                         # enable on Ampere+ (RTX 30xx, A100, L4...)
  ...
quantization:
  load_in_4bit: true                 # QLoRA 4-bit, requires bitsandbytes
```

### 5.2 Switching base model

Just change `base_model:` in the YAML — any HF model compatible with `AutoModelForCausalLM` works. Make sure `lora.target_modules` matches that model's layer names.

### 5.3 Your own dataset

Simplest format (Alpaca):

```json
[
  {"instruction": "...", "input": "(optional)", "output": "..."},
  ...
]
```

Drop it into `data/samples/my_dataset.json`, then change `dataset.source` in the YAML to point to it. Or copy a config:

```bash
cp configs/qwen15b_vi.yaml configs/my_run.yaml
sed -i 's|alpaca_vi_mini.json|my_dataset.json|' configs/my_run.yaml
python scripts/train_cli.py configs/my_run.yaml
```

Other supported formats: `sharegpt`, `chatml`, `freeform_jsonl` — change `dataset.format`.

## 6. Inference with the adapter

After training, chat with the adapter right from the terminal:

```bash
# REPL mode
python scripts/infer_cli.py outputs/checkpoints/qwen15b_vi

# 1-shot
python scripts/infer_cli.py outputs/checkpoints/qwen15b_vi \
  --prompt "Define fine-tuning."

# A/B base model vs adapter
python scripts/infer_cli.py outputs/checkpoints/qwen15b_vi --no-adapter --prompt "..."
python scripts/infer_cli.py outputs/checkpoints/qwen15b_vi             --prompt "..."

# Tunable sampling
python scripts/infer_cli.py outputs/checkpoints/qwen15b_vi \
  --temperature 0.3 --top-p 0.85 --max-new-tokens 128
```

In the REPL:
- `/reset` clears chat history
- `/system <text>` updates the system prompt and resets history
- `/quit` or Ctrl+D exits

## 7. Merging the adapter into base (for serving)

To deploy via vLLM / TGI / Ollama, merge the adapter into the base model:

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

Then load `outputs/merged/qwen15b-vi-merged/` like any other HF model.

## 8. Resource monitoring

In a separate terminal:

```bash
# GPU
watch -n 1 nvidia-smi

# CPU & RAM
htop

# Disk
watch -n 5 'df -h /workspace; du -sh outputs/* hf_cache/* 2>/dev/null | sort -h'

# Logs
tail -f outputs/logs/run.log
```

## 9. Cheat sheet — copy-paste for a fresh server

```bash
# 1. Setup
sudo apt install -y python3.12 python3.12-venv python3.12-dev build-essential
cd /workspace/LLMFinetuning/backend
python3.12 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
pip install "bitsandbytes>=0.43.0"   # if you have CUDA

# 2. Verify
python ../scripts/check_env.py
python -c "import torch; print('CUDA:', torch.cuda.is_available())"

# 3. Smoke test
cd ..
python scripts/train_cli.py configs/qwen15b_vi.yaml --max-steps 20

# 4. Real training (background)
tmux new -s train
python scripts/train_cli.py configs/qwen15b_bilingual.yaml | tee outputs/logs/run.log
# Ctrl+b d to detach

# 5. After it finishes — inference
python scripts/infer_cli.py outputs/checkpoints/qwen15b_bilingual
```

## 10. Troubleshooting

| Symptom | Fix |
|---|---|
| `torch: NOT INSTALLED` | venv not active or deps missing. `source backend/.venv/bin/activate && pip install -r backend/requirements.txt` |
| `CUDA out of memory` | Lower `per_device_train_batch_size`, `max_seq_length`; enable `gradient_checkpointing`, set `load_in_4bit: true` |
| `bitsandbytes: no` on Linux + GPU | `pip install bitsandbytes>=0.43.0`. On macOS, skip and disable 4bit |
| Loss not decreasing after 100 steps | Bump `learning_rate` to `3e-4` or check the dataset's ChatML format |
| `Queue objects should only be shared between processes through inheritance` | Old bug, fixed by switching `JobQueue` to `Manager().Queue()`. Pull latest code |
| Training is too slow (CPU-bound) | Confirm `device=cuda` in the Environment block. If it shows `cpu`, check `nvidia-smi` |
| HF download timeout | `export HF_HUB_DOWNLOAD_TIMEOUT=300`; or use a mirror: `export HF_ENDPOINT=https://hf-mirror.com` |
| `RuntimeError: Expected all tensors to be on the same device` | Some layer didn't move to GPU. Try disabling `gradient_checkpointing` |
| Process OOM-killed (Linux) | `dmesg \| tail` for OOM logs. Need RAM ≥ 32 GB for 1.5B, ≥ 64 GB for 3B |

## 11. Related

- Detailed installation: [03_installation.md](03_installation.md)
- QLoRA deep-dive: [06_training_guide.md](06_training_guide.md)
- REST + WS API reference: [05_api_reference.md](05_api_reference.md) — for HTTP integration
