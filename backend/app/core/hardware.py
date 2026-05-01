"""Hardware probing helpers."""

from __future__ import annotations

import platform
from dataclasses import asdict, dataclass
from typing import Any

import psutil


@dataclass
class HardwareInfo:
    platform: str
    python_version: str
    cpu_count: int
    ram_total_gb: float
    torch_version: str | None
    torch_device: str
    cuda_available: bool
    mps_available: bool
    gpus: list[dict[str, Any]]
    bnb_available: bool

    def dict(self) -> dict[str, Any]:
        return asdict(self)


def detect_device(preferred: str = "auto") -> str:
    try:
        import torch
    except Exception:
        return "cpu"

    if preferred == "auto":
        if torch.cuda.is_available():
            return "cuda"
        if hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
            return "mps"
        return "cpu"
    return preferred


def can_use_4bit(preferred: str = "auto") -> bool:
    if preferred == "false":
        return False
    try:
        import bitsandbytes  # noqa: F401
        import torch

        if not torch.cuda.is_available():
            return False
        return True if preferred in ("auto", "true") else False
    except Exception:
        return False


def collect_hardware_info() -> HardwareInfo:
    torch_version: str | None
    cuda_available = False
    mps_available = False
    gpus: list[dict[str, Any]] = []
    try:
        import torch

        torch_version = torch.__version__
        cuda_available = torch.cuda.is_available()
        mps_available = bool(getattr(torch.backends, "mps", None) and torch.backends.mps.is_available())
        if cuda_available:
            for i in range(torch.cuda.device_count()):
                props = torch.cuda.get_device_properties(i)
                gpus.append(
                    {
                        "index": i,
                        "name": props.name,
                        "total_memory_gb": round(props.total_memory / 1024**3, 2),
                        "capability": f"{props.major}.{props.minor}",
                    }
                )
    except Exception:
        torch_version = None

    bnb_available = False
    try:
        import bitsandbytes  # noqa: F401

        bnb_available = True
    except Exception:
        bnb_available = False

    return HardwareInfo(
        platform=platform.platform(),
        python_version=platform.python_version(),
        cpu_count=psutil.cpu_count(logical=True) or 1,
        ram_total_gb=round(psutil.virtual_memory().total / 1024**3, 2),
        torch_version=torch_version,
        torch_device=detect_device(),
        cuda_available=cuda_available,
        mps_available=mps_available,
        gpus=gpus,
        bnb_available=bnb_available,
    )
