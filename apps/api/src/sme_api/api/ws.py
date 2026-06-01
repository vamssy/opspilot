"""WebSocket chat endpoint — pipes the customer surface to the agent loop.

Protocol (JSON frames):
  client → server: {"type": "message", "content": "..."}
  server → client: {"type": "message", "message": {...}}   (inbound echo + agent reply)
                   {"type": "typing"}                        (FR-CHAT-3)
                   {"type": "turn_done", "escalated": bool, "tool_calls": [...]}
                   {"type": "error", "message": "..."}

The server is the single source of truth: it echoes the inbound message, shows a
typing indicator, runs the agent turn, then broadcasts the reply.
"""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from ..agent import run_agent_turn
from ..logging import get_logger
from ..realtime import manager

router = APIRouter(tags=["ws"])
log = get_logger("ws")


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@router.websocket("/ws/chat/{conversation_id}")
async def chat_ws(ws: WebSocket, conversation_id: str) -> None:
    room = conversation_id
    await manager.connect(room, ws)
    try:
        conv_uuid = UUID(conversation_id)
    except ValueError:
        await ws.send_json({"type": "error", "message": "invalid conversation_id"})
        await manager.disconnect(room, ws)
        return

    try:
        while True:
            data = await ws.receive_json()
            if data.get("type") != "message":
                continue
            content = (data.get("content") or "").strip()
            if not content:
                continue

            # Echo the customer message to all viewers of this conversation.
            await manager.broadcast(
                room,
                {
                    "type": "message",
                    "message": {
                        "direction": "inbound",
                        "sender_role": "customer",
                        "content": content,
                        "message_type": "text",
                        "created_at": _now_iso(),
                    },
                },
            )
            await manager.broadcast(room, {"type": "typing"})

            try:
                result = await run_agent_turn(conv_uuid, content)
            except Exception as e:  # noqa: BLE001 - never crash the socket on a turn error
                log.error("agent_turn_failed", error=str(e), conversation_id=conversation_id)
                await manager.broadcast(
                    room,
                    {"type": "error", "message": "We hit a snag — a human will follow up."},
                )
                continue

            if result.final_reply:
                await manager.broadcast(
                    room,
                    {
                        "type": "message",
                        "message": {
                            "direction": "outbound",
                            "sender_role": "human_operator" if result.escalated else "agent",
                            "content": result.final_reply,
                            "message_type": result.message_type,
                            "created_at": _now_iso(),
                        },
                    },
                )
            await manager.broadcast(
                room,
                {
                    "type": "turn_done",
                    "intent": result.intent,
                    "escalated": result.escalated,
                    "tool_calls": result.tool_calls,
                },
            )
    except WebSocketDisconnect:
        await manager.disconnect(room, ws)
