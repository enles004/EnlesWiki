from abc import ABC, abstractmethod
from typing import Any, Optional
from libs.result import Result, Error
from src.app.enles_wiki.agents.agent import BaseAgent


class AnalysisAgent(BaseAgent):
    @abstractmethod
    async def execute(
        self,
        intent: str,
        project_id: str,
        project_metadata: dict,
        query: str = "",
        **kwargs
    ) -> Result[Any, Error]:
        """Handles project-level analysis: overview, architecture scanning."""
        pass
