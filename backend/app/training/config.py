"""Training config schemas (dataclass) — dùng giữa worker và service."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class LoraConfig:
    r: int = 16
    alpha: int = 32
    dropout: float = 0.05
    bias: str = "none"
    target_modules: list[str] = field(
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


@dataclass
class QuantConfig:
    load_in_4bit: bool = False
    bnb_4bit_quant_type: str = "nf4"
    bnb_4bit_compute_dtype: str = "bfloat16"  # bfloat16 | float16
    bnb_4bit_use_double_quant: bool = True


@dataclass
class TrainingConfig:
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


@dataclass
class JobConfig:
    base_model: str
    train_path: str
    eval_path: str | None
    output_dir: str
    # device: 'auto' | 'cpu' | 'mps' | 'cuda' | 'cuda:0' | 'cuda:1' | ...
    device: str = "auto"
    lora: LoraConfig = field(default_factory=LoraConfig)
    training: TrainingConfig = field(default_factory=TrainingConfig)
    quantization: QuantConfig = field(default_factory=QuantConfig)
    notes: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "JobConfig":
        lora = LoraConfig(**payload.get("lora", {}))
        training = TrainingConfig(**payload.get("training", {}))
        quant = QuantConfig(**payload.get("quantization", {}))
        return cls(
            base_model=payload["base_model"],
            train_path=payload["train_path"],
            eval_path=payload.get("eval_path"),
            output_dir=payload["output_dir"],
            device=payload.get("device", "auto"),
            lora=lora,
            training=training,
            quantization=quant,
            notes=payload.get("notes", ""),
        )
