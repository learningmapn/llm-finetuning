"""Training pipeline — chạy trong subprocess để cô lập GPU memory.

Entry point: `run(job_config: JobConfig, event_queue) -> dict`.

Tương thích nhiều phiên bản TRL — kwargs được route vào SFTConfig hoặc
SFTTrainer dựa trên signature thực tế (TRL 0.9-0.13 thay đổi API liên tục
với `max_seq_length`, `packing`, `dataset_text_field`, `tokenizer` ↔ `processing_class`).
"""

from __future__ import annotations

import inspect
import os
import time
import traceback
from pathlib import Path
from typing import Any

from .callbacks import make_streaming_callback
from .config import JobConfig


def _select_dtype(cfg: JobConfig):
    import torch

    if cfg.training.bf16:
        return torch.bfloat16
    if cfg.training.fp16:
        return torch.float16
    return torch.float32


def _detect_device(preferred: str = "auto") -> str:
    """Trả về 'cuda' / 'mps' / 'cpu'.

    `preferred` có thể là 'auto', 'cuda', 'cuda:N' (đã được pin qua
    CUDA_VISIBLE_DEVICES), 'mps', 'cpu'.
    """
    import torch

    if preferred and preferred.startswith("cuda"):
        # CUDA_VISIBLE_DEVICES đã set ở worker_entrypoint; chỉ cần xác nhận
        return "cuda" if torch.cuda.is_available() else "cpu"
    if preferred == "mps":
        if hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
            return "mps"
        return "cpu"
    if preferred == "cpu":
        return "cpu"

    # auto
    if torch.cuda.is_available():
        return "cuda"
    if hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
        return "mps"
    return "cpu"


def _try_make_bnb_config(cfg: JobConfig):
    """Trả về BitsAndBytesConfig nếu có thể, ngược lại None."""
    if not cfg.quantization.load_in_4bit:
        return None
    try:
        import bitsandbytes  # noqa: F401
        import torch
        from transformers import BitsAndBytesConfig

        if not torch.cuda.is_available():
            return None
        compute_dtype = (
            torch.bfloat16
            if cfg.quantization.bnb_4bit_compute_dtype == "bfloat16"
            else torch.float16
        )
        return BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type=cfg.quantization.bnb_4bit_quant_type,
            bnb_4bit_compute_dtype=compute_dtype,
            bnb_4bit_use_double_quant=cfg.quantization.bnb_4bit_use_double_quant,
        )
    except Exception:
        return None


def _load_model_and_tokenizer(cfg: JobConfig, event_queue):
    from transformers import AutoModelForCausalLM, AutoTokenizer

    device = _detect_device(cfg.device)
    dtype = _select_dtype(cfg)
    bnb = _try_make_bnb_config(cfg)

    event_queue.put_nowait(
        {
            "type": "log",
            "level": "info",
            "message": f"Tải tokenizer: {cfg.base_model}",
            "ts": time.time(),
        }
    )
    tokenizer = AutoTokenizer.from_pretrained(cfg.base_model, trust_remote_code=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    event_queue.put_nowait(
        {
            "type": "log",
            "level": "info",
            "message": f"Tải model {cfg.base_model} (device={device}, 4bit={bool(bnb)})",
            "ts": time.time(),
        }
    )

    kwargs: dict[str, Any] = {"trust_remote_code": True}
    if bnb is not None:
        kwargs["quantization_config"] = bnb
        kwargs["torch_dtype"] = dtype
    else:
        kwargs["torch_dtype"] = dtype

    model = AutoModelForCausalLM.from_pretrained(cfg.base_model, **kwargs)

    # Move sang device tương ứng (cho non-quantized — bnb tự manage device map)
    if bnb is None and device in ("cuda", "mps"):
        try:
            model = model.to(device)
        except Exception as e:
            event_queue.put_nowait({
                "type": "log", "level": "warning",
                "message": f"Không move được model sang {device}: {e}", "ts": time.time(),
            })

    if bnb is not None:
        from peft import prepare_model_for_kbit_training

        model = prepare_model_for_kbit_training(
            model, use_gradient_checkpointing=cfg.training.gradient_checkpointing
        )
    elif cfg.training.gradient_checkpointing:
        model.gradient_checkpointing_enable()
        if hasattr(model, "enable_input_require_grads"):
            model.enable_input_require_grads()

    return tokenizer, model, device


def _apply_lora(model, cfg: JobConfig):
    from peft import LoraConfig as PeftLoraConfig
    from peft import get_peft_model

    peft_cfg = PeftLoraConfig(
        r=cfg.lora.r,
        lora_alpha=cfg.lora.alpha,
        lora_dropout=cfg.lora.dropout,
        bias=cfg.lora.bias,
        target_modules=cfg.lora.target_modules,
        task_type="CAUSAL_LM",
    )
    return get_peft_model(model, peft_cfg)


def _load_dataset(cfg: JobConfig):
    from datasets import load_dataset

    data_files: dict[str, str] = {"train": cfg.train_path}
    if cfg.eval_path:
        data_files["validation"] = cfg.eval_path
    return load_dataset("json", data_files=data_files)


def _build_sft_trainer(cfg: JobConfig, model, tokenizer, ds, callback, device: str):
    """Tạo SFTTrainer cho mọi version TRL bằng cách inspect signature.

    Background: TRL đổi API liên tục:
      - 0.9-0.11: SFTConfig nhận max_seq_length, packing, dataset_text_field
      - 0.12: vẫn nhận
      - 0.13+: max_seq_length & packing CHUYỂN sang SFTTrainer (hoặc vẫn ở SFTConfig
        tuỳ release nhỏ); `tokenizer` deprecated → `processing_class`.
    """
    from trl import SFTConfig, SFTTrainer

    # Tất cả kwargs ta MUỐN truyền — sẽ filter dựa trên signature
    desired_args: dict[str, Any] = {
        "output_dir": cfg.output_dir,
        "num_train_epochs": cfg.training.num_train_epochs,
        "max_steps": cfg.training.max_steps,
        "per_device_train_batch_size": cfg.training.per_device_train_batch_size,
        "per_device_eval_batch_size": cfg.training.per_device_eval_batch_size,
        "gradient_accumulation_steps": cfg.training.gradient_accumulation_steps,
        "learning_rate": cfg.training.learning_rate,
        "warmup_ratio": cfg.training.warmup_ratio,
        "lr_scheduler_type": cfg.training.lr_scheduler_type,
        "weight_decay": cfg.training.weight_decay,
        "max_seq_length": cfg.training.max_seq_length,
        "packing": cfg.training.packing,
        "gradient_checkpointing": cfg.training.gradient_checkpointing,
        "bf16": cfg.training.bf16 and device == "cuda",
        "fp16": cfg.training.fp16 and device == "cuda",
        "optim": cfg.training.optim,
        "eval_strategy": "steps" if cfg.eval_path else "no",
        "eval_steps": cfg.training.eval_steps if cfg.eval_path else None,
        "save_strategy": "steps",
        "save_steps": cfg.training.save_steps,
        "save_total_limit": cfg.training.save_total_limit,
        "logging_steps": cfg.training.logging_steps,
        "seed": cfg.training.seed,
        "report_to": [],
        "dataset_text_field": None,  # ta dùng cột 'messages'
    }

    sft_config_params = inspect.signature(SFTConfig.__init__).parameters
    sft_trainer_params = inspect.signature(SFTTrainer.__init__).parameters

    config_kwargs: dict[str, Any] = {}
    trainer_extra_kwargs: dict[str, Any] = {}

    for k, v in desired_args.items():
        if k in sft_config_params:
            config_kwargs[k] = v
        elif k in sft_trainer_params:
            # Một số kwargs (vd. max_seq_length, packing) bị TRL chuyển sang SFTTrainer
            trainer_extra_kwargs[k] = v
        # k không có ở đâu cả → bỏ qua, version này không dùng

    # Với eval_strategy: tên cũ là 'evaluation_strategy'
    if "eval_strategy" not in sft_config_params and "evaluation_strategy" in sft_config_params:
        v = config_kwargs.pop("eval_strategy", None)
        if v is not None:
            config_kwargs["evaluation_strategy"] = v

    sft_args = SFTConfig(**config_kwargs)

    # tokenizer ↔ processing_class (TRL >= 0.12)
    trainer_kwargs: dict[str, Any] = {
        "model": model,
        "args": sft_args,
        "train_dataset": ds["train"],
        "eval_dataset": ds.get("validation"),
        "callbacks": [callback],
    }
    if "processing_class" in sft_trainer_params:
        trainer_kwargs["processing_class"] = tokenizer
    elif "tokenizer" in sft_trainer_params:
        trainer_kwargs["tokenizer"] = tokenizer
    trainer_kwargs.update(trainer_extra_kwargs)

    return SFTTrainer(**trainer_kwargs)


def run(cfg: JobConfig, event_queue) -> dict[str, Any]:
    """Hàm chính — chạy trong worker process."""
    try:
        Path(cfg.output_dir).mkdir(parents=True, exist_ok=True)

        tokenizer, model, device = _load_model_and_tokenizer(cfg, event_queue)

        event_queue.put_nowait(
            {"type": "log", "level": "info", "message": "Apply LoRA adapters...", "ts": time.time()}
        )
        model = _apply_lora(model, cfg)

        ds = _load_dataset(cfg)

        callback = make_streaming_callback(event_queue)
        trainer = _build_sft_trainer(cfg, model, tokenizer, ds, callback, device)

        train_result = trainer.train()
        metrics = train_result.metrics

        adapter_dir = Path(cfg.output_dir)
        adapter_dir.mkdir(parents=True, exist_ok=True)
        trainer.save_model(str(adapter_dir))
        tokenizer.save_pretrained(str(adapter_dir))

        eval_loss = None
        if cfg.eval_path:
            try:
                ev = trainer.evaluate()
                eval_loss = float(ev.get("eval_loss")) if "eval_loss" in ev else None
            except Exception:
                eval_loss = None

        result = {
            "status": "completed",
            "metrics": {k: (float(v) if isinstance(v, (int, float)) else v) for k, v in metrics.items()},
            "eval_loss": eval_loss,
            "adapter_dir": str(adapter_dir),
            "device": device,
        }
        event_queue.put_nowait({"type": "done", "result": result, "ts": time.time()})
        return result

    except Exception as e:  # pragma: no cover
        tb = traceback.format_exc()
        event_queue.put_nowait(
            {"type": "error", "message": str(e), "traceback": tb, "ts": time.time()}
        )
        raise


def worker_entrypoint(cfg_dict: dict[str, Any], event_queue) -> dict[str, Any]:
    """Wrapper để gọi qua ProcessPoolExecutor (cần picklable).

    QUAN TRỌNG: pin CUDA_VISIBLE_DEVICES TRƯỚC KHI import torch để chọn đúng GPU.
    """
    # Pin device qua env BEFORE bất kỳ import torch nào (kể cả gián tiếp).
    device = cfg_dict.get("device") or "auto"
    if isinstance(device, str):
        if device.startswith("cuda:"):
            # cuda:0, cuda:1, ... → chỉ expose GPU đó cho process này
            os.environ["CUDA_VISIBLE_DEVICES"] = device.split(":", 1)[1]
        elif device == "cpu":
            os.environ["CUDA_VISIBLE_DEVICES"] = ""

    if "HF_HOME" in os.environ:
        os.environ.setdefault("TRANSFORMERS_CACHE", os.environ["HF_HOME"])

    cfg = JobConfig.from_dict(cfg_dict)
    return run(cfg, event_queue)
