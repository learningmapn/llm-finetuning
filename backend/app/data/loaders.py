"""Đọc/ghi file dataset (JSON / JSONL / CSV)."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any, Iterable, Iterator


def _detect_format(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix in {".jsonl", ".ndjson"}:
        return "jsonl"
    if suffix == ".json":
        return "json"
    if suffix == ".csv":
        return "csv"
    if suffix == ".tsv":
        return "tsv"
    raise ValueError(f"Định dạng không hỗ trợ: {suffix}")


def load_records(path: str | Path) -> list[dict[str, Any]]:
    """Đọc dataset thành list dict. Hỗ trợ JSON array / JSONL / CSV / TSV."""
    p = Path(path)
    fmt = _detect_format(p)

    if fmt == "jsonl":
        records: list[dict[str, Any]] = []
        with p.open("r", encoding="utf-8") as f:
            for i, line in enumerate(f, start=1):
                line = line.strip()
                if not line:
                    continue
                try:
                    records.append(json.loads(line))
                except json.JSONDecodeError as e:
                    raise ValueError(f"JSONL hỏng dòng {i}: {e}") from e
        return records

    if fmt == "json":
        with p.open("r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, list):
            raise ValueError("File JSON phải là một mảng các đối tượng.")
        return list(data)

    if fmt in {"csv", "tsv"}:
        delim = "," if fmt == "csv" else "\t"
        with p.open("r", encoding="utf-8") as f:
            reader = csv.DictReader(f, delimiter=delim)
            return [dict(r) for r in reader]

    raise ValueError(f"Không thể đọc {p}")


def save_jsonl(path: str | Path, records: Iterable[dict[str, Any]]) -> int:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    with p.open("w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
            n += 1
    return n


def iter_jsonl(path: str | Path) -> Iterator[dict[str, Any]]:
    p = Path(path)
    with p.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                yield json.loads(line)
