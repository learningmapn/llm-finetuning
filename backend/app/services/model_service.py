"""Adapter registry + inference."""

from __future__ import annotations

import asyncio
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models.adapter import Adapter
from ..training.inference import generate, merge_adapter


def list_adapters(db: Session) -> list[Adapter]:
    return list(db.scalars(select(Adapter).where(Adapter.archived.is_(False)).order_by(Adapter.id.desc())))


def get_adapter(db: Session, adapter_id: int) -> Adapter | None:
    return db.get(Adapter, adapter_id)


def archive_adapter(db: Session, adapter: Adapter) -> Adapter:
    adapter.archived = True
    db.commit()
    return adapter


async def infer(
    adapter: Adapter,
    *,
    messages: list[dict[str, str]],
    generation: dict[str, Any],
) -> dict[str, Any]:
    return await asyncio.to_thread(
        generate,
        adapter.base_model,
        adapter.path,
        messages,
        temperature=generation.get("temperature", 0.7),
        top_p=generation.get("top_p", 0.9),
        max_new_tokens=generation.get("max_new_tokens", 256),
        repetition_penalty=generation.get("repetition_penalty", 1.05),
    )


async def merge(adapter: Adapter, out_path: str) -> str:
    return await asyncio.to_thread(merge_adapter, adapter.base_model, adapter.path, out_path)
