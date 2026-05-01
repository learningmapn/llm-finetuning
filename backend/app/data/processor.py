"""High-level pipeline: load → validate → format → split → save."""

from __future__ import annotations

import random
from pathlib import Path
from typing import Any

from .formatters import to_chatml
from .loaders import load_records, save_jsonl
from .stats import compute_stats
from .validators import validate_records


def process_dataset(
    src_path: str | Path,
    *,
    fmt: str,
    out_dir: str | Path,
    eval_ratio: float = 0.05,
    freeform_mapping: dict[str, str] | None = None,
    seed: int = 42,
) -> dict[str, Any]:
    """
    Pipeline xử lý dataset:
      1. Đọc file
      2. Validate theo `fmt`
      3. Convert sang ChatML
      4. Shuffle + split train/eval
      5. Lưu ra `<out_dir>/train.jsonl` và `<out_dir>/eval.jsonl`
      6. Trả về dict thống kê + đường dẫn output
    """
    src = Path(src_path)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    records = load_records(src)
    validate_records(records, fmt)  # raise nếu sai schema
    chat_records = list(to_chatml(records, fmt, freeform_mapping=freeform_mapping))

    rng = random.Random(seed)
    rng.shuffle(chat_records)

    n_eval = max(1, int(len(chat_records) * eval_ratio)) if eval_ratio > 0 and len(chat_records) > 1 else 0
    eval_records = chat_records[:n_eval]
    train_records = chat_records[n_eval:]

    train_path = out / "train.jsonl"
    eval_path = out / "eval.jsonl" if eval_records else None

    n_train = save_jsonl(train_path, train_records)
    n_eval_saved = save_jsonl(eval_path, eval_records) if eval_path else 0

    stats = compute_stats(chat_records)

    return {
        "train_path": str(train_path),
        "eval_path": str(eval_path) if eval_path else None,
        "num_train": n_train,
        "num_eval": n_eval_saved,
        "stats": stats,
    }
