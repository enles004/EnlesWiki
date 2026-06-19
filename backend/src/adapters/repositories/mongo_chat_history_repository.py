import uuid
from typing import List, Optional
from motor.motor_asyncio import AsyncIOMotorClientSession, AsyncIOMotorDatabase

from libs.datetime import get_now
from src.domain.chat_models import ChatSession, ChatMessage


class MongoChatHistoryRepository:
    def __init__(
        self,
        db: AsyncIOMotorDatabase,
        session: AsyncIOMotorClientSession | None = None,
    ):
        self.db = db
        self.session = session
        self.sessions = db["chat_sessions"]
        self.messages = db["chat_messages"]

    async def create_session(self, session: ChatSession) -> None:
        await self.sessions.insert_one(session.model_dump(), session=self.session)

    async def get_session(self, session_id: str) -> Optional[ChatSession]:
        data = await self.sessions.find_one({"id": session_id}, session=self.session)
        if data:
            return ChatSession(**data)
        return None

    async def list_sessions_by_repo(
        self, user_id: str, repo_id: str, page: int = 1, per_page: int = 20
    ) -> List[ChatSession]:
        skip = (page - 1) * per_page
        cursor = (
            self.sessions.find(
                {"user_id": user_id, "repo_id": repo_id}, session=self.session
            )
            .sort("updated_at", -1)
            .skip(skip)
            .limit(per_page)
        )
        sessions = []
        async for data in cursor:
            sessions.append(ChatSession(**data))
        return sessions

    async def add_message(self, message: ChatMessage) -> None:
        await self.messages.insert_one(message.model_dump(), session=self.session)
        await self.sessions.update_one(
            {"id": message.session_id},
            {"$set": {"updated_at": message.created_at}},
            session=self.session,
        )

    async def get_messages_by_session(self, session_id: str) -> List[ChatMessage]:
        cursor = self.messages.find({"session_id": session_id}, session=self.session).sort(
            "created_at", 1
        )
        messages = []
        async for data in cursor:
            messages.append(ChatMessage(**data))
        return messages

    async def delete_session(self, session_id: str) -> None:
        await self.sessions.delete_one({"id": session_id}, session=self.session)
        await self.messages.delete_many({"session_id": session_id}, session=self.session)

    async def update_session(self, session: ChatSession) -> None:
        await self.sessions.replace_one(
            {"id": session.id}, session.model_dump(), session=self.session
        )

    async def delete_sessions_by_user(self, user_id: str) -> list[str]:
        session_ids: list[str] = []
        cursor = self.sessions.find(
            {"user_id": user_id}, {"id": 1}, session=self.session
        )
        async for doc in cursor:
            session_ids.append(doc["id"])

        if session_ids:
            await self.sessions.delete_many(
                {"id": {"$in": session_ids}}, session=self.session
            )
            await self.messages.delete_many(
                {"session_id": {"$in": session_ids}}, session=self.session
            )

        return session_ids

    async def delete_sessions_by_repo(self, repo_id: str) -> list[str]:
        """Delete all chat sessions (and their messages) for a repository.

        Returns the deleted session ids so dependent data (e.g. session graphs)
        can be cleaned up by the caller.
        """
        session_ids: list[str] = []
        cursor = self.sessions.find(
            {"repo_id": repo_id}, {"id": 1}, session=self.session
        )
        async for doc in cursor:
            session_ids.append(doc["id"])

        if session_ids:
            await self.sessions.delete_many(
                {"id": {"$in": session_ids}}, session=self.session
            )
            await self.messages.delete_many(
                {"session_id": {"$in": session_ids}}, session=self.session
            )

        return session_ids

    async def get_or_create_session(
        self, user_id: str, repo_id: str, session_id: Optional[str] = None
    ) -> ChatSession:
        """Get existing session or create a new one."""
        if session_id:
            session = await self.get_session(session_id)
            if session:
                return session

        # Create new session
        new_session = ChatSession(
            id=str(uuid.uuid4()),
            user_id=user_id,
            repo_id=repo_id,
            title="New Chat",
            created_at=get_now(),
            updated_at=get_now(),
        )
        await self.create_session(new_session)
        return new_session

    async def add_user_message(
        self, session_id: str, content: str
    ) -> ChatMessage:
        """Add a user message to the session."""
        message = ChatMessage(
            id=str(uuid.uuid4()),
            session_id=session_id,
            role="user",
            content=content,
            created_at=get_now(),
        )
        await self.add_message(message)
        return message

    async def add_assistant_message(
        self,
        session_id: str,
        content: str,
        context: Optional[List[dict]] = None,
        diagrams: Optional[List[dict]] = None,
    ) -> ChatMessage:
        """Add an assistant message to the session."""
        message = ChatMessage(
            id=str(uuid.uuid4()),
            session_id=session_id,
            role="assistant",
            content=content,
            context=context,
            diagrams=diagrams or [],
            created_at=get_now(),
        )
        await self.add_message(message)
        return message

    async def update_session_title(self, session_id: str, title: str) -> None:
        """Update the title of a session."""
        session = await self.get_session(session_id)
        if session:
            session.title = title
            session.updated_at = get_now()
            await self.update_session(session)

    async def get_session_history(self, session_id: str) -> List[ChatMessage]:
        """Get all messages for a session."""
        return await self.get_messages_by_session(session_id)
