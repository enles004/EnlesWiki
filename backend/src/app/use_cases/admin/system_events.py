import logging
from dataclasses import dataclass
from typing import Any

from libs.result import Result, Return, Error
from src.app.services.unit_of_work import UnitOfWork

logger = logging.getLogger(__name__)


@dataclass
class ListSystemEventsCommand:
    page: int = 1
    page_size: int = 20
    event_type: str | None = None
    severity: str | None = None
    unresolved_only: bool = False


@dataclass
class SystemEventItem:
    id: str
    event_type: str
    severity: str
    message: str
    details: dict | None
    created_at: str
    resolved_at: str | None
    resolved_by: str | None


@dataclass
class ListSystemEventsResult:
    data: list[SystemEventItem]
    total: int
    page: int
    page_size: int


@dataclass
class ResolveEventCommand:
    event_id: str
    resolved_by: str


class ListSystemEventsUseCase:
    def __init__(self, unit_of_work: UnitOfWork):
        self.unit_of_work = unit_of_work

    async def execute(self, command: ListSystemEventsCommand) -> Result[ListSystemEventsResult, Any]:
        async with self.unit_of_work as uow:
            events, total = await uow.system_event_repository.find_all(
                page=command.page,
                page_size=command.page_size,
                event_type=command.event_type,
                severity=command.severity,
                unresolved_only=command.unresolved_only,
            )
            return Return.ok(
                ListSystemEventsResult(
                    data=[
                        SystemEventItem(
                            id=e.id,
                            event_type=e.event_type,
                            severity=e.severity,
                            message=e.message,
                            details=e.details,
                            created_at=e.created_at.isoformat() if hasattr(e.created_at, 'isoformat') else str(e.created_at),
                            resolved_at=e.resolved_at.isoformat() if e.resolved_at and hasattr(e.resolved_at, 'isoformat') else (str(e.resolved_at) if e.resolved_at else None),
                            resolved_by=e.resolved_by,
                        )
                        for e in events
                    ],
                    total=total,
                    page=command.page,
                    page_size=command.page_size,
                )
            )


class ResolveSystemEventUseCase:
    def __init__(self, unit_of_work: UnitOfWork):
        self.unit_of_work = unit_of_work

    async def execute(self, command: ResolveEventCommand) -> Result[SystemEventItem, Any]:
        async with self.unit_of_work as uow:
            event = await uow.system_event_repository.mark_resolved(
                event_id=command.event_id,
                resolved_by=command.resolved_by,
            )
            if not event:
                return Return.err(Error(code="event_not_found", message=f"Event {command.event_id} not found"))
            await uow.commit()
            return Return.ok(
                SystemEventItem(
                    id=event.id,
                    event_type=event.event_type,
                    severity=event.severity,
                    message=event.message,
                    details=event.details,
                    created_at=event.created_at.isoformat() if hasattr(event.created_at, 'isoformat') else str(event.created_at),
                    resolved_at=event.resolved_at.isoformat() if event.resolved_at and hasattr(event.resolved_at, 'isoformat') else (str(event.resolved_at) if event.resolved_at else None),
                    resolved_by=event.resolved_by,
                )
            )

@dataclass
class CreateSystemEventCommand:
    event_type: str
    severity: str
    message: str
    details: dict | None = None

class CreateSystemEventUseCase:
    def __init__(self, unit_of_work: UnitOfWork):
        self.unit_of_work = unit_of_work

    async def execute(self, command: CreateSystemEventCommand) -> Result[SystemEventItem, Any]:
        from src.domain.sql_models import SystemEvent
        async with self.unit_of_work as uow:
            event = SystemEvent(
                event_type=command.event_type,
                severity=command.severity,
                message=command.message,
                details=command.details,
            )
            uow.session.add(event)
            await uow.session.flush()
            await uow.session.refresh(event)
            item = SystemEventItem(
                id=event.id,
                event_type=event.event_type,
                severity=event.severity,
                message=event.message,
                details=event.details,
                created_at=event.created_at.isoformat() if hasattr(event.created_at, 'isoformat') else str(event.created_at),
                resolved_at=None,
                resolved_by=None,
            )
            return Return.ok(item)
