"""Tải dataset mẫu vào hệ thống đang chạy (qua REST API).

Usage:
    APP_API_TOKEN=... python scripts/seed_demo.py [http://localhost:8000]
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    base = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000"
    token = os.environ.get("APP_API_TOKEN")
    if not token:
        print("Cần biến môi trường APP_API_TOKEN.")
        return 1

    headers = {"Authorization": f"Bearer {token}"}
    sample = ROOT / "data" / "samples" / "alpaca_vi_mini.json"

    with httpx.Client(base_url=base, headers=headers, timeout=60) as client:
        with sample.open("rb") as f:
            r = client.post(
                "/api/v1/datasets",
                data={"name": "alpaca-vi-mini", "format": "alpaca", "notes": "demo seed"},
                files={"file": ("alpaca_vi_mini.json", f, "application/json")},
            )
        print("upload status:", r.status_code, r.text[:200])
        if r.status_code >= 400:
            return 2
        ds = r.json()

        r = client.post(
            f"/api/v1/datasets/{ds['id']}/process",
            json={
                "tokenizer_id": "Qwen/Qwen2.5-1.5B-Instruct",
                "max_length": 1024,
                "eval_ratio": 0.1,
            },
        )
        print("process status:", r.status_code, r.text[:200])

    return 0


if __name__ == "__main__":
    sys.exit(main())
