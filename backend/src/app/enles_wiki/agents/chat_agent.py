from abc import ABC, abstractmethod
from typing import Any, Optional
from libs.result import Result, Error
from src.app.enles_wiki.agents.agent import BaseAgent
from src.domain.retrieval_plan import QueryMode


class ChatAgent(BaseAgent):
    @abstractmethod
    async def execute(
        self,
        user_id: str,
        query: str,
        project_id: str,
        skip_retrieval: bool = False,
        session_id: Optional[str] = None,
        memory_context: Optional[dict] = None,
        project_fingerprint: Optional[dict] = None,
        mode: QueryMode = QueryMode.FAST,
        **kwargs,
    ) -> Result[Any, Error]:
        pass
