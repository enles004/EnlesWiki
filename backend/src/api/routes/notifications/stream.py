import asyncio
import json
import logging

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse

from src.api.auth import get_current_user_id
from src.dependencies import get_unit_of_work as get_uow_factory
from src.dependencies import get_redis_service

router = APIRouter()
logger = logging.getLogger(__name__)

POLL_INTERVAL = 2


async def event_stream(user_id: str, uow_factory, redis_service):
    last_id: str | None = None
    redis_available = True
    pubsub = None

    # Try Redis Pub/Sub
    try:
        pubsub = redis_service.client.pubsub()
        await pubsub.subscribe(
            f"notifications:user:{user_id}",
            "notifications:broadcast",
        )
        redis_available = True
    except Exception as e:
        logger.warning(f"Redis unavailable for SSE, falling back to polling: {e}")
        redis_available = False

    while True:
        try:
            # Try Redis first
            if redis_available and pubsub:
                message = await pubsub.get_message(
                    ignore_subscribe_messages=True, timeout=2.0
                )
                if message:
                    data = json.loads(message["data"])
                    yield f"data: {json.dumps(data)}\n\n"
                    last_id = data.get("id", last_id)
                    continue

            # Fallback: Poll DB
            if not redis_available:
                async with uow_factory() as uow:
                    notifs = await uow.notification_repository.find_unread_for_user(
                        user_id=user_id,
                        since_id=last_id,
                    )
                    for n in notifs:
                        data = {
                            "id": n.id,
                            "title": n.title,
                            "body": n.body,
                            "type": n.type,
                            "is_read": n.is_read,
                            "created_at": n.created_at.isoformat(),
                        }
                        yield f"data: {json.dumps(data)}\n\n"
                        last_id = n.id

            # Heartbeat
            yield f": heartbeat\n\n"
            await asyncio.sleep(POLL_INTERVAL)

        except asyncio.CancelledError:
            break
        except Exception as e:
            logger.error(f"SSE stream error for user {user_id}: {e}")
            await asyncio.sleep(5)
        finally:
            if pubsub:
                try:
                    await pubsub.unsubscribe()
                    await pubsub.close()
                except Exception:
                    pass

@router.get("/notifications/stream")
async def notifications_stream(
    user_id: str = Depends(get_current_user_id),
):
    redis_service = get_redis_service()
    return StreamingResponse(
        event_stream(user_id, get_uow_factory, redis_service),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
