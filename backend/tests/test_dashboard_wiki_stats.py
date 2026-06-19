import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import asyncio
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock

from src.app.use_cases.admin.dashboard_stats import (
    DashboardStatsCommand,
    GetDashboardStatsUseCase,
)


def _fake_uow_cm():
    uow = MagicMock()
    cm = MagicMock()
    cm.__aenter__ = AsyncMock(return_value=uow)
    cm.__aexit__ = AsyncMock(return_value=False)
    return cm


def test_wiki_stats_collected_from_wiki_repository():
    """Requirement: 'Thống kê Tài liệu Wiki' — the dashboard stats must carry
    wiki doc counts sourced from the Mongo wiki store."""
    wiki_repo = MagicMock()
    wiki_repo.count_stats = AsyncMock(
        return_value={
            "total_docs": 3,
            "total_sections": 40,
            "verified_sections": 12,
            "last_generated_at": datetime(2026, 6, 1, 12, 0, 0),
        }
    )

    use_case = GetDashboardStatsUseCase(_fake_uow_cm(), wiki_doc_repository=wiki_repo)
    result = asyncio.run(use_case.execute(DashboardStatsCommand(period_days=7)))

    assert not result.is_err()
    wiki = result.ok_value.wiki
    assert wiki.total_docs == 3
    assert wiki.total_sections == 40
    assert wiki.verified_sections == 12
    assert wiki.last_generated_at == "2026-06-01T12:00:00"


def test_wiki_stats_failure_degrades_gracefully():
    wiki_repo = MagicMock()
    wiki_repo.count_stats = AsyncMock(side_effect=RuntimeError("mongo down"))

    use_case = GetDashboardStatsUseCase(_fake_uow_cm(), wiki_doc_repository=wiki_repo)
    result = asyncio.run(use_case.execute(DashboardStatsCommand()))

    assert not result.is_err()
    assert result.ok_value.wiki.total_docs == 0


def test_wiki_stats_skipped_without_repository():
    use_case = GetDashboardStatsUseCase(_fake_uow_cm())
    result = asyncio.run(use_case.execute(DashboardStatsCommand()))

    assert not result.is_err()
    assert result.ok_value.wiki.total_docs == 0
