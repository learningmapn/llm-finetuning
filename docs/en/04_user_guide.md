> [🇻🇳 Tiếng Việt](../04_user_guide.md) · 🇬🇧 **English** (this page)

# User guide

## 1. Sign in

Open `http://localhost:5173`, paste your API token (defined in the backend `.env` as `APP_API_TOKEN`). It's stored in `localStorage` and attached to every request.

> Use the **VI / EN** toggle in the top bar to switch the UI language. The choice persists across sessions.

## 2. Dashboard

Overview metrics: dataset count, active jobs, adapter count, recent job loss chart, latest logs.

## 3. Datasets

### 3.1 Upload data

`Datasets → New dataset`:
- **Name**: a memorable name.
- **Format**: `alpaca`, `sharegpt`, `chatml`, `freeform_jsonl`.
- **File**: drag & drop `.json`, `.jsonl`, or `.csv` (≤ 200 MB).
- **Notes**: source notes.

After upload:
- Backend validates the schema, computes sample count, mean/95th token length.
- On schema error, the UI flags the offending row and lets you re-upload.

### 3.2 Process the dataset

On the dataset detail page:
1. Choose a **Tokenizer** (= the base model you intend to fine-tune).
2. Set **Max length** (default 2048).
3. Set **Train/Eval split** (e.g. 95/5).
4. Click **Process**. The system creates a new `DatasetVersion` (tokenized) — this is the input for training jobs.

> You can create multiple `DatasetVersion`s for the same dataset (e.g. compare max_length 1024 vs 2048).

### 3.3 Preview & stats

The **Preview** tab lists samples, with keyword search. The **Stats** tab shows token-length histograms, top user-roles (for ShareGPT), duplicate ratio.

## 4. Create a training job

`Training → New job`:

| Field | Description |
|---|---|
| Name | A memorable name |
| Base model | `Qwen/Qwen2.5-1.5B-Instruct` or `3B-Instruct` |
| Dataset version | A processed dataset version |
| LoRA config | r, alpha, dropout, target_modules |
| Training | epochs, lr, batch_size, grad_accum, warmup_ratio, weight_decay |
| Optimizations | quantize_4bit, gradient_checkpointing, packing, bf16/fp16 |
| Eval | eval_steps, save_steps |
| Notes | description |

Click **Launch**: the job is queued. The detail page opens with:
- **Status badge**: queued / running / completed / failed / cancelled.
- **Loss chart** (real-time, smoothed).
- **LR chart**, **Grad norm**.
- **Throughput**: tokens/sec, samples/sec.
- **Log stream**: replaces having to tail a terminal.

## 5. Cancel / Resume

- **Cancel**: sends a graceful signal. Worker stops after the current step and saves the latest adapter.
- **Resume**: create a new job from an old one with `resume_from=<checkpoint>`.

## 6. Models & Playground

After a job finishes, an `Adapter` is registered under `Models`.

In **Playground**:
1. Pick an adapter.
2. Type the system prompt and user message.
3. The system loads base + adapter and generates a response.
4. Tunables: temperature, top_p, max_new_tokens.

> Playground is for quick testing; production serving should use vLLM/TGI separately.

## 7. Tips

- Start with 500–1000 samples to verify the pipeline before training in full.
- For 1× 12 GB GPU + Qwen2.5-3B: `batch=1`, `grad_accum=16`, `max_len=1024`, `4bit=true`.
- Track `eval_loss` (not just `train_loss`) to avoid overfitting.
- Adapter names should encode `(base_model, dataset_version, lr, epochs)` — easier to compare later.

## 8. Hotkeys

| Key | Action |
|---|---|
| `g d` | Datasets |
| `g t` | Training |
| `g m` | Models |
| `?` | Show hotkeys |
