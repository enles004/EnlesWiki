import asyncio
import json
import logging
from fastapi import APIRouter, Depends
from starlette.responses import StreamingResponse
from src.api.auth import get_current_user_id
from src.dependencies import get_redis_service

router = APIRouter()
logger = logging.getLogger(__name__)


async def event_stream(user_id: str, redis):
    pubsub = redis.client.pubsub()
    channel = f"repo_updates:{user_id}"
    await pubsub.subscribe(channel)
    try:
        yield f"event: connected\ndata: {json.dumps({'type': 'connected'})}\n\n"
        async for message in pubsub.listen():
            if message["type"] == "message":
                data = message["data"]
                yield f"event: update\ndata: {data}\n\n"
    except asyncio.CancelledError:
        pass
    finally:
        await pubsub.unsubscribe(channel)
        await pubsub.close()


@router.get("/updates/stream")
async def updates_stream(
    user_id=Depends(get_current_user_id),
    redis=Depends(get_redis_service),
):
    return StreamingResponse(
        event_stream(user_id, redis),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
