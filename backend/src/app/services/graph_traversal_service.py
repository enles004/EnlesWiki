from abc import ABC, abstractmethod
from typing import Any, Dict, List


class GraphTraversalService(ABC):
    @abstractmethod
    async def find_path(
        self,
        project_id: str,
        start_node_name: str,
        end_node_name: str,
        max_depth: int = 5,
    ) -> List[Dict[str, Any]]:
        """Finds a shortest call path between two functions/nodes within a project."""
        pass

    @abstractmethod
    async def find_impact(
        self, project_id: str, node_name: str, depth: int = 3
    ) -> List[Dict[str, Any]]:
        """Finds nodes that depend on the given node (Reverse dependency)."""
        pass

    @abstractmethod
    async def find_circular_dependencies(self, project_id: str) -> List[Dict[str, Any]]:
        """Detects circular (CALLS) dependencies in the project."""
        pass

    @abstractmethod
    async def analyze_module_dependencies(self, project_id: str) -> Dict[str, Any]:
        """Analyzes dependencies between top-level modules (directories)."""
        pass

    @abstractmethod
    async def find_outbound_calls(
        self, project_id: str, start_node_name: str, depth: int = 2
    ) -> List[List[Dict[str, Any]]]:
        """Finds outbound call paths starting from a node."""
        pass
