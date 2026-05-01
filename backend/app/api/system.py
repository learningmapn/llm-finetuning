from __future__ import annotations

from fastapi import APIRouter

from ..core.config import get_settings
from ..core.hardware import collect_hardware_info
from .deps import Auth

router = APIRouter(prefix="/system", tags=["system"], dependencies=[Auth])


@router.get("/info")
async def system_info():
    settings = get_settings()
    hw = collect_hardware_info().dict()
    hw["paths"] = {
        "data_dir": str(settings.data_dir_path),
        "outputs_dir": str(settings.outputs_dir_path),
        "hf_home": str(settings.hf_home_path),
    }
    hw["defaults"] = {"base_model": settings.default_base_model}
    return hw
