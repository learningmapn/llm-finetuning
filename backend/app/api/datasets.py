from __future__ import annotations

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from ..core.config import get_settings
from ..data.validators import ValidationError
from ..schemas.dataset import DatasetProcessRequest, DatasetRead, DatasetVersionRead
from ..services import dataset_service
from .deps import DB, Auth

router = APIRouter(prefix="/datasets", tags=["datasets"], dependencies=[Auth])


@router.get("", response_model=list[DatasetRead])
async def list_(db=DB):
    return dataset_service.list_datasets(db)


@router.post("", response_model=DatasetRead, status_code=201)
async def create(
    name: str = Form(...),
    format: str = Form(...),
    notes: str | None = Form(None),
    file: UploadFile = File(...),
    db=DB,
):
    settings = get_settings()
    raw = await file.read()
    if len(raw) > settings.max_upload_mb * 1024 * 1024:
        raise HTTPException(413, f"File quá {settings.max_upload_mb}MB")
    try:
        ds = await dataset_service.create_dataset_async(
            db,
            name=name,
            fmt=format,
            file_bytes=raw,
            filename=file.filename or "dataset.jsonl",
            notes=notes,
        )
    except ValidationError as e:
        raise HTTPException(422, detail=str(e))
    except Exception as e:
        raise HTTPException(400, detail=str(e))
    return ds


@router.get("/{dataset_id}", response_model=DatasetRead)
async def get(dataset_id: int, db=DB):
    ds = dataset_service.get_dataset(db, dataset_id)
    if not ds:
        raise HTTPException(404)
    return ds


@router.get("/{dataset_id}/preview")
async def preview(dataset_id: int, limit: int = 20, offset: int = 0, db=DB):
    ds = dataset_service.get_dataset(db, dataset_id)
    if not ds:
        raise HTTPException(404)
    return {"rows": dataset_service.preview_dataset(ds, limit=limit, offset=offset)}


@router.post("/{dataset_id}/process", response_model=DatasetVersionRead, status_code=201)
async def process(dataset_id: int, body: DatasetProcessRequest, db=DB):
    ds = dataset_service.get_dataset(db, dataset_id)
    if not ds:
        raise HTTPException(404)
    version = await dataset_service.process_dataset_async(
        db,
        ds,
        tokenizer_id=body.tokenizer_id,
        max_length=body.max_length,
        eval_ratio=body.eval_ratio,
    )
    return version


@router.get("/{dataset_id}/versions", response_model=list[DatasetVersionRead])
async def versions(dataset_id: int, db=DB):
    ds = dataset_service.get_dataset(db, dataset_id)
    if not ds:
        raise HTTPException(404)
    return dataset_service.list_versions(db, dataset_id)
