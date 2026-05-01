"""Kiểm tra môi trường nhanh — chạy TRƯỚC khi `pip install`.

Usage:
    python scripts/check_env.py
"""

from __future__ import annotations

import os
import platform
import shutil
import subprocess
import sys


def _node_version() -> str | None:
    if not shutil.which("node"):
        return None
    try:
        return subprocess.run(["node", "--version"], capture_output=True, text=True, timeout=5).stdout.strip()
    except Exception:
        return None


def _venv_active() -> str | None:
    """Trả về đường dẫn venv nếu đang active."""
    return os.environ.get("VIRTUAL_ENV") or None


def _conda_active() -> str | None:
    return os.environ.get("CONDA_DEFAULT_ENV") or None


def _is_apple_silicon_host() -> bool:
    """Máy thực tế là Apple Silicon? (khác với arch của Python đang chạy)."""
    if platform.system() != "Darwin":
        return False
    try:
        out = subprocess.run(["uname", "-m"], capture_output=True, text=True, timeout=3).stdout.strip()
        return out == "arm64"
    except Exception:
        return False


def main() -> int:
    print("=== Environment check ===\n")

    py = sys.version_info
    py_arch = platform.machine()
    print(f"Python  : {sys.version.split()[0]}  ({sys.executable})")
    print(f"Arch    : {py_arch}")
    print(f"Platform: {platform.platform()}")

    venv = _venv_active()
    conda_env = _conda_active()
    if venv:
        print(f"venv    : active ({venv})")
    elif conda_env:
        print(f"Conda   : env '{conda_env}' đang active")
    elif shutil.which("conda"):
        print("Env     : ⚠️  chưa active venv hoặc conda env nào")
    else:
        print("Env     : chưa có venv/conda env active")

    node = _node_version()
    if node:
        print(f"Node    : {node}")
    else:
        print("Node    : ⚠️  chưa cài — frontend sẽ không build được")

    ok = True
    print()

    # 1. Python version
    if (py.major, py.minor) >= (3, 13):
        print(
            "❌ Python {0}.{1} quá mới — torch chưa có wheel.\n"
            "\n"
            "   Khuyến nghị: cài Python 3.12 và tạo venv:\n"
            "       brew install python@3.12              # macOS\n"
            "       sudo apt install python3.12 python3.12-venv python3.12-dev   # Ubuntu\n"
            "       python3.12 -m venv .venv\n"
            "       source .venv/bin/activate\n"
            "       pip install --upgrade pip\n"
            "       pip install -r requirements.txt"
            .format(py.major, py.minor)
        )
        ok = False
    elif (py.major, py.minor) < (3, 10):
        print(f"❌ Python {py.major}.{py.minor} quá cũ. Tối thiểu 3.10, khuyến nghị 3.12.")
        ok = False
    elif (py.major, py.minor) == (3, 12):
        print("✅ Python 3.12 — phiên bản khuyến nghị, tương thích đầy đủ với toàn bộ stack ML.")
    else:
        print(f"✅ Python {py.major}.{py.minor} hợp lệ (khuyến nghị 3.12 để có wheel/feature mới nhất).")

    # 2. Architecture mismatch (chỉ macOS)
    if platform.system() == "Darwin" and _is_apple_silicon_host() and py_arch == "x86_64":
        print(
            "\n❌ Phát hiện ARM Mac nhưng Python đang chạy x86_64 (Rosetta).\n"
            "   Có thể vẫn cài được torch (≥ 2.2.x) nhưng sẽ chậm hơn arm64 native.\n"
            "\n"
            "   Sửa: cài lại Python 3.12 native arm64 — xem docs/03_installation.md §9.2."
        )
        ok = False
    elif platform.system() == "Darwin" and py_arch == "arm64":
        print("✅ Apple Silicon arm64 native — cài torch mới nhất bình thường.")

    if ok and not venv and not conda_env:
        print("\n💡 Bạn chưa active env nào. Gợi ý:")
        print("   cd backend")
        print("   python3.12 -m venv .venv")
        print("   source .venv/bin/activate")

    print("\nGợi ý kế tiếp:")
    if ok:
        if not venv and not conda_env:
            print("  cd backend && python3.12 -m venv .venv && source .venv/bin/activate")
        print("  pip install --upgrade pip")
        print("  pip install -r backend/requirements.txt")
        print("  python -m app.db.init_db")
        print("  uvicorn app.main:app --reload")
    else:
        print("  Khắc phục các cảnh báo trên trước khi tiếp tục (xem docs/03_installation.md §9).")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
