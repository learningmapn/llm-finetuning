from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from . import __version__
from .api import datasets as datasets_api
from .api import docs_router as docs_api
from .api import health as health_api
from .api import models_router as models_api
from .api import system as system_api
from .api import training as training_api
from .core.config import get_settings
from .core.logging import new_request_id, setup_logging
from .db.init_db import init_db
from .services import training_service
from .services.job_queue import queue
from .websocket.routes import router as ws_router

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    setup_logging(settings.log_level)
    init_db()

    queue.configure(on_event=training_service.on_event, on_done=training_service.on_done)
    await queue.start()

    logger.info("LLM-Finetuning backend started, version=%s", __version__)
    try:
        yield
    finally:
        await queue.stop()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="LLM Fine-tuning Platform",
        version=__version__,
        description="Pipeline fine-tune Qwen2.5 (1.5B/3B) với QLoRA — REST + WebSocket.",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def request_id_middleware(request: Request, call_next):
        rid = new_request_id()
        try:
            response = await call_next(request)
        except Exception as e:
            logger.exception("Unhandled error")
            return JSONResponse(
                status_code=500,
                content={"error": {"code": "INTERNAL", "message": str(e)}},
                headers={"X-Request-ID": rid},
            )
        response.headers["X-Request-ID"] = rid
        return response

    # Routers
    app.include_router(health_api.router)
    app.include_router(system_api.router, prefix="/api/v1")
    app.include_router(datasets_api.router, prefix="/api/v1")
    app.include_router(training_api.router, prefix="/api/v1")
    app.include_router(models_api.router, prefix="/api/v1")
    app.include_router(docs_api.router, prefix="/api/v1")
    app.include_router(ws_router)

    return app


app = create_app()
