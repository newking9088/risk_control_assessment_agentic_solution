"""Send messages from a Redis channel to an open page, as server-sent events."""

import json
import logging
from collections.abc import AsyncIterator

from fastapi import Request
from fastapi.responses import StreamingResponse

from app.infra.redis_client import get_redis

logger = logging.getLogger(__name__)
HEARTBEAT_SECONDS = 15.0


async def events(request: Request, channel: str) -> AsyncIterator[str]:
    async with get_redis().pubsub() as messages:
        await messages.subscribe(channel)
        yield f"data: {json.dumps({'type': 'connected'})}\n\n"
        while not await request.is_disconnected():
            # Without a timeout this returns at once, and the loop never rests.
            message = await messages.get_message(
                ignore_subscribe_messages=True, timeout=HEARTBEAT_SECONDS
            )
            if message and message["type"] == "message":
                yield f"data: {message['data']}\n\n"
            else:
                yield f"data: {json.dumps({'type': 'heartbeat'})}\n\n"


def live_updates(request: Request, channel: str) -> StreamingResponse:
    return StreamingResponse(
        events(request, channel),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
