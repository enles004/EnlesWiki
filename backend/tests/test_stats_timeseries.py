import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import asyncio
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, MagicMock

from src.app.use_cases.admin.stats_timeseries import (
    GetStatsTimeseriesUseCase,
    StatsTimeseriesCommand,
)


def _make_uow(usage_days, event_days, job_days):
    uow = MagicMock()
    uow.llm_usage_repository.get_daily_series = AsyncMock(return_value=usage_days)
    uow.system_event_repository.count_by_day = AsyncMock(return_value=event_days)
    uow.ingestion_job_repository.count_by_day = AsyncMock(return_value=job_days)
    ctx = MagicMock()
    ctx.__aenter__ = AsyncMock(return_value=uow)
    ctx.__aexit__ = AsyncMock(return_value=False)
    return ctx


def test_returns_one_entry_per_day_zero_filled():
    today = datetime.now().date()
    d1 = str(today - timedelta(days=1))
    ctx = _make_uow(
        usage_days=[{"date": d1, "cost": 1.5, "calls": 10, "tokens": 5000}],
        event_days=[{"date": d1, "count": 2}],
        job_days=[],
    )
    use_case = GetStatsTimeseriesUseCase(ctx)
    result = asyncio.run(use_case.execute(StatsTimeseriesCommand(period_days=7)))
    assert result.is_ok()
    days = result.ok_value.days
    assert len(days) == 7
    assert days[-1]["date"] == str(today)
    merged = next(d for d in days if d["date"] == d1)
    assert merged["cost"] == 1.5
    assert merged["error_count"] == 2
    assert merged["jobs_completed"] == 0
    # day with no data at all is zero-filled
    empty = next(d for d in days if d["date"] != d1)
    assert empty["calls"] == 0 and empty["error_count"] == 0


def test_merges_job_counts():
    today = str(datetime.now().date())
    ctx = _make_uow(
        usage_days=[],
        event_days=[],
        job_days=[{"date": today, "completed": 3, "failed": 1}],
    )
    use_case = GetStatsTimeseriesUseCase(ctx)
    result = asyncio.run(use_case.execute(StatsTimeseriesCommand(period_days=1)))
    assert result.is_ok()
    assert result.ok_value.days[-1]["jobs_completed"] == 3
    assert result.ok_value.days[-1]["jobs_failed"] == 1
