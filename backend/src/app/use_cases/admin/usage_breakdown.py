import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from libs.result import Result, Return, Error
from src.app.services.unit_of_work import UnitOfWork

logger = logging.getLogger(__name__)

ALLOWED_GROUPS = {"user", "repo", "purpose", "model"}


@dataclass
class UsageBreakdownCommand:
    """Command for aggregating LLM usage by dimensions."""

    group_by: list[str] = field(default_factory=list)
    period_days: int = 30
    limit: int = 20


@dataclass
class UsageBreakdownResult:
    """Aggregated usage rows sorted by estimated cost desc."""

    rows: list[dict] = field(default_factory=list)


class GetUsageBreakdownUseCase:
    """
    Aggregate LLM usage logs grouped by user/repo/purpose/model.

    Powers the dashboard relationship tiles (User->Repo->Cost,
    Purpose->Model->Cost).
    """

    def __init__(self, unit_of_work: UnitOfWork):
        self.unit_of_work = unit_of_work

    async def execute(
        self, command: UsageBreakdownCommand
    ) -> Result[UsageBreakdownResult, Error]:
        """
        Execute the breakdown aggregation.

        Args:
            command: group_by dimensions, period and row limit

        Returns:
            Result with UsageBreakdownResult or Error (invalid_group_by)
        """
        invalid = [g for g in command.group_by if g not in ALLOWED_GROUPS]
        if invalid or not command.group_by:
            return Return.err(
                Error(
                    code="invalid_group_by",
                    message=f"group_by must be a non-empty subset of {sorted(ALLOWED_GROUPS)}",
                )
            )

        since = datetime.now() - timedelta(days=command.period_days)
        try:
            async with self.unit_of_work as uow:
                rows = await uow.llm_usage_repository.get_breakdown(
                    group_by=command.group_by, since=since, limit=command.limit
                )
                return Return.ok(UsageBreakdownResult(rows=rows))
        except Exception as e:
            logger.error(f"Usage breakdown failed: {e}")
            return Return.err(Error(code="usage_breakdown_failed", message=str(e)))
