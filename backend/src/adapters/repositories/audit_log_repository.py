from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.app.repositories.audit_log_repository import (
    AuditLogFilter,
    AuditLogRepository,
)
from src.domain.audit_log import AuditLog


class SQLAuditLogRepository(AuditLogRepository):

    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, audit_log: AuditLog) -> AuditLog:
        self.session.add(audit_log)
        await self.session.flush()
        await self.session.refresh(audit_log)
        return audit_log

    async def find_with_filters(
        self,
        query_filter: AuditLogFilter,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[AuditLog], int]:
        query = select(AuditLog)
        count_query = select(func.count(AuditLog.id))

        if query_filter.admin_id:
            query = query.where(AuditLog.admin_id == query_filter.admin_id)
            count_query = count_query.where(AuditLog.admin_id == query_filter.admin_id)
        if query_filter.action:
            query = query.where(AuditLog.action == query_filter.action)
            count_query = count_query.where(AuditLog.action == query_filter.action)
        if query_filter.target_type:
            query = query.where(AuditLog.target_type == query_filter.target_type)
            count_query = count_query.where(AuditLog.target_type == query_filter.target_type)
        if query_filter.date_from:
            query = query.where(AuditLog.created_at >= query_filter.date_from)
            count_query = count_query.where(AuditLog.created_at >= query_filter.date_from)
        if query_filter.date_to:
            query = query.where(AuditLog.created_at <= query_filter.date_to)
            count_query = count_query.where(AuditLog.created_at <= query_filter.date_to)

        query = query.order_by(AuditLog.created_at.desc())
        query = query.offset((page - 1) * page_size).limit(page_size)

        result = await self.session.execute(query)
        items = result.scalars().all()

        count_result = await self.session.execute(count_query)
        total = count_result.scalar() or 0

        return list(items), total
