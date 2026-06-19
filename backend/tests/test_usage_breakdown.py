import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import asyncio
from unittest.mock import AsyncMock, MagicMock

from src.app.use_cases.admin.usage_breakdown import (
    GetUsageBreakdownUseCase,
    UsageBreakdownCommand,
)


def _make_uow(rows):
    uow = MagicMock()
    uow.llm_usage_repository.get_breakdown = AsyncMock(return_value=rows)
    ctx = MagicMock()
    ctx.__aenter__ = AsyncMock(return_value=uow)
    ctx.__aexit__ = AsyncMock(return_value=False)
    return ctx, uow


def test_rejects_invalid_group_by():
    ctx, _ = _make_uow([])
    use_case = GetUsageBreakdownUseCase(ctx)
    result = asyncio.run(
        use_case.execute(UsageBreakdownCommand(group_by=["user", "bogus"]))
    )
    assert result.is_err()
    assert result.err_value.code == "invalid_group_by"


def test_rejects_empty_group_by():
    ctx, _ = _make_uow([])
    use_case = GetUsageBreakdownUseCase(ctx)
    result = asyncio.run(use_case.execute(UsageBreakdownCommand(group_by=[])))
    assert result.is_err()
    assert result.err_value.code == "invalid_group_by"


def test_returns_rows_and_passes_args():
    rows = [{"user": "faris", "user_id": "u1", "repo": "enles-wiki", "repo_id": "r1",
             "calls": 10, "total_tokens": 1200, "estimated_cost": 1.21}]
    ctx, uow = _make_uow(rows)
    use_case = GetUsageBreakdownUseCase(ctx)
    result = asyncio.run(
        use_case.execute(UsageBreakdownCommand(group_by=["user", "repo"], period_days=7, limit=5))
    )
    assert result.is_ok()
    assert result.ok_value.rows == rows
    call = uow.llm_usage_repository.get_breakdown.call_args
    assert call.kwargs["group_by"] == ["user", "repo"]
    assert call.kwargs["limit"] == 5
