from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class AdapterRead(BaseModel):
    id: int
    job_id: int | None
    name: str
    base_model: str
    path: str
    size_bytes: int
    eval_loss: float | None
    archived: bool
    notes: str | None
    created_at: datetime

    class Config:
        from_attributes = True


class Message(BaseModel):
    role: str
    content: str


class GenerationParams(BaseModel):
    temperature: float = 0.7
    top_p: float = 0.9
    max_new_tokens: int = 256
    repetition_penalty: float = 1.05


class InferRequest(BaseModel):
    messages: list[Message] = Field(..., min_length=1)
    generation: GenerationParams = Field(default_factory=GenerationParams)


class InferResponse(BaseModel):
    response: str
    device: str
    extra: dict[str, Any] | None = None


class MergeRequest(BaseModel):
    output_path: str
