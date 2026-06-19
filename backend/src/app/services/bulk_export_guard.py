from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional


@dataclass
class BulkExportCheckResult:
    is_allowed: bool
    reason: Optional[str] = None


class BulkExportGuard(ABC):
    @abstractmethod
    def check_prompt(self, prompt: str) -> BulkExportCheckResult:
        pass
