from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks, HTTPException

from ..schemas.training import (
    TrainingJobCreate,
    TrainingJobRead,
    TrainingLogRead,
    TrainingMetricRead,
)
from ..services import training_service
from ..services.job_queue import queue
from .deps import DB, Auth

router = APIRouter(prefix="/training", tags=["training"], dependencies=[Auth])


@router.get("/jobs", response_model=list[TrainingJobRead])
async def list_jobs(db=DB):
    return training_service.list_jobs(db)


@router.post("/jobs", response_model=TrainingJobRead, status_code=201)
async def create_job(payload: TrainingJobCreate, background: BackgroundTasks, db=DB):
    try:
        job = training_service.create_job(db, payload.model_dump())
    except ValueError as e:
        raise HTTPException(400, detail=str(e))

    background.add_task(training_service.dispatch, job.id)
    return job


@router.get("/jobs/{job_id}", response_model=TrainingJobRead)
async def get_job(job_id: int, db=DB):
    job = training_service.get_job(db, job_id)
    if not job:
        raise HTTPException(404)
    return job


@router.post("/jobs/{job_id}/cancel")
async def cancel(job_id: int, db=DB):
    job = training_service.get_job(db, job_id)
    if not job:
        raise HTTPException(404)
    if job.status not in {"queued", "running"}:
        raise HTTPException(409, "Job đã kết thúc")
    queue.request_cancel(job_id)
    job.status = "cancelling"
    db.commit()
    return {"status": "cancelling"}


@router.get("/jobs/{job_id}/metrics", response_model=list[TrainingMetricRead])
async def metrics(job_id: int, since_step: int = 0, db=DB):
    return training_service.list_metrics(db, job_id, since_step=since_step)


@router.get("/jobs/{job_id}/logs", response_model=list[TrainingLogRead])
async def logs(job_id: int, tail: int = 200, db=DB):
    return training_service.list_logs(db, job_id, tail=tail)
