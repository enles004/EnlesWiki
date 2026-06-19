import json
import logging
import asyncio

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse

from config import get_config_main

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/repos/{repo_id}/progress/stream")
async def repo_progress_stream(repo_id: str):
    config = get_config_main()

    async def event_generator():
        import redis.asyncio as aioredis

        r = None
        try:
            r = aioredis.from_url(config.redis.url, decode_responses=True)
            pubsub = r.pubsub()
            await pubsub.subscribe(f"repo_progress:{repo_id}")

            # Send initial keepalive
            yield f"event: connected\ndata: {json.dumps({'repo_id': repo_id})}\n\n"

            async for message in pubsub.listen():
                if message["type"] == "message":
                    yield f"event: progress\ndata: {message['data']}\n\n"
        except asyncio.CancelledError:
            pass
        except Exception as e:
            logger.error(f"SSE error for repo {repo_id}: {e}")
        finally:
            if r:
                try:
                    await pubsub.unsubscribe(f"repo_progress:{repo_id}")
                    await r.close()
                except Exception:
                    pass

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
