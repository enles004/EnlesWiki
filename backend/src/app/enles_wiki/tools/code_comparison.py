from abc import ABC, abstractmethod
from typing import Dict, Any


class CodeComparisonTool(ABC):
    @abstractmethod
    async def compare_code(
        self, project_id: str, source_a: str, source_b: str, language: str = "Vietnamese"
    ) -> Dict[str, Any]:
        """Compares two code segments and returns an analysis."""
        pass
