from abc import ABC, abstractmethod
from typing import List, Dict, Any


class CodeSearchTool(ABC):
    @abstractmethod
    async def find_callers(
        self, project_id: str, function_name: str, limit: int = 20
    ) -> List[Dict[str, Any]]:
        """Finds callers of a specific function in a project."""
        pass

    @abstractmethod
    async def find_similar(
        self, project_id: str, function_name: str, top_k: int = 10
    ) -> List[Dict[str, Any]]:
        """Finds code segments similar to the given function."""
        pass

    @abstractmethod
    async def search(
        self, project_id: str, query: str, top_k: int = 10
    ) -> List[Dict[str, Any]]:
        """Semantically searches for code based on a natural language query."""
        pass
