import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from libs.result import Result, Return, Error
from src.app.services.unit_of_work import UnitOfWork

logger = logging.getLogger(__name__)


@dataclass
class StatsTimeseriesCommand:
    """Command for the correlated per-day timeline."""

    period_days: int = 30


@dataclass
class StatsTimeseriesResult:
    """One entry per day, oldest first, zero-filled."""

    days: list[dict] = field(default_factory=list)


class GetStatsTimeseriesUseCase:
    """
    Build a per-day series merging LLM usage, system events and
    ingestion job outcomes for the dashboard timeline chart.
    """

    def __init__(self, unit_of_work: UnitOfWork):
        self.unit_of_work = unit_of_work

    async def execute(
        self, command: StatsTimeseriesCommand
    ) -> Result[StatsTimeseriesResult, Error]:
        """
        Execute the timeseries aggregation.

        Args:
            command: period in days (ending today)

        Returns:
            Result with StatsTimeseriesResult or Error
        """
        today = datetime.now().date()
        start_date = today - timedelta(days=command.period_days - 1)
        since = datetime.combine(start_date, datetime.min.time())

        try:
            async with self.unit_of_work as uow:
                usage = await uow.llm_usage_repository.get_daily_series(since)
                events = await uow.system_event_repository.count_by_day(since)
                jobs = await uow.ingestion_job_repository.count_by_day(since)

            usage_by_day = {u["date"]: u for u in usage}
            events_by_day = {e["date"]: e["count"] for e in events}
            jobs_by_day = {j["date"]: j for j in jobs}

            days = []
            for i in range(command.period_days):
                d = str(start_date + timedelta(days=i))
                u = usage_by_day.get(d, {})
                j = jobs_by_day.get(d, {})
                days.append({
                    "date": d,
                    "cost": float(u.get("cost", 0.0)),
                    "calls": int(u.get("calls", 0)),
                    "tokens": int(u.get("tokens", 0)),
                    "error_count": int(events_by_day.get(d, 0)),
                    "jobs_completed": int(j.get("completed", 0)),
                    "jobs_failed": int(j.get("failed", 0)),
                })
            return Return.ok(StatsTimeseriesResult(days=days))
        except Exception as e:
            logger.error(f"Stats timeseries failed: {e}")
            return Return.err(Error(code="stats_timeseries_failed", message=str(e)))
