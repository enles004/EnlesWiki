import logging
from dataclasses import dataclass
from datetime import datetime

from libs.result import Error, Result, Return

from src.app.repositories.audit_log_repository import (
    AuditLogFilter,
    AuditLogRepository,
)
from src.domain.audit_log import AuditLog

logger = logging.getLogger(__name__)


@dataclass
class LogAuditCommand:
    admin_id: str
    action: str
    target_type: str
    target_id: str | None = None
    details: dict | None = None


class AuditLogUseCase:

    def __init__(self, audit_log_repository: AuditLogRepository):
        self.audit_log_repository = audit_log_repository

    async def log(self, command: LogAuditCommand) -> Result[AuditLog, Error]:
        try:
            audit_log = AuditLog(
                admin_id=command.admin_id,
                action=command.action,
                target_type=command.target_type,
                target_id=command.target_id,
                details=command.details or {},
            )
            created = await self.audit_log_repository.create(audit_log)
            return Return.ok(created)
        except Exception as e:
            logger.error(f"Failed to create audit log: {e}", exc_info=True)
            return Return.err(Error(code="audit_log_failed", message=str(e)))

    async def list_logs(
        self,
        query_filter: AuditLogFilter,
        page: int = 1,
        page_size: int = 20,
    ) -> Result[tuple[list[AuditLog], int], Error]:
        try:
            result = await self.audit_log_repository.find_with_filters(
                query_filter, page, page_size
            )
            return Return.ok(result)
        except Exception as e:
            logger.error(f"Failed to list audit logs: {e}", exc_info=True)
            return Return.err(
                Error(code="audit_log_list_failed", message=str(e))
            )
