"""Smoke test offline — verify rằng các module trong backend/app/data hoạt động đúng.

Không yêu cầu torch/transformers — dùng để kiểm tra pipeline dữ liệu trên môi trường nhẹ.

Usage:
    python scripts/smoke_pipeline.py
"""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.data.formatters import to_chatml  # noqa: E402
from app.data.loaders import load_records, save_jsonl  # noqa: E402
from app.data.processor import process_dataset  # noqa: E402
from app.data.stats import compute_stats  # noqa: E402
from app.data.validators import ValidationError, validate_records  # noqa: E402


def section(title: str) -> None:
    print(f"\n=== {title} ===")


def main() -> int:
    src = ROOT / "data" / "samples" / "alpaca_vi_mini.json"

    section("1) Load records")
    records = load_records(src)
    print(f"loaded {len(records)} records")
    assert len(records) >= 5

    section("2) Validate alpaca")
    n = validate_records(records, "alpaca")
    print(f"{n} records valid")
    assert n == len(records)

    section("3) Validate âm tính (sai schema)")
    bad = [{"foo": "bar"}]
    try:
        validate_records(bad, "alpaca")
        print("FAIL: phải raise ValidationError")
        return 1
    except ValidationError as e:
        print(f"OK: bắt được ValidationError → {e}")

    section("4) Convert sang ChatML")
    chat_records = list(to_chatml(records, "alpaca"))
    assert len(chat_records) == len(records)
    print(json.dumps(chat_records[0], ensure_ascii=False, indent=2)[:500] + "...")

    section("5) Stats")
    s = compute_stats(chat_records)
    print(json.dumps(s, ensure_ascii=False, indent=2))
    assert s["num_samples"] == len(records)

    section("6) Save jsonl")
    with tempfile.TemporaryDirectory() as td:
        path = Path(td) / "out.jsonl"
        n_saved = save_jsonl(path, chat_records)
        print(f"saved {n_saved} → {path}")
        assert n_saved == len(chat_records)
        assert path.read_text(encoding="utf-8").count("\n") == n_saved

    section("7) End-to-end process_dataset")
    with tempfile.TemporaryDirectory() as td:
        info = process_dataset(src, fmt="alpaca", out_dir=td, eval_ratio=0.2)
        print(json.dumps({k: v for k, v in info.items() if k != "stats"}, ensure_ascii=False, indent=2))
        assert info["num_train"] + info["num_eval"] == len(records)
        assert Path(info["train_path"]).exists()
        assert info["eval_path"] is None or Path(info["eval_path"]).exists()

    print("\n✅ Smoke test passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
