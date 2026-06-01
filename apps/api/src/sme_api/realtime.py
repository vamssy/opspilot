"""In-process WebSocket connection manager (PRD §8.1 — Redis pub/sub is the
multi-node upgrade; a single backend node uses this directly).

Connections are grouped by conversation id so a customer's chat surface and any
dashboard viewers of the same conversation receive the same frames.
"""

from __future__ import annotations

import asyncio
from collections import defaultdict
from typing import Any

from fastapi import WebSocket

from .logging import get_logger

log = get_logger("realtime")


class ConnectionManager:
    def __init__(self) -> None:
        self._rooms: dict[str, set[WebSocket]] = defaultdict(set)
        self._lock = asyncio.Lock()

    async def connect(self, room: str, ws: WebSocket) -> None:
        await ws.accept()
        async with self._lock:
            self._rooms[room].add(ws)

    async def disconnect(self, room: str, ws: WebSocket) -> None:
        async with self._lock:
            self._rooms[room].discard(ws)
            if not self._rooms[room]:
                self._rooms.pop(room, None)

    async def broadcast(self, room: str, payload: dict[str, Any]) -> None:
        # Snapshot under lock, then send outside it; drop dead sockets.
        async with self._lock:
            targets = list(self._rooms.get(room, ()))
        dead = []
        for ws in targets:
            try:
                await ws.send_json(payload)
            except Exception:  # noqa: BLE001 - a dead socket shouldn't break the turn
                dead.append(ws)
        for ws in dead:
            await self.disconnect(room, ws)


manager = ConnectionManager()
