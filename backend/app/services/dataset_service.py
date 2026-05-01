"""Dataset CRUD + processing (run trong asyncio context của FastAPI)."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any, Iterable

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..core.config import get_settings
from ..data.loaders import iter_jsonl, load_records, save_jsonl
from ..data.processor import process_dataset
from ..data.stats import compute_stats
from ..data.formatters import to_chatml
from ..data.validators import validate_records
from ..models.dataset import Dataset, DatasetVersion


def list_datasets(db: Session) -> list[Dataset]:
    return list(db.scalars(select(Dataset).order_by(Dataset.id.desc())))


def get_dataset(db: Session, dataset_id: int) -> Dataset | None:
    return db.get(Dataset, dataset_id)


def create_dataset(
    db: Session,
    *,
    name: str,
    fmt: str,
    file_bytes: bytes,
    filename: str,
    notes: str | None = None,
) -> Dataset:
    settings = get_settings()
    raw_dir = settings.data_dir_path / "raw" / name.replace(" ", "_")
    raw_dir.mkdir(parents=True, exist_ok=True)
    src_path = raw_dir / filename
    src_path.write_bytes(file_bytes)

    # Validate sớm + tính stats trên dạng ChatML
    records = load_records(src_path)
    validate_records(records, fmt)
    chat_records = list(to_chatml(records, fmt))
    stats = compute_stats(chat_records)

    ds = Dataset(
        name=name,
        format=fmt,
        source_path=str(src_path),
        num_samples=stats["num_samples"],
        notes=notes,
        stats=stats,
        status="ready",
    )
    db.add(ds)
    db.commit()
    db.refresh(ds)
    return ds


def preview_dataset(ds: Dataset, *, limit: int = 20, offset: int = 0) -> list[dict[str, Any]]:
    records = load_records(ds.source_path)
    out: list[dict[str, Any]] = []
    for i, rec in enumerate(records):
        if i < offset:
            continue
        out.append(rec)
        if len(out) >= limit:
            break
    return out


def process_dataset_to_version(
    db: Session,
    ds: Dataset,
    *,
    tokenizer_id: str,
    max_length: int,
    eval_ratio: float,
) -> DatasetVersion:
    settings = get_settings()
    out_dir = settings.data_dir_path / "processed" / f"{ds.id}_{tokenizer_id.replace('/', '_')}_{max_length}"
    info = process_dataset(
        ds.source_path,
        fmt=ds.format,
        out_dir=out_dir,
        eval_ratio=eval_ratio,
    )

    version = DatasetVersion(
        dataset_id=ds.id,
        tokenizer_id=tokenizer_id,
        max_length=max_length,
        train_path=info["train_path"],
        eval_path=info["eval_path"],
        num_train=info["num_train"],
        num_eval=info["num_eval"],
        eval_ratio=eval_ratio,
        config={"stats": info["stats"]},
    )
    db.add(version)
    db.commit()
    db.refresh(version)
    return version


def list_versions(db: Session, dataset_id: int) -> list[DatasetVersion]:
    return list(
        db.scalars(
            select(DatasetVersion).where(DatasetVersion.dataset_id == dataset_id).order_by(DatasetVersion.id.desc())
        )
    )


def get_version(db: Session, version_id: int) -> DatasetVersion | None:
    return db.get(DatasetVersion, version_id)


async def create_dataset_async(
    db: Session,
    *,
    name: str,
    fmt: str,
    file_bytes: bytes,
    filename: str,
    notes: str | None = None,
) -> Dataset:
    return await asyncio.to_thread(
        create_dataset,
        db,
        name=name,
        fmt=fmt,
        file_bytes=file_bytes,
        filename=filename,
        notes=notes,
    )


async def process_dataset_async(
    db: Session,
    ds: Dataset,
    *,
    tokenizer_id: str,
    max_length: int,
    eval_ratio: float,
) -> DatasetVersion:
    return await asyncio.to_thread(
        process_dataset_to_version,
        db,
        ds,
        tokenizer_id=tokenizer_id,
        max_length=max_length,
        eval_ratio=eval_ratio,
    )
