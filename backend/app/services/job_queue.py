"""In-process job queue đơn giản — 1 worker process tại một thời điểm.

Lý do tách subprocess:
  - GPU memory được giải phóng hoàn toàn khi job kết thúc.
  - Crash trong worker không kill server.

Sử dụng `multiprocessing.Manager().Queue()` (proxy queue) thay vì
`multiprocessing.Queue()` thường — vì với context 'spawn' (mặc định trên
macOS / Windows / Python ≥ 3.14), Queue thường không thể pass qua
argument: phải dùng manager proxy hoặc inherit qua fork.
"""

from __future__ import annotations

import asyncio
import logging
import multiprocessing as mp
import time
from concurrent.futures import ProcessPoolExecutor
from typing import Any, Callable

logger = logging.getLogger(__name__)


class JobQueue:
    def __init__(self) -> None:
        self._executor: ProcessPoolExecutor | None = None
        # event_q ở đây là proxy queue (do Manager cấp), không phải mp.Queue thật
        self._queue: asyncio.Queue[tuple[int, Callable, dict, Any]] = asyncio.Queue()
        self._task: asyncio.Task | None = None
        self._mp_ctx = mp.get_context("spawn")  # 'spawn' để tránh fork issues với CUDA
        self._manager: Any | None = None        # SyncManager
        self._current_job_id: int | None = None
        self._cancel_flag: dict[int, bool] = {}
        self._on_event: Callable[[int, dict[str, Any]], Any] | None = None
        self._on_done: Callable[[int, dict[str, Any] | None, str | None], Any] | None = None

    def configure(
        self,
        *,
        on_event: Callable[[int, dict[str, Any]], Any],
        on_done: Callable[[int, dict[str, Any] | None, str | None], Any],
    ) -> None:
        self._on_event = on_event
        self._on_done = on_done

    async def start(self) -> None:
        if self._task is not None:
            return
        # Manager process là dedicated process serve các proxy object.
        # Queue cấp từ Manager là PICKLABLE và có thể truyền cho worker.
        self._manager = self._mp_ctx.Manager()
        self._executor = ProcessPoolExecutor(max_workers=1, mp_context=self._mp_ctx)
        self._task = asyncio.create_task(self._worker_loop())
        logger.info("JobQueue worker started.")

    async def stop(self) -> None:
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            self._task = None
        if self._executor:
            self._executor.shutdown(wait=False, cancel_futures=True)
            self._executor = None
        if self._manager:
            try:
                self._manager.shutdown()
            except Exception:
                pass
            self._manager = None

    async def enqueue(self, job_id: int, fn: Callable, kwargs: dict[str, Any]) -> None:
        if self._manager is None:
            raise RuntimeError("JobQueue chưa được start() — gọi await queue.start() trước.")
        # manager.Queue() trả về proxy picklable — pass an toàn cho subprocess.
        event_q = self._manager.Queue(maxsize=2048)
        await self._queue.put((job_id, fn, kwargs, event_q))

    def is_running(self, job_id: int) -> bool:
        return self._current_job_id == job_id

    def request_cancel(self, job_id: int) -> None:
        self._cancel_flag[job_id] = True

    async def _worker_loop(self) -> None:
        loop = asyncio.get_running_loop()
        while True:
            job_id, fn, kwargs, event_q = await self._queue.get()
            self._current_job_id = job_id
            self._cancel_flag[job_id] = False

            assert self._executor is not None
            future = loop.run_in_executor(self._executor, _run_in_subprocess, fn, kwargs, event_q)

            # Drain events từ subprocess song song
            drainer = asyncio.create_task(self._drain_events(job_id, event_q, future))

            error: str | None = None
            result: dict[str, Any] | None = None
            try:
                result = await future
            except Exception as e:
                error = f"{type(e).__name__}: {e}"
                logger.exception("Job %s failed", job_id)
            finally:
                drainer.cancel()
                try:
                    await drainer
                except asyncio.CancelledError:
                    pass
                self._current_job_id = None
                if self._on_done:
                    try:
                        await _maybe_await(self._on_done(job_id, result, error))
                    except Exception:
                        logger.exception("on_done callback failed for job %s", job_id)

    async def _drain_events(self, job_id: int, q: Any, future) -> None:
        loop = asyncio.get_running_loop()
        while True:
            done = future.done()
            try:
                empty = q.empty()
            except Exception:
                # Manager có thể đã bị shutdown — coi như xong
                empty = True
            if done and empty:
                break
            try:
                event = await loop.run_in_executor(None, _safe_get, q, 0.2)
            except Exception:
                event = None
            if event is None:
                continue
            if self._on_event:
                try:
                    await _maybe_await(self._on_event(job_id, event))
                except Exception:
                    logger.exception("on_event callback failed for job %s", job_id)


async def _maybe_await(value):
    if asyncio.iscoroutine(value):
        return await value
    return value


def _safe_get(q: Any, timeout: float):
    try:
        return q.get(timeout=timeout)
    except Exception:
        return None


def _run_in_subprocess(fn: Callable, kwargs: dict[str, Any], event_q: Any):
    """Wrapper chạy trong process con — không có ref về asyncio.

    `event_q` là proxy queue từ Manager (đã pickled qua spawn).
    """
    try:
        return fn(event_queue=event_q, **kwargs)
    except Exception as e:
        # Đẩy lỗi qua queue để parent ghi log; sau đó re-raise
        try:
            event_q.put_nowait({"type": "error", "message": str(e), "ts": time.time()})
        except Exception:
            pass
        raise


# Singleton
queue = JobQueue()
