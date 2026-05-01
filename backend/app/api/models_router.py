from __future__ import annotations

from fastapi import APIRouter, HTTPException

from ..schemas.model import AdapterRead, InferRequest, InferResponse, MergeRequest
from ..services import model_service
from .deps import DB, Auth

router = APIRouter(prefix="/models", tags=["models"], dependencies=[Auth])


@router.get("/adapters", response_model=list[AdapterRead])
async def list_adapters(db=DB):
    return model_service.list_adapters(db)


@router.get("/adapters/{adapter_id}", response_model=AdapterRead)
async def get_adapter(adapter_id: int, db=DB):
    adapter = model_service.get_adapter(db, adapter_id)
    if not adapter:
        raise HTTPException(404)
    return adapter


@router.delete("/adapters/{adapter_id}", response_model=AdapterRead)
async def archive(adapter_id: int, db=DB):
    adapter = model_service.get_adapter(db, adapter_id)
    if not adapter:
        raise HTTPException(404)
    return model_service.archive_adapter(db, adapter)


@router.post("/adapters/{adapter_id}/infer", response_model=InferResponse)
async def infer(adapter_id: int, body: InferRequest, db=DB):
    adapter = model_service.get_adapter(db, adapter_id)
    if not adapter:
        raise HTTPException(404)
    try:
        out = await model_service.infer(
            adapter,
            messages=[m.model_dump() for m in body.messages],
            generation=body.generation.model_dump(),
        )
    except Exception as e:
        raise HTTPException(500, detail=f"Inference lỗi: {e}")
    return InferResponse(response=out["response"], device=out.get("device", "cpu"))


@router.post("/adapters/{adapter_id}/merge")
async def merge(adapter_id: int, body: MergeRequest, db=DB):
    adapter = model_service.get_adapter(db, adapter_id)
    if not adapter:
        raise HTTPException(404)
    out_path = await model_service.merge(adapter, body.output_path)
    return {"output_path": out_path}
