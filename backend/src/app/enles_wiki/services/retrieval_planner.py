from abc import ABC, abstractmethod

from src.domain.retrieval_plan import QueryMode, RetrievalPlan
from src.app.enles_wiki.agents.orchestrator_state import IntentType
from libs.result import Result, Error


class RetrievalPlanner(ABC):
    @abstractmethod
    async def plan(
        self, query: str, mode: QueryMode, intent: IntentType
    ) -> Result[RetrievalPlan, Error]:
        pass
