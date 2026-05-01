"""Training job orchestration."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..core.config import get_settings
from ..db.session import session_scope
from ..models.adapter import Adapter
from ..models.dataset import DatasetVersion
from ..models.training import TrainingJob, TrainingLog, TrainingMetric
from ..training.config import JobConfig, LoraConfig, QuantConfig, TrainingConfig
from ..training.pipeline import worker_entrypoint
from ..websocket.manager import ws_manager
from .job_queue import queue

logger = logging.getLogger(__name__)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def list_jobs(db: Session) -> list[TrainingJob]:
    return list(db.scalars(select(TrainingJob).order_by(TrainingJob.id.desc())))


def get_job(db: Session, job_id: int) -> TrainingJob | None:
    return db.get(TrainingJob, job_id)


def list_metrics(db: Session, job_id: int, since_step: int = 0) -> list[TrainingMetric]:
    stmt = (
        select(TrainingMetric)
        .where(TrainingMetric.job_id == job_id, TrainingMetric.step >= since_step)
        .order_by(TrainingMetric.step.asc())
    )
    return list(db.scalars(stmt))


def list_logs(db: Session, job_id: int, tail: int = 200) -> list[TrainingLog]:
    stmt = (
        select(TrainingLog)
        .where(TrainingLog.job_id == job_id)
        .order_by(TrainingLog.id.desc())
        .limit(tail)
    )
    return list(reversed(list(db.scalars(stmt))))


def build_job_config(version: DatasetVersion, payload: dict[str, Any]) -> JobConfig:
    settings = get_settings()
    output_dir = settings.outputs_dir_path / "checkpoints" / f"job_{payload.get('_job_id', 'tmp')}"
    return JobConfig(
        base_model=payload["base_model"],
        train_path=version.train_path,
        eval_path=version.eval_path,
        output_dir=str(output_dir),
        lora=LoraConfig(**payload.get("lora", {})),
        training=TrainingConfig(**payload.get("training", {})),
        quantization=QuantConfig(**payload.get("quantization", {})),
        notes=payload.get("notes", ""),
    )


def create_job(db: Session, payload: dict[str, Any]) -> TrainingJob:
    version = db.get(DatasetVersion, payload["dataset_version_id"])
    if version is None:
        raise ValueError("dataset_version_id không tồn tại")

    job = TrainingJob(
        name=payload["name"],
        base_model=payload["base_model"],
        dataset_version_id=version.id,
        config=payload,
        status="queued",
        notes=payload.get("notes"),
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    return job


async def dispatch(job_id: int) -> None:
    """Đẩy job vào queue (gọi sau khi đã commit job_id vào DB)."""
    settings = get_settings()
    with session_scope() as db:
        job = db.get(TrainingJob, job_id)
        if job is None:
            raise ValueError(f"job {job_id} không tồn tại")
        version = db.get(DatasetVersion, job.dataset_version_id)
        if version is None:
            raise ValueError("dataset_version_id không tồn tại")

        output_dir = settings.outputs_dir_path / "checkpoints" / f"job_{job.id}"
        cfg = JobConfig(
            base_model=job.base_model,
            train_path=version.train_path,
            eval_path=version.eval_path,
            output_dir=str(output_dir),
            device=job.config.get("device", "auto"),
            lora=LoraConfig(**job.config.get("lora", {})),
            training=TrainingConfig(**job.config.get("training", {})),
            quantization=QuantConfig(**job.config.get("quantization", {})),
            notes=job.config.get("notes", ""),
        )
        job.status = "running"
        job.started_at = _utcnow()
        job.error_message = None

    await queue.enqueue(job_id, worker_entrypoint, {"cfg_dict": cfg.to_dict()})


# === Callbacks dùng cho job_queue =========================================


async def on_event(job_id: int, event: dict[str, Any]) -> None:
    """Gọi mỗi event từ subprocess; ghi DB + push WS."""
    etype = event.get("type")
    try:
        with session_scope() as db:
            if etype == "metric":
                m = TrainingMetric(
                    job_id=job_id,
                    step=int(event.get("step", 0)),
                    loss=event.get("loss"),
                    lr=event.get("lr"),
                    grad_norm=event.get("grad_norm"),
                    throughput=event.get("throughput"),
                )
                db.add(m)
                job = db.get(TrainingJob, job_id)
                if job:
                    job.current_step = m.step
                    if m.loss is not None:
                        job.latest_loss = m.loss
            elif etype == "eval":
                m = TrainingMetric(
                    job_id=job_id,
                    step=int(event.get("step", 0)),
                    eval_loss=event.get("eval_loss"),
                )
                db.add(m)
                job = db.get(TrainingJob, job_id)
                if job and event.get("eval_loss") is not None:
                    job.eval_loss = float(event["eval_loss"])
            elif etype == "log":
                db.add(
                    TrainingLog(
                        job_id=job_id,
                        level=event.get("level", "info"),
                        message=event.get("message", ""),
                    )
                )
            elif etype == "status":
                job = db.get(TrainingJob, job_id)
                if job:
                    job.total_steps = int(event.get("total_steps", job.total_steps))
                    job.current_step = int(event.get("current_step", job.current_step))
            elif etype == "error":
                job = db.get(TrainingJob, job_id)
                if job:
                    job.error_message = event.get("message")
            elif etype == "done":
                pass  # done được xử lý ở on_done
    except Exception:
        logger.exception("Failed to persist event for job %s", job_id)

    await ws_manager.broadcast(job_id, event)


async def on_done(job_id: int, result: dict[str, Any] | None, error: str | None) -> None:
    """Đóng sổ một job khi worker kết thúc."""
    settings = get_settings()
    with session_scope() as db:
        job = db.get(TrainingJob, job_id)
        if job is None:
            return
        job.finished_at = _utcnow()
        if error:
            job.status = "failed"
            job.error_message = error
        elif result:
            job.status = "completed"
            ev_loss = result.get("eval_loss")
            if ev_loss is not None:
                job.eval_loss = float(ev_loss)

            adapter_dir = result.get("adapter_dir")
            if adapter_dir:
                final_dir = settings.outputs_dir_path / "adapters" / f"job_{job.id}"
                final_dir.parent.mkdir(parents=True, exist_ok=True)
                if not final_dir.exists():
                    try:
                        Path(adapter_dir).rename(final_dir)
                    except Exception:
                        # nếu khác filesystem, copy
                        import shutil

                        shutil.copytree(adapter_dir, final_dir, dirs_exist_ok=True)
                size = sum(p.stat().st_size for p in final_dir.rglob("*") if p.is_file())
                adapter = Adapter(
                    job_id=job.id,
                    name=job.name,
                    base_model=job.base_model,
                    path=str(final_dir),
                    size_bytes=int(size),
                    eval_loss=job.eval_loss,
                )
                db.add(adapter)
        else:
            job.status = "failed"
            job.error_message = job.error_message or "unknown failure"

    await ws_manager.broadcast(
        job_id,
        {
            "type": "done" if error is None else "error",
            "message": error or "completed",
        },
    )
