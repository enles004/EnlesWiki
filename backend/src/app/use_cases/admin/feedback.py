import logging
from dataclasses import dataclass

from motor.motor_asyncio import AsyncIOMotorDatabase

from libs.result import Error, Result, Return

logger = logging.getLogger(__name__)


@dataclass
class ListFeedbackCommand:
    page: int = 1
    page_size: int = 20


@dataclass
class ListFeedbackResult:
    feedback: list[dict]
    total: int


class ListFeedbackUseCase:
    def __init__(self, mongo_db: AsyncIOMotorDatabase):
        self.db = mongo_db

    async def execute(self, command: ListFeedbackCommand) -> Result[ListFeedbackResult, Error]:
        try:
            collection = self.db["feedback_records"]
            total = await collection.count_documents({})
            cursor = (
                collection.find({})
                .sort("created_at", -1)
                .skip((command.page - 1) * command.page_size)
                .limit(command.page_size)
            )
            records = await cursor.to_list(length=command.page_size)
            
            from src.dependencies import get_session_factory
            from src.domain import User
            from sqlalchemy import select

            async with get_session_factory()() as sql_session:
                user_ids = list({r.get("user_id") for r in records if r.get("user_id")})
                users_map = {}
                if user_ids:
                    res_users = await sql_session.execute(select(User).where(User.id.in_(user_ids)))
                    for u in res_users.scalars():
                        users_map[u.id] = u.username or u.email

            for r in records:
                if "id" in r:
                    r["id"] = str(r["id"])
                if "_id" in r:
                    r["_id"] = str(r["_id"])
                
                uid = r.get("user_id")
                if uid and uid in users_map:
                    r["user_name"] = users_map[uid]
                    
            return Return.ok(ListFeedbackResult(feedback=records, total=total))
        except Exception as e:
            logger.error(f"Failed to list feedback: {e}", exc_info=True)
            return Return.err(Error(code="list_feedback_failed", message=str(e)))
