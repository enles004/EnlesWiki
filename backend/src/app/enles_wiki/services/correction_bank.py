from abc import ABC, abstractmethod

from src.domain.feedback_models import CorrectionRecord
from libs.result import Error, Result


class CorrectionBank(ABC):
    @abstractmethod
    async def generate_and_store(
        self,
        feedback_record_id: str,
        query: str,
        failed_answer: str,
        context: list[dict],
        issues: list[str],
        source: str = "llm_judge",
        user_correction: str | None = None,
        user_feedback_text: str = "",
        repo_id: str = "",
    ) -> Result[CorrectionRecord, Error]:
        pass

    @abstractmethod
    async def find_similar_corrections(
        self, query: str, top_k: int = 3
    ) -> list[CorrectionRecord]:
        pass

    @abstractmethod
    async def format_corrections_as_context(
        self, corrections: list[CorrectionRecord]
    ) -> str:
        pass
