import logging
from datetime import datetime
from typing import Optional

from motor.motor_asyncio import AsyncIOMotorDatabase

from src.app.repositories.correction_repository import CorrectionRepository
from src.domain.feedback_models import CorrectionRecord

logger = logging.getLogger(__name__)


class MongoCorrectionRepository(CorrectionRepository):
    def __init__(self, db: AsyncIOMotorDatabase):
        self._collection = db["corrections"]

    async def add(self, record: CorrectionRecord) -> None:
        await self._collection.insert_one(record.model_dump())

    async def get(self, record_id: str) -> Optional[CorrectionRecord]:
        data = await self._collection.find_one({"id": record_id})
        if data:
            data.pop("_id", None)
            return CorrectionRecord(**data)
        return None

    async def update(self, record: CorrectionRecord) -> None:
        await self._collection.replace_one(
            {"id": record.id}, record.model_dump(), upsert=True
        )

    async def get_verified_corrections(
        self, limit: int = 100
    ) -> list[CorrectionRecord]:
        cursor = self._collection.find({"verified": True}).limit(limit)
        results = []
        async for data in cursor:
            data.pop("_id", None)
            results.append(CorrectionRecord(**data))
        return results

    async def search_similar(
        self,
        query_embedding: list[float],
        top_k: int = 3,
        min_confidence: float = 0.5,
        min_similarity: float = 0.8,
    ) -> list[CorrectionRecord]:
        import numpy as np

        cursor = self._collection.find(
            {
                "confidence": {"$gte": min_confidence},
                "query_embedding": {"$exists": True, "$ne": []},
            }
        )
        candidates = []
        async for data in cursor:
            data.pop("_id", None)
            record = CorrectionRecord(**data)
            if not record.query_embedding:
                continue
            q_vec = np.array(query_embedding)
            c_vec = np.array(record.query_embedding)
            norm_q = np.linalg.norm(q_vec)
            norm_c = np.linalg.norm(c_vec)
            if norm_q == 0 or norm_c == 0:
                continue
            similarity = float(np.dot(q_vec, c_vec) / (norm_q * norm_c))
            if similarity >= min_similarity:
                candidates.append((similarity, record))

        candidates.sort(key=lambda x: x[0], reverse=True)
        return [rec for _, rec in candidates[:top_k]]

    async def increment_usage(self, record_id: str) -> None:
        await self._collection.update_one(
            {"id": record_id},
            {"$inc": {"usage_count": 1}, "$set": {"last_used_at": datetime.utcnow()}},
        )
