from abc import ABC, abstractmethod

from src.domain.retrieval_plan import RetrievalPlan


class IterativeRetriever(ABC):
    @abstractmethod
    async def retrieve(self, plan: RetrievalPlan, project_id: str) -> list[dict]:
        pass
