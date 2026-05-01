"""Sinh dataset song ngữ từ 2 dataset đơn ngữ bằng cách INTERLEAVE
(luân phiên từng mẫu). So với concat đơn thuần, cách này giữ tỉ lệ
ngôn ngữ đều theo step và giảm rủi ro mô hình "lãng quên" một ngôn ngữ
khi chia batch.

Usage:
    python scripts/make_bilingual.py
"""

from __future__ import annotations

import json
import sys
from itertools import zip_longest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load(path: Path) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8"))


def annotate(records: list[dict], lang: str) -> list[dict]:
    """Ghi 'lang' vào mỗi record để dễ phân tích/lọc về sau."""
    out = []
    for r in records:
        rec = dict(r)
        rec.setdefault("meta", {})["lang"] = lang
        out.append(rec)
    return out


def interleave(*datasets: list[dict]) -> list[dict]:
    out: list[dict] = []
    for tup in zip_longest(*datasets, fillvalue=None):
        for r in tup:
            if r is not None:
                out.append(r)
    return out


def main() -> int:
    vi_path = ROOT / "data" / "samples" / "alpaca_vi_mini.json"
    en_path = ROOT / "data" / "samples" / "alpaca_en_mini.json"
    out_path = ROOT / "data" / "samples" / "alpaca_bilingual_mini.json"

    vi = annotate(load(vi_path), "vi")
    en = annotate(load(en_path), "en")
    merged = interleave(vi, en)

    out_path.write_text(
        json.dumps(merged, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Wrote {len(merged)} records (vi={len(vi)}, en={len(en)}) → {out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
