from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class LoRAConfigSchema(BaseModel):
    r: int = 16
    alpha: int = 32
    dropout: float = 0.05
    bias: str = "none"
    target_modules: list[str] = Field(
        default_factory=lambda: [
            "q_proj",
            "k_proj",
            "v_proj",
            "o_proj",
            "gate_proj",
            "up_proj",
            "down_proj",
        ]
    )


class QuantConfigSchema(BaseModel):
    load_in_4bit: bool = False
    bnb_4bit_quant_type: str = "nf4"
    bnb_4bit_compute_dtype: str = "bfloat16"
    bnb_4bit_use_double_quant: bool = True


class TrainingConfigSchema(BaseModel):
    num_train_epochs: float = 3.0
    max_steps: int = -1
    per_device_train_batch_size: int = 1
    per_device_eval_batch_size: int = 1
    gradient_accumulation_steps: int = 16
    learning_rate: float = 2e-4
    warmup_ratio: float = 0.03
    lr_scheduler_type: str = "cosine"
    weight_decay: float = 0.0
    max_seq_length: int = 2048
    packing: bool = True
    gradient_checkpointing: bool = True
    bf16: bool = True
    fp16: bool = False
    optim: str = "adamw_torch"
    eval_steps: int = 50
    save_steps: int = 100
    save_total_limit: int = 3
    logging_steps: int = 5
    seed: int = 42


class TrainingJobCreate(BaseModel):
    name: str
    base_model: str
    dataset_version_id: int
    # device: 'auto' | 'cpu' | 'mps' | 'cuda' | 'cuda:0' | 'cuda:1' | ...
    device: str = "auto"
    lora: LoRAConfigSchema = Field(default_factory=LoRAConfigSchema)
    training: TrainingConfigSchema = Field(default_factory=TrainingConfigSchema)
    quantization: QuantConfigSchema = Field(default_factory=QuantConfigSchema)
    notes: str | None = None


class TrainingJobRead(BaseModel):
    id: int
    name: str
    base_model: str
    dataset_version_id: int
    config: dict[str, Any]
    status: str
    error_message: str | None
    current_step: int
    total_steps: int
    latest_loss: float | None
    eval_loss: float | None
    started_at: datetime | None
    finished_at: datetime | None
    created_at: datetime
    notes: str | None

    class Config:
        from_attributes = True


class TrainingMetricRead(BaseModel):
    step: int
    ts: datetime
    loss: float | None
    eval_loss: float | None
    lr: float | None
    grad_norm: float | None
    throughput: float | None

    class Config:
        from_attributes = True


class TrainingLogRead(BaseModel):
    ts: datetime
    level: str
    message: str

    class Config:
        from_attributes = True
