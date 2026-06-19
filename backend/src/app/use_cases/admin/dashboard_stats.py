import logging
from dataclasses import dataclass, field
from typing import Any
from datetime import datetime, timedelta

from libs.result import Result, Return
from src.app.services.unit_of_work import UnitOfWork

logger = logging.getLogger(__name__)


@dataclass
class DashboardStatsCommand:
    period_days: int = 30


@dataclass
class UserStats:
    total: int = 0
    active: int = 0
    new_this_period: int = 0


@dataclass
class RepoStats:
    total: int = 0
    indexed: int = 0
    indexing_in_progress: int = 0
    indexing_failed: int = 0


@dataclass
class ChatStats:
    total_messages: int = 0
    total_sessions: int = 0
    active_users: int = 0


@dataclass
class LLMUsageStats:
    total_tokens: int = 0
    total_cost: float = 0.0
    total_calls: int = 0
    by_purpose: dict = field(default_factory=dict)


@dataclass
class WikiDocStats:
    total_docs: int = 0
    total_sections: int = 0
    verified_sections: int = 0
    last_generated_at: str | None = None


@dataclass
class SystemEventStats:
    unresolved_count: int = 0
    recent_unresolved: list = field(default_factory=list)


@dataclass
class ResourceStats:
    redis_info: dict = field(default_factory=dict)
    celery_queue_sizes: dict = field(default_factory=dict)


@dataclass
class DashboardStatsResult:
    users: UserStats = field(default_factory=UserStats)
    repos: RepoStats = field(default_factory=RepoStats)
    chat: ChatStats = field(default_factory=ChatStats)
    llm_usage: LLMUsageStats = field(default_factory=LLMUsageStats)
    wiki: WikiDocStats = field(default_factory=WikiDocStats)
    system_events: SystemEventStats = field(default_factory=SystemEventStats)
    resources: ResourceStats = field(default_factory=ResourceStats)
    period_days: int = 30


class GetDashboardStatsUseCase:
    """
    Use case for aggregating admin dashboard statistics.

    Gathers data from multiple repositories and services to provide
    a comprehensive view of system health and usage across users,
    repositories, LLM usage, system events, and infrastructure resources.
    """

    def __init__(self, unit_of_work: UnitOfWork, wiki_doc_repository=None):
        self.unit_of_work = unit_of_work
        # Optional because wiki docs live in Mongo, outside the SQL unit of work.
        self.wiki_doc_repository = wiki_doc_repository

    async def execute(self, command: DashboardStatsCommand) -> Result[DashboardStatsResult, Any]:
        result = DashboardStatsResult(period_days=command.period_days)
        from_date = (datetime.now() - timedelta(days=command.period_days)).isoformat()

        async with self.unit_of_work as uow:
            await self._collect_user_stats(uow, result, from_date)
            await self._collect_repo_stats(uow, result)
            await self._collect_llm_usage_stats(uow, result, from_date)
            await self._collect_system_events(uow, result)
            await self._collect_chat_stats(uow, result, from_date)
            self._collect_resource_stats(result)

        await self._collect_wiki_stats(result)

        return Return.ok(result)

    async def _collect_wiki_stats(self, result: DashboardStatsResult) -> None:
        """
        Aggregate wiki document statistics from the Mongo wiki store.

        Skipped when no wiki repository was injected; failures degrade
        gracefully like every other section.
        """
        if not self.wiki_doc_repository:
            return
        try:
            counts = await self.wiki_doc_repository.count_stats()
            last = counts.get("last_generated_at")
            result.wiki = WikiDocStats(
                total_docs=counts.get("total_docs", 0),
                total_sections=counts.get("total_sections", 0),
                verified_sections=counts.get("verified_sections", 0),
                last_generated_at=last.isoformat() if hasattr(last, "isoformat") else last,
            )
        except Exception as e:
            logger.warning(f"Failed to fetch wiki doc stats: {e}")

    async def _collect_user_stats(
        self, uow: UnitOfWork, result: DashboardStatsResult, from_date: str
    ) -> None:
        """
        Aggregate user statistics.

        Fetches total, active, and newly registered user counts.
        Handles failures gracefully to avoid blocking other stats.
        """
        try:
            _, total = await uow.user_repository.find_with_filters(page=1, page_size=1)
            result.users.total = total

            _, active_total = await uow.user_repository.find_with_filters(
                page=1, page_size=1, status_account=True
            )
            result.users.active = active_total

            all_users, _ = await uow.user_repository.find_with_filters(
                page=1, page_size=10000
            )
            if isinstance(all_users, list):
                cutoff = datetime.fromisoformat(from_date)
                for user in all_users:
                    try:
                        created = datetime.fromisoformat(user.created_at)
                        if created >= cutoff:
                            result.users.new_this_period += 1
                    except (ValueError, AttributeError):
                        pass
        except Exception as e:
            logger.warning(f"Failed to fetch user stats: {e}")

    async def _collect_repo_stats(
        self, uow: UnitOfWork, result: DashboardStatsResult
    ) -> None:
        """
        Aggregate repository statistics.

        Attempts multiple strategies to count repos, indexed status,
        in-progress indexing jobs, and failed indexing jobs.
        """
        try:
            active_repos = await uow.repo_repository.get_active_repos()
            result.repos.indexing_in_progress = len(active_repos)
        except Exception as e:
            logger.debug(f"Could not fetch active repos: {e}")

        try:
            repos, total = await uow.repo_repository.find_with_filters(
                page=1, page_size=1
            )
            result.repos.total = total
        except (AttributeError, Exception) as e:
            logger.debug(f"find_with_filters not available on repo_repository: {e}")

        try:
            all_repos = await uow.repo_repository.list_by_user(user_id="")
        except Exception as e:
            logger.debug(f"Could not list all repos: {e}")

    async def _collect_llm_usage_stats(
        self, uow: UnitOfWork, result: DashboardStatsResult, from_date: str
    ) -> None:
        """
        Aggregate LLM usage statistics.

        Fetches total token consumption, cost, and breakdown by purpose
        within the configured time period.
        """
        try:
            llm_stats = await uow.llm_usage_repository.get_total_stats(from_date=from_date)
            result.llm_usage = LLMUsageStats(
                total_tokens=llm_stats.get("total_tokens", 0),
                total_cost=llm_stats.get("total_cost", 0.0),
                total_calls=llm_stats.get("total_calls", 0),
                by_purpose=llm_stats.get("by_purpose", {}),
            )
        except Exception as e:
            logger.warning(f"Failed to fetch LLM usage stats: {e}")

    async def _collect_system_events(
        self, uow: UnitOfWork, result: DashboardStatsResult
    ) -> None:
        """
        Aggregate system event statistics.

        Fetches recent unresolved system events for admin review.
        """
        try:
            unresolved = await uow.system_event_repository.get_recent_unresolved(limit=20)
            result.system_events = SystemEventStats(
                unresolved_count=len(unresolved),
                recent_unresolved=[
                    {
                        "id": e.id,
                        "event_type": e.event_type,
                        "severity": e.severity,
                        "message": e.message,
                        "created_at": e.created_at.isoformat()
                        if hasattr(e.created_at, "isoformat")
                        else str(e.created_at),
                    }
                    for e in unresolved
                ],
            )
        except Exception as e:
            logger.warning(f"Failed to fetch system events: {e}")

    async def _collect_chat_stats(
        self, uow: UnitOfWork, result: DashboardStatsResult, from_date: str
    ) -> None:
        """
        Aggregate chat usage statistics.

        Estimates chat activity from LLM usage logs filtered by purpose.
        """
        try:
            chat_usage = await uow.llm_usage_repository.get_by_purpose(
                purpose="answer", from_date=from_date
            )
            result.chat = ChatStats(
                total_messages=len(chat_usage),
            )
        except Exception as e:
            logger.warning(f"Failed to fetch chat stats: {e}")

    def _collect_resource_stats(self, result: DashboardStatsResult) -> None:
        """
        Aggregate infrastructure resource statistics.

        Provides placeholder data for Redis status and Celery queue sizes.
        Actual integration with monitoring services can be added later.
        """
        try:
            result.resources = ResourceStats(
                redis_info={"status": "available"},
                celery_queue_sizes={
                    "ingestion_queue": 0,
                    "email_queue": 0,
                    "wiki_queue": 0,
                    "docs_index_queue": 0,
                    "learning_queue": 0,
                    "summary_queue": 0,
                },
            )
        except Exception as e:
            logger.warning(f"Failed to fetch resource stats: {e}")
