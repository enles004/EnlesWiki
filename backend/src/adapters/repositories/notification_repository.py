from sqlalchemy import select, func, or_
from sqlalchemy.ext.asyncio.session import AsyncSession

from src.domain.notification import Notification
from src.app.repositories.notification_repository import (
    NotificationRepository as NotificationRepositoryInterface,
)


class NotificationRepository(NotificationRepositoryInterface):
    def __init__(self, session: AsyncSession):
        self.session = session

    async def find_by_id(self, notification_id: str) -> Notification | None:
        result = await self.session.execute(
            select(Notification).where(Notification.id == notification_id)
        )
        return result.scalar_one_or_none()

    async def find_by_user(
        self, user_id: str, page: int = 1, page_size: int = 20, unread_only: bool = False
    ) -> tuple[list[Notification], int]:
        conditions = or_(
            Notification.user_id == user_id,
            Notification.user_id.is_(None),
        )
        if unread_only:
            conditions = conditions & (Notification.is_read == False)

        base_query = select(Notification).where(conditions).order_by(Notification.created_at.desc())

        count_query = select(func.count()).select_from(base_query.subquery())
        total_result = await self.session.execute(count_query)
        total = total_result.scalar()

        paginated = base_query.offset((page - 1) * page_size).limit(page_size)
        result = await self.session.execute(paginated)
        items = list(result.scalars().all())

        return items, total

    async def find_broadcast(self, page: int = 1, page_size: int = 20) -> tuple[list[Notification], int]:
        query = select(Notification).where(Notification.user_id.is_(None)).order_by(Notification.created_at.desc())
        count_query = select(func.count()).select_from(query.subquery())
        total_result = await self.session.execute(count_query)
        total = total_result.scalar()
        paginated = query.offset((page - 1) * page_size).limit(page_size)
        result = await self.session.execute(paginated)
        return list(result.scalars().all()), total

    async def find_all(self, page: int = 1, page_size: int = 20) -> tuple[list[Notification], int]:
        query = select(Notification).order_by(Notification.created_at.desc())
        count_query = select(func.count()).select_from(query.subquery())
        total_result = await self.session.execute(count_query)
        total = total_result.scalar()
        paginated = query.offset((page - 1) * page_size).limit(page_size)
        result = await self.session.execute(paginated)
        return list(result.scalars().all()), total

    async def find_unread_for_user(self, user_id: str, since_id: str | None = None) -> list[Notification]:
        conditions = or_(
            Notification.user_id == user_id,
            Notification.user_id.is_(None),
        ) & (Notification.is_read == False)

        if since_id:
            since_notif = await self.find_by_id(since_id)
            if since_notif:
                conditions = conditions & (Notification.created_at > since_notif.created_at)

        query = select(Notification).where(conditions).order_by(Notification.created_at.asc())
        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def create(self, notification: Notification) -> None:
        self.session.add(notification)

    async def mark_read(self, notification_id: str, user_id: str) -> Notification | None:
        notif = await self.find_by_id(notification_id)
        if notif:
            if notif.user_id is not None and notif.user_id != user_id:
                return None
            notif.is_read = True
            self.session.add(notif)
        return notif
