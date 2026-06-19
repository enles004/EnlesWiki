import logging
from datetime import datetime, timedelta
from typing import Optional
import json
import asyncio

import redis.asyncio as aioredis
from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from config import get_config_main
from src.api.error import ClientError, ServerError
from src.dependencies import get_unit_of_work, get_redis_service
from src.api.auth import get_current_admin_user
from src.api.schemas.common import ApiResponse, ApiResponseWithMetadata
from src.app.services.unit_of_work import UnitOfWork
from src.adapters.services.workers.celery.celery_worker import worker as celery_app

router = APIRouter()
logger = logging.getLogger(__name__)

FAST_TICK_SECONDS = 10
HEAVY_EVERY_N_TICKS = 6  # heavy block every 60s
HEAVY_CACHE_TTL = 65     # seconds; must outlive the 60s heavy cadence so lock-losers can always read a fresh value
EVENT_COALESCE_SECONDS = 0.3  # swallow the rest of a progress-event burst before re-emitting ops
PROGRESS_CHANNEL_PATTERN = "repo_progress:*"  # channels published by StandardIngestionProgressService

# Queue names declared in celery_worker task_routes, deduplicated
CELERY_QUEUE_NAMES = [
    "ingestion_queue",
    "summary_queue",
    "email_queue",
    "wiki_queue",
    "learning_queue",
]


# --- Schemas ---

class UserStatsResponse(BaseModel):
    total: int = 0
    active: int = 0
    new_this_period: int = 0


class RepoStatsResponse(BaseModel):
    total: int = 0
    indexed: int = 0
    indexing_in_progress: int = 0
    indexing_failed: int = 0


class ChatStatsResponse(BaseModel):
    total_messages: int = 0
    total_sessions: int = 0
    active_users: int = 0


class LLMUsageStatsResponse(BaseModel):
    total_tokens: int = 0
    total_cost: float = 0.0
    total_calls: int = 0
    by_purpose: dict = {}


class WikiDocStatsResponse(BaseModel):
    total_docs: int = 0
    total_sections: int = 0
    verified_sections: int = 0
    last_generated_at: Optional[str] = None


class SystemEventStatsResponse(BaseModel):
    unresolved_count: int = 0
    recent_unresolved: list = []


class ResourceStatsResponse(BaseModel):
    redis_info: dict = {}
    celery_queue_sizes: dict = {}


class DashboardStatsResponse(BaseModel):
    users: UserStatsResponse = UserStatsResponse()
    repos: RepoStatsResponse = RepoStatsResponse()
    chat: ChatStatsResponse = ChatStatsResponse()
    llm_usage: LLMUsageStatsResponse = LLMUsageStatsResponse()
    wiki: WikiDocStatsResponse = WikiDocStatsResponse()
    system_events: SystemEventStatsResponse = SystemEventStatsResponse()
    resources: ResourceStatsResponse = ResourceStatsResponse()
    period_days: int = 30


class SystemEventItemResponse(BaseModel):
    id: str
    event_type: str
    severity: str
    message: str
    details: Optional[dict] = None
    created_at: str
    resolved_at: Optional[str] = None
    resolved_by: Optional[str] = None


class LLMUsageItemResponse(BaseModel):
    id: str
    purpose: str
    model: str
    provider: str
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    estimated_cost: float
    user_id: Optional[str] = None
    repo_id: Optional[str] = None
    created_at: str


class LLMUsageSummaryResponse(BaseModel):
    total_tokens: int = 0
    total_cost: float = 0.0
    total_calls: int = 0
    by_purpose: dict = {}


class UsageBreakdownRowResponse(BaseModel):
    user: Optional[str] = None
    user_id: Optional[str] = None
    repo: Optional[str] = None
    repo_id: Optional[str] = None
    purpose: Optional[str] = None
    model: Optional[str] = None
    calls: int = 0
    total_tokens: int = 0
    estimated_cost: float = 0.0


class TimeseriesDayResponse(BaseModel):
    date: str
    cost: float = 0.0
    calls: int = 0
    tokens: int = 0
    error_count: int = 0
    jobs_completed: int = 0
    jobs_failed: int = 0


# --- Endpoints ---

@router.get("/stats/dashboard", response_model=ApiResponse[DashboardStatsResponse])
async def get_dashboard_stats(
    period_days: int = Query(30, ge=1, le=365, description="Number of days for stats period"),
    admin_id: str = Depends(get_current_admin_user),
    uow: UnitOfWork = Depends(get_unit_of_work),
):
    """Get aggregated dashboard statistics for all sections."""
    from src.app.use_cases.admin.dashboard_stats import GetDashboardStatsUseCase, DashboardStatsCommand
    from src.dependencies import get_wiki_doc_repository

    use_case = GetDashboardStatsUseCase(uow, wiki_doc_repository=get_wiki_doc_repository())
    command = DashboardStatsCommand(period_days=period_days)

    result = await use_case.execute(command)

    if result.is_err():
        raise ServerError(result.err_value)

    stats = result.ok_value

    return ApiResponse(
        message="Dashboard stats retrieved",
        status=status.HTTP_200_OK,
        data=DashboardStatsResponse(
            users=UserStatsResponse(
                total=stats.users.total,
                active=stats.users.active,
                new_this_period=stats.users.new_this_period,
            ),
            repos=RepoStatsResponse(
                total=stats.repos.total,
                indexed=stats.repos.indexed,
                indexing_in_progress=stats.repos.indexing_in_progress,
                indexing_failed=stats.repos.indexing_failed,
            ),
            chat=ChatStatsResponse(
                total_messages=stats.chat.total_messages,
                total_sessions=stats.chat.total_sessions,
                active_users=stats.chat.active_users,
            ),
            llm_usage=LLMUsageStatsResponse(
                total_tokens=stats.llm_usage.total_tokens,
                total_cost=stats.llm_usage.total_cost,
                total_calls=stats.llm_usage.total_calls,
                by_purpose=stats.llm_usage.by_purpose,
            ),
            wiki=WikiDocStatsResponse(
                total_docs=stats.wiki.total_docs,
                total_sections=stats.wiki.total_sections,
                verified_sections=stats.wiki.verified_sections,
                last_generated_at=stats.wiki.last_generated_at,
            ),
            system_events=SystemEventStatsResponse(
                unresolved_count=stats.system_events.unresolved_count,
                recent_unresolved=stats.system_events.recent_unresolved,
            ),
            resources=ResourceStatsResponse(
                redis_info=stats.resources.redis_info,
                celery_queue_sizes=stats.resources.celery_queue_sizes,
            ),
            period_days=stats.period_days,
        ),
    )


@router.get("/stats/llm-usage", response_model=ApiResponseWithMetadata[list[LLMUsageItemResponse]])
async def list_llm_usage(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    purpose: Optional[str] = Query(None),
    user_id: Optional[str] = Query(None),
    repo_id: Optional[str] = Query(None),
    from_date: Optional[str] = Query(None),
    to_date: Optional[str] = Query(None),
    admin_id: str = Depends(get_current_admin_user),
    uow: UnitOfWork = Depends(get_unit_of_work),
):
    """List LLM usage logs with pagination and filters."""
    from src.app.use_cases.admin.llm_usage import ListLLMUsageUseCase, ListLLMUsageCommand

    use_case = ListLLMUsageUseCase(uow)
    command = ListLLMUsageCommand(
        page=page,
        page_size=page_size,
        purpose=purpose,
        user_id=user_id,
        repo_id=repo_id,
        from_date=from_date,
        to_date=to_date,
    )

    result = await use_case.execute(command)

    if result.is_err():
        raise ServerError(result.err_value)

    res = result.ok_value

    return ApiResponseWithMetadata(
        message="LLM usage logs retrieved",
        status=status.HTTP_200_OK,
        data=[
            LLMUsageItemResponse(
                id=item.id,
                purpose=item.purpose,
                model=item.model,
                provider=item.provider,
                prompt_tokens=item.prompt_tokens,
                completion_tokens=item.completion_tokens,
                total_tokens=item.total_tokens,
                estimated_cost=item.estimated_cost,
                user_id=item.user_id,
                repo_id=item.repo_id,
                created_at=item.created_at,
            )
            for item in res.data
        ],
        metadata={
            "page": res.page,
            "page_size": res.page_size,
            "total": res.total,
        },
    )


@router.get("/stats/llm-usage/summary", response_model=ApiResponse[LLMUsageSummaryResponse])
async def get_llm_usage_summary(
    period_days: int = Query(30, ge=1, le=365),
    admin_id: str = Depends(get_current_admin_user),
    uow: UnitOfWork = Depends(get_unit_of_work),
):
    """Get aggregated LLM usage summary for the given period."""
    from src.app.use_cases.admin.llm_usage import GetLLMUsageSummaryUseCase

    use_case = GetLLMUsageSummaryUseCase(uow)

    result = await use_case.execute(period_days=period_days)

    if result.is_err():
        raise ServerError(result.err_value)

    summary = result.ok_value

    return ApiResponse(
        message="LLM usage summary retrieved",
        status=status.HTTP_200_OK,
        data=LLMUsageSummaryResponse(
            total_tokens=summary.total_tokens,
            total_cost=summary.total_cost,
            total_calls=summary.total_calls,
            by_purpose=summary.by_purpose,
        ),
    )


@router.get("/stats/usage-breakdown", response_model=ApiResponse[list[UsageBreakdownRowResponse]])
async def get_usage_breakdown(
    group_by: str = Query(..., description="Comma-separated: user,repo,purpose,model"),
    period_days: int = Query(30, ge=1, le=365),
    limit: int = Query(20, ge=1, le=100),
    admin_id: str = Depends(get_current_admin_user),
    uow: UnitOfWork = Depends(get_unit_of_work),
):
    """Aggregate LLM usage grouped by the requested dimensions."""
    from src.app.use_cases.admin.usage_breakdown import (
        GetUsageBreakdownUseCase, UsageBreakdownCommand,
    )

    use_case = GetUsageBreakdownUseCase(uow)
    command = UsageBreakdownCommand(
        group_by=[g.strip() for g in group_by.split(",") if g.strip()],
        period_days=period_days,
        limit=limit,
    )
    result = await use_case.execute(command)

    if result.is_err():
        error = result.err_value
        if error.code == "invalid_group_by":
            raise ClientError(
                base_error=error,
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        raise ServerError(error)

    return ApiResponse(
        message="Usage breakdown retrieved",
        status=status.HTTP_200_OK,
        data=[UsageBreakdownRowResponse(**row) for row in result.ok_value.rows],
    )


@router.get("/stats/timeseries", response_model=ApiResponse[list[TimeseriesDayResponse]])
async def get_stats_timeseries(
    period_days: int = Query(30, ge=1, le=365),
    admin_id: str = Depends(get_current_admin_user),
    uow: UnitOfWork = Depends(get_unit_of_work),
):
    """Per-day correlated series: cost, calls, tokens, errors, job outcomes."""
    from src.app.use_cases.admin.stats_timeseries import (
        GetStatsTimeseriesUseCase, StatsTimeseriesCommand,
    )

    use_case = GetStatsTimeseriesUseCase(uow)
    result = await use_case.execute(StatsTimeseriesCommand(period_days=period_days))

    if result.is_err():
        raise ServerError(result.err_value)

    return ApiResponse(
        message="Timeseries retrieved",
        status=status.HTTP_200_OK,
        data=[TimeseriesDayResponse(**d) for d in result.ok_value.days],
    )


@router.get("/stats/system-events", response_model=ApiResponseWithMetadata[list[SystemEventItemResponse]])
async def list_system_events(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    event_type: Optional[str] = Query(None),
    severity: Optional[str] = Query(None),
    unresolved_only: bool = Query(False),
    admin_id: str = Depends(get_current_admin_user),
    uow: UnitOfWork = Depends(get_unit_of_work),
):
    """List system events with pagination and filters."""
    from src.app.use_cases.admin.system_events import ListSystemEventsUseCase, ListSystemEventsCommand

    use_case = ListSystemEventsUseCase(uow)
    command = ListSystemEventsCommand(
        page=page,
        page_size=page_size,
        event_type=event_type,
        severity=severity,
        unresolved_only=unresolved_only,
    )

    result = await use_case.execute(command)

    if result.is_err():
        raise ServerError(result.err_value)

    res = result.ok_value

    return ApiResponseWithMetadata(
        message="System events retrieved",
        status=status.HTTP_200_OK,
        data=[
            SystemEventItemResponse(
                id=item.id,
                event_type=item.event_type,
                severity=item.severity,
                message=item.message,
                details=item.details,
                created_at=item.created_at,
                resolved_at=item.resolved_at,
                resolved_by=item.resolved_by,
            )
            for item in res.data
        ],
        metadata={
            "page": res.page,
            "page_size": res.page_size,
            "total": res.total,
        },
    )


@router.post("/stats/system-events/{event_id}/resolve", response_model=ApiResponse[SystemEventItemResponse])
async def resolve_system_event(
    event_id: str,
    admin_id: str = Depends(get_current_admin_user),
    uow: UnitOfWork = Depends(get_unit_of_work),
):
    """Mark a system event as resolved."""
    from src.app.use_cases.admin.system_events import ResolveSystemEventUseCase, ResolveEventCommand

    use_case = ResolveSystemEventUseCase(uow)
    command = ResolveEventCommand(event_id=event_id, resolved_by=admin_id)

    result = await use_case.execute(command)

    if result.is_err():
        err = result.err_value
        if err.code == "event_not_found":
            raise ClientError(
                base_error=err,
                status_code=status.HTTP_404_NOT_FOUND,
            )
        raise ServerError(err)

    event = result.ok_value

    return ApiResponse(
        message="Event resolved",
        status=status.HTTP_200_OK,
        data=SystemEventItemResponse(
            id=event.id,
            event_type=event.event_type,
            severity=event.severity,
            message=event.message,
            details=event.details,
            created_at=event.created_at,
            resolved_at=event.resolved_at,
            resolved_by=event.resolved_by,
        ),
    )


class CreateSystemEventRequest(BaseModel):
    event_type: str
    severity: str = "info"
    message: str
    details: dict = {}


@router.post("/stats/system-events")
async def create_system_event(
    request: CreateSystemEventRequest,
    unit_of_work=Depends(get_unit_of_work),
    admin_id: str = Depends(get_current_admin_user),
):
    from src.app.use_cases.admin.system_events import CreateSystemEventUseCase, CreateSystemEventCommand
    use_case = CreateSystemEventUseCase(unit_of_work)
    result = await use_case.execute(CreateSystemEventCommand(
        event_type=request.event_type,
        severity=request.severity,
        message=request.message,
        details=request.details,
    ))
    
    if result.is_err():
        raise ServerError(result.err_value)

    return ApiResponse(
        message="System event created",
        status=status.HTTP_201_CREATED,
        data={"id": result.ok_value.id},
    )


_broker_client: aioredis.Redis | None = None


def _get_broker_client() -> aioredis.Redis:
    """Redis client bound to the Celery broker URL.

    Queue lists live in the broker database (env.yaml `celery.broker_url`,
    db 1), not in the cache database `redis.url` points at (db 0) — reading
    queue depths through the cache client always returns 0.
    """
    global _broker_client
    if _broker_client is None:
        _broker_client = aioredis.from_url(
            get_config_main().celery.broker_url, decode_responses=True
        )
    return _broker_client


async def _build_ops_block(
    redis_service,
    *,
    with_worker_ping: bool = True,
    last_worker_count: int | None = None,
) -> dict:
    """
    Cheap operational snapshot emitted on every stream tick.

    Collects worker liveness, Celery queue depths, live ingestion jobs
    and recent unresolved system events. Each section degrades
    gracefully so one failing source never blanks the whole block.

    Event-driven rebuilds pass ``with_worker_ping=False`` to skip the
    slow Celery inspect ping (up to ~4s) and reuse the last known count.
    """
    ops = {
        "worker_count": last_worker_count,
        "queues": {},
        "active_jobs": [],
        "unresolved_errors": 0,
        "recent_errors": [],
    }

    if with_worker_ping:
        try:
            pong = await asyncio.wait_for(
                asyncio.to_thread(lambda: celery_app.control.inspect(timeout=2).ping()),
                timeout=4,
            )
            ops["worker_count"] = len(pong) if pong else 0
        except Exception as e:
            logger.warning(f"Worker ping failed: {e}")
            ops["worker_count"] = None

    for queue in CELERY_QUEUE_NAMES:
        try:
            ops["queues"][queue] = int(await _get_broker_client().llen(queue))
        except Exception as e:
            logger.warning(f"Queue depth read failed for {queue}: {e}")

    async with get_unit_of_work() as uow:
        try:
            active = await uow.repo_repository.list_active_indexing()
            ops["active_jobs"] = [
                {
                    "repo_id": repo.id,
                    "name": repo.name,
                    "status": repo.status,
                    "progress": repo.progress,
                    "processed_files": repo.processed_files,
                    "total_files": repo.total_files,
                }
                for repo in active
            ]
        except Exception as e:
            logger.warning(f"Active jobs fetch failed: {e}")

        try:
            events, total = await uow.system_event_repository.find_all(
                page=1,
                page_size=5,
                unresolved_only=True,
            )
            ops["unresolved_errors"] = total
            ops["recent_errors"] = [
                {
                    "id": e.id,
                    "event_type": e.event_type,
                    "severity": e.severity,
                    "message": e.message,
                    "created_at": e.created_at.isoformat()
                    if hasattr(e.created_at, "isoformat")
                    else str(e.created_at),
                }
                for e in events
            ]
        except Exception as e:
            logger.warning(f"System events fetch failed: {e}")

    return ops


async def _build_heavy_block(redis_service, period_days: int) -> dict | None:
    """
    Expensive aggregate block, cached in Redis with a single-flight lock.

    Returns the cached payload when fresh; otherwise one stream
    connection computes it while concurrent ones wait briefly and
    re-read the cache (or skip the block this tick).
    """
    cache_key = f"admin:dash:heavy:{period_days}"
    lock_key = f"{cache_key}:lock"

    try:
        cached = await redis_service.client.get(cache_key)
        if cached:
            return json.loads(cached)
    except Exception as e:
        logger.warning(f"Heavy cache read failed: {e}")

    got_lock = True
    try:
        got_lock = await redis_service.client.set(lock_key, "1", nx=True, ex=30)
    except Exception as e:
        logger.warning(f"Heavy lock acquire failed: {e}")

    if not got_lock:
        await asyncio.sleep(1)
        try:
            cached = await redis_service.client.get(cache_key)
            if cached:
                return json.loads(cached)
        except Exception as e:
            logger.warning(f"Heavy cache re-read failed: {e}")
        return None

    try:
        heavy = await _compute_heavy_block(period_days)
        if heavy is None:
            # Core stats failed: skip the block this round, never cache a hollow value.
            return None
        try:
            await redis_service.client.set(
                cache_key, json.dumps(heavy, default=str), ex=HEAVY_CACHE_TTL
            )
        except Exception as e:
            logger.warning(f"Heavy cache write failed: {e}")
        return heavy
    finally:
        try:
            await redis_service.client.delete(lock_key)
        except Exception as e:
            logger.warning(f"Heavy lock release failed: {e}")


async def _compute_heavy_block(period_days: int) -> dict | None:
    """
    Run the expensive aggregations backing the heavy block.

    Returns None when the core dashboard-stats aggregation fails so a
    hollow block is never cached or emitted.
    """
    from src.app.use_cases.admin.dashboard_stats import GetDashboardStatsUseCase, DashboardStatsCommand
    from src.app.use_cases.admin.usage_breakdown import (
        GetUsageBreakdownUseCase, UsageBreakdownCommand,
    )
    from src.app.use_cases.admin.stats_timeseries import (
        GetStatsTimeseriesUseCase, StatsTimeseriesCommand,
    )
    from src.dependencies import get_wiki_doc_repository

    heavy: dict = {
        "stats": {},
        "usage_user_repo": [],
        "usage_purpose_model": [],
        "timeseries": [],
        "cost_today": 0.0,
        "cost_yesterday": 0.0,
    }

    stats_result = await GetDashboardStatsUseCase(
        get_unit_of_work(), wiki_doc_repository=get_wiki_doc_repository()
    ).execute(DashboardStatsCommand(period_days=period_days))
    if stats_result.is_err():
        logger.warning(f"Dashboard stats failed for stream: {stats_result.err_value}")
        return None

    stats = stats_result.ok_value
    heavy["stats"] = {
        "users": {
            "total": stats.users.total,
            "active": stats.users.active,
            "new_this_period": stats.users.new_this_period,
        },
        "repos": {
            "total": stats.repos.total,
            "indexed": stats.repos.indexed,
            "indexing_in_progress": stats.repos.indexing_in_progress,
            "indexing_failed": stats.repos.indexing_failed,
        },
        "chat": {
            "total_messages": stats.chat.total_messages,
            "total_sessions": stats.chat.total_sessions,
            "active_users": stats.chat.active_users,
        },
        "llm_usage": {
            "total_tokens": stats.llm_usage.total_tokens,
            "total_cost": stats.llm_usage.total_cost,
            "total_calls": stats.llm_usage.total_calls,
            "by_purpose": stats.llm_usage.by_purpose,
        },
        "wiki": {
            "total_docs": stats.wiki.total_docs,
            "total_sections": stats.wiki.total_sections,
            "verified_sections": stats.wiki.verified_sections,
            "last_generated_at": stats.wiki.last_generated_at,
        },
        "period_days": stats.period_days,
    }

    user_repo_result = await GetUsageBreakdownUseCase(get_unit_of_work()).execute(
        UsageBreakdownCommand(group_by=["user", "repo"], period_days=period_days, limit=10)
    )
    if not user_repo_result.is_err():
        heavy["usage_user_repo"] = user_repo_result.ok_value.rows

    purpose_model_result = await GetUsageBreakdownUseCase(get_unit_of_work()).execute(
        UsageBreakdownCommand(group_by=["purpose", "model"], period_days=period_days, limit=10)
    )
    if not purpose_model_result.is_err():
        heavy["usage_purpose_model"] = purpose_model_result.ok_value.rows

    timeseries_result = await GetStatsTimeseriesUseCase(get_unit_of_work()).execute(
        StatsTimeseriesCommand(period_days=period_days)
    )
    if not timeseries_result.is_err():
        heavy["timeseries"] = timeseries_result.ok_value.days

    try:
        midnight_today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        midnight_yesterday = midnight_today - timedelta(days=1)
        async with get_unit_of_work() as uow:
            today_stats = await uow.llm_usage_repository.get_total_stats(
                from_date=midnight_today.isoformat()
            )
            yesterday_stats = await uow.llm_usage_repository.get_total_stats(
                from_date=midnight_yesterday.isoformat(),
                to_date=midnight_today.isoformat(),
            )
        heavy["cost_today"] = float(today_stats.get("total_cost", 0.0))
        heavy["cost_yesterday"] = float(yesterday_stats.get("total_cost", 0.0))
    except Exception as e:
        logger.warning(f"Cost window fetch failed: {e}")

    return heavy


async def _next_progress_event(pubsub, timeout: float) -> dict | None:
    """Wait up to `timeout` seconds for one ingestion progress event.

    Returns the message, or None on timeout / filtered frame / read error
    (callers treat None as "no event, carry on with the slow tick").
    """
    if pubsub is None:
        await asyncio.sleep(timeout)
        return None
    try:
        msg = await pubsub.get_message(ignore_subscribe_messages=True, timeout=timeout)
    except Exception as e:
        logger.warning(f"Progress pub/sub read failed: {e}")
        await asyncio.sleep(timeout)
        return None
    if msg and msg.get("type") in ("message", "pmessage"):
        return msg
    return None


async def _drain_progress_events(pubsub, window: float) -> None:
    """Swallow the rest of an event burst so one indexing batch → one emit."""
    if pubsub is None:
        return
    loop = asyncio.get_event_loop()
    deadline = loop.time() + window
    while True:
        remaining = deadline - loop.time()
        if remaining <= 0:
            return
        try:
            msg = await pubsub.get_message(ignore_subscribe_messages=True, timeout=remaining)
        except Exception:
            return
        if msg is None:
            return


async def dashboard_stats_stream(period_days: int):
    """
    Two-cadence SSE generator for the admin dashboard.

    Emits a cheap `ops` block every FAST_TICK_SECONDS and attaches the
    Redis-cached `heavy` block every HEAVY_EVERY_N_TICKS ticks. Between
    ticks it listens on the `repo_progress:*` pub/sub channels (the same
    ones the user-side progress SSE uses) and re-emits a fresh ops block
    immediately, so admin job/progress tiles track ingestion in near
    real time instead of lagging up to a full tick.
    """
    redis_service = get_redis_service()
    loop = asyncio.get_event_loop()

    pubsub = None
    try:
        try:
            pubsub = redis_service.pubsub()
            await pubsub.psubscribe(PROGRESS_CHANNEL_PATTERN)
        except Exception as e:
            logger.warning(f"Progress pub/sub unavailable, polling only: {e}")
            pubsub = None

        tick = 0
        last_worker_count: int | None = None
        while True:
            try:
                ops = await _build_ops_block(redis_service)
                last_worker_count = ops["worker_count"]
                payload = {"ops": ops}
                if tick % HEAVY_EVERY_N_TICKS == 0:
                    try:
                        heavy = await _build_heavy_block(redis_service, period_days)
                    except Exception as e:
                        logger.warning(f"Heavy block build failed, shipping ops only: {e}")
                        heavy = None
                    if heavy:
                        payload["heavy"] = heavy
                    else:
                        payload["heavy_error"] = True
                yield f"data: {json.dumps(payload, default=str)}\n\n"
                tick += 1

                # Until the next full tick, wake on ingestion events and push
                # an ops-only update right away (worker ping skipped: it can
                # block ~4s, which would defeat the point of waking early).
                deadline = loop.time() + FAST_TICK_SECONDS
                while True:
                    remaining = deadline - loop.time()
                    if remaining <= 0:
                        break
                    event = await _next_progress_event(pubsub, remaining)
                    if event is None:
                        continue
                    await _drain_progress_events(pubsub, EVENT_COALESCE_SECONDS)
                    ops = await _build_ops_block(
                        redis_service,
                        with_worker_ping=False,
                        last_worker_count=last_worker_count,
                    )
                    yield f"data: {json.dumps({'ops': ops}, default=str)}\n\n"
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in dashboard stats stream: {e}")
                await asyncio.sleep(FAST_TICK_SECONDS)
    finally:
        if pubsub is not None:
            try:
                await pubsub.punsubscribe(PROGRESS_CHANNEL_PATTERN)
                await pubsub.close()
            except Exception:
                pass


@router.get("/stats/dashboard/stream")
async def dashboard_stats_stream_endpoint(
    period_days: int = Query(30, ge=1, le=365),
    admin_id: str = Depends(get_current_admin_user),
):
    return StreamingResponse(
        dashboard_stats_stream(period_days),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
