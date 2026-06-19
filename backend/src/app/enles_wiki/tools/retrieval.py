from abc import ABC, abstractmethod
from typing import Dict, Any, List


class CodeRetrievalTool(ABC):
    @abstractmethod
    async def retrieve_context(
        self, 
        project_id: str, 
        query: str, 
        top_k: int = 15,
        rerank_top_k: int = 8
    ) -> List[Dict[str, Any]]:
        """Retrieves and reranks relevant code context for a query."""
        pass
