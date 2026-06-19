from datetime import datetime

from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio.session import AsyncSession

from src.app.repositories.system_event_repository import (
    SystemEventRepository as SystemEventRepositoryInterface,
)
from src.domain.sql_models import SystemEvent


class SystemEventRepository(SystemEventRepositoryInterface):
    def __init__(self, session: AsyncSession):
        self.session = session

    async def add(self, event: SystemEvent) -> None:
        self.session.add(event)

    async def find_by_id(self, event_id: str) -> SystemEvent | None:
        result = await self.session.execute(
            select(SystemEvent).where(SystemEvent.id == event_id)
        )
        return result.scalars().first()

    async def find_all(
        self,
        page: int = 1,
        page_size: int = 20,
        event_type: str | None = None,
        severity: str | None = None,
        unresolved_only: bool = False,
    ) -> tuple[list[SystemEvent], int]:
        query = select(SystemEvent)
        count_query = select(func.count(SystemEvent.id))
        conditions = []
        if event_type:
            conditions.append(SystemEvent.event_type == event_type)
        if severity:
            conditions.append(SystemEvent.severity == severity)
        if unresolved_only:
            conditions.append(SystemEvent.resolved_at.is_(None))
        if conditions:
            query = query.where(and_(*conditions))
            count_query = count_query.where(and_(*conditions))
        query = query.order_by(SystemEvent.created_at.desc())
        query = query.offset((page - 1) * page_size).limit(page_size)
        result = await self.session.execute(query)
        total_result = await self.session.execute(count_query)
        return list(result.scalars().all()), total_result.scalar() or 0

    async def get_recent_unresolved(self, limit: int = 10) -> list[SystemEvent]:
        result = await self.session.execute(
            select(SystemEvent)
            .where(SystemEvent.resolved_at.is_(None))
            .order_by(SystemEvent.created_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())

    async def mark_resolved(self, event_id: str, resolved_by: str) -> SystemEvent | None:
        event = await self.find_by_id(event_id)
        if not event:
            return None
        event.resolved_at = func.now()
        event.resolved_by = resolved_by
        self.session.add(event)
        return event

    async def count_by_day(self, since: datetime) -> list[dict]:
        """Per-day event counts for the timeline chart."""
        day = func.date(SystemEvent.created_at).label("date")
        result = await self.session.execute(
            select(day, func.count(SystemEvent.id).label("count"))
            .where(SystemEvent.created_at >= since)
            .group_by(day)
            .order_by(day)
        )
        return [{"date": str(r.date), "count": int(r.count)} for r in result.all()]
