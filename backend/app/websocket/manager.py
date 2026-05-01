"""WebSocket connection manager — group theo job_id."""

from __future__ import annotations

import asyncio
import json
import logging
from collections import defaultdict
from typing import Any

from fastapi import WebSocket

logger = logging.getLogger(__name__)


class WebSocketManager:
    def __init__(self) -> None:
        self._connections: dict[int, set[WebSocket]] = defaultdict(set)
        self._lock = asyncio.Lock()

    async def connect(self, job_id: int, websocket: WebSocket) -> None:
        await websocket.accept()
        async with self._lock:
            self._connections[job_id].add(websocket)
        logger.info("WS connected job=%s, total=%s", job_id, len(self._connections[job_id]))

    async def disconnect(self, job_id: int, websocket: WebSocket) -> None:
        async with self._lock:
            self._connections[job_id].discard(websocket)
            if not self._connections[job_id]:
                del self._connections[job_id]

    async def broadcast(self, job_id: int, payload: dict[str, Any]) -> None:
        text = json.dumps(payload, default=str, ensure_ascii=False)
        dead: list[WebSocket] = []
        async with self._lock:
            sockets = list(self._connections.get(job_id, ()))
        for ws in sockets:
            try:
                await ws.send_text(text)
            except Exception:
                dead.append(ws)
        if dead:
            async with self._lock:
                for ws in dead:
                    self._connections[job_id].discard(ws)


ws_manager = WebSocketManager()
