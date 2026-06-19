import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import asyncio
import time
from contextlib import asynccontextmanager
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.api.routes.admin import stats as stats_module


class FakePubSub:
    """Pub/sub stub: serves queued messages, then behaves like a quiet channel."""

    def __init__(self, messages=None):
        self._messages = list(messages or [])

    async def psubscribe(self, pattern):
        pass

    async def punsubscribe(self, pattern):
        pass

    async def close(self):
        pass

    async def get_message(self, ignore_subscribe_messages=False, timeout=None):
        if self._messages:
            return self._messages.pop(0)
        await asyncio.sleep(min(timeout or 0, 0.05))
        return None


def _fake_uow():
    uow = MagicMock()
    uow.repo_repository.list_active_indexing = AsyncMock(return_value=[])
    uow.system_event_repository.find_all = AsyncMock(return_value=([], 0))

    @asynccontextmanager
    async def factory():
        yield uow

    return factory


def test_queue_depths_come_from_celery_broker_db():
    """Celery queues live in the broker redis DB (db 1), not the cache DB the
    redis_service client points at (db 0) — reading via the cache client
    silently reports 0 for every queue."""
    broker = MagicMock()
    broker.llen = AsyncMock(return_value=7)
    cache_service = MagicMock()
    cache_service.client.llen = AsyncMock(return_value=0)

    with patch.object(stats_module, "_get_broker_client", return_value=broker), \
         patch.object(stats_module, "get_unit_of_work", _fake_uow()):
        ops = asyncio.run(
            stats_module._build_ops_block(cache_service, with_worker_ping=False)
        )

    assert ops["queues"] == {q: 7 for q in stats_module.CELERY_QUEUE_NAMES}
    cache_service.client.llen.assert_not_called()


def test_event_driven_rebuild_skips_worker_ping_and_keeps_last_count():
    broker = MagicMock()
    broker.llen = AsyncMock(return_value=0)

    with patch.object(stats_module, "_get_broker_client", return_value=broker), \
         patch.object(stats_module, "get_unit_of_work", _fake_uow()), \
         patch.object(stats_module.celery_app.control, "inspect") as inspect:
        ops = asyncio.run(
            stats_module._build_ops_block(
                MagicMock(), with_worker_ping=False, last_worker_count=3
            )
        )

    assert ops["worker_count"] == 3
    inspect.assert_not_called()


def test_stream_emits_ops_immediately_on_progress_event():
    """A repo_progress pub/sub event must wake the stream and push a fresh ops
    block right away instead of waiting out the FAST_TICK_SECONDS poll."""
    event = {"type": "pmessage", "channel": "repo_progress:r1", "data": "{}"}

    async def run():
        pubsub = FakePubSub([event])
        redis_service = MagicMock()
        redis_service.pubsub = MagicMock(return_value=pubsub)

        ops_mock = AsyncMock(return_value={"worker_count": 1, "queues": {}})
        with patch.object(stats_module, "get_redis_service", return_value=redis_service), \
             patch.object(stats_module, "_build_ops_block", ops_mock), \
             patch.object(stats_module, "_build_heavy_block", AsyncMock(return_value=None)):
            gen = stats_module.dashboard_stats_stream(period_days=30)
            try:
                first = await asyncio.wait_for(gen.__anext__(), timeout=2)
                started = time.monotonic()
                second = await asyncio.wait_for(gen.__anext__(), timeout=2)
                elapsed = time.monotonic() - started
            finally:
                await gen.aclose()
        return first, second, elapsed, ops_mock

    first, second, elapsed, ops_mock = asyncio.run(run())

    assert '"ops"' in first
    assert '"ops"' in second
    # Event-driven emit: far sooner than the 10s tick.
    assert elapsed < 2
    # The wake-up rebuild must skip the slow worker ping.
    assert ops_mock.await_args_list[-1].kwargs.get("with_worker_ping") is False


def test_stream_quiet_channel_waits_for_full_tick():
    """Without progress events the stream must NOT spin: no extra emits before
    the next full tick."""

    async def run():
        pubsub = FakePubSub([])
        redis_service = MagicMock()
        redis_service.pubsub = MagicMock(return_value=pubsub)

        ops_mock = AsyncMock(return_value={"worker_count": 1, "queues": {}})
        with patch.object(stats_module, "get_redis_service", return_value=redis_service), \
             patch.object(stats_module, "_build_ops_block", ops_mock), \
             patch.object(stats_module, "_build_heavy_block", AsyncMock(return_value=None)):
            gen = stats_module.dashboard_stats_stream(period_days=30)
            try:
                await asyncio.wait_for(gen.__anext__(), timeout=2)
                # Timeout, or graceful end when wait_for's cancel lands on the
                # stream's CancelledError handler — either way: no early emit.
                with pytest.raises((asyncio.TimeoutError, StopAsyncIteration)):
                    await asyncio.wait_for(gen.__anext__(), timeout=1)
            finally:
                await gen.aclose()

    asyncio.run(run())
