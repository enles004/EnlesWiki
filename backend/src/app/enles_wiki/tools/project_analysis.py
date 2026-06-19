from abc import ABC, abstractmethod
from typing import Dict, Any, List


class ProjectAnalysisTool(ABC):
    @abstractmethod
    async def generate_overview(
        self, 
        project_id: str, 
        project_metadata: Dict[str, Any], 
        language: str = "Vietnamese"
    ) -> Dict[str, Any]:
        """Generates an onboarding overview for a project."""
        pass

    @abstractmethod
    async def analyze_architecture(
        self, project_id: str, query: str
    ) -> Dict[str, Any]:
        """Analyzes project architecture, including dependency matrix and circular detection."""
        pass
