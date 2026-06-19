from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime

from src.domain.audit_log import AuditLog


@dataclass
class AuditLogFilter:
    admin_id: str | None = None
    action: str | None = None
    target_type: str | None = None
    date_from: datetime | None = None
    date_to: datetime | None = None


class AuditLogRepository(ABC):

    @abstractmethod
    async def create(self, audit_log: AuditLog) -> AuditLog:
        ...

    @abstractmethod
    async def find_with_filters(
        self,
        query_filter: AuditLogFilter,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[AuditLog], int]:
        ...
