"""CLI fine-tune từ file YAML — chạy trực tiếp qua terminal, không cần web UI.

USAGE
    python scripts/train_cli.py configs/qwen15b_vi.yaml
    python scripts/train_cli.py configs/qwen15b_en.yaml --max-steps 50
    python scripts/train_cli.py configs/qwen15b_bilingual.yaml --output outputs/adapters/run-2026-05

OPTIONS
    config              Đường dẫn file YAML config (bắt buộc)
    --output PATH       Override thư mục output adapter (mặc định outputs/checkpoints/<name>)
    --max-steps N       Override training.max_steps (vd. 50 để smoke test nhanh)
    --skip-process      Không chạy lại preprocessing nếu data/processed/<name>/ đã có
    --dry-run           Chỉ in plan, không thực sự load model
    --hf-token TOKEN    Token HuggingFace (override env HUGGINGFACE_HUB_TOKEN)

YÊU CẦU
    Đã `pip install -r backend/requirements.txt` (xem docs/07_terminal_training.md).
"""

from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import os
import sys
import threading
import time
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.data.processor import process_dataset  # noqa: E402
from app.training.config import (  # noqa: E402
    JobConfig,
    LoraConfig,
    QuantConfig,
    TrainingConfig,
)
from app.training.pipeline import run  # noqa: E402


# =============================================================================
# UI helpers
# =============================================================================

class C:
    R = "\033[0m"
    BOLD = "\033[1m"
    DIM = "\033[2m"
    BLUE = "\033[34m"
    CYAN = "\033[36m"
    GREEN = "\033[32m"
    YELLOW = "\033[33m"
    RED = "\033[31m"
    GREY = "\033[90m"


def _supports_color() -> bool:
    return sys.stdout.isatty() and os.environ.get("NO_COLOR") is None


def colored(text: str, color: str) -> str:
    if not _supports_color():
        return text
    return f"{color}{text}{C.R}"


def section(title: str) -> None:
    bar = "─" * (len(title) + 4)
    print(colored(f"\n┌{bar}┐", C.BLUE))
    print(colored(f"│  {title}  │", C.BLUE + C.BOLD))
    print(colored(f"└{bar}┘", C.BLUE))


def kv(key: str, value: object) -> None:
    print(f"  {colored(key + ':', C.GREY):<22} {value}")


# =============================================================================
# Live event drainer
# =============================================================================

class LiveDrainer:
    """Đọc event queue trên một thread riêng và in ra terminal ngay khi tới."""

    def __init__(self, q: mp.Queue) -> None:
        self.q = q
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self.last_step = 0
        self.start_ts = time.time()

    def start(self) -> None:
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=2)

    def _loop(self) -> None:
        while not self._stop.is_set():
            try:
                ev = self.q.get(timeout=0.2)
            except Exception:
                continue
            self._render(ev)

    def _render(self, ev: dict) -> None:
        t = ev.get("type", "?")
        if t == "metric":
            step = ev.get("step", 0)
            loss = ev.get("loss")
            lr = ev.get("lr") or 0
            gn = ev.get("grad_norm") or 0
            tp = ev.get("throughput")
            elapsed = time.time() - self.start_ts
            self.last_step = step
            tp_str = f" tp={tp:.1f}/s" if tp else ""
            print(
                f"  {colored(f'step {step:>5}', C.CYAN)}"
                f"  loss={colored(f'{loss:.4f}' if loss is not None else '—', C.BOLD)}"
                f"  lr={lr:.2e}"
                f"  gn={gn:.3f}{tp_str}"
                f"  {colored(f'[{elapsed:6.1f}s]', C.GREY)}"
            )
        elif t == "eval":
            step = ev.get("step", 0)
            ev_loss = ev.get("eval_loss")
            print(
                f"  {colored('eval', C.GREEN + C.BOLD)} @ step {step}: "
                f"loss={colored(f'{ev_loss:.4f}', C.BOLD)}"
            )
        elif t == "log":
            level = ev.get("level", "info")
            msg = ev.get("message", "")
            color = {"info": C.GREY, "warning": C.YELLOW, "error": C.RED}.get(level, C.GREY)
            print(f"  {colored(f'[{level}]', color)} {msg}")
        elif t == "status":
            print(
                f"  {colored('status', C.BLUE)} "
                f"{ev.get('status')} ({ev.get('current_step')}/{ev.get('total_steps')})"
            )
        elif t == "error":
            print(colored(f"  ✗ ERROR: {ev.get('message')}", C.RED + C.BOLD))


# =============================================================================
# Main
# =============================================================================


def _path_candidates(src_str: str, config_path: Path) -> list[Path]:
    """Trả về các vị trí có thể chứa dataset, theo thứ tự ưu tiên.

    Ưu tiên 1: relative tới thư mục chứa file config (cách config hay viết).
    Ưu tiên 2: relative tới project ROOT.
    Ưu tiên 3: relative tới cwd.
    Ưu tiên 4: absolute path nguyên gốc (nếu user đã đưa absolute).
    """
    p = Path(src_str)
    if p.is_absolute():
        return [p]
    return [
        (config_path.parent / p).resolve(),    # vd. configs/../data/... = project_root/data/...
        (ROOT / p).resolve(),                  # với path 'data/samples/...' nếu có
        (Path.cwd() / p).resolve(),            # nếu user đặt path tương đối tới cwd
        Path(src_str),                         # cuối cùng — chính xác như user truyền
    ]


def _resolve_dataset_path(src_str: str, config_path: Path) -> Path | None:
    """Tìm file dataset thực sự tồn tại; None nếu không thấy ở mọi vị trí."""
    for cand in _path_candidates(src_str, config_path):
        if cand.exists():
            return cand
    return None


def _print_environment() -> None:
    section("Environment")
    kv("Python", sys.version.split()[0])
    try:
        import torch
        device = (
            "cuda" if torch.cuda.is_available()
            else "mps" if hasattr(torch.backends, "mps") and torch.backends.mps.is_available()
            else "cpu"
        )
        kv("torch", torch.__version__)
        kv("device", colored(device, C.GREEN if device != "cpu" else C.YELLOW))
        if torch.cuda.is_available():
            kv("cuda", torch.version.cuda)
            for i in range(torch.cuda.device_count()):
                p = torch.cuda.get_device_properties(i)
                kv(f"GPU {i}", f"{p.name} · {p.total_memory / 1024**3:.1f} GB")
    except ImportError:
        kv("torch", colored("CHƯA CÀI", C.RED))
        print(colored("  Cài đặt: pip install -r backend/requirements.txt", C.YELLOW))
        sys.exit(2)

    try:
        import bitsandbytes  # noqa: F401
        kv("bnb", "có")
    except Exception:
        kv("bnb", colored("không (chỉ hoạt động trên Linux + CUDA)", C.GREY))


def _print_plan(cfg: JobConfig, raw: dict, info: dict) -> None:
    section("Training plan")
    kv("name", raw.get("name", "(unnamed)"))
    kv("base_model", colored(cfg.base_model, C.CYAN))
    kv("dataset", raw["dataset"]["source"])
    kv("train samples", info["num_train"])
    kv("eval samples", info["num_eval"])
    kv("max_seq_length", cfg.training.max_seq_length)
    kv("batch × grad_accum", f"{cfg.training.per_device_train_batch_size} × {cfg.training.gradient_accumulation_steps}")
    kv("learning_rate", cfg.training.learning_rate)
    kv("epochs / max_steps", f"{cfg.training.num_train_epochs} / {cfg.training.max_steps}")
    kv("LoRA r/α/dropout", f"{cfg.lora.r} / {cfg.lora.alpha} / {cfg.lora.dropout}")
    kv("4-bit quantize", cfg.quantization.load_in_4bit)
    kv("gradient_ckpt", cfg.training.gradient_checkpointing)
    kv("packing", cfg.training.packing)
    kv("bf16 / fp16", f"{cfg.training.bf16} / {cfg.training.fp16}")
    kv("output_dir", cfg.output_dir)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Fine-tune Qwen2.5 với QLoRA từ YAML config qua terminal.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "VÍ DỤ:\n"
            "  python scripts/train_cli.py configs/qwen15b_vi.yaml\n"
            "  python scripts/train_cli.py configs/qwen15b_en.yaml --max-steps 50\n"
            "  python scripts/train_cli.py configs/qwen15b_bilingual.yaml --output outputs/adapters/run-2026-05\n"
        ),
    )
    parser.add_argument("config", help="Đường dẫn file YAML config")
    parser.add_argument("--output", default=None, help="Override output_dir")
    parser.add_argument("--max-steps", type=int, default=None,
                        help="Override training.max_steps (vd. 50 cho smoke test)")
    parser.add_argument("--skip-process", action="store_true",
                        help="Bỏ qua preprocessing nếu data/processed/<name>/ đã có")
    parser.add_argument("--dry-run", action="store_true",
                        help="In plan rồi thoát, không load model")
    parser.add_argument("--hf-token", default=None,
                        help="Token HuggingFace (override env HUGGINGFACE_HUB_TOKEN)")
    args = parser.parse_args()

    config_path = Path(args.config)
    if not config_path.is_absolute():
        config_path = (Path.cwd() / config_path).resolve()
    if not config_path.exists():
        print(colored(f"ERROR: Không tìm thấy config: {config_path}", C.RED), file=sys.stderr)
        return 2

    with open(config_path, "r", encoding="utf-8") as f:
        raw = yaml.safe_load(f)

    if args.hf_token:
        os.environ["HUGGINGFACE_HUB_TOKEN"] = args.hf_token

    _print_environment()

    # 1) Xử lý dataset → train.jsonl/eval.jsonl
    section("Dataset preprocessing")
    src_str = raw["dataset"]["source"]
    src = _resolve_dataset_path(src_str, config_path)
    if src is None:
        tried = _path_candidates(src_str, config_path)
        print(colored(f"ERROR: Không tìm thấy dataset source: {src_str}", C.RED), file=sys.stderr)
        print(colored("  Đã thử các vị trí:", C.GREY), file=sys.stderr)
        for c in tried:
            print(colored(f"    - {c}", C.GREY), file=sys.stderr)
        print(colored(
            "\n  Gợi ý: paths trong YAML thường relative tới file YAML đó. "
            "Ví dụ trong configs/qwen15b_vi.yaml: '../data/samples/alpaca_vi_mini.json' "
            "= đi ra khỏi configs/ rồi vào data/samples/.",
            C.YELLOW,
        ), file=sys.stderr)
        return 2

    processed_dir = ROOT / "data" / "processed" / config_path.stem
    train_path = processed_dir / "train.jsonl"
    eval_path = processed_dir / "eval.jsonl"

    if args.skip_process and train_path.exists():
        # đếm nhanh
        n_train = sum(1 for _ in open(train_path, encoding="utf-8"))
        n_eval = sum(1 for _ in open(eval_path, encoding="utf-8")) if eval_path.exists() else 0
        info = {
            "train_path": str(train_path),
            "eval_path": str(eval_path) if eval_path.exists() else None,
            "num_train": n_train,
            "num_eval": n_eval,
        }
        kv("source", str(src))
        kv("processed", str(processed_dir))
        kv("status", colored("SKIP (--skip-process)", C.YELLOW))
        kv("samples", f"train={n_train} eval={n_eval}")
    else:
        kv("source", str(src))
        kv("format", raw["dataset"]["format"])
        kv("eval_ratio", raw["dataset"].get("eval_ratio", 0.05))
        info = process_dataset(
            src,
            fmt=raw["dataset"]["format"],
            out_dir=processed_dir,
            eval_ratio=raw["dataset"].get("eval_ratio", 0.05),
        )
        kv("processed", str(processed_dir))
        kv("samples", f"train={info['num_train']} eval={info['num_eval']}")

    # 2) Build JobConfig
    output_dir = args.output or str(ROOT / "outputs" / "checkpoints" / config_path.stem)
    training_kwargs = dict(raw["training"])
    if args.max_steps is not None:
        training_kwargs["max_steps"] = args.max_steps

    cfg = JobConfig(
        base_model=raw["base_model"],
        train_path=info["train_path"],
        eval_path=info["eval_path"],
        output_dir=output_dir,
        lora=LoraConfig(**raw.get("lora", {})),
        training=TrainingConfig(**training_kwargs),
        quantization=QuantConfig(**raw.get("quantization", {})),
        notes=raw.get("notes", ""),
    )

    _print_plan(cfg, raw, info)

    if args.dry_run:
        print(colored("\n[dry-run] Dừng sau khi in plan. Bỏ --dry-run để thực sự train.", C.YELLOW))
        return 0

    # 3) Chạy pipeline với live drainer
    section("Training")
    os.environ.setdefault("TRANSFORMERS_VERBOSITY", "info")
    # Dùng manager queue để pickle an toàn (giống logic JobQueue dùng cho web).
    mp_ctx = mp.get_context("spawn")
    manager = mp_ctx.Manager()
    q = manager.Queue(maxsize=2048)

    drainer = LiveDrainer(q)
    drainer.start()
    t0 = time.time()
    try:
        result = run(cfg, q)
    except KeyboardInterrupt:
        print(colored("\n^C — đã ngắt training.", C.YELLOW))
        drainer.stop()
        manager.shutdown()
        return 130
    except Exception as e:
        print(colored(f"\n✗ Training failed: {e}", C.RED + C.BOLD))
        drainer.stop()
        manager.shutdown()
        raise
    finally:
        time.sleep(0.3)  # cho drainer hoàn tất event cuối
        drainer.stop()
        manager.shutdown()

    elapsed = time.time() - t0

    # 4) Summary
    section("Summary")
    kv("status", colored(result.get("status", "?"), C.GREEN + C.BOLD))
    kv("eval_loss", result.get("eval_loss"))
    kv("adapter_dir", colored(result.get("adapter_dir", ""), C.CYAN))
    kv("elapsed", f"{elapsed:.1f}s ({elapsed/60:.1f}m)")

    # Lưu metadata để tiện inference
    meta_path = Path(result.get("adapter_dir", output_dir)) / "training_meta.json"
    try:
        meta_path.write_text(
            json.dumps({
                "base_model": cfg.base_model,
                "config_yaml": str(config_path),
                "name": raw.get("name"),
                "elapsed_seconds": elapsed,
                "result": {k: v for k, v in result.items() if isinstance(v, (str, int, float, bool, type(None)))},
            }, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        kv("meta", str(meta_path))
    except Exception:
        pass

    print(colored("\n✓ Training done.\n", C.GREEN + C.BOLD))
    print(f"Test inference với adapter:")
    print(colored(
        f"  python scripts/infer_cli.py {result.get('adapter_dir', output_dir)}",
        C.CYAN,
    ))
    return 0


if __name__ == "__main__":
    sys.exit(main())
