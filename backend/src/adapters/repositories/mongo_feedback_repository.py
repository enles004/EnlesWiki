import logging
from typing import Optional

from motor.motor_asyncio import AsyncIOMotorDatabase

from src.app.repositories.feedback_repository import FeedbackRepository
from src.domain.feedback_models import FeedbackRecord

logger = logging.getLogger(__name__)


class MongoFeedbackRepository(FeedbackRepository):
    def __init__(self, db: AsyncIOMotorDatabase):
        self._collection = db["feedback_records"]

    async def add(self, record: FeedbackRecord) -> None:
        await self._collection.insert_one(record.model_dump())

    async def get(self, record_id: str) -> Optional[FeedbackRecord]:
        data = await self._collection.find_one({"id": record_id})
        if data:
            data.pop("_id", None)
            return FeedbackRecord(**data)
        return None

    async def get_by_message_id(self, message_id: str) -> Optional[FeedbackRecord]:
        data = await self._collection.find_one({"message_id": message_id})
        if data:
            data.pop("_id", None)
            return FeedbackRecord(**data)
        return None

    async def update(self, record: FeedbackRecord) -> None:
        await self._collection.replace_one(
            {"id": record.id}, record.model_dump(), upsert=True
        )

    async def get_pending_corrections(self, limit: int = 50) -> list[FeedbackRecord]:
        cursor = self._collection.find(
            {"needs_correction": True, "correction_status": "pending"}
        ).limit(limit)
        results = []
        async for data in cursor:
            data.pop("_id", None)
            results.append(FeedbackRecord(**data))
        return results
