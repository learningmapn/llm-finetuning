from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class DatasetCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    format: Literal["alpaca", "sharegpt", "chatml", "freeform_jsonl"]
    notes: str | None = None


class DatasetRead(BaseModel):
    id: int
    name: str
    format: str
    source_path: str
    num_samples: int
    notes: str | None
    stats: dict[str, Any] | None
    status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class DatasetVersionRead(BaseModel):
    id: int
    dataset_id: int
    tokenizer_id: str
    max_length: int
    train_path: str
    eval_path: str | None
    num_train: int
    num_eval: int
    eval_ratio: float
    config: dict[str, Any] | None
    created_at: datetime

    class Config:
        from_attributes = True


class DatasetProcessRequest(BaseModel):
    tokenizer_id: str = Field(..., description="HF model id để tokenize")
    max_length: int = 2048
    eval_ratio: float = Field(0.05, ge=0.0, le=0.5)
