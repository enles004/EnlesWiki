import logging
from dataclasses import dataclass, field
from typing import Any
from datetime import datetime, timedelta

from libs.result import Result, Return
from src.app.services.unit_of_work import UnitOfWork

logger = logging.getLogger(__name__)


@dataclass
class ListLLMUsageCommand:
    page: int = 1
    page_size: int = 20
    purpose: str | None = None
    user_id: str | None = None
    repo_id: str | None = None
    from_date: str | None = None
    to_date: str | None = None


@dataclass
class LLMUsageItem:
    id: str
    purpose: str
    model: str
    provider: str
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    estimated_cost: float
    user_id: str | None
    repo_id: str | None
    created_at: str


@dataclass
class ListLLMUsageResult:
    data: list[LLMUsageItem]
    total: int
    page: int
    page_size: int


@dataclass
class LLMUsageSummary:
    total_tokens: int = 0
    total_cost: float = 0.0
    total_calls: int = 0
    by_purpose: dict = field(default_factory=dict)


class ListLLMUsageUseCase:
    def __init__(self, unit_of_work: UnitOfWork):
        self.unit_of_work = unit_of_work

    async def execute(self, command: ListLLMUsageCommand) -> Result[ListLLMUsageResult, Any]:
        async with self.unit_of_work as uow:
            logs, total = await uow.llm_usage_repository.find_all(
                page=command.page,
                page_size=command.page_size,
                purpose=command.purpose,
                user_id=command.user_id,
                repo_id=command.repo_id,
                from_date=command.from_date,
                to_date=command.to_date,
            )
            return Return.ok(
                ListLLMUsageResult(
                    data=[
                        LLMUsageItem(
                            id=log.id,
                            purpose=log.purpose,
                            model=log.model,
                            provider=log.provider,
                            prompt_tokens=log.prompt_tokens,
                            completion_tokens=log.completion_tokens,
                            total_tokens=log.total_tokens,
                            estimated_cost=log.estimated_cost,
                            user_id=log.user_id,
                            repo_id=log.repo_id,
                            created_at=log.created_at.isoformat() if hasattr(log.created_at, 'isoformat') else str(log.created_at),
                        )
                        for log in logs
                    ],
                    total=total,
                    page=command.page,
                    page_size=command.page_size,
                )
            )


class GetLLMUsageSummaryUseCase:
    def __init__(self, unit_of_work: UnitOfWork):
        self.unit_of_work = unit_of_work

    async def execute(self, period_days: int = 30) -> Result[LLMUsageSummary, Any]:
        from_date = (datetime.now() - timedelta(days=period_days)).isoformat()
        async with self.unit_of_work as uow:
            stats = await uow.llm_usage_repository.get_total_stats(from_date=from_date)
            return Return.ok(
                LLMUsageSummary(
                    total_tokens=stats.get("total_tokens", 0),
                    total_cost=stats.get("total_cost", 0.0),
                    total_calls=stats.get("total_calls", 0),
                    by_purpose=stats.get("by_purpose", {}),
                )
            )


class GetRepoLLMStatsUseCase:
    def __init__(self, unit_of_work: UnitOfWork):
        self.unit_of_work = unit_of_work

    async def execute(self, repo_id: str) -> Result[LLMUsageSummary, Any]:
        async with self.unit_of_work as uow:
            stats = await uow.llm_usage_repository.get_total_stats(repo_id=repo_id)
            return Return.ok(
                LLMUsageSummary(
                    total_tokens=stats.get("total_tokens", 0),
                    total_cost=stats.get("total_cost", 0.0),
                    total_calls=stats.get("total_calls", 0),
                    by_purpose=stats.get("by_purpose", {}),
                )
            )
