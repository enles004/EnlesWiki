import logging
from dataclasses import dataclass

from motor.motor_asyncio import AsyncIOMotorDatabase

from libs.result import Error, Result, Return

logger = logging.getLogger(__name__)


@dataclass
class ListChatSessionsCommand:
    user_id: str | None = None
    repo_id: str | None = None
    page: int = 1
    page_size: int = 20


@dataclass
class ListChatSessionsResult:
    sessions: list[dict]
    total: int


class ListChatSessionsUseCase:
    def __init__(self, mongo_db: AsyncIOMotorDatabase):
        self.db = mongo_db

    async def execute(self, command: ListChatSessionsCommand) -> Result[ListChatSessionsResult, Error]:
        try:
            collection = self.db["chat_sessions"]
            query_filter = {}
            if command.user_id:
                query_filter["user_id"] = command.user_id
            if command.repo_id:
                query_filter["repo_id"] = command.repo_id

            total = await collection.count_documents(query_filter)
            cursor = (
                collection.find(query_filter)
                .sort("created_at", -1)
                .skip((command.page - 1) * command.page_size)
                .limit(command.page_size)
            )
            sessions = await cursor.to_list(length=command.page_size)

            from src.dependencies import get_session_factory
            from src.domain import User, Repo
            from sqlalchemy import select

            async with get_session_factory()() as sql_session:
                user_ids = list({s.get("user_id") for s in sessions if s.get("user_id")})
                repo_ids = list({s.get("repo_id") for s in sessions if s.get("repo_id")})
                
                users_map = {}
                repos_map = {}
                if user_ids:
                    res_users = await sql_session.execute(select(User).where(User.id.in_(user_ids)))
                    for u in res_users.scalars():
                        users_map[u.id] = u.username or u.email
                if repo_ids:
                    res_repos = await sql_session.execute(select(Repo).where(Repo.id.in_(repo_ids)))
                    for r in res_repos.scalars():
                        repos_map[r.id] = r.name

            for session in sessions:
                msg_count = await self.db["chat_messages"].count_documents(
                    {"session_id": session["id"]}
                )
                session["message_count"] = msg_count
                session["message_count"] = msg_count
                if "id" in session:
                    session["id"] = str(session["id"])
                if "_id" in session:
                    session["_id"] = str(session["_id"])
                
                uid = session.get("user_id")
                if uid and uid in users_map:
                    session["user_name"] = users_map[uid]
                    
                rid = session.get("repo_id")
                if rid and rid in repos_map:
                    session["repo_name"] = repos_map[rid]

            return Return.ok(ListChatSessionsResult(sessions=sessions, total=total))
        except Exception as e:
            logger.error(f"Failed to list chat sessions: {e}", exc_info=True)
            return Return.err(Error(code="list_chat_sessions_failed", message=str(e)))


class DeleteChatSessionUseCase:
    def __init__(self, mongo_db: AsyncIOMotorDatabase):
        self.db = mongo_db

    async def execute(self, session_id: str) -> Result[None, Error]:
        try:
            await self.db["chat_messages"].delete_many({"session_id": session_id})
            await self.db["session_graphs"].delete_many({"session_id": session_id})
            await self.db["chat_sessions"].delete_one({"id": session_id})
            return Return.ok(None)
        except Exception as e:
            logger.error(f"Failed to delete chat session: {e}", exc_info=True)
            return Return.err(Error(code="delete_chat_session_failed", message=str(e)))


class GetChatSessionMessagesUseCase:
    def __init__(self, mongo_db: AsyncIOMotorDatabase):
        self.db = mongo_db

    async def execute(self, session_id: str) -> Result[list[dict], Error]:
        try:
            cursor = self.db["chat_messages"].find(
                {"session_id": session_id}
            ).sort("created_at", 1)
            messages = await cursor.to_list(length=None)
            for msg in messages:
                if "id" in msg:
                    msg["id"] = str(msg["id"])
                if "_id" in msg:
                    msg["_id"] = str(msg["_id"])
            return Return.ok(messages)
        except Exception as e:
            logger.error(f"Failed to get session messages: {e}", exc_info=True)
            return Return.err(Error(code="get_messages_failed", message=str(e)))
