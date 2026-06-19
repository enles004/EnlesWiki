from abc import ABC, abstractmethod
from typing import Dict, Any


class IndexTriggerTool(ABC):
    @abstractmethod
    async def trigger_indexing(
        self, user_id: str, project_id: str
    ) -> Dict[str, Any]:
        """Triggers a re-indexing task for a project."""
        pass

    @abstractmethod
    async def get_indexing_status(
        self, project_id: str
    ) -> Dict[str, Any]:
        """Gets the current status of an indexing task."""
        pass
